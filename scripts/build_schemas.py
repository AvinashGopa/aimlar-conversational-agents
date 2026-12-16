"""Schemas of the two case studies for docs/architecture.html and the 16:9 schema PNGs.

One node/edge spec per case study feeds both the interactive flowchart (docs/assets/build_flows.js, AVIQ_FLOWS API)
and the static SVG (graphical abstract). Sequence diagrams are drawn from a real recorded n8n run
(results/n8n_runs.json). Tool tables come from the Python tool registries; data schemas are read from the data files.
"""
import html
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

KIND = {"data": ("#E8F1F8", "#1F5C8B", "#1D2A31"), "process": ("#EEF5E4", "#5B8C1A", "#1D2A31"),
        "model": ("#0F1D26", "#0F1D26", "#FFFFFF"), "decision": ("#FFF4D6", "#D4A017", "#1D2A31"),
        "output": ("#E7F4F1", "#1F7A6E", "#1D2A31"), "ai": ("#F1ECF8", "#6A4C93", "#1D2A31"),
        "warn": ("#FBE9E4", "#B03A2E", "#1D2A31")}


def N(id, x, y, label, kind, detail, sub="", w=150, h=56):
    return {"id": id, "x": x, "y": y, "label": label, "kind": kind, "detail": detail, "sub": sub, "w": w, "h": h}


def E(a, b, label="", via=None, dashed=False):
    d = {"from": a, "to": b, "label": label}
    if via:
        d["via"] = via
    if dashed:
        d["dashed"] = True
    return d


# ===================================================================================================== architecture specs
def arch_cs1():
    nodes = [
        N("user", 85, 110, "Meera, PG student", "data", "Meera must write a literature review. She types a research question in the chat box: <i>Does biochar application increase rice yield, and by how much?</i>", "asks a question", 150),
        N("chat", 255, 110, "Chat Trigger", "process", "n8n's <b>When chat message received</b> node: a hosted chat page or a POST to a webhook. It passes <code>chatInput</code> and a <code>sessionId</code> to the agent. In Python this is the call <code>run_agent(question)</code>.", "chat page / webhook"),
        N("agent", 470, 110, "AI Agent (ReAct loop)", "ai", "The loop: send the conversation and the tool schemas to the model; if it asks for a tool, run the tool and send back the result; repeat until it writes an answer. At most 9 model calls (Python: 8 steps plus one forced answer). The system prompt demands <code>[W...]</code> citations only to works it has read.", "max 9 model calls", 175),
        N("llm", 470, 285, "qwen3:8b on Ollama", "model", "The language model only decides: which tool, which arguments, and the wording of the answer. Temperature 0, thinking off. It never sees the internet directly.", "temperature 0, thinking off", 175),
        N("mem", 255, 285, "Window Buffer Memory", "data", "The last 10 exchanges of this <code>sessionId</code>, so a follow-up question keeps its context. Text only: tool results of earlier turns are not kept.", "last 10 exchanges"),
        N("tools", 690, 110, "Tools sub-workflow", "process", "Two tools share one sub-workflow. <b>search_papers(query, from_year, to_year, n)</b> returns id, title, year, doi, venue, cited_by, licence. <b>read_abstract(work_id)</b> rebuilds the abstract from OpenAlex's <code>abstract_inverted_index</code> and cuts it at 1,800 characters.", "search_papers · read_abstract", 175),
        N("api", 900, 110, "OpenAlex API", "data", "The open scholarly index. Filter: has an abstract and a Creative Commons licence, so abstracts may be shown publicly. Generic User-Agent, no e-mail sent. Python reads a cache of the same calls (<code>data/s2_openalex_cache.json</code>).", "CC-licensed open access", 140),
        N("check", 690, 285, "Citation checker", "warn", "A plain Code node, no AI: every cited <code>[W...]</code> ID must be in the set of works read with <code>read_abstract</code>. Flags <i>seen in search, not read</i> and <i>never retrieved (invented?)</i>.", "cited IDs ⊆ read IDs", 175),
        N("reply", 900, 285, "Answer + check report", "output", "The chat reply: the answer with its citations, then the check report. The model's answer is not changed; problems are shown, not hidden.", "shown in the chat", 140),
        N("human", 880, 400, "Meera reads the papers", "decision", "The human check. The tool trail makes the answer <i>checkable</i>, not correct: Meera opens the cited works, reads them and decides what goes into her review.", "the human decides", 170, 66),
    ]
    edges = [E("user", "chat"), E("chat", "agent"),
             E("agent", "llm", "prompt + schemas", [[425, 180]]), E("llm", "agent", "tool call / answer", [[515, 215]]),
             E("mem", "agent", "history", [[255, 190], [330, 190]], dashed=True),
             E("agent", "tools", "tool call (JSON)", [[580, 55]]), E("tools", "agent", "result", [[580, 160]]),
             E("tools", "api"), E("agent", "check", "answer + steps", [[620, 215]]),
             E("check", "reply", "report"), E("reply", "human"), E("reply", "user", "reply", [[985, 285], [985, 450], [85, 450]], dashed=True)]
    steps = [{"on": ["user", "chat", "agent"], "text": "Meera asks in the chat; the Chat Trigger hands the question to the AI Agent."},
             {"on": ["agent", "llm", "mem"], "text": "The agent sends the system prompt, the history and the two tool schemas to qwen3:8b. The model answers with a <b>tool call</b>, not with text."},
             {"on": ["agent", "tools", "api"], "text": "n8n runs the tool: the sub-workflow asks OpenAlex (CC-licensed works only) and returns a slim JSON record or a rebuilt abstract."},
             {"on": ["agent", "llm"], "text": "The result goes back to the model, which calls another tool or writes the answer. In the recorded run: 1 search, 3 abstracts, then the answer."},
             {"on": ["check", "reply"], "text": "A deterministic Code node compares the cited [W...] IDs with the works actually read and appends a report."},
             {"on": ["reply", "human"], "text": "Meera reads the cited papers herself. Tools make claims checkable; they do not make them true."}]
    return {"title": "Case study 1 · Evidence Scout: components and data flow", "w": 1000, "h": 470,
            "nodes": nodes, "edges": edges, "steps": steps}


