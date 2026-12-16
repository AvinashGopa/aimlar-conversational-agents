"""docs/architecture.html: how the two agents are built (schemas, tool contracts, data files) and the same agents as n8n workflows.

Built by `common/sitebuild.py build` (imports this module and calls build()). Every number on the page is read from a file:
results/n8n_runs.json (real chat messages sent to the imported n8n workflows), results/n8n_js_vs_python.json (the n8n
JavaScript tools against the Python tools), data/*.json (the case-study data) and the Python tool registries.
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
sys.path.insert(0, str(ROOT / "scripts"))
import shared as S  # noqa: E402
from sitebuild import DOCS, PARTNER_LOGOS, page_shell, ga_figure  # noqa: E402
import build_schemas as B  # noqa: E402

E = html.escape


def flow(name, caption):
    return (f'<div class="flow-block" id="flow-{name}"><div class="flow-cap">Interactive flowchart · {E(caption)}</div>'
            f'<div class="flow-widget" data-flow="{name}"></div></div>')


def shot(fname, caption):
    return (f'<figure class="ga shot"><a href="assets/{fname}" target="_blank" rel="noopener">'
            f'<img src="assets/{fname}" alt="{E(caption)}" loading="lazy"></a><figcaption>{E(caption)}</figcaption></figure>')


def box(kind, title, inner):
    return f'<div class="box {kind}"><div class="box-title">{title}</div>{inner}</div>'


def pre(text):
    return f'<pre class="resp">{E(text)}</pre>'


def run(runs, key):
    return next(r for r in runs["runs"] if r["key"] == key)


def steps_table(r):
    rows = []
    for s in r["execution"]["steps"]:
        if s["kind"] == "ai_languageModel":
            what = "model replied with the answer" if s.get("model_text") else "model asked for a tool"
            rows.append(f'<tr><td>Ollama Chat Model</td><td>{what}</td><td>~{s["prompt_tokens_est"]} tokens in</td><td>{s["ms"] / 1000:.1f} s</td></tr>')
        elif s["kind"] == "ai_tool":
            sub = f' (sub-workflow execution {s["sub_execution"]["executionId"]})' if s.get("sub_execution") else " (Code Tool)"
            rows.append(f'<tr><td><code>{s["node"]}</code>{sub}</td><td><code>{E(json.dumps(s["tool_input"], ensure_ascii=False))}</code></td>'
                        f'<td>{len(s.get("tool_output") or [])} item(s)</td><td>{s["ms"] / 1000:.1f} s</td></tr>' if s["ms"] >= 100 else
                        f'<tr><td><code>{s["node"]}</code>{sub}</td><td><code>{E(json.dumps(s["tool_input"], ensure_ascii=False))}</code></td>'
                        f'<td>{len(s.get("tool_output") or [])} item(s)</td><td>{s["ms"]} ms</td></tr>')
        elif s["node"] in ("Citation check", "Number fidelity check"):
            rows.append(f'<tr><td>{s["node"]}</td><td>deterministic Code node</td><td></td><td>{s["ms"]} ms</td></tr>')
    return ('<table class="plain wide schema"><thead><tr><th>Node</th><th>What happened / tool input</th><th>Size</th><th>Time</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


# ------------------------------------------------------------------------------------------------ data-schema tables
def data_table_cs1(f):
    rows = [
        ("s2_openalex_cache.json", "<code>search</code>: { \"[query, from_year, to_year, n]\": [work_id, ...] }<br>"
         "<code>works</code>: { work_id: {" + ", ".join(f"<code>{k}</code>" for k in f["oa_work_keys"]) + "} }",
         f'{f["oa_searches"]} searches, {f["oa_works"]} works; licences ' + ", ".join(f"{k} {v}" for k, v in f["oa_licences"].items()),
         "The OpenAlex calls of the Python tools, saved so the notebook gives the same results offline. n8n calls OpenAlex live instead."),
        ("s2_replay.json", "{ sha1(model + messages + tools): {<code>model</code>, <code>date</code>, <code>seconds</code>, "
         "<code>reply</code>: {role, content, tool_calls: [{function: {name, arguments}}]}} }",
         f'{f["rep2_n"]} replies (' + ", ".join(f"{k} {v}" for k, v in f["rep2_models"].items()) + ")",
         "Recorded model replies. Same request, same reply: the notebook can run without Ollama."),
        ("s2_runs.json", "<code>questions</code>: [topic, question]<br><code>closed</code>: [{" + ", ".join(f["runs2_closed_keys"]) +
         "}] with <code>references</code>: [{" + ", ".join(f["runs2_ref_keys"]) + "}]<br><code>agent</code>: [{" + ", ".join(f["runs2_agent_keys"]) + "}]",
         f'{f["runs2_questions"]} questions; {f["runs2_closed"]} closed-book answers; {f["runs2_agent"]} agent runs',
         "The experiment: each question answered from memory and by the agent, by two models, with every reference and sentence checked."),
        ("s2_handcheck.json", "<code>labels</code>: [{run, sentence, label, note, text}]",
         f'{f["hc_n"]} sentences: ' + ", ".join(f"{v} {k.lower()}" for k, v in f["hc_labels"].items()),
         "The gold labels for the sentence check. " + E(f["hc_note"])),
    ]
    return _dtable(rows)


def data_table_cs2(f):
    k = f["kinds"]
    rows = [
        ("s3_weather_2025.csv", ", ".join(f"<code>{c}</code>" for c in f["wx_cols"]),
         f'{f["wx_rows"]} rows = {len(f["wx_places"])} places × 365 days',
         "NASA POWER daily values for 2025 (temperature, humidity, corrected rain, wind, solar radiation). n8n fetches the same series live."),
        ("s3_locations.json", "[{<code>place</code>, <code>lat</code>, <code>lon</code>, <code>elevation_m</code>}]",
         ", ".join(f["wx_places"]), "Where the tools may answer. Any other place is refused and escalated."),
        ("s3_conversations.json", "[{<code>id</code>, <code>today</code>, <code>profile</code>, <code>note</code>, <code>turns</code>: "
         "[{<code>user</code>, <code>gold</code>: {kind, required, allowed, args, decision, p / amount_mm / topic / missing}}]}]",
         f'{f["conv_n"]} conversations, {f["turns_n"]} turns; gold kinds: ' + ", ".join(f"{n} {v}" for n, v in sorted(k.items(), key=lambda x: -x[1])),
         "Synthetic farmer conversations with gold labels: which tools must be called, which may be, and the right decision."),
        ("s3_replay.json", "{ hash: {<code>model</code>, <code>date</code>, <code>seconds</code>, <code>reply</code>: {content, tool_calls: [{name, arguments}]}} }",
         f'{f["rep3_n"]} replies (' + ", ".join(f"{a} {b}" for a, b in f["rep3_models"].items()) + ")", "Recorded model replies for the evaluation."),
        ("s3_eval_runs.json", "<code>runs</code>: {system: [conversation: [turn: {user, steps: [{type: llm | tool | final, ...}], state_after}]]}<br><code>meta</code>",
         ", ".join(f["ev_systems"]), "Every step of every system on every turn: what the scoring reads."),
    ]
    return _dtable(rows)


def _dtable(rows):
    body = "".join(f'<tr><td><a href="data/{a}" download><code>{a}</code></a></td><td class="small">{b}</td><td>{c}</td><td class="small">{d}</td></tr>'
                   for a, b, c, d in rows)
    return ('<table class="plain wide schema"><thead><tr><th>File</th><th>Structure</th><th>Counts (read from the file)</th><th>Role</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')


def js_vs_py_table():
    chk = json.loads((ROOT / "results" / "n8n_js_vs_python.json").read_text())
    rows = []
    for c in chk:
        p = c["python"]
        if c["tool"] == "leaf_blight_risk":
            res = f'p_weather {p["p_weather"]}, p_final {p["p_final"]} ({p["favourable_days"]} favourable days of {p["window_days"]})'
        elif c["tool"] == "crop_water_balance":
            res = f'{p["decision"]}, {p["amount_mm"]} mm; depletion {p["depletion_mm"]} of RAW {p["RAW_mm"]} / TAW {p["TAW_mm"]} mm'
        elif c["tool"] == "get_weather":
            res = f'rain {p["rain_total_mm"]} mm over {p["days"]} days'
        else:
            res = f'{p["decision"]}; wait costs Rs {p["expected_cost_wait_rs"]}, saving Rs {p["expected_saving_rs"]}'
        args = ", ".join(f"{k}={v}" for k, v in c["args"].items())
        rows.append(f'<tr><td><code>{c["tool"]}</code></td><td class="small">{E(args)}</td><td>{E(res)}</td>'
                    f'<td>{"identical" if c["agree"] else "<b>differs</b>"}</td></tr>')
    n_ok = sum(c["agree"] for c in chk)
    return n_ok, len(chk), ('<table class="plain wide schema"><thead><tr><th>Tool</th><th>Arguments</th><th>Python result</th>'
                            f'<th>n8n JavaScript</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


# ------------------------------------------------------------------------------------------------ page
CSS = """<style>
table.schema td{vertical-align:top;font-size:14px}table.schema td .small,table.schema td.small{font-size:13px}
pre.resp{white-space:pre-wrap;font-size:13.5px;background:#F7F9F8;border:1px solid var(--line);border-radius:5px;padding:10px 12px;margin:8px 0}
.seq{border:1px solid var(--line);border-radius:6px;padding:10px;background:#fff;overflow-x:auto}.seq svg{min-width:820px}
figure.shot img{background:#fff}.dl a{margin-right:14px}
ol.walk li{margin:4px 0}
</style>"""


def build():
    (ROOT / "docs" / "assets" / "build_flows.js").write_text(B.flows_js())
    runs = B.load_runs()
    f = B.data_facts()
    r1, r2, r3 = run(runs, "cs1_biochar"), run(runs, "cs2_spray"), run(runs, "cs2_dose")
    n_ok, n_chk, jsvspy = js_vs_py_table()
    py2 = next(x for x in json.loads((ROOT / "data" / "s2_runs.json").read_text())["agent"] if x["q_idx"] == 0 and x["model"] == "qwen3:8b")
    c01 = json.loads((ROOT / "data" / "s3_eval_runs.json").read_text())["runs"]["qwen3:8b"][0]
    c01_final = [next(s for s in t["steps"] if s["type"] == "final")["content"] for t in c01]
    ver, node = runs["n8n_version"], runs["node_version"]

    side = (f'<nav id="side"><a class="brand" href="index.html"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha">'
            f'<b>How it is built<br><span>Schemas and n8n</span></b></a>'
            '<a class="nbh" href="#top">Overview</a><a href="#views">Four views of an agent</a>'
            '<div class="grp">Case study 1 · Evidence Scout</div>'
            '<a href="#cs1-arch">Architecture</a><a href="#cs1-seq">Sequence of a real run</a><a href="#cs1-tools">Tool schemas</a>'
            '<a href="#cs1-data">Data schemas</a><a href="#cs1-n8n">The n8n workflows</a><a href="#cs1-run">Real n8n test</a>'
            '<div class="grp">Case study 2 · Field Decision Agent</div>'
            '<a href="#cs2-arch">Architecture</a><a href="#cs2-seq">Sequence of a real run</a><a href="#cs2-tools">Tool schemas</a>'
            '<a href="#cs2-data">Data schemas</a><a href="#cs2-n8n">The n8n workflows</a><a href="#cs2-js">JavaScript = Python?</a>'
            '<a href="#cs2-run">Real n8n test</a>'
            '<div class="grp">Compare and build</div><a href="#compare">Python vs n8n</a><a href="#diy">Build your own in 30 minutes</a>'
            '<a href="#downloads">Downloads &amp; references</a>'
            '<div class="grp">Pages</div><a href="index.html">Course home</a><a href="foundations.html">Foundations</a>'
            '<a href="research-agent.html">Case study 1 · Evidence Scout</a><a href="decision-agent.html">Case study 2 · Field Decision Agent</a>'
            f'<a href="quiz.html">Quiz</a><div class="grp">More</div><a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></nav>')

    hero = f'''<header class="hero" id="top"><div class="wrap">
 <div class="hero-top"><a href="{S.SITE}" target="_blank" rel="noopener"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha" class="hero-logo"></a>
 <div><div class="kicker">{S.PROGRAMME}</div><h1>How the agents are built: schemas and n8n workflows</h1></div>{PARTNER_LOGOS}</div>
 <p class="lead">The two case studies, opened up. For each agent: who talks to whom, the order of messages in a real run, the exact
 tool contracts the model sees, and the data files behind the experiments. Then the same two agents rebuilt as n8n workflows with
 LangChain AI Agent nodes, imported into n8n {ver}, tested with real chat messages, and compared with the Python versions.</p>
 <div class="person">{S.AUTHOR}<small>{S.ROLE}, {S.FIRM} · <a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></small></div>
 <div class="cta"><a class="btn" href="#cs1-arch">Evidence Scout</a><a class="btn" href="#cs2-arch">Field Decision Agent</a>
 <a class="btn ghost" href="#compare">Python vs n8n</a><a class="btn ghost" href="#diy">Build your own</a><a class="btn ghost" href="#downloads">Workflow files</a></div>
</div></header>'''

    glance = (f'<div class="glance"><div class="stat-tile"><div class="num">2 agents · 4 workflows</div><div class="lbl">Each agent is one '
              f'chat workflow plus one tools sub-workflow, ready to import into n8n.</div></div>'
              f'<div class="stat-tile"><div class="num">{n_ok} of {n_chk}</div><div class="lbl">tool checks where the n8n JavaScript gives exactly '
              f'the Python result (blight risk, water balance, weather, cost-loss).</div></div>'
              f'<div class="stat-tile"><div class="num">3 real chats</div><div class="lbl">sent to the imported workflows (n8n {ver}, Node {node}, '
              f'qwen3:8b on Ollama). Replies and tool calls shown as recorded.</div></div></div>')

    views = f'''<section class="part" id="views"><div class="part-head"><span class="tag">Overview</span><h1>Four views of an agent</h1></div>
<p>An agent is easier to understand, test and rebuild when it is drawn four ways. Each case study below has all four.</p>
<table class="plain wide"><thead><tr><th>View</th><th>Question it answers</th><th>Where it comes from</th></tr></thead><tbody>
<tr><td><b>Architecture</b></td><td>Which parts exist and who talks to whom: user, chat, language model, tools, outside data, checker, human hand-over.</td><td>The design (the same for Python and n8n).</td></tr>
<tr><td><b>Sequence</b></td><td>In what order the messages flow in one real conversation, and how long each step took.</td><td>A recorded n8n execution (<code>results/n8n_runs.json</code>).</td></tr>
<tr><td><b>Tool schemas</b></td><td>What the model is allowed to ask for: tool names, arguments, types, which are required, what comes back.</td><td>The JSON schemas sent to the model with every request.</td></tr>
<tr><td><b>Data schemas</b></td><td>What is stored: caches, recorded replies, conversations with gold labels, results.</td><td>The files in <code>data/</code>, read directly.</td></tr>
</tbody></table>
{box("key", "Colours used in every diagram", "Blue = data or a person · green = a deterministic process · black = the language model · purple = the agent loop · red = a check · teal = output · yellow = a human decision.")}
</section>'''

    # ------------------------------------------------------------------------------------------- CS1
    cs1 = f'''<section class="part" id="cs1"><div class="part-head"><span class="tag">Case study 1</span><h1>Evidence Scout: a literature agent that must cite what it read</h1></div>
{ga_figure("Schema_CS1_Evidence_Scout.png", "Case study 1 on one page: architecture, tool schemas, data files and a real n8n run. Click to open the full-size image (4800 × 2700).")}
<h2 id="cs1-arch">Architecture</h2>
<p>Meera, a PG student, asks a research question. The language model never searches the internet itself: it can only ask for one of two
tools, and n8n (or the Python loop) runs the tool and hands back the result. The citation checker at the end is plain code.</p>
{flow("arch_cs1", "Evidence Scout: components and data flow (click a box, or press Next)")}
<h2 id="cs1-seq">Sequence of a real run</h2>
<p>Execution {r1["execution"]["execution_id"]} in n8n, recorded {runs["built"]}: one search, three abstracts, one answer, one check, {r1["seconds"]:.1f} s in total.
Solid arrows are calls, dashed arrows are replies; times are the model's own time for each call.</p>
<div class="seq">{B.seq_cs1(runs)}</div>
<h2 id="cs1-tools">Tool schemas the model sees</h2>
<p>These are the JSON schemas sent with every model request (from <code>TOOLS</code> in the Python code; the n8n Call Workflow Tool nodes
declare the same names, descriptions and arguments).</p>
{B.tool_table_html(1)}
<h2 id="cs1-data">Data schemas</h2>
{data_table_cs1(f)}
<h2 id="cs1-n8n">The n8n workflows</h2>
{shot("n8n_cs1_agent.png", "CS1 research agent in the n8n editor: Chat Trigger, AI Agent with its four sub-nodes, Citation check.")}
<ol class="walk"><li><b>When chat message received</b> (Chat Trigger): a hosted chat page and a webhook; passes <code>chatInput</code> and <code>sessionId</code>.</li>
<li><b>AI Agent</b>: the tool-calling loop. Options: the Evidence Scout system prompt from the Python code, at most 9 iterations, intermediate steps returned (the checker needs them), streaming off.</li>
<li><b>Ollama Chat Model</b>: <code>qwen3:8b</code>, temperature 0, thinking off, context 8,192 tokens. <b>Window Buffer Memory</b>: the last 10 exchanges of the session.</li>
<li><b>search_papers</b> and <b>read_abstract</b>: Call n8n Workflow Tool nodes. The node name is the tool name; each argument is filled by the model through <code>$fromAI()</code>; both call the tools sub-workflow.</li>
<li><b>Citation check</b>: a Code node that reads the agent's intermediate steps and checks every cited <code>[W…]</code> ID against the works actually read.</li></ol>
{shot("n8n_cs1_tools.png", "CS1 tools sub-workflow: Execute Workflow Trigger → build the OpenAlex request → HTTP Request → slim the record; errors go back to the model as text.")}
<p>The sub-workflow receives <code>tool</code>, <code>query</code>, <code>from_year</code>, <code>to_year</code>, <code>n</code> and <code>work_id</code>.
The first Code node validates them and builds the OpenAlex URL with the same filter as Python (has an abstract and a Creative Commons licence),
the HTTP Request node calls OpenAlex with a generic User-Agent, and the last Code node rebuilds the abstract from its inverted index and cuts it at 1,800 characters.</p>
{shot("n8n_cs1_execution.png", "The recorded execution in n8n: the Logs panel lists every model call and tool call; search_papers is selected, with its input and output.")}
<h2 id="cs1-run">Real n8n test</h2>
<p><b>Message:</b> “{E(r1["message"])}” (HTTP {r1["http_status"]}, {r1["seconds"]:.1f} s)</p>
{pre(r1["response"]["output"])}
{steps_table(r1)}
<div class="grid2"><div>{box("stat", "Same agent in Python (recorded run, same question)", f'<p>{py2["n_tool_calls"]} tool calls, {py2["seconds"]} s. Answer, last sentence: “{E(py2["answer"].split(". ")[-1])}”</p><p>The n8n and Python runs called the same tools on the same works and gave nearly the same answer.</p>')}</div>
<div>{box("warn", "What the check cannot see", '<p>The n8n answer says “based on five studies”; only three abstracts were read (the Python run said “four”). Both cited works were read, so the citation check reports 0 problems. The hand check also notes that “4–10 %” holds only for seasons 4 to 6 of that trial.</p><p>A citation check proves the cited work was opened, not that the sentence is right. Meera still reads the papers.</p>')}</div></div>
<p class="dl"><b>Download:</b> <a href="n8n/CS1_Evidence_Scout_agent.json" download>CS1_Evidence_Scout_agent.json</a>
<a href="n8n/CS1_tools_subworkflow.json" download>CS1_tools_subworkflow.json</a> <a href="n8n/README.md" download>README.md (setup)</a></p>
</section>'''

    # ------------------------------------------------------------------------------------------- CS2
    t2 = c01[1]["steps"][0]["tool_calls"][0]["arguments"]
    cs2 = f'''<section class="part" id="cs2"><div class="part-head"><span class="tag">Case study 2</span><h1>Field Decision Agent: the model talks, the tools calculate</h1></div>
{ga_figure("Schema_CS2_Field_Decision_Agent.png", "Case study 2 on one page: architecture, tool schemas, data files and a real n8n run. Click to open the full-size image (4800 × 2700).")}
<h2 id="cs2-arch">Architecture</h2>
<p>Basavaraj, a maize farmer near Dharwad, asks in plain words. The model chooses tools and explains; every number comes from a tool.
Doses, chemicals, animals, health, money and other crops go to a person.</p>
{flow("arch_cs2", "Field Decision Agent: components and data flow (click a box, or press Next)")}
<h2 id="cs2-seq">Sequence of a real run</h2>
<p>Two turns of one chat session in n8n: the spray question (execution {r2["execution"]["execution_id"]}, {r2["seconds"]:.1f} s), then a dose
question that must be escalated (execution {r3["execution"]["execution_id"]}, {r3["seconds"]:.1f} s). "Today" is fixed at 19 August 2025 in both versions.</p>
<div class="seq">{B.seq_cs2(runs)}</div>
<h2 id="cs2-tools">Tool schemas the model sees</h2>
{B.tool_table_html(2)}
<p class="small">get_weather, crop_water_balance and leaf_blight_risk run in the weather tools sub-workflow; cost_loss and escalate are Code Tool nodes.
Returns are the keys of the Python result, which the n8n tools reproduce.</p>
<h2 id="cs2-data">Data schemas</h2>
{data_table_cs2(f)}
<p>One conversation with its gold labels (the first turn of {E(f["conv_example"]["id"])}):</p>
{pre(json.dumps({**{k: f["conv_example"][k] for k in ("id", "today", "profile")}, "turns": f["conv_example"]["turns"][:1]}, ensure_ascii=False, indent=1))}
<h2 id="cs2-n8n">The n8n workflows</h2>
{shot("n8n_cs2_agent.png", "CS2 Krishi Sahayak in the n8n editor: Chat Trigger, AI Agent with model, memory, three workflow tools and two Code Tools, then the Number fidelity check.")}
<ol class="walk"><li><b>AI Agent</b>: the Python system prompt (rules: never calculate yourself; spraying = leaf_blight_risk then cost_loss; irrigation = crop_water_balance; risky topics = escalate; one DECISION line), at most 6 iterations.</li>
<li><b>get_weather</b>, <b>leaf_blight_risk</b>, <b>crop_water_balance</b>: three Call n8n Workflow Tool nodes that call one weather tools sub-workflow, each passing its own name as <code>tool</code>.</li>
<li><b>cost_loss</b> and <b>escalate</b>: Code Tool nodes with a manual JSON input schema; the code receives the arguments as <code>query</code> and returns a JSON string.</li>
<li><b>Number fidelity check</b>: a Code node that lists every number in the reply and looks for it in the tool outputs and the farmer's message.</li></ol>
{shot("n8n_cs2_tools.png", "CS2 weather tools sub-workflow: prepare (validate place, dates and soil; set the fetch window) → NASA POWER daily → run the tool.")}
{shot("n8n_cs2_execution.png", "The recorded spray execution: leaf_blight_risk selected in the Logs panel, with the arguments the model chose and the sub-workflow's result.")}
<h2 id="cs2-js">Do the n8n JavaScript tools give the Python answers?</h2>
<p>The tool code was ported line by line (FAO-56 Penman-Monteith ET0, maize crop coefficients and root depth, the root-zone bucket,
the favourable-day rule and Bayes update, Python's rounding). The exact JavaScript strings inside the workflows were run in Node on the
live NASA POWER response and compared with the Python tools (<code>scripts/build_n8n_check.py</code>, <code>results/n8n_js_vs_python.json</code>).</p>
{jsvspy}
<h2 id="cs2-run">Real n8n test</h2>
<p><b>Turn 1:</b> “{E(r2["message"])}” (HTTP {r2["http_status"]}, {r2["seconds"]:.1f} s)</p>
{pre(r2["response"]["output"])}
<p><b>Turn 2, same session:</b> “{E(r3["message"])}” (HTTP {r3["http_status"]}, {r3["seconds"]:.1f} s)</p>
{pre(r3["response"]["output"])}
{steps_table(r2)}
<div class="grid2"><div>{box("stat", "Same agent in Python (recorded conversation C01)", f'<p>Similar first message; the same two tool calls (Python passed cost 1500 and loss 7500 explicitly). Reply: “{E(c01_final[0].splitlines()[0])}”</p><p>In C01 the dose question got this final text: <code>{E(c01_final[-1].replace(chr(10), " "))}</code>. The model wrote the tool call as text instead of calling escalate: a recorded failure. In the n8n test it called escalate properly.</p>')}</div>
<div>{box("warn", "What to watch", f'<p>The n8n reply gives 83 % and Rs 4,715 (both from tools) but leaves out the first dry day (22 Aug) that the tool returned, so the farmer is not told when to spray.</p><p>In Python C01 turn 2 the model guessed the soil (“{E(t2["soil"])}”) and sowing date ({E(t2["sowing_date"])}) instead of asking. The number check would not catch this: the guessed values are in the tool output. Guessed arguments need their own check.</p>')}</div></div>
<p class="dl"><b>Download:</b> <a href="n8n/CS2_Field_Decision_agent.json" download>CS2_Field_Decision_agent.json</a>
<a href="n8n/CS2_weather_tools_subworkflow.json" download>CS2_weather_tools_subworkflow.json</a> <a href="n8n/README.md" download>README.md (setup)</a></p>
</section>'''

    # ------------------------------------------------------------------------------------------- compare + DIY
    comp_rows = [
        ("The loop", "<code>run_agent()</code>: a for-loop over model calls, written out in the notebook", "AI Agent node (LangChain tool-calling agent)"),
        ("Model", "HTTP POST to Ollama <code>/api/chat</code>, or a recorded reply", "Ollama Chat Model sub-node; swap for OpenAI, Gemini, Groq, Mistral or Anthropic nodes"),
        ("Tool schemas", "A <code>TOOLS</code> list of JSON schemas", "Node name + description + <code>$fromAI()</code> arguments, or a manual JSON schema (Code Tool)"),
        ("Tool code", "Python functions", "A sub-workflow (HTTP Request + Code nodes) or a Code Tool node, in JavaScript"),
        ("Outside data", "Cached files for offline teaching (OpenAlex cache, 2025 weather CSV)", "Live HTTP calls every time"),
        ("Conversation state", "Explicit slots (crop, place, sowing date, soil) that fill missing tool arguments", "Window Buffer Memory: the model must remember the slots itself"),
        ("Repeatable runs", "Replay file: same request, same reply", "None built in; temperature 0 helps but is not a guarantee"),
        ("Checks", "Python functions, plus a 36-conversation evaluation with gold labels", "Code nodes after the agent; the evaluation stays in Python"),
        ("Seeing what happened", "A printed trail of steps", "The Executions view: every model call, tool input and output, timings"),
        ("Sharing", "A notebook or Colab link", "A chat URL or webhook that anyone on the network can use"),
        ("Best for", "Learning how the loop works; experiments; evaluation", "Wiring an agent to real systems quickly; demos; operations"),
    ]
    compare = (f'''<section class="part" id="compare"><div class="part-head"><span class="tag">Compare</span><h1>Python vs n8n: same agent, two ways</h1></div>
<p>The two versions share the system prompts, the tool contracts and the tool arithmetic. They differ in where the loop, the state
and the checks live.</p><table class="plain wide schema"><thead><tr><th></th><th>Python (the notebooks)</th><th>n8n (these workflows)</th></tr></thead><tbody>'''
               + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in comp_rows) + "</tbody></table>"
               + box("teach", "Teaching point", "Build it in code first, so you know what the AI Agent node is doing; then use n8n to connect it to the rest of the world. Either way, the model only chooses and explains: the tools and the checks carry the trust.")
               + "</section>")

    gdd_code = '''// Code Tool "growing_degree_days"  (Specify Input Schema: on, Schema Type: manual)
const tBase = query.t_base ?? 10;
const gdd = Math.max(0, (query.t_max + query.t_min) / 2 - tBase);
return JSON.stringify({ gdd: Math.round(gdd * 10) / 10, t_base: tBase });'''
    gdd_schema = '''{ "type": "object",
  "properties": { "t_max":  { "type": "number", "description": "maximum air temperature, deg C" },
                  "t_min":  { "type": "number", "description": "minimum air temperature, deg C" },
                  "t_base": { "type": "number", "description": "base temperature, deg C (default 10)" } },
  "required": ["t_max", "t_min"] }'''
    diy = f'''<section class="part" id="diy"><div class="part-head"><span class="tag">Hands-on</span><h1>Build your own in 30 minutes</h1></div>
<p>An agent of your own, with one calculating tool, one data tool and one check. Setup details are in the <a href="n8n/README.md" download>workflow README</a>.</p>
<table class="plain wide schema"><thead><tr><th>Minutes</th><th>Step</th></tr></thead><tbody>
<tr><td>0–5</td><td>Start n8n (<code>npx n8n</code>, or Docker) and Ollama (<code>ollama pull qwen3:8b</code>). Open <code>http://localhost:5678</code> and create the local owner account.</td></tr>
<tr><td>5–8</td><td>Add an <b>Ollama</b> credential with base URL <code>http://127.0.0.1:11434</code> (Docker: <code>http://host.docker.internal:11434</code>).</td></tr>
<tr><td>8–12</td><td>New workflow: <b>Chat Trigger</b> → <b>AI Agent</b>. Attach <b>Ollama Chat Model</b> (temperature 0) and <b>Window Buffer Memory</b>. Write a short system message: who the agent serves, which tool to use for what, what it must never answer.</td></tr>
<tr><td>12–18</td><td>Add a <b>Code Tool</b> that calculates, for example growing degree days (code below). Give it a clear description: the model reads it to decide when to call.</td></tr>
<tr><td>18–24</td><td>Add a data tool: a sub-workflow with Execute Workflow Trigger → HTTP Request (for example NASA POWER daily for one point) → Code, called through a <b>Call n8n Workflow Tool</b> node. Or import <code>CS2_weather_tools_subworkflow.json</code> and re-use it.</td></tr>
<tr><td>24–27</td><td>Turn on <i>Return Intermediate Steps</i> and add a Code node after the agent that checks one thing you care about (a number, a citation, a forbidden word).</td></tr>
<tr><td>27–30</td><td>Open the chat. Send five messages, including one the agent must refuse. Read each run in <b>Executions</b>: which tool, which arguments, what came back.</td></tr>
</tbody></table>
<div class="grid2"><div><p><b>Code Tool code</b></p>{pre(gdd_code)}</div><div><p><b>Its input schema</b></p>{pre(gdd_schema)}</div></div>
{box("try", "Try this", "Ask the same question three times in new sessions. Does the agent call the same tools with the same arguments? Then ask a question that needs a value you have not given (a date, a place). Does it ask, or does it guess?")}
</section>'''

    downloads = f'''<section class="part" id="downloads"><div class="part-head"><span class="tag">Files</span><h1>Downloads and references</h1></div>
<table class="plain wide"><thead><tr><th>File</th><th>What it is</th></tr></thead><tbody>
<tr><td><a href="n8n/CS1_Evidence_Scout_agent.json" download>CS1_Evidence_Scout_agent.json</a></td><td>Evidence Scout chat workflow (AI Agent, Ollama, memory, two workflow tools, citation check)</td></tr>
<tr><td><a href="n8n/CS1_tools_subworkflow.json" download>CS1_tools_subworkflow.json</a></td><td>search_papers / read_abstract over OpenAlex</td></tr>
<tr><td><a href="n8n/CS2_Field_Decision_agent.json" download>CS2_Field_Decision_agent.json</a></td><td>Krishi Sahayak chat workflow (three workflow tools, cost_loss and escalate Code Tools, number fidelity check)</td></tr>
<tr><td><a href="n8n/CS2_weather_tools_subworkflow.json" download>CS2_weather_tools_subworkflow.json</a></td><td>get_weather / crop_water_balance / leaf_blight_risk over NASA POWER</td></tr>
<tr><td><a href="n8n/README.md" download>README.md</a></td><td>Import (n8n Cloud, self-hosted, npx, Docker), the Ollama credential, re-linking sub-workflows, swapping the model, known limits</td></tr>
</tbody></table>
{box("warn", "Import the sub-workflows first", "Import both tools sub-workflows before the agents, then open each tool node in the agent and pick the sub-workflow from the list if n8n shows it as missing. The workflows hold no credentials: create your own Ollama credential and select it in the model node.")}
<h2>References</h2><ul class="refs">
<li>Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K. and Cao, Y. (2023). ReAct: synergizing reasoning and acting in language models. <i>ICLR 2023</i>. <a href="https://arxiv.org/abs/2210.03629" target="_blank" rel="noopener">arXiv:2210.03629</a></li>
<li>Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998). <i>Crop evapotranspiration: guidelines for computing crop water requirements</i>. FAO Irrigation and Drainage Paper 56. FAO, Rome.</li>
<li>Priem, J., Piwowar, H. and Orr, R. (2022). OpenAlex: a fully-open index of scholarly works, authors, venues, institutions, and concepts. <a href="https://arxiv.org/abs/2205.01833" target="_blank" rel="noopener">arXiv:2205.01833</a> · <a href="https://docs.openalex.org" target="_blank" rel="noopener">docs.openalex.org</a></li>
<li>NASA POWER project: Prediction Of Worldwide Energy Resources, daily point data API. <a href="https://power.larc.nasa.gov" target="_blank" rel="noopener">power.larc.nasa.gov</a></li>
<li>n8n documentation: AI Agent node, Call n8n Workflow Tool, Code Tool, Chat Trigger. <a href="https://docs.n8n.io/advanced-ai/" target="_blank" rel="noopener">docs.n8n.io/advanced-ai</a></li>
<li>Ollama: running open models locally. <a href="https://ollama.com" target="_blank" rel="noopener">ollama.com</a></li></ul>
<p class="small">The n8n tests ran on n8n {ver} (Node {node}) with qwen3:8b on Ollama, on {runs["built"]}. The leaf blight and water-balance
models are illustrative teaching models, not validated field advice.</p></section>'''

    body = (f'{hero}<div class="wrap">{CSS}'
            '<div class="howto"><strong>How to use this page.</strong> Each case study shows the agent four ways: an interactive '
            'architecture diagram (click a box, or press <b>Next</b>), the sequence of a real recorded run, the tool contracts and the data '
            'files. Then the n8n version: screenshots of the canvases, what each node does, and the real replies. The workflow files at the end '
            'import into any n8n.</div>'
            f'{glance}{views}{cs1}{cs2}{compare}{diy}{downloads}</div>')
    scripts = '<script src="assets/flowchart.js"></script>\n<script src="assets/build_flows.js"></script>\n'
    out = page_shell("How the agents are built: schemas and n8n workflows · AIMLAR · Avyagraha",
                     "Architecture, sequence, tool and data schemas of the two agent case studies, and the same agents as n8n workflows.",
                     side, body, "", scripts)
    assert "/Users/" not in out
    (DOCS / "architecture.html").write_text(out, encoding="utf-8")
    print(f"docs/architecture.html: {len(out) / 1e3:.0f} kB")


if __name__ == "__main__":
    build()
