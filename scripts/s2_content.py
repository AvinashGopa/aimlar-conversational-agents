"""Case study 1 (s2) · Evidence Scout: a research-assistant agent that cites only what it has read.

One Colab notebook. The agent code, the closed-book condition, the reference verifier and the judge are the code blocks
of scripts/s2_code.py, the same blocks scripts/s2_experiment.py ran when the course was built (Ollama + OpenAlex +
Crossref). HEAVY cells replay those recorded calls at build time; browser cells analyse data/s2_runs.json.
"""
from shared import C, COLAB, FLOW, HEAVY, I, M, SETUP, TEACH, X
import s2_code as K

META = {"ho": "s2", "label": "Case study 1", "title": "Evidence Scout: a research agent that cites only what it has read",
        "page": "research-agent.html",
        "data_note": "Research papers: OpenAlex records (CC0 metadata) of open-access works under a Creative Commons licence; only "
                     "their abstracts are cached and shown. Reference checks: Crossref and OpenAlex. Every model reply in this notebook "
                     "is a real recorded call of qwen3:8b or llama3.2:3b (Ollama, temperature 0, seed 42), made on 16 December 2026."}

SETUP_S2 = SETUP('''
import re

def load_json(name):
    """A json file shipped with the course (local copy, or downloaded from GitHub in Colab)."""
    path = data_path(name)
    if path.startswith("http"):
        import urllib.request
        return json.load(urllib.request.urlopen(path))
    return json.load(open(path, encoding="utf-8"))

COL = {"navy": "#0F1D26", "teal": "#1F7A6E", "rust": "#C0632B", "lime": "#8DB32A", "blue": "#1F5C8B", "grey": "#8a979e",
       "red": "#B03A2E", "gold": "#D4A017"}''')

NOTEBOOKS, KEYS, CHECKS = {}, {}, {}