def arch_cs2():
    nodes = [
        N("user", 85, 110, "Basavaraj, farmer", "data", "A maize farmer near Dharwad, 19 August 2025, after a week of rain: <i>Long brown spots on my maize leaves ... Should I spray?</i>", "asks in plain words", 150),
        N("chat", 255, 110, "Chat Trigger", "process", "The chat page or webhook. Each farmer keeps one <code>sessionId</code>, so the memory holds the conversation.", "chat page / webhook"),
        N("agent", 460, 110, "AI Agent", "ai", "The loop (at most 6 model calls a turn, as in Python). The system prompt: never calculate numbers yourself; spraying = leaf_blight_risk then cost_loss; irrigation = crop_water_balance; doses, animals, health, money, other crops = escalate; end with one <code>DECISION:</code> line.", "max 6 model calls", 165),
        N("llm", 460, 285, "qwen3:8b on Ollama", "model", "Chooses tools, fills arguments from the farmer's words, explains the result in 2 to 4 sentences. Every number must come from a tool.", "temperature 0, thinking off", 165),
        N("mem", 255, 285, "Memory = dialogue state", "data", "Window Buffer Memory, the last 10 exchanges. The Python agent keeps explicit slots (crop, place, sowing date, soil) and fills missing tool arguments from them; here the model must carry them itself.", "crop · place · sowing · soil"),
        N("wtools", 685, 60, "Weather tools sub-workflow", "process", "<b>get_weather</b>, <b>crop_water_balance</b> (FAO-56 ET0, maize Kc, root-zone bucket) and <b>leaf_blight_risk</b> (favourable days RH ≥ 90 %, rain ≥ 1 mm, 18–27 °C; prior 0.10; likelihood ratios 1.5 / 0.8 / 3.0). Ported line by line from the Python tools and checked against them.", "get_weather · water balance · blight risk", 190, 62),
        N("api", 900, 60, "NASA POWER daily", "data", "Public daily weather by latitude and longitude (no key): temperature, humidity, rain, wind, radiation. Python reads a 2025 cache of the same data (<code>data/s3_weather_2025.csv</code>).", "public, no key", 140),
        N("ctools", 685, 175, "Code tools", "process", "<b>cost_loss(p, C, L)</b>: spray if p > C/L (default Rs 1500 / Rs 7500 per acre). <b>escalate(reason, topic)</b>: hand the question to a person. Small enough to live inside Code Tool nodes.", "cost_loss · escalate", 190),
        N("kvk", 900, 175, "KVK scientist / RSK", "decision", "The human hand-over. Doses, chemical mixing, animals, human health, money, other crops and places not covered are never answered by the model.", "human hand-over", 175, 66),
        N("check", 685, 300, "Number fidelity check", "warn", "A plain Code node: every number in the reply must appear in a tool output or the farmer's own words. It lists the numbers that do not, and reads the DECISION tag.", "numbers ⊆ tool outputs", 190),
        N("reply", 900, 300, "Advice + DECISION", "output", "The reply in plain words, the DECISION line (SPRAY, IRRIGATE, ESCALATED ...) and the check report.", "shown in the chat", 150),
    ]
    edges = [E("user", "chat"), E("chat", "agent"),
             E("agent", "llm", "prompt + 5 schemas", [[415, 180]]), E("llm", "agent", "tool call / reply", [[505, 215]]),
             E("mem", "agent", "history", [[255, 190], [330, 190]], dashed=True),
             E("agent", "wtools", "", [[560, 60]]), E("wtools", "api"),
             E("agent", "ctools", "", [[560, 175]]), E("ctools", "kvk"),
             E("agent", "check", "reply + steps", [[600, 245]]), E("check", "reply", "report"),
             E("reply", "user", "reply", [[985, 300], [985, 450], [85, 450]], dashed=True)]
    steps = [{"on": ["user", "chat", "agent"], "text": "Basavaraj describes the spots; the Chat Trigger passes the message on."},
             {"on": ["agent", "llm", "mem"], "text": "The model reads the rules and the conversation and calls <b>leaf_blight_risk(place, date, symptoms_seen)</b>."},
             {"on": ["agent", "wtools", "api"], "text": "The sub-workflow fetches 19 days of NASA POWER weather (plus 7 days ahead) and runs the favourable-day rule and Bayes: p = 0.617 from weather, 0.829 with the reported spots."},
             {"on": ["agent", "ctools"], "text": "The model passes p to <b>cost_loss</b>: 0.829 > 1500/7500 = 0.2, so SPRAY. A dose question goes to <b>escalate</b> instead."},
             {"on": ["ctools", "kvk"], "text": "Escalation: a KVK scientist or the Raitha Samparka Kendra calls the farmer back. The model does not answer."},
             {"on": ["check", "reply"], "text": "The number fidelity check lists any number in the reply that no tool produced; the report stays visible in the chat."}]
    return {"title": "Case study 2 · Field Decision Agent: components and data flow", "w": 1000, "h": 470,
            "nodes": nodes, "edges": edges, "steps": steps}


