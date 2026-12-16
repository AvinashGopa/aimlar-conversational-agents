"""Landing page docs/index.html (built by: python common/sitebuild.py hub)."""
import html
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
import shared as S  # noqa: E402
from sitebuild import COLAB, DOCS, PARTNER_LOGOS, ga_figure, page_shell  # noqa: E402

PAGES = [
    ("s1", "foundations.html", "Notes", "How conversational agents and decision support work",
     "Notes and explanations from first principles: chatbot vs agent, how a language model writes, tools and function calling, "
     "the reason–act–observe loop, memory and dialogue state, grounding with retrieval, guardrails and escalation, decision theory "
     "(expected cost, Bayesian updating, the cost–loss rule, value of information) and how to evaluate an agent. You build an agent "
     "from scratch in your browser, then swap in a real language model."),
    ("s2", "research-agent.html", "Case study 1", "Evidence Scout: a research agent that cites only what it has read",
     "A PG student needs the evidence on an agronomy question. A plain chatbot answers fluently with references, some of which may "
     "not exist. The Evidence Scout agent searches open-access literature, reads the abstracts, answers with citations and has every "
     "citation checked. Both are tested on the same research questions with two open models."),
    ("s3", "decision-agent.html", "Case study 2", "Field Decision Agent: should Basavaraj spray, and should he irrigate?",
     "A conversational decision-support agent for a maize farmer near Dharwad, built on real NASA POWER weather, a crop water balance, "
     "a Bayesian leaf-blight risk model and the cost–loss rule. The language model only talks and chooses tools; every number comes "
     "from a tool. Tested on scripted conversations and a season backtest, including the questions it must hand over to a human."),
    ("build", "architecture.html", "How it is built", "Schemas and n8n workflows of both agents",
     "The blueprint of each agent: its architecture, the message flow of a real run, the JSON schema of every tool and the data records. "
     "Then the same two agents rebuilt as visual n8n automation workflows (AI Agent node, local Ollama model, tool sub-workflows and "
     "an automatic check after every answer), tested end to end, with the workflow files to import into your own n8n."),
]

PLAN = [
    ("11:30–11:40", "Opening", "Two people, two questions: Basavaraj's leaf spots and Meera's literature review", "#story"),
    ("11:40–12:10", "Notes · How agents work", "Language model, tools, the agent loop, memory, grounding, guardrails, decision theory; an agent built live in the browser", "foundations.html"),
    ("12:10–12:30", "Case study 1 · Evidence Scout", "Closed-book chatbot vs a tool-using research agent: which references are real, which claims are supported", "research-agent.html"),
    ("12:30–12:50", "Case study 2 · Field Decision Agent", "A multi-turn farm conversation, the tools behind every number, the backtest, and when to hand over to a human", "decision-agent.html"),
    ("12:50–12:55", "How it is built", "The schema of each agent and the same agents as visual n8n workflows", "architecture.html"),
    ("12:55–13:00", "Quiz and take-home", "Simple-to-medium questions with explanations; what to build next in your own institute", "quiz.html"),
]

GAS = [
    ("Agents_DSS_Roadmap.png", "Course roadmap: from a chatbot to a trustworthy agent and a decision-support system, the parts of an agent, and the checks before it is used."),
    ("GA_Notes_How_Agents_Work.png", "Notes · How an agent works: the language model, tools, the loop, memory, grounding, guardrails and the decision rule."),
    ("GA_CS1_Evidence_Scout.png", "Case study 1 · Evidence Scout: closed-book answers vs a tool-using research agent, checked citation by citation."),
    ("GA_CS2_Field_Decision_Agent.png", "Case study 2 · Field Decision Agent: weather, water balance, leaf-blight risk and the cost–loss rule behind a farm conversation."),
    ("Schema_CS1_Evidence_Scout.png", "Schema · Case study 1: the components of the Evidence Scout agent and how a question flows through them."),
    ("Schema_CS2_Field_Decision_Agent.png", "Schema · Case study 2: the components of the Field Decision Agent and how a conversation flows through them."),
]


