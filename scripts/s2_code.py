"""Case study 1 (s2) · Evidence Scout: the code blocks shared by the notebook (scripts/s2_content.py) and the
build-time experiment (scripts/s2_experiment.py).

Keeping one copy of every function guarantees that the notebook replays exactly the conversations recorded when the
experiment was run: a replay key is sha1(model + json(messages) + json(tools)), so any difference in prompts or tool
outputs would break it.
"""

# ------------------------------------------------------------------------------------------- backend ladder (HEAVY)
LADDER = r'''
# The LLM backend ladder: 1) Ollama on this machine, 2) an OpenAI-compatible endpoint, 3) replay of recorded replies
import hashlib, re, time, requests
from pathlib import Path

def _secret(name, default=None):
    """An environment variable, or a Colab Secret (key icon on the left) with the same name."""
    val = os.environ.get(name)
    if not val:
        try:
            from google.colab import userdata
            val = userdata.get(name)
        except Exception:
            val = None
    return val or default

OLLAMA_URL = _secret("OLLAMA_URL", "http://localhost:11434")
AGENT_MODEL = _secret("AGENT_MODEL", "qwen3:8b")          # the main agent model
SMALL_MODEL = "llama3.2:3b"                                # the small comparison model
AGENT_BASE_URL, AGENT_API_KEY = _secret("AGENT_BASE_URL"), _secret("AGENT_API_KEY")
OPTIONS = {"temperature": 0, "seed": 42}                   # as deterministic as the backend allows

def load_json_data(name, default=None):
    """A json file shipped with the course: local copy, or downloaded from GitHub in Colab."""
    path = data_path(name)
    try:
        if path.startswith("http"):
            return requests.get(path, timeout=60).json()
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

REPLAY = load_json_data("s2_replay.json", {})              # replies recorded when the course was built
_BUILD = os.environ.get("LLM_RECORD")                      # set only while the course material is being built
_REPLAY_SAVE = Path(_BUILD).resolve().parents[1] / "data" / "s2_replay.json" if _BUILD else None
CALL_LOG = []                                              # every call made in this session

def replay_key(model, messages, tools=None, fmt=None):
    blob = model + json.dumps(messages, sort_keys=True, ensure_ascii=False) + json.dumps(tools or [], sort_keys=True)
    if fmt is not None:
        blob += json.dumps(fmt, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()

def _ollama_models():
    try:
        return [m["name"] for m in requests.get(OLLAMA_URL + "/api/tags", timeout=3).json().get("models", [])]
    except Exception:
        return []

OLLAMA_MODELS = _ollama_models()
if OLLAMA_MODELS:
    BACKEND = "ollama"
elif AGENT_BASE_URL and AGENT_API_KEY:
    BACKEND = "openai-compatible"
else:
    BACKEND = "replay"

def _norm_reply(content, tool_calls):
    """One canonical assistant message, whatever the backend (no call ids: they are random)."""
    msg = {"role": "assistant", "content": (content or "").strip()}
    calls = []
    for tc in tool_calls or []:
        fn = tc.get("function", tc)
        args = fn.get("arguments") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {"_unparsed": args}
        calls.append({"function": {"name": fn.get("name"), "arguments": args}})
    if calls:
        msg["tool_calls"] = calls
    return msg

def _call_ollama(model, messages, tools, fmt):
    body = {"model": model, "messages": messages, "stream": False, "options": OPTIONS}
    if tools:
        body["tools"] = tools
    if fmt is not None:
        body["format"] = fmt
    if model.startswith("qwen3"):
        body["think"] = False                              # no hidden reasoning: answer or call a tool directly
    r = requests.post(OLLAMA_URL + "/api/chat", json=body, timeout=600)
    r.raise_for_status()
    m = r.json()["message"]
    return _norm_reply(m.get("content"), m.get("tool_calls"))

def _to_openai(messages):
    out, n = [], 0
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            calls = []
            for tc in m["tool_calls"]:
                n += 1
                calls.append({"id": f"call_{n}", "type": "function",
                              "function": {"name": tc["function"]["name"], "arguments": json.dumps(tc["function"]["arguments"])}})
            out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": calls})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": f"call_{n}", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out

def _call_openai(model, messages, tools, fmt):
    body = {"model": model, "messages": _to_openai(messages), "temperature": 0, "seed": 42}
    if tools:
        body["tools"] = tools
    if fmt is not None:
        body["response_format"] = {"type": "json_object"}
    r = requests.post(AGENT_BASE_URL.rstrip("/") + "/chat/completions", json=body, timeout=600,
                      headers={"Authorization": f"Bearer {AGENT_API_KEY}"})
    r.raise_for_status()
    m = r.json()["choices"][0]["message"]
    return _norm_reply(m.get("content"), m.get("tool_calls"))

class NoModel(Exception):
    pass

def chat(messages, tools=None, model=None, fmt=None, prefer_replay=False):
    """Send a conversation to the model. Returns (assistant_message, info) with info = {source, seconds}."""
    model = model or AGENT_MODEL
    key = replay_key(model, messages, tools, fmt)
    rec = REPLAY.get(key)
    use_replay = rec is not None and (prefer_replay or _BUILD or BACKEND == "replay"
                                      or (BACKEND == "ollama" and model not in OLLAMA_MODELS))
    if use_replay:
        reply, info = dict(rec["reply"]), {"source": f"replay of {model} (recorded {rec['date']})", "seconds": rec["seconds"]}
    elif BACKEND == "ollama" and model in OLLAMA_MODELS:
        t0 = time.time()
        reply = _call_ollama(model, messages, tools, fmt)
        info = {"source": f"{model} via Ollama", "seconds": round(time.time() - t0, 2)}
    elif BACKEND == "openai-compatible":
        t0 = time.time()
        reply = _call_openai(model, messages, tools, fmt)
        info = {"source": f"{model} via {AGENT_BASE_URL}", "seconds": round(time.time() - t0, 2)}
    else:
        raise NoModel(f"no recorded reply for this exact conversation with {model}; connect Ollama or an endpoint")
    if _REPLAY_SAVE is not None and not use_replay:          # build time: keep every live reply for replay
        REPLAY[key] = {"model": model, "date": time.strftime("%Y-%m-%d"), "seconds": info["seconds"], "reply": reply}
        _REPLAY_SAVE.write_text(json.dumps(REPLAY, ensure_ascii=False, indent=0))
    CALL_LOG.append({"model": model, "messages": messages, "tools": [t["function"]["name"] for t in tools or []],
                     "reply": reply, **info})
    return reply, info

print(f"Backend: {BACKEND}" + (f" (models: {', '.join(OLLAMA_MODELS)})" if OLLAMA_MODELS else "")
      + f" | agent model: {AGENT_MODEL} | recorded replies available: {len(REPLAY)}")
if BACKEND == "replay":
    print("No model connected: the cells below REPLAY the replies recorded when the course was built.")
'''