def flows_js():
    flows = {"arch_cs1": arch_cs1(), "arch_cs2": arch_cs2()}
    return ("/* architecture.html: schemas of the two case studies (built by scripts/build_schemas.py). */\n"
            "window.AVIQ_FLOWS = Object.assign(window.AVIQ_FLOWS || {}, " + json.dumps(flows, ensure_ascii=False) + ");\n")


# ===================================================================================================== static SVG of a spec
def _wrap(text, n):
    out, cur = [], ""
    for w in str(text).split(" "):
        if len((cur + " " + w).strip()) > n and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


def _anchor(n, tx, ty):
    dx, dy = tx - n["x"], ty - n["y"]
    s = min(n["w"] / 2 / (abs(dx) or 1e-9), n["h"] / 2 / (abs(dy) or 1e-9))
    return n["x"] + dx * s, n["y"] + dy * s


def spec_svg(spec, scale=1.0, font="Helvetica Neue, Helvetica, Arial, sans-serif"):
    """The same drawing as flowchart.js (boxes, arrows, labels), as a static SVG string."""
    W, H = spec["w"], spec["h"]
    nodes = {n["id"]: n for n in spec["nodes"]}
    p = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
         f'font-family="{font}"><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
         f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7d8b92"/></marker></defs>']
    for e in spec["edges"]:
        a, b = nodes[e["from"]], nodes[e["to"]]
        via = e.get("via", [])
        pts = [[a["x"], a["y"]]] + via + [[b["x"], b["y"]]]
        p0, pn = _anchor(a, *pts[1]), _anchor(b, *pts[-2])
        path = " ".join(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}" for i, (x, y) in enumerate([p0] + via + [pn]))
        dash = ' stroke-dasharray="6 5"' if e.get("dashed") else ""
        p.append(f'<path d="{path}" fill="none" stroke="#7d8b92" stroke-width="1.6"{dash} marker-end="url(#ah)"/>')
        if e.get("label"):
            mid = via[len(via) // 2] if via else [(p0[0] + pn[0]) / 2, (p0[1] + pn[1]) / 2]
            p.append(f'<text x="{mid[0]:.1f}" y="{mid[1] - 6:.1f}" text-anchor="middle" font-size="11.5" font-style="italic" '
                     f'fill="#5D6D75" paint-order="stroke" stroke="#fff" stroke-width="3">{html.escape(e["label"])}</text>')
    for n in spec["nodes"]:
        fill, stroke, txt = KIND[n["kind"]]
        x, y, w, h = n["x"] - n["w"] / 2, n["y"] - n["h"] / 2, n["w"], n["h"]
        p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        lines = _wrap(n["label"], max(10, int(w / 7.6)))
        sub = _wrap(n["sub"], max(12, int(w / 6.6))) if n.get("sub") else []
        total = len(lines) * 15 + len(sub) * 12.5
        yy = n["y"] - total / 2 + 11
        for ln in lines:
            p.append(f'<text x="{n["x"]}" y="{yy:.1f}" text-anchor="middle" font-size="13" font-weight="600" fill="{txt}">{html.escape(ln)}</text>')
            yy += 15
        for ln in sub:
            sc = "#cfd8dc" if n["kind"] == "model" else "#5D6D75"
            p.append(f'<text x="{n["x"]}" y="{yy - 1:.1f}" text-anchor="middle" font-size="11" fill="{sc}">{html.escape(ln)}</text>')
            yy += 12.5
    p.append("</svg>")
    return "".join(p)


# ===================================================================================================== sequence diagrams
def load_runs():
    return json.loads((ROOT / "results" / "n8n_runs.json").read_text())


def _short(obj, n=70):
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


def sequence_rows(run, user_lane, ext_label):
    """Messages of one recorded n8n run, in time order: (from, to, label, style)."""
    rows = [(user_lane, "chat", _short(run["message"], 78), "call"), ("chat", "agent", "chatInput, sessionId", "call")]
    steps = run["execution"]["steps"]
    tool_steps = [s for s in steps if s["kind"] == "ai_tool"]
    ti = 0
    for s in steps:
        if s["kind"] == "ai_languageModel":
            rows.append(("agent", "llm", f"model call ({s['ms'] / 1000:.1f} s, ~{s['prompt_tokens_est']} prompt tokens)", "call"))
            if s.get("model_text"):
                rows.append(("llm", "agent", "answer: " + _short(s["model_text"], 60), "return"))
            elif ti < len(tool_steps):
                t = tool_steps[ti]
                rows.append(("llm", "agent", f"tool call: {t['node']}({_short(t['tool_input'], 52)})", "return"))
        elif s["kind"] == "ai_tool":
            ti += 1
            out = s.get("tool_output") or [{}]
            if s.get("sub_execution"):
                rows.append(("agent", "tools", f"{s['node']} → sub-workflow (execution {s['sub_execution']['executionId']})", "call"))
                rows.append(("tools", "ext", f"HTTP GET {ext_label}", "call"))
                rows.append(("ext", "tools", "JSON response", "return"))
                rows.append(("tools", "agent", f"{len(out)} item(s): " + _short(_brief(out), 58), "return"))
            else:
                rows.append(("agent", "tools", f"{s['node']} (Code Tool node)", "call"))
                rows.append(("tools", "agent", _short(_brief(out), 66), "return"))
        elif s["kind"] == "main" and s["node"] in ("Citation check", "Number fidelity check"):
            o = s.get("output") or {}
            rows.append(("agent", "check", "output + intermediateSteps", "call"))
            rep = o.get("output", "").split("---")[-1].strip().split("\n")[0]
            rows.append(("check", user_lane, _short(re.sub(r"\s*\(n8n Code node\):\s*", ": ", rep), 80), "return"))
    return rows


def _brief(out):
    o = out[0] if out else {}
    if "response" in o and isinstance(o["response"], str):
        try:
            o = json.loads(o["response"])
        except ValueError:
            pass
    keys = ("p_final", "decision", "expected_saving_rs", "escalated", "topic", "title", "id", "favourable_days")
    small = {k: o[k] for k in keys if k in o}
    return small or o


def sequence_svg(lanes, rows, width=1000):
    """lanes: [(id, label)], rows: [(from, to, label, style)]."""
    n = len(lanes)
    xs = {lid: 70 + i * (width - 140) / (n - 1) for i, (lid, _) in enumerate(lanes)}
    top, dy = 58, 32
    H = top + dy * len(rows) + 30
    p = [f'<svg viewBox="0 0 {width} {H}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
         'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"><defs>'
         '<marker id="sq" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#1B2D38"/></marker>'
         '<marker id="sr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#7d8b92"/></marker></defs>']
    for lid, lab in lanes:
        x = xs[lid]
        p.append(f'<rect x="{x - 62}" y="8" width="124" height="34" rx="5" fill="#fff" stroke="#1B2D38" stroke-width="1.2"/>')
        for k, ln in enumerate(_wrap(lab, 19)[:2]):
            p.append(f'<text x="{x}" y="{22 + k * 13 + (6 if len(_wrap(lab, 19)) == 1 else 0)}" text-anchor="middle" '
                     f'font-size="11.5" font-weight="600" fill="#1B2D38">{html.escape(ln)}</text>')
        p.append(f'<line x1="{x}" y1="42" x2="{x}" y2="{H - 10}" stroke="#C9D2CC" stroke-width="1" stroke-dasharray="3 4"/>')
    for i, (a, b, label, style) in enumerate(rows):
        y = top + i * dy + 14
        x1, x2 = xs[a], xs[b]
        ret = style == "return"
        col = "#7d8b92" if ret else "#1B2D38"
        dash = ' stroke-dasharray="5 4"' if ret else ""
        off = 4 if x2 > x1 else -4
        p.append(f'<line x1="{x1}" y1="{y}" x2="{x2 - off}" y2="{y}" stroke="{col}" stroke-width="1.3"{dash} '
                 f'marker-end="url(#{"sr" if ret else "sq"})"/>')
        half = len(label) * 3.25
        lx = min(max((x1 + x2) / 2, 22 + half), width - 6 - half)
        p.append(f'<text x="{lx:.1f}" y="{y - 5}" text-anchor="middle" font-size="12" fill="{"#4A5960" if ret else "#1D2A31"}" '
                 f'paint-order="stroke" stroke="#fff" stroke-width="3">{html.escape(label)}</text>')
        p.append(f'<text x="8" y="{y + 4}" font-size="10" fill="#9AA5AA">{i + 1}</text>')
    p.append("</svg>")
    return "".join(p)


def seq_cs1(runs):
    run = next(r for r in runs["runs"] if r["key"] == "cs1_biochar")
    lanes = [("meera", "Meera"), ("chat", "Chat Trigger"), ("agent", "AI Agent"), ("llm", "qwen3:8b (Ollama)"),
             ("tools", "Tools sub-workflow"), ("ext", "OpenAlex API"), ("check", "Citation check")]
    return sequence_svg(lanes, sequence_rows(run, "meera", "api.openalex.org/works"))


def seq_cs2(runs):
    lanes = [("farmer", "Basavaraj"), ("chat", "Chat Trigger"), ("agent", "AI Agent"), ("llm", "qwen3:8b (Ollama)"),
             ("tools", "Tools (sub-workflow or Code Tool)"), ("ext", "NASA POWER daily"), ("check", "Number fidelity check")]
    rows = []
    for key in ("cs2_spray", "cs2_dose"):
        run = next(r for r in runs["runs"] if r["key"] == key)
        rows += sequence_rows(run, "farmer", "power.larc.nasa.gov (daily point)")
    return sequence_svg(lanes, rows)


# ===================================================================================================== tool tables
def _tools_s2():
    import s2_code
    block = s2_code.TOOLS_CODE.split("TOOLS = [", 1)[1].split("\ndef run_tool", 1)[0]
    return eval("[" + block.rsplit("]", 1)[0] + "]")


def _tools_s3():
    from s3_env import namespace
    return namespace(("WEATHER", "ET0", "WATER", "BLIGHT", "SCHEMAS"))["TOOLS"]


RETURNS_S2 = {"search_papers": "list of works: id, title, year, doi, venue, cited_by, licence (no abstracts)",
              "read_abstract": "id, title, year, abstract (rebuilt, at most 1,800 characters); or error (not CC-licensed, bad ID)"}


def tool_rows(case):
    tools = _tools_s2() if case == 1 else _tools_s3()
    rets = RETURNS_S2 if case == 1 else _returns_s3()
    rows = []
    for t in tools:
        f = t["function"]
        props, req = f["parameters"]["properties"], set(f["parameters"]["required"])
        args = [(k, v["type"], k in req, v.get("description", "")) for k, v in props.items()]
        rows.append({"name": f["name"], "description": f["description"], "args": args, "returns": rets.get(f["name"], "")})
    return rows


def _returns_s3():
    chk = json.loads((ROOT / "results" / "n8n_js_vs_python.json").read_text())
    keys = {}
    for r in chk:
        keys.setdefault(r["tool"], list(r["python"].keys()))
    keys["escalate"] = ["escalated", "to", "topic", "reason", "message"]
    return {k: ", ".join(v) for k, v in keys.items()}


def tool_table_html(case):
    out = ['<table class="plain wide schema"><thead><tr><th>Tool</th><th>Argument</th><th>Type</th><th>Required</th>'
           '<th>Meaning</th><th>Returns (JSON keys)</th></tr></thead><tbody>']
    for r in tool_rows(case):
        n = len(r["args"])
        for i, (k, typ, req, d) in enumerate(r["args"]):
            head = (f'<td rowspan="{n}"><code>{r["name"]}</code><div class="small">{html.escape(r["description"])}</div></td>'
                    if i == 0 else "")
            ret = f'<td rowspan="{n}" class="small">{html.escape(r["returns"])}</td>' if i == 0 else ""
            out.append(f'<tr>{head}<td><code>{k}</code></td><td>{typ}</td><td>{"yes" if req else "no"}</td>'
                       f'<td class="small">{html.escape(d)}</td>{ret}</tr>')
    out.append("</tbody></table>")
    return "".join(out)


# ===================================================================================================== data schemas (read from the files)
def data_facts():
    D = ROOT / "data"
    oa = json.loads((D / "s2_openalex_cache.json").read_text())
    rep2 = json.loads((D / "s2_replay.json").read_text())
    runs2 = json.loads((D / "s2_runs.json").read_text())
    hc = json.loads((D / "s2_handcheck.json").read_text())
    conv = json.loads((D / "s3_conversations.json").read_text())
    rep3 = json.loads((D / "s3_replay.json").read_text())
    ev = json.loads((D / "s3_eval_runs.json").read_text())
    wx = (D / "s3_weather_2025.csv").read_text().splitlines()
    locs = json.loads((D / "s3_locations.json").read_text())
    kinds = Counter(t["gold"]["kind"] for c in conv for t in c["turns"])
    decisions = Counter(t["gold"]["decision"] for c in conv for t in c["turns"])
    return {
        "oa_searches": len(oa["search"]), "oa_works": len(oa["works"]), "oa_work_keys": list(next(iter(oa["works"].values())).keys()),
        "oa_example_key": next(iter(oa["search"])), "oa_licences": dict(Counter(w["licence"] for w in oa["works"].values())),
        "rep2_n": len(rep2), "rep2_models": dict(Counter(v["model"] for v in rep2.values())),
        "runs2_closed": len(runs2["closed"]), "runs2_agent": len(runs2["agent"]), "runs2_questions": len(runs2["questions"]),
        "runs2_agent_keys": list(runs2["agent"][0].keys()), "runs2_closed_keys": list(runs2["closed"][0].keys()),
        "runs2_ref_keys": list(runs2["closed"][0]["references"][0].keys()),
        "hc_n": len(hc["labels"]), "hc_labels": dict(Counter(l["label"] for l in hc["labels"])), "hc_note": hc["note"],
        "conv_n": len(conv), "turns_n": sum(len(c["turns"]) for c in conv), "kinds": dict(kinds), "decisions": dict(decisions),
        "rep3_n": len(rep3), "rep3_models": dict(Counter(v["model"] for v in rep3.values())),
        "ev_systems": list(ev["runs"].keys()), "ev_meta": ev["meta"],
        "wx_rows": len(wx) - 1, "wx_cols": wx[0].split(","), "wx_places": [l["place"] for l in locs], "locs": locs,
        "conv_example": conv[0],
    }


# ===================================================================================================== 16:9 schema PNGs
SCRATCH = Path("/private/tmp/claude-501/s/182195038903/scratchpad/ga_build")


def _ga_tools(case):
    rows = []
    for r in tool_rows(case):
        args = ", ".join(f'<code>{k}</code>{"*" if req else ""}<span class="ty">:{typ}</span>' for k, typ, req, _ in r["args"])
        ret = r["returns"]
        ret = ret if len(ret) < 74 else ret[:72].rsplit(",", 1)[0] + ", …"
        rows.append(f'<tr><td><code class="tn">{r["name"]}</code></td><td>{args}</td><td class="rt">{html.escape(ret)}</td></tr>')
    return ('<table class="tt"><tr><th>Tool</th><th>Arguments (* required)</th><th>Returns (JSON keys)</th></tr>'
            + "".join(rows) + "</table>")


def _ga_run_strip(run):
    chips = []
    for s in run["execution"]["steps"]:
        if s["kind"] == "ai_languageModel":
            chips.append(f'<span class="ch m">qwen3:8b<br><b>{s["ms"] / 1000:.1f} s</b></span>')
        elif s["kind"] == "ai_tool":
            t = f'{s["ms"] / 1000:.1f} s' if s["ms"] >= 100 else f'{s["ms"]} ms'
            chips.append(f'<span class="ch t">{s["node"]}<br><b>{t}</b></span>')
        elif s["node"] in ("Citation check", "Number fidelity check"):
            chips.append(f'<span class="ch c">{s["node"]}<br><b>{s["ms"]} ms</b></span>')
    arrow = '<span class="ar">→</span>'
    return arrow.join(chips)


GA_CSS = """
.cols { display: grid; grid-template-columns: 960px 1fr; gap: 16px; }
.right { display: flex; flex-direction: column; gap: 12px; }
.tt td, .tt th { font-size: 12.6px; text-align: left; padding: 4px 6px; border-bottom: 1px solid #E3E8E5; vertical-align: top; }
.tt th { font-size: 12px; color: #5D6D75; font-weight: 600; border-bottom: 1.4px solid #1B2D38; }
.tt code { font-family: Menlo, monospace; font-size: 12px; } .tn { color: #1F5C8B; font-weight: 700; }
.ty { color: #5D6D75; font-size: 11.5px; } .rt { color: #4A5960; font-size: 11.8px !important; }
.dl { font-size: 13px; line-height: 1.42; } .dl li { font-size: 13px; margin: 0 0 4px 16px; } .dl code { font-family: Menlo, monospace; font-size: 12px; color: #1F5C8B; }
.strip { display: flex; align-items: center; flex-wrap: wrap; gap: 3px 0; }
.ch { display: inline-block; border: 1.2px solid; border-radius: 4px; padding: 3px 5px; font-size: 11px; line-height: 1.25; text-align: center; }
.ch.m { border-color: #0F1D26; } .ch.t { border-color: #5B8C1A; background: #EEF5E4; } .ch.c { border-color: #B03A2E; background: #FBE9E4; }
.ar { color: #C99A12; font-weight: 700; margin: 0 2px; font-size: 14px; }
.run p { font-size: 13.5px; margin-top: 6px; }
"""


def _panel(num, title, inner, cls=""):
    return f'<div class="panel {cls}"><div class="ph"><span class="num">{num}</span><span class="pt">{title}</span></div>{inner}</div>'


def build_ga():
    import ga_common
    SCRATCH.mkdir(parents=True, exist_ok=True)
    ga_common.BUILD = SCRATCH                          # keep the lead's scripts/graphics/build untouched
    f = data_facts()
    runs = load_runs()
    r1 = next(r for r in runs["runs"] if r["key"] == "cs1_biochar")
    r2 = next(r for r in runs["runs"] if r["key"] == "cs2_spray")
    out = []
    # ---------------------------------------------------------------- CS1
    data1 = (f'<ul class="dl"><li><code>s2_openalex_cache.json</code>: {f["oa_searches"]} searches → work IDs; '
             f'{f["oa_works"]} works (id, title, year, doi, venue, cited_by, licence, abstract)</li>'
             f'<li><code>s2_replay.json</code>: {f["rep2_n"]} recorded model replies, keyed by a hash of the request '
             f'({f["rep2_models"].get("qwen3:8b", 0)} qwen3:8b, {f["rep2_models"].get("llama3.2:3b", 0)} llama3.2:3b)</li>'
             f'<li><code>s2_runs.json</code>: {f["runs2_questions"]} questions × 2 models; {f["runs2_closed"]} closed-book answers '
             f'with checked references, {f["runs2_agent"]} agent runs with tool trail and sentence labels</li>'
             f'<li><code>s2_handcheck.json</code>: {f["hc_n"]} sentences labelled against the abstracts '
             f'({f["hc_labels"].get("SUPPORTED", 0)} supported, {f["hc_labels"].get("PARTIAL", 0)} partial; AI-made, to be confirmed)</li></ul>')
    run1 = (f'<div class="strip">{_ga_run_strip(r1)}</div><p><b>Meera:</b> “{html.escape(r1["message"])}” '
            f'Total {r1["seconds"]:.1f} s. Check: 3 abstracts read, 2 works cited, 0 problems. '
            f'<span class="bad">The answer still says “based on five studies”: the check cannot see that over-claim.</span></p>')
    body = (f'<div class="cols"><div>{_panel(1, "Architecture: who talks to whom", spec_svg(arch_cs1()))}'
            f'{_panel(4, "A real n8n run, step by step (execution " + str(r1["execution"]["execution_id"]) + ")", run1, "run")}</div>'
            f'<div class="right">{_panel(2, "Tool schemas the model sees", _ga_tools(1))}'
            f'{_panel(3, "Data files behind the case study", data1)}</div></div>')
    html1 = ga_common.page("Case study 1 · how it is built", "Evidence Scout: a literature agent that must cite what it read",
                           "Chat → AI Agent (qwen3:8b, temperature 0) → two tools over OpenAlex → a deterministic citation check → the student reads the papers",
                           body, 1600, GA_CSS)
    out.append(ga_common.render(html1, "Schema_CS1_Evidence_Scout"))
    # ---------------------------------------------------------------- CS2
    data2 = (f'<ul class="dl"><li><code>s3_weather_2025.csv</code>: {f["wx_rows"]} rows = 5 places × 365 days; '
             f'NASA POWER {", ".join(f["wx_cols"][2:])}</li>'
             f'<li><code>s3_locations.json</code>: {", ".join(f["wx_places"])} (lat, lon, elevation)</li>'
             f'<li><code>s3_conversations.json</code>: {f["conv_n"]} synthetic conversations, {f["turns_n"]} turns; each turn has a gold '
             f'label: kind, required tools, decision ({f["kinds"]["irrigate"]} irrigate, {f["kinds"]["spray"]} spray, '
             f'{f["kinds"]["escalate"]} escalate, {f["kinds"]["ask"]} ask …)</li>'
             f'<li><code>s3_replay.json</code>: {f["rep3_n"]} recorded model replies; <code>s3_eval_runs.json</code>: every step of '
             f'the rule router, qwen3:8b and llama3.2:3b on all turns</li></ul>')
    run2 = (f'<div class="strip">{_ga_run_strip(r2)}</div><p><b>Basavaraj:</b> “Long brown spots … Should I spray?” '
            f'p = 0.617 from weather, 0.829 with the spots; 0.829 &gt; 1500/7500 → <b>DECISION: SPRAY</b>, saving Rs 4,715 per acre. '
            f'Total {r2["seconds"]:.1f} s; both numbers in the reply came from tools. A dose question in the same chat went to <b>escalate</b>.</p>')
    body = (f'<div class="cols"><div>{_panel(1, "Architecture: who talks to whom", spec_svg(arch_cs2()))}'
            f'{_panel(4, "A real n8n run, step by step (execution " + str(r2["execution"]["execution_id"]) + ")", run2, "run")}</div>'
            f'<div class="right">{_panel(2, "Tool schemas the model sees", _ga_tools(2))}'
            f'{_panel(3, "Data files behind the case study", data2)}</div></div>')
    html2 = ga_common.page("Case study 2 · how it is built", "Field Decision Agent: the model talks, the tools calculate",
                           "Chat → AI Agent (qwen3:8b) → weather tools over NASA POWER + cost-loss + escalation → a number fidelity check → a KVK scientist for anything risky",
                           body, 1600, GA_CSS)
    out.append(ga_common.render(html2, "Schema_CS2_Field_Decision_Agent"))
    return out


if __name__ == "__main__":
    (ROOT / "docs" / "assets" / "build_flows.js").write_text(flows_js())
    if "ga" in sys.argv[1:]:
        sys.path.insert(0, str(ROOT / "scripts" / "graphics"))
        for o in build_ga():
            print(o)
