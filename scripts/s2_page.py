"""Case study 1 (s2) · Evidence Scout: page configuration (theory, plan, Part C explorers, references).

Numbers come from results/s2_nb1_keys.json (common/nbbuild.py s2). Importing this module refreshes docs/assets/s2_data.js
(scripts/s2_export.py) from the recorded experiment.
"""
from s2_export import export

KEYS1, _ = export()


def k(name):
    return KEYS1.get(name, "…")


def F(name, caption):
    return f'<div class="flow-widget" data-flow="{name}" data-caption="{caption}"></div>'


META = {"ho": "s2", "label": "Case study 1", "id": "s2", "title": "Evidence Scout: a research agent that cites only what it has read",
        "short": "Evidence Scout", "page": "research-agent.html",
        "lead": "Meera, a PG student at UAS, needs evidence for her literature review. A chatbot answering from memory writes fluent text with "
                "references, many of which do not exist. Evidence Scout is a small tool-using agent that searches OpenAlex, reads open-access "
                "abstracts and may cite only what it has read. We test both on 8 agricultural research questions with two local models, "
                "look up every reference, and check every citation and every cited sentence."}

THEORY_TOC = [("t-problem", "A1 · Invented references"), ("t-tools", "A2 · Tools on OpenAlex"),
              ("t-loop", "A3 · The agent loop"), ("t-check", "A4 · Checking an agent"), ("t-results", "A5 · Results and lessons")]

STYLE = '''<style>
.s2 table.plain td,.s2 table.plain th{vertical-align:top}
.s2 .methods-wrap{overflow-x:auto}
.s2 table.methods{font-size:13.5px}
.s2 table.methods td:first-child{font-weight:600;white-space:nowrap}
.s2 .formula small{display:block;color:#5D6D75;font-size:12.5px;margin-top:3px}
.s2 pre.json{background:#f6f8f9;border:1px solid #dfe5e8;padding:8px 10px;font-size:12.5px;overflow-x:auto;white-space:pre}
.s2 .ex-row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:14px;margin:8px 0}
.s2 .ex-row select{font-size:13.5px;padding:3px 6px;max-width:100%}
.s2 .ex-row button{font-size:13.5px;padding:3px 10px;border:1px solid #b9c4c9;background:#fff;cursor:pointer}
.s2 #c1-log{max-height:620px;overflow-y:auto;border:1px solid #dfe5e8;padding:8px;background:#fff}
.s2 .s2-ev{border-left:3px solid #c9d2d6;padding:6px 10px;margin:6px 0;font-size:14px;line-height:1.5;background:#fff}
.s2 .s2-user{border-left-color:#1F5C8B}
.s2 .s2-model{border-left-color:#0F1D26}
.s2 .s2-tool{border-left-color:#5B8C1A}
.s2 .s2-answer{border-left-color:#1F7A6E}
.s2 .s2-check{border-left-color:#6A4C93}
.s2 .s2-system{border-left-color:#8a979e;color:#3d4a50}
.s2 .s2-now{outline:2px solid #C6E84B}
.s2 .s2-lbl{font-size:12px;font-weight:700;color:#5D6D75;text-transform:uppercase;letter-spacing:.03em;margin-bottom:3px}
.s2 .s2-pre{background:#f6f8f9;border:1px solid #dfe5e8;padding:6px 8px;font-size:12.5px;white-space:pre-wrap;margin:2px 0}
.s2 .s2-small{font-size:12.5px}
.s2 .s2-abs{font-size:13px;color:#3d4a50}
.s2 .s2-ans{border:1px solid #dfe5e8;padding:8px 10px;margin:4px 0 10px;font-size:14px;line-height:1.55;background:#fff}
.s2 .s2-cite{display:inline-block;padding:0 4px;border:1px solid;font-size:12.5px;font-weight:600}
.s2 .s2-read{color:#1F7A6E;border-color:#1F7A6E;background:#E7F4F1}
.s2 .s2-seen{color:#8a6400;border-color:#D4A017;background:#FFF4D6}
.s2 .s2-never{color:#B03A2E;border-color:#B03A2E;background:#FBE9E4}
.s2 .s2-nocite{color:#5D6D75;border-color:#8a979e;background:#f2f4f5}
.s2 .s2-bad{color:#B03A2E;font-weight:600}
.s2 .legend-row{font-size:12.5px;color:#5D6D75;margin:4px 0 8px}
</style>'''