# ------------------------------------------------------------------------------------------- abstract rebuild (C, browser-safe)
ABSTRACT_CODE = r'''
# OpenAlex stores an abstract as an "inverted index": each word with the positions where it occurs
def rebuild_abstract(inverted_index):
    """Turn {"Biochar": [0], "increased": [1, 9], ...} back into running text."""
    if not inverted_index:
        return ""
    positions = sorted((pos, word) for word, where in inverted_index.items() for pos in where)
    text = " ".join(word for _, word in positions)
    return re.sub(r"^(abstract|summary)[:.\s]+", "", text, flags=re.I).strip()
'''

# ------------------------------------------------------------------------------------------- tools (HEAVY)
TOOLS_CODE = r'''
# The two tools of the agent: search OpenAlex (CC-licensed open-access works only) and read an abstract
OPENALEX = "https://api.openalex.org/works"
HEADERS = {"User-Agent": "aimlar-course-notebook"}      # a generic client name; no e-mail is sent
CC_LICENCES = "cc-by|cc-by-sa|cc-by-nc|cc-by-nc-sa|cc-by-nd|cc-by-nc-nd|cc0"
OPENALEX_API_KEY = _secret("OPENALEX_API_KEY")           # optional: a free key raises the daily OpenAlex budget
LIVE_SEARCH = False                                      # True: ask OpenAlex again even if the answer is cached
OA_CACHE = load_json_data("s2_openalex_cache.json", {"search": {}, "works": {}})
TOOL_LOG = []

def _openalex(url, params=None):
    params = dict(params or {})
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    r = requests.get(url, params=params, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return r.json()

def _as_year(v):
    try:
        return int(str(v)[:4]) if v not in (None, "", "null") else None
    except Exception:
        return None

def _slim(w):
    """The fields we keep from an OpenAlex work (the abstract is rebuilt from its inverted index)."""
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
    return {"id": w["id"].rsplit("/", 1)[-1], "title": " ".join((w.get("title") or "").split()),
            "year": w.get("publication_year"), "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
            "venue": src, "cited_by": w.get("cited_by_count"),
            "licence": (w.get("best_oa_location") or {}).get("license"),
            "abstract": rebuild_abstract(w.get("abstract_inverted_index"))}

def search_papers(query, from_year=None, to_year=None, n=5):
    """OpenAlex search restricted to works with an abstract and a Creative Commons open-access licence."""
    n = max(1, min(int(n or 5), 8))
    fy, ty = _as_year(from_year), _as_year(to_year)
    key = json.dumps([str(query).strip().lower(), fy, ty, n])
    if key not in OA_CACHE["search"] or LIVE_SEARCH:
        filt = f"has_abstract:true,best_oa_location.license:{CC_LICENCES}"
        if fy:
            filt += f",from_publication_date:{fy}-01-01"
        if ty:
            filt += f",to_publication_date:{ty}-12-31"
        data = _openalex(OPENALEX, {"search": str(query), "filter": filt, "per-page": n,
                                    "select": "id,title,publication_year,doi,cited_by_count,primary_location,"
                                              "best_oa_location,abstract_inverted_index"})
        works = [_slim(w) for w in data["results"]]
        for w in works:
            OA_CACHE["works"][w["id"]] = w
        OA_CACHE["search"][key] = [w["id"] for w in works]
    return [{k: OA_CACHE["works"][i][k] for k in ("id", "title", "year", "doi", "venue", "cited_by", "licence")}
            for i in OA_CACHE["search"][key]]

ABSTRACT_CHARS = 1800                                    # long abstracts are cut here to keep the context small

def read_abstract(work_id):
    """The abstract of one work (OpenAlex ID such as W2921169853)."""
    m = re.search(r"W\d+", str(work_id))
    if not m:
        return {"error": f"'{work_id}' is not an OpenAlex work ID (they look like W2921169853)"}
    wid = m.group(0)
    if wid not in OA_CACHE["works"]:
        try:
            OA_CACHE["works"][wid] = _slim(_openalex(f"{OPENALEX}/{wid}"))
        except Exception as err:
            return {"error": f"work {wid} not found ({type(err).__name__})"}
    w = OA_CACHE["works"][wid]
    if not str(w.get("licence") or "").startswith("cc"):
        return {"error": f"{wid} has no Creative Commons licence; its abstract is not used in this course"}
    ab = w["abstract"] or ""
    if len(ab) > ABSTRACT_CHARS:
        ab = ab[:ABSTRACT_CHARS].rsplit(" ", 1)[0] + " …"
    return {"id": wid, "title": w["title"], "year": w["year"], "abstract": ab}

TOOL_FUNCS = {"search_papers": search_papers, "read_abstract": read_abstract}
TOOLS = [
    {"type": "function", "function": {
        "name": "search_papers",
        "description": "Search OpenAlex for open-access research papers (Creative Commons licence) about a topic. "
                       "Returns a list of works with id, title, year, doi, venue, cited_by and licence (no abstracts).",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "search words, e.g. 'biochar rice yield'"},
            "from_year": {"type": "integer", "description": "earliest publication year (optional)"},
            "to_year": {"type": "integer", "description": "latest publication year (optional)"},
            "n": {"type": "integer", "description": "number of results, 1-8 (default 5)"}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "read_abstract",
        "description": "Read the abstract of one work found by search_papers.",
        "parameters": {"type": "object", "properties": {
            "work_id": {"type": "string", "description": "OpenAlex work ID, e.g. W2921169853"}},
            "required": ["work_id"]}}},
]

def run_tool(name, args):
    """Execute one tool call; errors are returned to the model as {'error': ...} instead of crashing the loop."""
    if name not in TOOL_FUNCS:
        return {"error": f"unknown tool '{name}'. Available: search_papers, read_abstract"}
    if not isinstance(args, dict):
        return {"error": "arguments must be a JSON object"}
    try:
        return TOOL_FUNCS[name](**args)
    except TypeError as err:
        return {"error": f"bad arguments for {name}: {err}"}
    except Exception as err:
        return {"error": f"{name} failed: {type(err).__name__}: {err}"}

def save_cache():
    if _REPLAY_SAVE is not None:                        # build time only
        (_REPLAY_SAVE.parent / "s2_openalex_cache.json").write_text(json.dumps(OA_CACHE, ensure_ascii=False))

print(f"OpenAlex cache: {len(OA_CACHE['search'])} searches, {len(OA_CACHE['works'])} works | live search: {LIVE_SEARCH}")
'''