NOTEBOOKS["1"] = dict(
    file="CS1_Evidence_Scout_Research_Agent",
    title="Evidence Scout: a research agent that cites only what it has read",
    parts="≈ 20 min live · OpenAlex tools, a ReAct loop with native tool calls, a citation checker, closed-book vs agent on 8 questions",
    intro="""
**Meera**, a PG student at UAS, must write a literature review: *does biochar increase rice yield, and by how much?* A chatbot gives her
a fluent paragraph with five neat references in seconds. Are those papers real? Did the chatbot read them? We build **Evidence Scout**,
a small research agent that searches OpenAlex, reads abstracts and may cite only what it has read, and we test it against the same
model answering from memory (closed-book) on 8 questions from soil, water, crop protection, millets, nutrition and climate.
Every reference is looked up in Crossref and OpenAlex; every citation and every cited sentence is checked.
""",
    cells=[
        SETUP_S2,
        M("## 1 · Meera's question and the plan"),
        M("""
A plain chatbot answers from the patterns it learned in training. It has no list of papers to look in, so when asked for references it
**writes text that looks like references**: plausible authors, a plausible journal, a plausible year. Some match real papers; many do not.

An **agent** is the same language model given **tools** and a **loop**: it can search a database, read a result, decide to search again,
and only then answer. That turns "plausible" into "checkable", because every citation now points to a record that a program can look up.
It does not make the answer correct: we still have to check what the agent claims the papers say.

The plan of this notebook:

| Step | What we do | Runs where |
|---|---|---|
| 2 | connect a model (Ollama, an OpenAI-compatible endpoint, or replay) | Colab / Jupyter |
| 3 | build two tools on the OpenAlex API: `search_papers`, `read_abstract` | Colab (+ a browser demo) |
| 4 | the agent loop (ReAct with native tool calls) on Meera's question | Colab |
| 5 | a deterministic citation checker | **browser** |
| 6-7 | the closed-book chatbot, and a reference verifier (Crossref + OpenAlex) | Colab (+ browser) |
| 8-10 | the full experiment, claim support, a hand spot-check and the failures | Colab (+ browser) |
"""),
        FLOW("s2_experiment", "The experiment: a closed-book chatbot against a tool-using agent"),
        TEACH("""
Open with the question to the room: "Who has asked ChatGPT for references? Who checked them?" Then show one closed-book reference from
section 6 and ask the room whether it is real, before revealing the lookup.
"""),

        M("## 2 · Connect a model: the backend ladder"),
        M("""
The notebook tries three backends, in this order, so that **Run all always finishes**:

1. **Ollama** on this machine (`OLLAMA_URL`, default `http://localhost:11434`) with `AGENT_MODEL` (default `qwen3:8b`).
2. Otherwise an **OpenAI-compatible endpoint**, if `AGENT_BASE_URL`, `AGENT_API_KEY` and `AGENT_MODEL` are set as environment variables
   or Colab Secrets (for example Gemini's OpenAI-compatible endpoint, or Groq). Plain `requests` against `/chat/completions` with `tools`.
3. Otherwise **replay**: the reply recorded when this course was built, looked up by `sha1(model + messages + tools)`. Replay works only
   for exactly the same conversation; a new question needs a real model.

To run Ollama in Colab, choose **Runtime → Change runtime type → T4 GPU** and run the next cell (it downloads about 5 GB). On a CPU-only
runtime `llama3.2:3b` is the practical choice (set `AGENT_MODEL` to it). Calls use temperature 0 and seed 42; live replies can still
differ slightly between machines and Ollama versions.
"""),
        COLAB('''
# Install and start Ollama inside Colab (T4 GPU runtime recommended), then download the models
!sudo apt-get -qq install zstd
!curl -fsSL https://ollama.com/install.sh | sh
import subprocess, time
subprocess.Popen(["ollama", "serve"])
time.sleep(5)
!ollama pull qwen3:8b
!ollama pull llama3.2:3b
'''),
        HEAVY(K.LADDER),
        I("""
The first line says which backend is active. On the course machine it was Ollama with both models. Without a model the notebook prints
that it is **replaying**: you see exactly what the models answered when the course was built, not a live answer.
"""),

        M("## 3 · Two tools on OpenAlex"),
        M("""
**OpenAlex** is a free, open index of more than 250 million scholarly works. Its works API answers a search with JSON records: title,
year, DOI, venue, citation count, licence, and the abstract. Two details matter for us:

* **Licence filter.** We ask only for open-access works whose best open copy carries a **Creative Commons** licence
  (`best_oa_location.license:cc-by|cc-by-nc|…`), so that their abstracts may be cached and republished on this page with attribution.
  This is also a **bias**: many important papers are paywalled and invisible to our agent.
* **Abstracts as an inverted index.** For copyright reasons OpenAlex does not ship the abstract as text but as `{word: [positions]}`.
  We rebuild the text by sorting the words by position. The next cell shows the idea in the browser on a cached abstract.

OpenAlex now gives every IP address a small free daily budget; searches cost a little of it, single-record lookups are free. We send a
generic `User-Agent` and **no e-mail**. Every response the course used is cached in `s2_openalex_cache.json`, so the notebook reruns
without the network (set `LIVE_SEARCH = True` to ask OpenAlex again; an optional free `OPENALEX_API_KEY` raises the budget).
"""),
        C(K.ABSTRACT_CODE + '''

def make_inverted_index(text):
    """The opposite direction: what OpenAlex stores."""
    inv = {}
    for pos, word in enumerate(text.split()):
        inv.setdefault(word, []).append(pos)
    return inv

oa_cache = load_json("s2_openalex_cache.json")
demo_id = "W2921169853"
demo_text = oa_cache["works"][demo_id]["abstract"]
demo_inv = make_inverted_index(demo_text)
print(oa_cache["works"][demo_id]["title"], "|", oa_cache["works"][demo_id]["licence"])
print("inverted index (first 6 words):", dict(list(demo_inv.items())[:6]))
print("rebuilt text identical:", rebuild_abstract(demo_inv) == demo_text)
print(f"cache: {len(oa_cache['search'])} searches, {len(oa_cache['works'])} works, licences:",
      pd.Series([w["licence"] for w in oa_cache["works"].values()]).value_counts().to_dict())
'''),
        I("""
The cache holds **{{n_cache_searches}} searches** and **{{n_cache_works}} works**, every one under a Creative Commons licence
(most common: {{top_licence}}). The rebuilt abstract is identical to the stored text: the inverted index loses nothing except the
original spacing.
"""),
        M("""
Now the two tools. Each is an ordinary Python function plus a **JSON schema** that tells the model the tool's name, what it does and
which arguments it takes. The model never runs code: it only *asks* for a call, and our program executes it. Errors (a wrong ID, a bad
argument) are returned to the model as `{"error": ...}` so it can correct itself instead of crashing the loop.
"""),
        HEAVY(K.TOOLS_CODE + '''
hits = search_papers("biochar rice yield", n=5)
display(pd.DataFrame(hits))
print(json.dumps(read_abstract(hits[1]["id"]), indent=1, ensure_ascii=False)[:900])
'''),
        TEACH("""
Show the JSON schema of `search_papers` on screen. This is the whole "interface" the model sees: if the description is vague, the model
will call the tool badly. Ask: what would happen if `n` had no upper limit?
"""),

        M("## 4 · The agent loop"),
        M("""
The loop follows the **ReAct** pattern (reason, act, observe): the model reads the conversation, returns a structured **tool call**,
our program runs it and appends the result as a `tool` message, and the model decides again, until it returns an answer without a tool
call. Ollama's `/api/chat` supports **native tool calls**: the reply has a `tool_calls` field with the tool name and JSON arguments, so
we never have to parse free text.

Three safety rails: a **system prompt** with strict citation rules, a **step limit** of 8 (then one last call without tools), and a log
of which IDs the agent **saw** in search results and which abstracts it actually **read**.
"""),
        FLOW("s2_loop_nb", "Evidence Scout: the agent loop (reason, act, observe)"),
        HEAVY(K.AGENT_CODE + '''
print(SYSTEM_PROMPT, "\\n" + "-" * 100)
scout = run_agent("Does biochar application increase rice yield, and by how much?", model=AGENT_MODEL)
'''),
        I("""
qwen3:8b searched once, read **{{demo_read}} abstracts** in {{demo_calls}} tool calls ({{demo_seconds}} s of model time) and cited
{{demo_cited}} of them. Its numbers ({{demo_numbers}}) can be traced to the abstracts it read. Two slips already: the last sentence
speaks of findings from **"{{demo_nstudies}} studies"** while it read {{demo_read}}, and "generally increases" hides that one of the
studies saw yields **fall** in the first three seasons (section 9). Tools make claims checkable; they do not make them right.
"""),
        TEACH("""
Walk through the trace slowly on the page explorer (Part C1): the JSON of each tool call, the result, the next decision. This is the
core picture of the session: the model chooses, the program acts.
"""),

        M("## 5 · A deterministic citation checker (runs in your browser)"),
        M("""
Because the agent cites OpenAlex IDs, a plain program can check every citation against the agent's own log: was this work **read**
(its abstract was returned by `read_abstract`), only **seen** as a title in a search result, or **never retrieved** at all? No model is
involved, so the check gives the same result every time. We run it on the recorded runs of both models for Meera's question.
"""),
        C(K.CHECKER_CODE + '''
runs = load_json("s2_runs.json")
agent_runs = runs["agent"]
for r in [a for a in agent_runs if a["q_idx"] == 0]:
    print(f"--- {r['model']}: {r['n_tool_calls']} tool calls, read {r['read_ids']}")
    print(r["answer"][:600], "\\n")
    display(check_citations(r["answer"], r["read_ids"], r["seen_ids"]))
'''),
        I("""
For Meera's question **llama3.2:3b** made a single search and **read nothing**, yet began *"Based on the abstracts read"* and cited
{{q1_llama_cited}} works with exact-looking numbers ({{q1_llama_numbers}}). The checker flags every citation as *seen in search, NOT
read*: the 3 B model saw the titles and wrote numbers that sound right (the abstracts say 15.53-24.43 % and 4-10 %). qwen3:8b read
before it cited. Without the checker the two answers look equally trustworthy.
"""),

        M("## 6 · Condition A: the closed-book chatbot"),
        M("""
Now the comparison. The same model, **no tools**, is asked to answer and to give 3-5 references with authors, year, title, journal and
DOI. We ask for JSON (Ollama's structured output), so every reference can be checked by a program. The prompt allows an empty DOI
when the model does not know it.
"""),
        HEAVY(K.CLOSED_CODE + '''
cb = closed_book("Does biochar application increase rice yield, and by how much?", AGENT_MODEL)
print(cb["answer"], "\\n")
display(pd.DataFrame(cb["references"]))
'''),

        M("## 7 · Is each reference real?"),
        M("""
Each reference is searched by title in **Crossref** (two searches) and its DOI is looked up in Crossref and OpenAlex. The classifier
below is plain Python and **runs in your browser** on the recorded candidate records:

* titles are compared word by word (similarity 1 = same words in the same order; a title that is contained in the other, with at
  least 60 % of its words, also counts as 1); **0.9** or more means "the same title";
* **exists**: the title matches and the year (±1), first author, DOI and journal all agree;
* **exists, wrong details**: the title matches but one of these is wrong;
* **not found**: no record with a matching title, or a matching (often generic) title with two or more details wrong, which means
  another work. We also note when the reference's DOI belongs to another paper.

While building the course we first used a looser rule (character-level similarity ≥ 0.85). Reading the matches showed false hits
such as *"Push-pull technology for sustainable maize production in sub-Saharan Africa"* matched to *"Seed technology for sustainable
maize production in sub-Saharan Africa"*. A verifier needs checking too.
"""),
        FLOW("s2_verify_nb", "Is a reference real? Looking it up"),
        C(K.CLASSIFY_CODE + '''
ref_rows = []
for c in runs["closed"]:
    for r in c["references"]:
        status, wrong, best = classify_reference(r, r["candidates"])
        ref_rows.append({"q": c["q_idx"] + 1, "topic": c["topic"], "model": c["model"], "status": status.split(" (")[0],
                         "status_full": status, "wrong": ", ".join(wrong), "stored": r["status"],
                         "reference": f"{r['authors']} ({r['year']}) {r['title']}", "doi": r["doi"],
                         "closest record": (f"{best['title'][:70]} ({best['year']})" if best else ""),
                         "sim": title_similarity(r["title"], best["title"]) if best else 0.0})
refs_df = pd.DataFrame(ref_rows)
print("browser re-classification agrees with the recorded one:", (refs_df["status_full"] == refs_df["stored"]).all())
refs_df[refs_df.q == 1][["model", "status", "wrong", "sim", "reference", "closest record"]]
'''),
        HEAVY('''
# The same check, live, on the closed-book references of section 6 (Crossref and OpenAlex; cached responses are reused)
checked = [verify_reference(r) for r in cb["references"]]
for r in checked:
    print(f"{r['status']:40s} sim {r['sim']:.2f} | {r['authors']} {r['year']} {r['title'][:70]}")
    if r["best"]:
        print(f"{'':40s} closest: {r['best']['title'][:70]} ({r['best']['year']}, {r['best']['db']})")
save_crossref_cache()
'''),
        I("""
For Meera's question the closed-book models wrote **{{q1_closed_refs}} references; {{q1_closed_exist}} of them exist**. qwen3:8b's look
professional (Elsevier-style DOIs, real journal names, one of the best-known names in biochar research), yet no title matches a real
paper and every one of its DOIs belongs to a **different** paper. llama3.2:3b gave no DOIs and wrote two invented titles twice each,
with different authors or years.
"""),
        TEACH("""
This is the "aha" moment. Put one invented reference on the screen next to the closest real record. The fake is not obviously fake:
real author surnames, a real journal, a well-formed DOI. Only a lookup reveals it.
"""),

        M("## 8 · The full experiment: 8 questions × 2 models × 2 conditions"),
        M("""
The questions span six fields. For each question and each model we run the closed-book chatbot (with every reference verified) and
Evidence Scout (with the citation checker and the judge of section 9). The next Colab cell repeats the whole experiment: by default it
uses the recorded replies (a few seconds); set `EXPERIMENT_LIVE = True` to rerun it with your own model (about 15 minutes on a T4 GPU).
The browser cells after it read the same results from `s2_runs.json`.
"""),
        HEAVY(K.JUDGE_CODE + K.QUESTIONS_CODE + K.EXPERIMENT_CODE + '''
EXPERIMENT_LIVE = False
t0 = time.time()
closed_all, agent_all = run_experiment(prefer_replay=not EXPERIMENT_LIVE)
print(f"\\n{len(closed_all) + len(agent_all)} runs in {time.time() - t0:.0f} s; "
      f"model time when recorded: {sum(c['seconds'] for c in CALL_LOG):.0f} s over {len(CALL_LOG)} calls")
'''),
        C('''
# Browser: the experiment's results, per model and condition (from s2_runs.json)
questions_rec = pd.DataFrame(runs["questions"], columns=["field", "question"])
questions_rec.index += 1
display(questions_rec)

ref_summary = (refs_df.assign(n=1).pivot_table(index="model", columns="status", values="n", aggfunc="sum", fill_value=0)
               .reindex(columns=["exists", "exists, wrong details", "not found"], fill_value=0))
ref_summary["total"] = ref_summary.sum(axis=1)
ref_summary["% exist"] = (100 * ref_summary["exists"] / ref_summary["total"]).round(1)
print("Condition A, closed-book references:")
display(ref_summary)

agent_rows = []
for r in agent_runs:
    chk = check_citations(r["answer"], r["read_ids"], r["seen_ids"])
    lab = pd.Series([s["label"] for s in r["sentences"]])
    agent_rows.append({"q": r["q_idx"] + 1, "model": r["model"], "status": r["status"], "tool_calls": r["n_tool_calls"],
                       "steps": r["n_steps"], "seconds": r["seconds"], "read": len(r["read_ids"]), "cited": len(chk),
                       "cited_read": int((chk["status"] == "read").sum()),
                       "cited_not_read": int((chk["status"] == "seen in search, NOT read").sum()),
                       "cited_invented": int((chk["status"] == "never retrieved (invented?)").sum()),
                       "sentences": len(lab), "supported": int((lab == "SUPPORTED").sum()), "partial": int((lab == "PARTIAL").sum()),
                       "not_supported": int((lab == "NOT_SUPPORTED").sum()), "uncited": int((lab == "NO CITATION").sum())})
agent_df = pd.DataFrame(agent_rows)
agent_summary = agent_df.groupby("model").agg(runs=("q", "size"), tool_calls=("tool_calls", "mean"), steps=("steps", "mean"),
                                              seconds=("seconds", "mean"), read=("read", "sum"), cited=("cited", "sum"),
                                              cited_read=("cited_read", "sum"), cited_not_read=("cited_not_read", "sum"),
                                              cited_invented=("cited_invented", "sum"), sentences=("sentences", "sum"),
                                              supported=("supported", "sum"), partial=("partial", "sum"),
                                              not_supported=("not_supported", "sum"), uncited=("uncited", "sum"))
agent_summary["% cited read"] = (100 * agent_summary.cited_read / agent_summary.cited.where(agent_summary.cited > 0)).round(1)
cited_sent = agent_summary.supported + agent_summary.partial + agent_summary.not_supported
agent_summary["% cited sentences supported"] = (100 * agent_summary.supported / cited_sent.where(cited_sent > 0)).round(1)
print("Condition B, Evidence Scout:")
display(agent_summary.round(1).T)
'''),
        C('''
# Browser: the two headline charts
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
order = list(runs["models"])
a = ref_summary.reindex(order)
left = np.zeros(len(order))
for col, colr in [("exists", COL["teal"]), ("exists, wrong details", COL["gold"]), ("not found", COL["red"])]:
    axes[0].barh(order, a[col], left=left, color=colr, label=col)
    left += a[col].values
axes[0].set_title("A · closed-book: references written from memory", fontsize=11)
axes[0].set_xlabel("number of references (8 questions)")
axes[0].legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4, frameon=False)
b = agent_summary.reindex(order)
left = np.zeros(len(order))
for col, colr, lab in [("supported", COL["teal"], "supported"), ("partial", COL["gold"], "partly supported"),
                       ("not_supported", COL["red"], "not supported"), ("uncited", COL["grey"], "no citation")]:
    axes[1].barh(order, b[col], left=left, color=colr, label=lab)
    left += b[col].values
axes[1].set_title("B · Evidence Scout: sentences of the answers (LLM judge)", fontsize=11)
axes[1].set_xlabel("number of sentences (8 questions)")
axes[1].legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4, frameon=False)
plt.tight_layout()
plt.show()
'''),
        I("""
**Closed-book**, the two models wrote **{{n_refs_closed}} references** for the 8 questions. **{{n_notfound_closed}} ({{pct_notfound_closed_all}} %)
were not found** in Crossref or OpenAlex; {{n_wrong_closed}} are real papers cited with a wrong detail ({{wrong_examples}}); and
**{{n_exist_closed}}** were real with every detail correct.

**Evidence Scout** cited **{{n_cited_agent}} works**, every one a real OpenAlex record because it came from a tool ({{n_invented_agent}}
invented IDs). But "real" is not "read": qwen3:8b had read **{{pct_read_qwen}} %** of what it cited, llama3.2:3b only
**{{pct_read_llama}} %**. Of the cited sentences, the judge found **{{pct_supp_qwen}} %** fully supported for qwen3:8b and
**{{pct_supp_llama}} %** for llama3.2:3b. qwen3:8b used {{calls_qwen}} tool calls and {{sec_qwen}} s of model time per question on
average; llama3.2:3b {{calls_llama}} calls and {{sec_llama}} s.
"""),
        TEACH("""
Read the two charts left to right: the left one is about **existence**, the right one about **support**. Tools fix the first problem
almost completely; they fix the second only partly, and only for the bigger model. That is the lesson of the case study.
"""),

        M("## 9 · Claim support and a hand spot-check"),
        M("""
"Cites a real paper it has read" is still not "says what the paper says". For every sentence with a citation, an **LLM judge**
(qwen3:8b, JSON output) reads the sentence and the cited abstract(s) and answers SUPPORTED, PARTIAL or NOT_SUPPORTED with a reason.
A judge is itself a model: it can be lenient, especially towards answers written by the same model family. So a sample of
{{hand_n}} judged sentences (10 per model) was also labelled by reading each abstract, and we report how often the two agree.
"""),
        C('''
hand = load_json("s2_handcheck.json")
rows = []
for h in hand["labels"]:
    s = agent_runs[h["run"]]["sentences"][h["sentence"]]
    rows.append({"model": agent_runs[h["run"]]["model"], "q": agent_runs[h["run"]]["q_idx"] + 1,
                 "sentence": s["sentence"][:110], "judge": s["label"], "hand": h["label"], "note": h["note"]})
hand_df = pd.DataFrame(rows)
hand_agree = int((hand_df.judge == hand_df.hand).sum())
RANK = {"NOT_SUPPORTED": 0, "PARTIAL": 1, "SUPPORTED": 2}
print(f"judge and hand labels agree on {hand_agree} of {len(hand_df)} sentences")
print(pd.crosstab(hand_df.judge, hand_df.hand, rownames=["judge"], colnames=["hand"]))
hand_df
'''),
        I("""
The judge agrees with the hand labels on **{{hand_agree}} of {{hand_n}}** sentences. Where they differ, the judge was more lenient
{{hand_lenient}} time(s) (for example it accepted "generally increases" for a study whose yields first fell, and a citation of a paper
for "no significant impact" when that paper found a 3 % loss) and stricter {{hand_strict}} time(s). Treat the support percentages of
section 8 as a screen with an error of this size, not as a measurement. **Who labelled:** the hand labels were made while building
the course by the AI assistant that built it, reading each sentence next to its abstract with the judge's own definitions. They are
not a human expert's labels and should be confirmed by a second reader before anyone cites them.
"""),

        M("## 10 · The failure gallery"),
        M("""
An honest evaluation keeps the failures. The cell lists every run that did not end cleanly, every citation of a work that was not read,
every tool call that returned an error and every sentence the judge marked as not supported.
"""),
        C('''
fail_rows = []
for i, r in enumerate(agent_runs):
    tag = f"Q{r['q_idx'] + 1} {r['model']}"
    if r["status"] != "answered":
        fail_rows.append({"run": tag, "failure": "loop", "detail": r["status"]})
    if len(r["read_ids"]) < 3:
        fail_rows.append({"run": tag, "failure": "read fewer than 3 abstracts", "detail": f"read {len(r['read_ids'])}"})
    for c in r["tool_calls"]:
        if not c["ok"]:
            fail_rows.append({"run": tag, "failure": "tool error", "detail": f"{c['name']}({json.dumps(c['args'])[:80]})"})
        bad_types = [a for a in ("n", "from_year", "to_year") if isinstance(c["args"].get(a), str)]
        if bad_types:
            fail_rows.append({"run": tag, "failure": "number sent as text", "detail": json.dumps({a: c["args"][a] for a in bad_types})})
    for c in check_citations(r["answer"], r["read_ids"], r["seen_ids"]).itertuples():
        if c.status != "read":
            fail_rows.append({"run": tag, "failure": "citation " + c.status, "detail": c.cited_id})
    for s in r["sentences"]:
        if s["label"] == "NOT_SUPPORTED":
            fail_rows.append({"run": tag, "failure": "sentence not supported", "detail": s["sentence"][:100]})
fail_df = pd.DataFrame(fail_rows)
print(fail_df.failure.value_counts().to_string())
fail_df
'''),
        I("""
The gallery lists **{{n_failures}} failures** in 16 agent runs: {{fail_summary}}. They come in three families. **The loop and the
arguments:** llama3.2:3b stopped after a single search in all 8 runs and sent numbers as text (`"5"`, `"null"`, `"1900"`); our tool
code converted them, a stricter API would have failed. **Citations:** every one of its {{n_unread_llama}} citations points to a title
it saw but never read. **Claims:** numbers or generalisations the abstract does not support. Reading the answers adds failures a
program does not count: qwen3:8b's uncited summary sentences overgeneralise (on heat and wheat it wrote "each showing a significant
yield reduction" right after citing a study where warming **raised** winter-wheat yield), and both models miscount their own sources.
None of this is visible in the fluent answer itself.
"""),

        M("## 11 · Exercises"),
        X("Exercise 1 · Rebuild an abstract",
          """OpenAlex sent this inverted index. Rebuild the sentence with `rebuild_abstract`. Runs in the browser.""",
          '''
tiny = {"Biochar": [0], "raised": [1], "rice": [2], "yield": [3], "by": [4], "8%": [5], "in": [6], "two": [7], "seasons.": [8]}
print(____(tiny))
''',
          '''
tiny = {"Biochar": [0], "raised": [1], "rice": [2], "yield": [3], "by": [4], "8%": [5], "in": [6], "two": [7], "seasons.": [8]}
print(rebuild_abstract(tiny))
'''),
        X("Exercise 2 · Catch an unread citation",
          """Write an answer that cites one work the agent read (W2921169853) and one it only saw in a search (W2039455543), plus one
invented ID. Run the checker with the read and seen lists below. Runs in the browser.""",
          '''
my_answer = "Biochar raised yield by 4-10 % [W2921169853]. ____ [W2039455543]. ____ [W1234567890]."
check_citations(my_answer, read_ids=["W2921169853"], seen_ids=["W2921169853", "W2039455543"])
''',
          '''
my_answer = ("Biochar raised yield by 4-10 % [W2921169853]. Upland rice in the Cerrado also responded [W2039455543]. "
             "Biochar doubles yield everywhere [W1234567890].")
check_citations(my_answer, read_ids=["W2921169853"], seen_ids=["W2921169853", "W2039455543"])
'''),
        X("Exercise 3 · How close is close enough?",
          """A model remembered the title of a real paper slightly wrong. Compute the title similarity of each version with the real title.
Which versions pass the 0.9 threshold? Runs in the browser.""",
          '''
real = "Continuous applications of biochar to rice: Effects on grain yield and yield attributes"
for guess in ["Continuous application of biochar to rice: effects on grain yield",
              "Effects of continuous biochar application on rice grain yield",
              "Biochar improves rice yield in long-term trials"]:
    print(f"{____:.2f}  {guess}")
''',
          '''
real = "Continuous applications of biochar to rice: Effects on grain yield and yield attributes"
for guess in ["Continuous application of biochar to rice: effects on grain yield",
              "Effects of continuous biochar application on rice grain yield",
              "Biochar improves rice yield in long-term trials"]:
    print(f"{title_similarity(guess, real):.2f}  {guess}")
'''),
        X("Exercise 4 · One question, both conditions",
          """For question 2 (alternate wetting and drying), list the closed-book references of both models with their status, and the
agent's citation check. Runs in the browser.""",
          '''
display(refs_df[refs_df.q == ____][["model", "status", "reference"]])
display(agent_df[agent_df.q == ____][["model", "read", "cited", "cited_read", "supported", "sentences"]])
''',
          '''
display(refs_df[refs_df.q == 2][["model", "status", "reference"]])
display(agent_df[agent_df.q == 2][["model", "read", "cited", "cited_read", "supported", "sentences"]])
'''),
        M("""
### ✍ Exercise 5 · Your own question (Colab, needs a model)
Ask Evidence Scout a question from your own field, then check its citations and claims. Change `my_q`, and try both models. Without a
model only the recorded example below can be replayed.
"""),
        HEAVY('''
# Exercise 5 · solution
my_q = "Does mulching reduce soil moisture loss in rainfed groundnut?"
mine = run_agent(my_q, model=AGENT_MODEL, verbose=True)
if mine["status"] != "no model":
    display(check_citations(mine["answer"], mine["read_ids"], mine["seen_ids"]))
    display(pd.DataFrame(judge_answer(mine["answer"]))[["label", "sentence", "reason"]])
save_cache()
'''),

        M("## 12 · What Meera can act on, and the limits"),
        I("""
**What Meera can act on.** (1) Never paste closed-book references into a thesis: in this test **{{pct_notfound_closed_all}} %** of them could
not be found at all and {{n_exist_closed}} of {{n_refs_closed}} were fully correct. (2) A tool-using agent is a good **first search assistant**: its
citations point to real records she can open, and a program can tell her which ones it actually read. (3) She must still read every
cited abstract, and the full paper before citing a number: even the better agent had **{{pct_supp_qwen}} %** of its cited sentences fully
supported. (4) Ask for the agent's log (searches, reads), not just its answer.

**Limitations.** Eight questions and two small local models, one run each at temperature 0: the percentages are illustrations, not
benchmarks. Only open-access, Creative Commons works with an abstract were searchable, so much of the literature (and most Indian
journals) is invisible to the agent. Abstracts are summaries: methods, doses and caveats live in the full text. The reference verifier
depends on title similarity and can miss a real paper with a garbled title or accept a near-namesake. The judge is an 8 B model judging
answers that include its own, and the hand spot-check covers only {{hand_n}} sentences.
"""),
    ])