def methods_table(rows):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td><td>{f}</td></tr>" for a, b, c, d, e, f in rows)
    return ('<div class="methods-wrap"><table class="plain wide methods"><thead><tr><th>Method</th><th>In plain words</th><th>Key formula or schema</th>'
            f'<th>Main settings</th><th>Use it when</th><th>Common mistake</th></tr></thead><tbody>{body}</tbody></table></div>')


SCHEMA = '''{"type": "function", "function": {
  "name": "search_papers",
  "description": "Search OpenAlex for open-access research papers (Creative Commons licence) ...",
  "parameters": {"type": "object", "properties": {
      "query":     {"type": "string"},
      "from_year": {"type": "integer"},
      "to_year":   {"type": "integer"},
      "n":         {"type": "integer", "description": "1-8"}},
    "required": ["query"]}}}'''

CALL = '''{"role": "assistant", "content": "",
 "tool_calls": [{"function": {"name": "search_papers",
                              "arguments": {"query": "biochar rice yield", "n": 5}}}]}

{"role": "tool", "tool_name": "search_papers",
 "content": "[{\\"id\\": \\"W2039455543\\", \\"title\\": \\"Soil fertility and upland rice yield ...\\", ...}]"}'''

THEORY = STYLE + f'''
<div class="s2">
<section id="t-problem">
<h2>A1 · The problem: references that look real</h2>
<p><b>The story.</b> Meera has two weeks to draft the literature review of her thesis on biochar and rice. She asks a chatbot: <i>"Does biochar
increase rice yield, and by how much? Give references."</i> In ten seconds she has a confident paragraph ("increases of 5 % to 30 %") and
three references with authors, journals and DOIs. They look exactly like the ones in her supervisor's papers.</p>
<p><b>The plain idea.</b> A language model writes the most plausible next words. It has no list of papers to look in. When asked for a
reference it writes something that <i>looks like</i> a reference: a common surname, a journal that publishes on the topic, a recent year,
a well-formed DOI. Sometimes this matches a real paper it saw often in training; often it does not. Nothing in the text tells you which.</p>
<div class="grid2">
<div class="box stat"><div class="box-title">What we measured (closed-book, 8 questions, 2 models)</div>The models wrote <b>{k("n_refs_closed")}</b>
references. Looked up in Crossref and OpenAlex, <b>{k("n_notfound_closed")} ({k("pct_notfound_closed_all")} %)</b> were not found at all;
{k("n_wrong_closed")} are real papers cited with a wrong detail ({k("wrong_examples")}); <b>{k("n_exist_closed")}</b> were real with every detail correct.</div>
<div class="box warn"><div class="box-title">Common mistake</div>"The DOI is there, so the paper is real." An invented reference often carries a
well-formed DOI of a real journal; it simply resolves to a different paper, or to nothing. Always open the DOI and compare the title.</div>
</div>
<p>Larger, newer chatbots invent fewer references than the small local models used here, but published audits of general chatbots still
found many fabricated or garbled citations (for example Walters &amp; Wilder 2023). The cure is not a bigger model: it is to make every
citation <b>checkable</b>.</p>
</section>

<section id="t-tools">
<h2>A2 · Tools: giving the model a library card</h2>
<p><b>The plain idea.</b> A <i>tool</i> is an ordinary function (here: search a database, read an abstract) that the model may ask our program
to run. The model sees only a short description and a JSON schema of each tool. It replies with a structured request; the program runs
it and sends back the result. The model never touches the internet itself (Schick et al. 2023 showed models learning to call such tools).</p>
<div class="grid2">
<div><pre class="json">{SCHEMA}</pre><p class="small">The tool schema the model sees (shortened). Its quality decides how well the tool is used.</p></div>
<div><pre class="json">{CALL}</pre><p class="small">A native tool call (Ollama <code>/api/chat</code>) and the tool message our program sends back.</p></div>
</div>
<table class="plain wide"><thead><tr><th>Tool</th><th>What it does</th><th>Why this design</th></tr></thead><tbody>
<tr><td><code>search_papers(query, from_year, to_year, n)</code></td><td>OpenAlex works search, filtered to works with an abstract whose best open-access
copy carries a Creative Commons licence; returns id, title, year, DOI, venue, citation count, licence (no abstract).</td>
<td>Titles only, so the agent must decide what to read. The CC filter lets us cache and republish the abstracts. <code>n</code> is capped at 8 to keep
the context small.</td></tr>
<tr><td><code>read_abstract(work_id)</code></td><td>Rebuilds the abstract from OpenAlex's inverted index (word → positions), cut at 1,800 characters.</td>
<td>Reading is a separate, logged act: the program knows exactly what the agent read, which makes the citation check possible.</td></tr>
</tbody></table>
<div class="formula">abstract = words sorted by position, from &#123;"Biochar": [0], "increased": [1, 9], "rice": [2], …&#125;
<small>OpenAlex stores abstracts as an inverted index for copyright reasons; rebuilding it is three lines of Python (Notebook section 3).</small></div>
<div class="grid2">
<div class="box key"><div class="box-title">Privacy and politeness</div>The tools send a generic User-Agent and <b>no e-mail</b>. OpenAlex now gives each IP
address a small free daily budget (single-record lookups are free, searches cost a little); every response used in this course is cached in
<code>s2_openalex_cache.json</code> ({k("n_cache_searches")} searches, {k("n_cache_works")} works), so the notebook reruns offline.</div>
<div class="box warn"><div class="box-title">Common mistake</div>Forgetting the filter's bias. Only open-access, CC-licensed works with an abstract are
searchable here: much of the literature, and many Indian journals, are invisible to this agent. "No paper found" means "none in this slice".</div>
</div>
</section>

<section id="t-loop">
<h2>A3 · The agent loop: reason, act, observe</h2>
<p><b>The plain idea.</b> An agent is a loop around the model. At each step the model reads the whole conversation and either asks for a tool or
answers. The program runs the tool, appends the result and asks again. This is the <b>ReAct</b> pattern (Yao et al. 2023). Because the
evidence is retrieved and put into the context before the answer is written, it is also a form of retrieval-augmented generation (Lewis et
al. 2020), with the model choosing what to retrieve.</p>
{F("s2_agent_loop", "Evidence Scout: the agent loop (reason, act, observe)")}
{methods_table([
    ("System prompt", "Standing rules the model sees first: search, read at least 3 abstracts, cite only what was read as [W…], quote numbers only from abstracts.",
     "messages = [system, user, assistant, tool, …]", "wording of the rules, answer length (≤ 200 words)", "Always; it is the agent's job description.",
     "Believing the rules are obeyed: the 3 B model cited works it never read."),
    ("Native tool calls", "The model replies with a structured tool_calls field, not free text.",
     "{\"name\": …, \"arguments\": {…}} validated against the JSON schema", "tool descriptions, argument types and limits", "Any model and server that support it (Ollama, OpenAI-style APIs).",
     "Not handling bad arguments: llama3.2:3b sent \"null\" and \"5\" as strings."),
    ("Step limit", "Stop after a fixed number of model calls, then force an answer from what was read.",
     "for step in 1..8: …; step 9 without tools", "max_steps = 8", "Always: loops can run and cost forever.", "No limit, or a silent stop with no answer."),
    ("Seen / read log", "The program records which IDs appeared in search results and which abstracts were returned.",
     "seen ⊇ read; cited ⊆ read is the rule", "none", "Whenever answers must be audited.", "Trusting the model's own account of what it read."),
])}
<div class="box stat"><div class="box-title">Effort (8 questions)</div>qwen3:8b used on average <b>{k("calls_qwen")}</b> tool calls and <b>{k("sec_qwen")} s</b> of model time per
question; llama3.2:3b <b>{k("calls_llama")}</b> calls and <b>{k("sec_llama")} s</b>. The smaller model is faster mainly because it does less: it often answers
after a single search.</div>
</section>

<section id="t-check">
<h2>A4 · Checking an agent: existence, reading, support</h2>
<p><b>The plain idea.</b> Three different questions, three different checks. <b>Does the cited paper exist?</b> (look it up). <b>Did the agent read
it?</b> (compare with its own log; no model needed). <b>Does the paper say what the sentence claims?</b> (a judge, checked by a person).</p>
{F("s2_checker", "Checking an answer: citations first, then claims")}
{methods_table([
    ("Reference lookup", "Search Crossref by title and look up the DOI in Crossref and OpenAlex; compare the details.",
     "same title if word-level sim ≥ 0.9; then year ±1, first author, DOI, journal (2+ wrong = another work)", "similarity threshold (0.9), year tolerance (±1), records per search (5)",
     "Any reference a model wrote from memory.", "Calling a reference real because its journal or DOI prefix is real."),
    ("Citation checker", "Every cited [W…] ID is compared with the agent's read and seen lists.",
     "status = read | seen, NOT read | never retrieved", "the ID pattern (regex W\\\\d+)", "Every agent answer, automatically.",
     "Accepting author-year citations an agent cannot link to a record."),
    ("LLM judge", "A model reads a sentence and the abstract(s) it cites and labels the support.",
     "label ∈ {SUPPORTED, PARTIAL, NOT_SUPPORTED} (JSON output)", "judge model (qwen3:8b), label definitions, temperature 0",
     "Screening many sentences quickly.", "Treating the judge as ground truth; a judge can be lenient towards its own family (Zheng et al. 2023)."),
    ("Hand spot-check", "A person labels a sample of sentences by reading the abstract, and the agreement is reported.",
     "agreement = matching labels / sample size", "sample size, who labels", "Before quoting any judge-based number.",
     "Checking only the sentences the judge flagged."),
])}
{F("s2_verify", "Is a reference real? Looking it up")}
<div class="grid2">
<div class="formula">title similarity = 2·M / (|a| + |b|)
<small>|a|, |b| = number of words in the two normalised titles; M = words matched in order (Python <code>difflib.SequenceMatcher</code> on word lists);
1 = identical. A title contained in the other with at least 60 % of its words (a subtitle left out) counts as 1. Threshold 0.9: a looser
character-level rule matched "Push-pull technology for sustainable maize production…" to "Seed technology for sustainable maize production…".</small></div>
<div class="box teach"><div class="box-title">The judge, checked</div>On {k("hand_n")} sentences labelled by reading the abstract, the judge agreed
{k("hand_agree")} times. The hand labels were made by the AI assistant that built the course, not by a human expert; the presenter should confirm them.</div>
</div>
</section>

<section id="t-results">
<h2>A5 · Results and lessons</h2>
<table class="plain wide"><thead><tr><th>Measure</th><th>qwen3:8b</th><th>llama3.2:3b</th></tr></thead><tbody>
<tr><td>(A) closed-book references not found at all</td><td>{k("pct_nf_qwen")} %</td><td>{k("pct_nf_llama")} %</td></tr>
<tr><td>(A) closed-book references real with every detail correct</td><td>{k("pct_exist_closed_qwen")} %</td><td>{k("pct_exist_closed_llama")} %</td></tr>
<tr><td>(B) agent citations that are real records</td><td colspan="2">all {k("n_cited_agent")} ({k("n_invented_agent")} invented IDs): they come from the tool</td></tr>
<tr><td>(B) cited works the agent had actually read</td><td>{k("pct_read_qwen")} %</td><td>{k("pct_read_llama")} %</td></tr>
<tr><td>(B) cited sentences fully supported (LLM judge)</td><td>{k("pct_supp_qwen")} %</td><td>{k("pct_supp_llama")} %</td></tr>
<tr><td>(B) tool calls / seconds of model time per question</td><td>{k("calls_qwen")} / {k("sec_qwen")} s</td><td>{k("calls_llama")} / {k("sec_llama")} s</td></tr>
</tbody></table>
<div class="grid2">
<div class="box key"><div class="box-title">The lesson</div>Tools turn <b>"plausible"</b> into <b>"checkable"</b>: every citation of the agent points to a real
record, and a program can tell which ones were read. They do not make an answer <b>correct</b>: a small model still cites what it did not read,
and even the better model stretches what an abstract says. A human still reads the papers.</div>
<div class="box warn"><div class="box-title">What could go wrong</div><ul>
<li>Eight questions, two small models, one run each: illustrations, not benchmarks.</li>
<li>Only CC-licensed open-access abstracts were searchable; abstracts omit methods, doses and caveats.</li>
<li>The verifier can miss a real paper with a garbled title, or accept a near-namesake.</li>
<li>The judge is an 8 B model; its labels were spot-checked on only {k("hand_n")} sentences.</li></ul></div>
</div>
<div class="box interp"><div class="box-title">For Meera, in one line</div>Use the agent to find and shortlist papers, use its log to see what it read, and read every
cited abstract (and the full paper before quoting a number) yourself. Never copy a chatbot's references into a thesis.</div>
</section>
</div>
'''