# ------------------------------------------------------------------------------------------- agent loop (HEAVY)
AGENT_CODE = r'''
# The agent: a ReAct loop with native tool calls, a step limit and strict citation rules
SYSTEM_PROMPT = """You are Evidence Scout, a research assistant for agricultural scientists.
Rules:
1. Use search_papers to find papers, then read_abstract to read the most relevant ones (read at least 3).
2. Answer ONLY from abstracts you have read with read_abstract. Cite them by their ID in square brackets, e.g. [W2921169853], right after each claim.
3. Never cite a work you have not read. Never invent IDs, papers or numbers.
4. Quote a number (for example a % yield change) only if it appears in an abstract you read.
5. If the abstracts do not answer the question, say so plainly.
6. End with one sentence on how strong the evidence is (how many studies, what kind).
Keep the final answer under 200 words."""
MAX_STEPS = 8

def run_agent(question, model=None, max_steps=MAX_STEPS, prefer_replay=False, verbose=True):
    """Run Evidence Scout on one question. Returns a record with the answer and the full trace."""
    model = model or AGENT_MODEL
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    trace = [{"kind": "user", "text": question}]
    read_ids, seen_ids, calls = [], [], []
    status, answer, t_llm = "answered", "", 0.0
    for step in range(1, max_steps + 2):
        last = step > max_steps                          # step limit reached: one last call without tools
        if last:
            messages.append({"role": "user", "content": "Step limit reached. Answer now, using only the abstracts you have read."})
            trace.append({"kind": "limit", "text": messages[-1]["content"]})
        try:
            reply, info = chat(messages, None if last else TOOLS, model, prefer_replay=prefer_replay)
        except NoModel as err:
            status, answer = "no model", str(err)
            break
        t_llm += info["seconds"]
        messages.append(reply)
        if reply["content"]:
            trace.append({"kind": "thought" if reply.get("tool_calls") else "answer", "text": reply["content"],
                          "step": step, "seconds": info["seconds"]})
        if not reply.get("tool_calls"):
            answer = reply["content"]
            status = "step limit, forced answer" if last else "answered"
            break
        for tc in reply["tool_calls"]:
            name, args = tc["function"]["name"], tc["function"]["arguments"]
            result = run_tool(name, args)
            ok = not (isinstance(result, dict) and "error" in result)
            calls.append({"step": step, "name": name, "args": args, "ok": ok})
            if name == "search_papers" and ok:
                seen_ids += [w["id"] for w in result if w["id"] not in seen_ids]
            if name == "read_abstract" and ok and result["id"] not in read_ids:
                read_ids.append(result["id"])
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result, ensure_ascii=False)})
            trace.append({"kind": "call", "step": step, "seconds": info["seconds"], "name": name, "args": args})
            trace.append({"kind": "result", "name": name, "ok": ok, "result": result})
            if verbose:
                short = (f"{len(result)} works" if isinstance(result, list) else
                         result.get("error") or f"{result['id']}: {result['title'][:70]}")
                print(f"step {step} ({info['seconds']:.1f} s)  {name}({json.dumps(args, ensure_ascii=False)})  ->  {short}")
    if not answer and status == "answered":
        status = "empty answer"
    elif re.search(r'\{\s*"name"\s*:\s*"(search_papers|read_abstract)"', answer or ""):
        status = "wrote a tool call as text, loop ended"
    if verbose:
        print(f"\n[{status}] {len(calls)} tool calls, {t_llm:.0f} s of model time\n")
        print(answer)
    return {"question": question, "model": model, "answer": answer, "status": status, "trace": trace,
            "messages": messages, "read_ids": read_ids, "seen_ids": seen_ids, "tool_calls": calls,
            "n_steps": len([m for m in messages if m["role"] == "assistant"]),
            "n_tool_calls": len(calls), "seconds": round(t_llm, 1)}
'''