KEYS["1"] = {
    "n_cache_searches": "len(oa_cache['search'])", "n_cache_works": "len(oa_cache['works'])",
    "top_licence": "pd.Series([w['licence'] for w in oa_cache['works'].values()]).value_counts().index[0]",
    "demo_read": "len(scout['read_ids'])", "demo_calls": "scout['n_tool_calls']", "demo_seconds": "round(scout['seconds'])",
    "demo_cited": "len(cited_ids(scout['answer']))",
    "demo_numbers": "', '.join(re.findall(r'\\d[\\d.]*(?:\\s?[–-]\\s?\\d[\\d.]*)?\\s?%', scout['answer']))",
    "n_refs_closed": "len(refs_df)", "n_exist_closed": "int((refs_df.status == 'exists').sum())",
    "n_wrong_closed": "int((refs_df.status == 'exists, wrong details').sum())",
    "n_notfound_closed": "int((refs_df.status == 'not found').sum())",
    "pct_exist_closed_all": "round(100 * (refs_df.status == 'exists').mean(), 1)",
    "pct_notfound_closed_all": "round(100 * (refs_df.status == 'not found').mean(), 1)",
    "pct_exist_closed_qwen": "ref_summary.loc['qwen3:8b', '% exist']",
    "pct_nf_qwen": "round(100 * ref_summary.loc['qwen3:8b', 'not found'] / ref_summary.loc['qwen3:8b', 'total'], 1)",
    "pct_nf_llama": "round(100 * ref_summary.loc['llama3.2:3b', 'not found'] / ref_summary.loc['llama3.2:3b', 'total'], 1)", "pct_exist_closed_llama": "ref_summary.loc['llama3.2:3b', '% exist']",
    "q1_closed_refs": "int((refs_df.q == 1).sum())", "q1_closed_exist": "int(((refs_df.q == 1) & (refs_df.status == 'exists')).sum())",
    "n_cited_agent": "int(agent_df.cited.sum())", "n_invented_agent": "int(agent_df.cited_invented.sum())",
    "pct_read_qwen": "agent_summary.loc['qwen3:8b', '% cited read']", "pct_read_llama": "agent_summary.loc['llama3.2:3b', '% cited read']",
    "pct_cited_read_all": "round(100 * agent_df.cited_read.sum() / agent_df.cited.sum(), 1)",
    "pct_supp_qwen": "agent_summary.loc['qwen3:8b', '% cited sentences supported']",
    "pct_supp_llama": "agent_summary.loc['llama3.2:3b', '% cited sentences supported']",
    "calls_qwen": "round(agent_summary.loc['qwen3:8b', 'tool_calls'], 1)", "calls_llama": "round(agent_summary.loc['llama3.2:3b', 'tool_calls'], 1)",
    "sec_qwen": "round(agent_summary.loc['qwen3:8b', 'seconds'])", "sec_llama": "round(agent_summary.loc['llama3.2:3b', 'seconds'])",
    "hand_n": "len(hand_df)", "hand_agree": "hand_agree",
    "hand_lenient": "int(sum(RANK[j] > RANK[h] for j, h in zip(hand_df.judge, hand_df.hand)))",
    "hand_strict": "int(sum(RANK[j] < RANK[h] for j, h in zip(hand_df.judge, hand_df.hand)))",
    "demo_nstudies": "re.findall(r'(\\w+) studies', scout['answer'])[-1]",
    "q1_llama_cited": "len(cited_ids(agent_runs[1]['answer']))",
    "q1_llama_numbers": "', '.join(re.findall(r'\\d+\\s?%', agent_runs[1]['answer']))",
    "wrong_examples": "'; '.join(f\"{r.reference.split(' (')[0].split(',')[0]} {r.reference.split('(')[1][:4]}: wrong {r.wrong}\" for r in refs_df[refs_df.status == 'exists, wrong details'].itertuples())",
    "n_unread_llama": "int(agent_summary.loc['llama3.2:3b', 'cited_not_read'])",
    "n_failures": "len(fail_df)",
    "fail_summary": "'; '.join(f'{v} × {k}' for k, v in fail_df.failure.value_counts().items())",
}
CHECKS["1"] = [
    "(refs_df['status_full'] == refs_df['stored']).all()",
    "len(runs['agent']) == 16 and len(runs['closed']) == 16",
    "all(w['licence'].startswith('cc') for w in oa_cache['works'].values())",
    "len(closed_all) == 16 and len(agent_all) == 16",
    "[a['answer'] for a in agent_all] == [a['answer'] for a in agent_runs]",
    "[len(c['refs_checked']) for c in closed_all] == [len(c['references']) for c in runs['closed']]",
    "scout['answer'] == agent_runs[0]['answer']",
    "agent_runs[1]['model'] == 'llama3.2:3b' and agent_runs[1]['q_idx'] == 0 and agent_runs[1]['read_ids'] == []",
    "agent_runs[1]['answer'].startswith('Based on the abstracts read') and agent_runs[1]['n_tool_calls'] == 1",
    "all(r['n_tool_calls'] == 1 and not r['read_ids'] for r in agent_runs if r['model'] == 'llama3.2:3b')",
    "re.findall(r'(\\w+) studies', scout['answer'])[-1] == 'four' and len(scout['read_ids']) == 3",
    "'15.53' in OA_CACHE['works']['W3122892394']['abstract'] and '4–10%' in OA_CACHE['works']['W2921169853']['abstract']",
    "all(r['status'].startswith('not found (its DOI') for r in runs['closed'][0]['references'])",
    "refs_df[(refs_df.q == 1) & (refs_df.model == 'llama3.2:3b')].reference.str.split(') ', n=1, regex=False).str[1].duplicated().sum() == 2",
    "agent_summary.loc['llama3.2:3b', 'cited_read'] == 0 and agent_summary.loc['qwen3:8b', '% cited read'] == 100",
    "agent_df.cited_invented.sum() == 0",
    "'each showing a significant yield reduction' in agent_runs[10]['answer'] and 'increased winter wheat yield' in agent_runs[10]['answer']",
    "'3 percent' in OA_CACHE['works']['W4200506839']['abstract']",
    "'first three seasons' in OA_CACHE['works']['W2921169853']['abstract']",
    "(fail_df.failure == 'number sent as text').sum() > 0",
    "set(refs_df.status) <= {'exists', 'exists, wrong details', 'not found'}",
]