PLAN = '''
<div class="grid2"><div>
<table class="plain"><thead><tr><th>Minutes</th><th>Activity</th></tr></thead><tbody>
<tr><td>0-3</td><td>Meera's question; "who has checked a chatbot reference?" (A1)</td></tr>
<tr><td>3-7</td><td><b>Live</b>: C2, question 1: the closed-book references next to the closest real record</td></tr>
<tr><td>7-14</td><td><b>Live</b>: C1 trace replay, qwen3:8b then llama3.2:3b on the same question: tool calls, results, coloured citations</td></tr>
<tr><td>14-18</td><td><b>Live</b>: C3 results charts; A5 table; the lesson</td></tr>
<tr><td>18-20</td><td>Questions; point to the notebook and quiz</td></tr>
</tbody></table>
<div class="box try"><div class="box-title">Homework</div>Read A2-A4 and play the flowcharts; run the browser cells of the notebook (sections 3, 5, 7-10);
in Colab with Ollama, Exercise 5 with a question from your own field, then check its citations.</div>
</div>
<div>
<div class="box key"><div class="box-title">Learning outcomes</div><ol class="outcomes">
<li>Explain why a chatbot answering from memory invents references, and verify a reference by title and DOI.</li>
<li>Describe a tool by a JSON schema and read a native tool call and its result.</li>
<li>Explain the ReAct loop with a step limit, and build one on OpenAlex.</li>
<li>Check an agent's answer at three levels: existence, reading, support.</li>
<li>Judge when an agent's literature answer may be used, and what a person must still do.</li></ol></div>
<div class="box teach"><div class="box-title">🎓 How to run this session</div>
The Part C explorers carry the live demo and need no Python or network: every trace is a real recorded run. The notebook is a Colab
notebook; without a model it replays the recorded replies, with Ollama (T4 GPU runtime) it runs live. The browser cells of Part B run
here on the page. Live slot about 20 minutes; everything else is homework.</div>
</div></div>
'''