# ------------------------------------------------------------------------------------------- citation checker (C, browser-safe)
CHECKER_CODE = r'''
# A deterministic citation checker: which cited works were actually read by the agent?
import re

def cited_ids(answer):
    """OpenAlex work IDs cited in an answer, in order of first appearance."""
    out = []
    for wid in re.findall(r"W\d{5,}", answer or ""):
        if wid not in out:
            out.append(wid)
    return out

def check_citations(answer, read_ids, seen_ids):
    """One row per cited ID: read / only seen in a search result / never retrieved."""
    rows = []
    for wid in cited_ids(answer):
        if wid in read_ids:
            status = "read"
        elif wid in seen_ids:
            status = "seen in search, NOT read"
        else:
            status = "never retrieved (invented?)"
        rows.append({"cited_id": wid, "status": status})
    other = re.findall(r"\b[A-Z][A-Za-z\-]+ et al\.?,? \(?(?:19|20)\d\d", answer or "")
    for o in other:
        rows.append({"cited_id": o, "status": "author-year citation, not checkable"})
    return pd.DataFrame(rows, columns=["cited_id", "status"])

def split_sentences(text):
    """Sentences of an answer; a citation that follows the full stop is attached to its sentence."""
    text = re.sub(r"\*\*|__|^#+\s*", "", text or "", flags=re.M)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\[(])|\n+", text.strip())
    out = []
    for p in (p.strip(" -*•\t") for p in parts):
        if not p:
            continue
        if out and re.fullmatch(r"[\[\(]?(W\d+[\],;\s]*)+[\)\]]?\.?", p):
            out[-1] += " " + p
        elif len(re.findall(r"[A-Za-z]{2,}", p)) >= 4:
            out.append(p)
    return out
'''