def build():
    cards, rows = [], []
    for key, page, kicker, title, desc in PAGES:
        try:
            nbs = importlib.import_module(f"{key}_content").NOTEBOOKS
        except Exception:
            nbs = {}
        cards.append(f'''<div class="card"><div class="kicker" style="color:#C0632B">{kicker}</div><h3>{html.escape(title)}</h3>
<p>{desc}</p><p style="flex:0"><a class="btn" href="{page}">Open →</a></p>
<p style="flex:0;font-size:13px">{f"{len(nbs)} notebook{'s' if len(nbs) != 1 else ''} · Open in Colab" if nbs else "schemas · n8n workflow files"}</p></div>''')
        for k, s in nbs.items():
            rows.append(f'<tr><td>{kicker}</td><td>{html.escape(s["title"])}</td>'
                        f'<td><a href="{COLAB}{s["file"]}_STUDENT.ipynb" target="_blank" rel="noopener">participant</a> · '
                        f'<a href="{COLAB}{s["file"]}_INSTRUCTOR.ipynb" target="_blank" rel="noopener">with solutions</a></td></tr>')
    nq = 0
    for key in ("s1", "s2", "s3"):
        f = ROOT / "results" / f"{key}_quiz.json"
        nq += len(json.loads(f.read_text())) if f.exists() else 0
    cards.append(f'''<div class="card"><div class="kicker" style="color:#C0632B">Close</div><h3>Quiz</h3>
<p>{nq} simple-to-medium multiple-choice questions on the notes and both case studies.
Each answer is marked at once and explained.</p><p style="flex:0"><a class="btn" href="quiz.html">Take the quiz →</a></p>
<p style="flex:0;font-size:13px">nothing is sent anywhere</p></div>''')
    plan = "".join(
        f'<tr><td style="white-space:nowrap"><b>{t}</b></td><td>{p}</td><td>{f"<a href={chr(34)}{link}{chr(34)}>{html.escape(d)}</a>" if link else d}</td></tr>'
        for t, p, d, link in PLAN)
    gas = [g for g in GAS if (DOCS / "assets" / "ga" / g[0]).exists()]
    ga_html = ""
    if gas:
        first, rest = gas[0], gas[1:]
        ga_html = (f'<section class="part" id="ga"><div class="part-head"><span class="tag">Graphics</span><h1>Graphical abstracts</h1></div>'
                   '<p>The whole session on one page, then one graphical abstract per part. Every number in them comes from the executed notebooks. '
                   'Click an image for the full-size PNG (4800 × 2700, 16:9, ready for slides or print).</p>'
                   + ga_figure(*first) + '<div class="ga-grid">' + "".join(ga_figure(*g, "ga-s") for g in rest) + "</div></section>")
    side = (f'<nav id="side"><a class="brand" href="index.html"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha">'
            f'<b>Agents &amp; Decision Support<br><span>AIMLAR · 17 Dec 2026</span></b></a>'
            '<a class="nbh" href="#top">Overview</a><a href="#story">The two stories</a><a href="#paths">Three ways in</a>'
            '<a href="#plan">The session plan</a><a href="#pages">Pages and quiz</a>' + ('<a href="#ga">Graphical abstracts</a>' if gas else "")
            + '<a href="#colab">All notebooks in Colab</a><a href="#models">Running the agents</a><a href="#how">How the pages work</a>'
            '<a href="#data">About the data</a><a href="#about">About Avyagraha</a><div class="grp">Pages</div>'
            + "".join(f'<a href="{p}">{k} · {html.escape(t.split(":")[0])}</a>' for _, p, k, t, _ in PAGES)
            + '<a href="quiz.html">📝 Quiz</a>'
            f'<div class="grp">More</div><a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></nav>')
    body = f'''<header class="hero" id="top"><div class="wrap">
 <div class="hero-top"><a href="{S.SITE}" target="_blank" rel="noopener"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha" class="hero-logo"></a>
 <div><div class="kicker">{S.PROGRAMME}</div>
 <h1>{html.escape(S.TOPIC)}</h1></div>{PARTNER_LOGOS}</div>
 <p class="lead">Everyone has now chatted with an AI. Far fewer have asked what happens when that AI is allowed to <i>do</i> things: search the
 literature, fetch the weather, run a crop model, and then advise a farmer or a scientist. This session opens the box. It explains how a
 conversational agent is built, how it turns a conversation into a decision, and how to test whether it can be trusted, through two case
 studies built for agricultural research, with real data, real open models, notebooks in Google Colab and a quiz.</p>
 <div class="person">{S.AUTHOR}<small>{S.ROLE}, {S.FIRM} · <a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></small></div>
 <div class="cta"><a class="btn" href="foundations.html">Notes · How agents work</a><a class="btn" href="research-agent.html">Case study 1 · Evidence Scout</a>
 <a class="btn" href="decision-agent.html">Case study 2 · Field Decision Agent</a><a class="btn ghost" href="quiz.html">📝 Quiz</a></div>
</div></header>
<div class="wrap">
<section class="part" id="story"><div class="part-head"><span class="tag">Story</span><h1>Two people, two questions</h1></div>
<div class="grid2">
<div class="box bio"><div class="box-title">Basavaraj, a maize farmer near Dharwad</div>
19 August 2025, six in the morning. A week of drizzle has just ended and there are long brown, cigar-shaped spots on the lower leaves of his
maize. He sends a message: <i>"Long brown spots on my maize leaves after a week of rain. Should I spray?"</i> A good answer needs the
weather of the last week, the disease that fits the symptoms, how likely it is to spread, what a spray costs and what the crop is worth,
and the honesty to say "ask the expert" when the question goes beyond what the assistant knows. <a href="decision-agent.html">Case study 2</a>
builds that agent.</div>
<div class="box bio"><div class="box-title">Meera, a PG student at UAS</div>
Her advisor wants a short evidence summary by Friday: <i>"Does biochar increase rice yield, and by how much?"</i> A chatbot gives her a
confident paragraph with five references in seconds. Are those papers real? Do they say what the paragraph claims? A good research
assistant searches the literature, reads what it cites, and lets her check every sentence. <a href="research-agent.html">Case study 1</a>
builds that agent and tests it against the chatbot.</div></div>
<div class="box key"><div class="box-title">The thread that runs through the session</div>
In both stories the language model is the <b>interface</b>, not the source of truth. It understands the question, chooses the right
tools, and explains the result in plain words. The facts come from tools (a literature database, a weather service, a crop model), and the
decision comes from decision theory (probabilities, costs and losses). The <a href="foundations.html">notes</a> explain each part; the
case studies build them and measure where they fail.</div></section>
<section class="part" id="paths"><div class="part-head"><span class="tag">Start</span><h1>Three ways in</h1></div>
<p>The same ideas are offered three ways. Pick the one that suits you; you can switch at any time.</p>
<table class="plain wide"><thead><tr><th>If you are…</th><th>Start with</th><th>Then</th></tr></thead><tbody>
<tr><td><b>New to the subject</b>: you want the idea, not the code</td><td>The two stories above, then the plain-language parts of the <a href="foundations.html">notes</a></td><td>The opening story and the verdict of each case study, and the interpretation boxes after each result</td></tr>
<tr><td><b>Technical</b>: statistics, programming or modelling background</td><td>The maths and JSON parts of the <a href="foundations.html">notes</a> and the agent you build in the browser</td><td>The two Colab notebooks: run the agents on a local open model, change the tools, and repeat the evaluation</td></tr>
<tr><td><b>Visual</b>: you understand best by seeing and playing</td><td>The interactive flowcharts and the agent-loop animator in the <a href="foundations.html">notes</a></td><td>The step-by-step replays of real agent runs in each case study, the explorers, and the graphical abstracts below</td></tr>
</tbody></table></section>
<section class="part" id="plan"><div class="part-head"><span class="tag">Plan</span><h1>The session plan · Thursday 17 December 2026</h1></div>
<table class="plain wide"><thead><tr><th>Time</th><th>Part</th><th>Contents</th></tr></thead><tbody>{plan}</tbody></table>
<p class="small">The live session shows the ideas and the results; each page goes much further and is meant to be worked through afterwards.</p></section>
<section class="part" id="pages"><div class="part-head"><span class="tag">Pages</span><h1>Pages and quiz</h1></div>
<div class="cards">{"".join(cards)}</div></section>
{ga_html}
<section class="part" id="colab"><div class="part-head"><span class="tag">Colab</span><h1>All notebooks in Google Colab</h1></div>
<table class="plain wide"><thead><tr><th>Part</th><th>Notebook</th><th>Open in Colab</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p>The participant copy has the exercises blank; the copy with solutions has them filled in and every output saved, so it can be read
without running anything. The notebooks read their data from this course's GitHub repository, so nothing needs uploading.</p></section>
<section class="part" id="models"><div class="part-head"><span class="tag">Models</span><h1>Running the agents: which language model?</h1></div>
<p>The agents were built and tested with two <b>open</b> language models running on an ordinary laptop through
<a href="https://ollama.com" target="_blank" rel="noopener">Ollama</a>: <b>Qwen3 8B</b> (the main agent model) and <b>Llama 3.2 3B</b>
(a small model, for comparison). Nothing was sent to a commercial AI service. Every notebook that calls a model tries, in order:</p>
<ol><li><b>Ollama</b> on the same machine (on your laptop, or inside Colab: the notebook has a cell that installs it; choose a T4 GPU runtime for speed);</li>
<li>any <b>OpenAI-compatible service</b> you have a key for (set <code>AGENT_BASE_URL</code>, <code>AGENT_API_KEY</code> and <code>AGENT_MODEL</code> in Colab Secrets);</li>
<li>otherwise it <b>replays</b> the model replies recorded when this course was built, and says so, so "Run all" always finishes.</li></ol>
<div class="box warn"><div class="box-title">Read this before using any agent in the field</div>
These are teaching systems. The advisory knowledge base is paraphrased and illustrative, the costs are examples, and the decision rules are
evaluated inside their own assumptions, not against field trials. Before any advice reaches a farmer it must be checked against the
university Package of Practices and an extension scientist.</div></section>
<section class="part" id="how"><div class="part-head"><span class="tag">Guide</span><h1>How the pages work</h1></div>
<div class="grid3">
<div class="box key"><div class="box-title">Theory with flowcharts</div>Each idea is explained in plain words, then with its formula or JSON, then with an interactive flowchart: click a box to read about it, or press Next ▶ / Play to walk through it step by step.</div>
<div class="box stat"><div class="box-title">Run code in the browser</div>Press ▶ on a code cell and Python runs inside your browser through Pyodide. Edit the code and run it again. Cells that call a language model or the internet are marked <i>Runs in Colab or Jupyter</i>; their saved output is shown.</div>
<div class="box try"><div class="box-title">Replay a real agent</div>Each case study replays a recorded agent run step by step: the message, the tool the model chose, the exact JSON it sent, what the tool returned, and the final answer.</div>
</div></section>
<section class="part" id="data"><div class="part-head"><span class="tag">Data</span><h1>About the data</h1></div>
<table class="plain wide"><thead><tr><th>Data</th><th>What it is</th><th>Used in</th></tr></thead><tbody>
<tr><td><b>Daily weather</b></td><td>NASA POWER daily data (temperature, humidity, rainfall, wind, solar radiation) for Dharwad and other Karnataka locations, 2025. Public domain.</td><td>Notes, case study 2</td></tr>
<tr><td><b>Research papers</b></td><td>Titles, abstracts and metadata retrieved from the OpenAlex catalogue of scholarly works (CC0 metadata). Abstracts are kept only for open-access works published under a Creative Commons licence; each record keeps its DOI and licence.</td><td>Case study 1</td></tr>
<tr><td><b>Farmer conversations and research questions</b></td><td><b>Written for teaching</b> (synthetic), with the expected tools and decisions marked, so the agents can be scored. No real farmer's message is included.</td><td>Notes, case studies</td></tr>
<tr><td><b>Advisory knowledge base</b></td><td>55 short advisory passages, paraphrased and illustrative, written for teaching; to be verified against the university Package of Practices before any field use.</td><td>Notes, case study 2</td></tr>
<tr><td><b>Language models</b></td><td>Qwen3 8B and Llama 3.2 3B (open weights, run locally through Ollama, under their own licences); BAAI bge-base-en-v1.5 for text embeddings.</td><td>Notes, case studies</td></tr>
</tbody></table></section>
<section class="part" id="about"><div class="part-head"><span class="tag">Avyagraha</span><h1>About Avyagraha</h1></div>
<div class="grid2"><div>
<p><strong>{S.FIRM}</strong> builds data-driven solutions for agriculture and research: AI/ML models, statistical analysis,
dashboards, decision-support systems and AI assistants, and runs hands-on training programmes for universities and research institutes.</p>
<p><a class="btn" href="{S.SITE}" target="_blank" rel="noopener">Visit www.aviqlabs.com</a></p></div>
<div class="box key"><div class="box-title">Contact</div><strong>{S.AUTHOR}</strong><br>{S.ROLE}<br>{S.FIRM}<br>
🌐 <a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a><br>✉ avinashstat@aviqlabs.com</div></div>
</section>
</div>'''
    out = page_shell("AI Conversational Agents and Intelligent Decision Support for Agricultural Research · AIMLAR · Avyagraha",
                     "AI conversational agents and intelligent decision support systems for agricultural research: notes, two case studies with real open models and data, Colab notebooks and a quiz.",
                     side, body)
    (DOCS / "index.html").write_text(out, encoding="utf-8")
    print(f"docs/index.html written ({len(gas)} graphical abstracts, {len(rows)} notebooks)")