EXTRA_TITLE = "Interactive explorers"
EXTRA_TOC = [("c-trace", "C1 · Replay an agent run"), ("c-compare", "C2 · Closed-book vs agent"), ("c-results", "C3 · Results charts")]
EXTRA = '''
<section class="part s2" id="explorer"><div class="part-head"><span class="tag">Part C</span><h1>Interactive explorers</h1></div>
<p class="part-sub">These run in your browser without Python. Every message, tool call and answer is a real recorded call of qwen3:8b or
llama3.2:3b (Ollama, temperature 0, seed 42, 16 December 2026), exported to docs/assets/s2_data.js.</p>

<h2 id="c-trace">C1 · Replay an agent run, step by step</h2>
<p>Choose a question and a model, then press <b>Next ▶</b> or <b>Play</b>: Meera's question, each tool call (the JSON the model returned), each tool
result, the final answer, and finally the citation checker and the judge. In the answer, citations are coloured:</p>
<div class="legend-row"><span class="s2-cite s2-read">read</span> read before citing · <span class="s2-cite s2-seen">seen</span> seen in a search result, NOT read ·
<span class="s2-cite s2-never">never</span> never retrieved</div>
<div class="ex-row"><label>question <select id="c1-q"></select></label><label>model <select id="c1-m"></select></label></div>
<div class="ex-row"><button id="c1-prev" type="button">◀ Prev</button><button id="c1-next" type="button">Next ▶</button>
<button id="c1-play" type="button">⏵ Play</button><button id="c1-all" type="button">Show all</button><button id="c1-reset" type="button">Reset</button>
<span id="c1-count" class="small"></span></div>
<div id="c1-log"></div>

<h2 id="c-compare">C2 · One question, both conditions</h2>
<p>For each model: the closed-book answer and its references, each looked up in Crossref and OpenAlex (with the closest real record found), then
Evidence Scout's answer on the same question.</p>
<div class="ex-row"><label>question <select id="c2-q"></select></label></div>
<div id="c2-body"></div>

<h2 id="c-results">C3 · Results of the experiment</h2>
<div class="grid2"><div id="c3a" class="plot"></div><div id="c3b" class="plot"></div></div>
<div id="c3c" class="plot"></div>
<div id="c3d" class="plot"></div>
<div class="box warn"><div class="box-title">Read with care</div>One run per question and model at temperature 0. A different seed, model version or
wording of the prompt changes individual answers; the pattern (closed-book references often invented, agent citations real but not always read
or supported) is what to take away. Support labels come from an LLM judge, spot-checked by hand.</div>
</section>
'''