# ------------------------------------------------------------------------------------------- reference classifier (C, browser-safe)
CLASSIFY_CODE = r'''
# Is a reference real? Compare it with candidate records from Crossref / OpenAlex (pure Python, runs in the browser)
import difflib, unicodedata

def norm_title(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"<[^>]+>", " ", t)
    return " ".join(re.findall(r"[a-z0-9]+", t))

def title_similarity(a, b):
    """Word-level similarity of two titles (1.0 = same words in the same order). A title that is contained in the
    other and has at least 60 % of its words (a subtitle left out) also counts as 1.0."""
    a, b = norm_title(a).split(), norm_title(b).split()
    if not a or not b:
        return 0.0
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if len(short) >= 4 and len(short) >= 0.6 * len(long_):
        n = len(short)
        if any(long_[i:i + n] == short for i in range(len(long_) - n + 1)):
            return 1.0
    return round(difflib.SequenceMatcher(None, a, b).ratio(), 3)

def surname(authors):
    """The first author's family name from strings such as 'Liu X., Zhang A.' or 'Xiaoyu Liu and Afeng Zhang'."""
    first = re.split(r",|;| and |&", str(authors or ""))[0].strip()
    words = [w for w in re.findall(r"[A-Za-zÀ-ɏ'\-]+", first) if len(w) > 1]
    if not words:
        return ""
    if "," in str(authors) and len(words) == 1:
        return words[0].lower()
    return (words[0] if len(words[-1]) <= 2 else words[-1]).lower()

MATCH = 0.9           # word-level title similarity needed to call two records the same paper

def classify_reference(ref, candidates):
    """ref: {authors, year, title, journal, doi} written by a model; candidates: records found by title and DOI.
    exists = title matches and year (±1), first author, DOI and journal agree; exists, wrong details = one of them is
    wrong; two or more wrong = another work with a similar title. Returns (status, wrong_fields, best_candidate)."""
    best = max(candidates, key=lambda c: title_similarity(ref.get("title"), c.get("title")), default=None)
    sim = title_similarity(ref.get("title"), best.get("title")) if best else 0.0
    if best is None or sim < MATCH:
        doi_hit = [c for c in candidates if c.get("via") == "doi"]
        note = "not found" + (" (its DOI belongs to another paper)" if doi_hit else "")
        return note, [], best
    wrong = []
    ry, by = ref.get("year"), best.get("year")
    if ry and by and abs(int(ry) - int(by)) > 1:
        wrong.append("year")
    s = surname(ref.get("authors"))
    if s and best.get("authors") and s not in [a.lower() for a in best["authors"]]:
        wrong.append("first author")
    rd, bd = str(ref.get("doi") or "").lower().strip(), str(best.get("doi") or "").lower()
    rd = rd.replace("https://doi.org/", "").replace("doi:", "").strip()
    if rd and bd and rd != bd:
        wrong.append("DOI")
    rj, bj = ref.get("journal"), best.get("venue")
    if rj and bj and title_similarity(rj, bj) < 0.6:
        wrong.append("journal")
    if len(wrong) >= 2:                  # a similar (often generic) title, but another work
        return "not found (closest title is another work)", wrong, best
    return ("exists" if not wrong else "exists, wrong details"), wrong, best
'''

# ------------------------------------------------------------------------------------------- closed-book + verification (HEAVY)
CLOSED_CODE = r'''
# Condition A: the closed-book chatbot, asked for an answer with 3-5 references (no tools)
CLOSED_SCHEMA = {"type": "object", "properties": {
    "answer": {"type": "string"},
    "references": {"type": "array", "items": {"type": "object", "properties": {
        "authors": {"type": "string"}, "year": {"type": "integer"}, "title": {"type": "string"},
        "journal": {"type": "string"}, "doi": {"type": "string"}},
        "required": ["authors", "year", "title", "journal", "doi"]}}},
    "required": ["answer", "references"]}

def closed_book_prompt(question):
    return (f"{question}\n\nAnswer for an agricultural scientist in about 150 words and support the answer with 3 to 5 "
            "peer-reviewed references, cited in the text as [1], [2], ... For each reference give the authors, year, title, "
            "journal and DOI (an empty string if you do not know the DOI). Reply as JSON with the keys 'answer' and 'references'.")

def closed_book(question, model=None, prefer_replay=False):
    model = model or AGENT_MODEL
    reply, info = chat([{"role": "user", "content": closed_book_prompt(question)}], model=model, fmt=CLOSED_SCHEMA,
                       prefer_replay=prefer_replay)
    try:
        out = json.loads(reply["content"])
    except Exception:
        out = {"answer": reply["content"], "references": []}
    return {"question": question, "model": model, "answer": out.get("answer", ""),
            "references": out.get("references", []), "seconds": info["seconds"], "source": info["source"]}

# Every reference is looked up by title (Crossref, twice) and by DOI (Crossref and OpenAlex)
CROSSREF = "https://api.crossref.org/works"
CR_CACHE = load_json_data("s2_crossref_cache.json", {})

def _cached_get(key, url, params=None):
    if key not in CR_CACHE or LIVE_SEARCH:
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=60)
            CR_CACHE[key] = r.json() if r.status_code == 200 else {"status": r.status_code}
        except Exception as err:
            return {"status": f"network error: {type(err).__name__}"}      # not cached: try again next time
    return CR_CACHE[key]

def _from_crossref(item, via):
    yr = (item.get("issued") or {}).get("date-parts", [[None]])[0][0]
    return {"title": " ".join((item.get("title") or [""])[0].split()), "year": yr, "doi": (item.get("DOI") or "").lower(),
            "authors": [a.get("family", "") for a in item.get("author", [])][:12], "venue": (item.get("container-title") or [""])[0],
            "via": via, "db": "Crossref"}

def candidate_records(ref):
    title, cands = str(ref.get("title") or ""), []
    sel = "DOI,title,author,issued,container-title"
    for label, params in (("cr-bib", {"query.bibliographic": f"{title} {ref.get('authors', '')} {ref.get('year', '')}"}),
                          ("cr-title", {"query.title": title})):
        data = _cached_get(f"{label}|{title.lower()}|{ref.get('authors', '')}", CROSSREF, dict(params, rows=5, select=sel))
        for it in (data.get("message") or {}).get("items", []):
            cands.append(_from_crossref(it, "title"))
    doi = str(ref.get("doi") or "").lower().replace("https://doi.org/", "").replace("doi:", "").strip()
    if doi.startswith("10."):
        data = _cached_get(f"cr-doi|{doi}", f"{CROSSREF}/{doi}")
        if "message" in data:
            cands.append(_from_crossref(data["message"], "doi"))
        data = _cached_get(f"oa-doi|{doi}", f"{OPENALEX}/doi:{doi}", {"select": "id,title,publication_year,doi,authorships"})
        if data.get("id"):
            cands.append({"title": data.get("title") or "", "year": data.get("publication_year"),
                          "doi": (data.get("doi") or "").replace("https://doi.org/", "").lower(),
                          "authors": [(a.get("author") or {}).get("display_name", "").split()[-1] for a in data.get("authorships", [])[:12]
                                      if (a.get("author") or {}).get("display_name")],
                          "via": "doi", "db": "OpenAlex"})
    return cands

def verify_reference(ref):
    cands = candidate_records(ref)
    status, wrong, best = classify_reference(ref, cands)
    return {**ref, "status": status, "wrong": wrong, "sim": title_similarity(ref.get("title"), (best or {}).get("title")),
            "best": best, "candidates": cands}

def save_crossref_cache():
    if _REPLAY_SAVE is not None:
        (_REPLAY_SAVE.parent / "s2_crossref_cache.json").write_text(json.dumps(CR_CACHE, ensure_ascii=False))
'''