DATA_FILES = ["s2_openalex_cache.json", "s2_runs.json", "s2_handcheck.json"]
PACKAGES = ["numpy", "pandas", "matplotlib"]
MICROPIP = []
SCRIPTS = ["s2_data.js", "s2_flows.js", "s2_explorer.js"]
GA = ("GA_CS1_Evidence_Scout.png", "Graphical abstract · Case study 1: closed-book answers vs the Evidence Scout agent, checked citation by citation.")
FILES_TABLE = [
    ("s2_openalex_cache.json", "Every OpenAlex search the agents made (query → work IDs) and every work they saw: id, title, year, DOI, venue, "
                               "citation count, licence and the abstract rebuilt from OpenAlex's inverted index. Creative Commons works only."),
    ("s2_runs.json", "The recorded experiment: 8 questions × 2 models; closed-book answers with every reference and its Crossref / OpenAlex candidate "
                     "records; agent answers with tool calls, read and seen IDs, and the judge's label for every sentence."),
    ("s2_handcheck.json", "Spot-check of the judge on 20 sentences: label from reading the abstract, and a note (made by the AI assistant that "
                          "built the course, not by a human expert; to be confirmed by a second reader)."),
    ("s2_replay.json", "Every LLM reply recorded at build time, keyed by sha1(model + messages + tools): the notebook replays them when no model is connected."),
    ("s2_crossref_cache.json", "Cached Crossref and OpenAlex responses used to verify the closed-book references."),
]
REFERENCES = '''
<li>Yao S., Zhao J., Yu D., Du N., Shafran I., Narasimhan K., Cao Y. (2023) ReAct: synergizing reasoning and acting in language models. <em>International Conference on Learning Representations (ICLR 2023)</em>.</li>
<li>Schick T., Dwivedi-Yu J., Dessì R., Raileanu R., Lomeli M., Zettlemoyer L., Cancedda N., Scialom T. (2023) Toolformer: language models can teach themselves to use tools. <em>Advances in Neural Information Processing Systems 36 (NeurIPS 2023)</em>.</li>
<li>Lewis P. et al. (2020) Retrieval-augmented generation for knowledge-intensive NLP tasks. <em>Advances in Neural Information Processing Systems</em> 33: 9459-9474.</li>
<li>Walters W.H., Wilder E.I. (2023) Fabrication and errors in the bibliographic citations generated by ChatGPT. <em>Scientific Reports</em> 13: 14045.</li>
<li>Ji Z. et al. (2023) Survey of hallucination in natural language generation. <em>ACM Computing Surveys</em> 55(12): 1-38.</li>
<li>Zheng L. et al. (2023) Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. <em>Advances in Neural Information Processing Systems 36 (NeurIPS 2023), Datasets and Benchmarks Track</em>.</li>
<li>Priem J., Piwowar H., Orr R. (2022) OpenAlex: a fully-open index of scholarly works, authors, venues, institutions, and concepts. arXiv:2205.01833.</li>
<li>Crossref REST API, <a href="https://api.crossref.org" target="_blank" rel="noopener">api.crossref.org</a>; OpenAlex API documentation, <a href="https://docs.openalex.org" target="_blank" rel="noopener">docs.openalex.org</a>; Ollama tool calling, <a href="https://ollama.com" target="_blank" rel="noopener">ollama.com</a>.</li>
<li>Models: qwen3:8b (Qwen team) and llama3.2:3b (Meta), run locally with Ollama. Data: OpenAlex (CC0 metadata), abstracts under their articles' Creative Commons licences.</li>
'''


def glance(keys):
    a = keys.get("1", {})
    if not a:
        return ""
    return f'''<div class="glance">
 <div class="stat-tile"><div class="num">{a["pct_notfound_closed_all"]} %</div><div class="lbl">of {a["n_refs_closed"]} references written from memory (closed-book) could not be found in Crossref or OpenAlex</div></div>
 <div class="stat-tile"><div class="num">{a["n_invented_agent"]} of {a["n_cited_agent"]}</div><div class="lbl">agent citations pointing to a work that does not exist: every one came from a tool</div></div>
 <div class="stat-tile"><div class="num">{a["pct_read_qwen"]} % vs {a["pct_read_llama"]} %</div><div class="lbl">of cited works actually read by the agent: qwen3:8b vs llama3.2:3b</div></div>
 <div class="stat-tile"><div class="num">{a["pct_supp_qwen"]} %</div><div class="lbl">of qwen3:8b's cited sentences fully supported by the abstract (LLM judge; {a["hand_agree"]}/{a["hand_n"]} agreement with spot-check labels)</div></div>
</div>'''