# ------------------------------------------------------------------------------------------- support judge (HEAVY)
JUDGE_CODE = r'''
# Claim support: an LLM judge reads each cited sentence next to the abstract(s) it cites
JUDGE_MODEL = AGENT_MODEL
JUDGE_SCHEMA = {"type": "object", "properties": {
    "label": {"type": "string", "enum": ["SUPPORTED", "PARTIAL", "NOT_SUPPORTED"]},
    "reason": {"type": "string"}}, "required": ["label", "reason"]}

def judge_sentence(sentence, abstracts, prefer_replay=False):
    """abstracts: list of (id, title, abstract). Returns (label, reason)."""
    src = "\n\n".join(f"[{i}] {t}\n{a}" for i, t, a in abstracts)
    prompt = ("You check a sentence written by a research assistant against the abstract(s) it cites.\n"
              "SUPPORTED: every claim in the sentence, including any number, is stated in the abstract(s).\n"
              "PARTIAL: part of the sentence is supported, but something is missing, exaggerated or generalised beyond the abstract(s).\n"
              "NOT_SUPPORTED: the abstract(s) do not state the claim.\n"
              f"Reply as JSON with 'label' and a one-sentence 'reason'.\n\nSENTENCE:\n{sentence}\n\nCITED ABSTRACT(S):\n{src}")
    reply, info = chat([{"role": "user", "content": prompt}], model=JUDGE_MODEL, fmt=JUDGE_SCHEMA, prefer_replay=prefer_replay)
    try:
        out = json.loads(reply["content"])
        return out.get("label", "NOT_SUPPORTED"), out.get("reason", "")
    except Exception:
        return "NOT_SUPPORTED", "judge reply was not valid JSON"

def judge_answer(answer, prefer_replay=False):
    rows = []
    for s in split_sentences(answer):
        ids = cited_ids(s)
        if not ids:
            rows.append({"sentence": s, "cited": [], "label": "NO CITATION", "reason": ""})
            continue
        known = [i for i in ids if i in OA_CACHE["works"]]
        if not known:
            rows.append({"sentence": s, "cited": ids, "label": "NOT_SUPPORTED", "reason": "cited work not found"})
            continue
        abstracts = [(i, OA_CACHE["works"][i]["title"], OA_CACHE["works"][i]["abstract"][:ABSTRACT_CHARS]) for i in known]
        label, reason = judge_sentence(s, abstracts, prefer_replay)
        rows.append({"sentence": s, "cited": ids, "label": label, "reason": reason})
    return rows
'''

# ------------------------------------------------------------------------------------------- the experiment (HEAVY)
QUESTIONS_CODE = r'''
# Eight research questions across soil, water, crop protection, millets, nutrition and climate
QUESTIONS = [
    ("soil", "Does biochar application increase rice yield, and by how much?"),
    ("water", "Does alternate wetting and drying irrigation save water in rice without reducing grain yield?"),
    ("crop protection", "How well do Trichoderma-based biocontrol agents control soil-borne fungal diseases of crops?"),
    ("millets", "How does drought stress affect the grain yield of finger millet and pearl millet?"),
    ("nutrition", "Does eating biofortified crops such as iron pearl millet or zinc wheat improve micronutrient status in people?"),
    ("climate", "How much does rising temperature reduce wheat yield?"),
    ("soil carbon", "Does zero tillage increase soil organic carbon compared with conventional tillage?"),
    ("pest management", "Does push-pull technology reduce fall armyworm damage in maize?"),
]
MODELS = [AGENT_MODEL, SMALL_MODEL]
'''

EXPERIMENT_CODE = r'''
def run_experiment(prefer_replay=True, verbose=False):
    """Both conditions for every question and model. Returns (closed_records, agent_records)."""
    closed, agent = [], []
    for qi, (topic, q) in enumerate(QUESTIONS):
        for model in MODELS:
            c = closed_book(q, model, prefer_replay=prefer_replay)
            c["refs_checked"] = [verify_reference(r) for r in c["references"]]
            c["q_idx"], c["topic"] = qi, topic
            closed.append(c)
            a = run_agent(q, model, prefer_replay=prefer_replay, verbose=verbose)
            a["checks"] = check_citations(a["answer"], a["read_ids"], a["seen_ids"]).to_dict("records")
            a["sentences"] = judge_answer(a["answer"], prefer_replay=prefer_replay)
            a["q_idx"], a["topic"] = qi, topic
            agent.append(a)
            n_real = sum(r["status"] == "exists" for r in c["refs_checked"])
            print(f"Q{qi + 1} {topic:15s} {model:12s} closed-book: {n_real}/{len(c['refs_checked'])} references exist | "
                  f"agent: {a['n_tool_calls']} tool calls, read {len(a['read_ids'])}, cited {len(cited_ids(a['answer']))}, {a['status']}")
    return closed, agent
'''
