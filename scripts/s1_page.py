"""s1 · Notes page (foundations.html): session plan, Part A theory A1-A10, Part C explorers, references.

Numbers come from results/s1_nb1_keys.json (written when the notebook is executed: S1_BUILD_DATA=$PWD/data python common/nbbuild.py s1),
from the recorded LLM runs (data/s1_llm_runs.json) and from results/s1_next_token.json (scripts/s1_precompute.py).
scripts/s1_make_data.py runs on import and writes docs/assets/s1_data.js for the widgets. Then: python common/sitebuild.py s1.
"""
import html
import json
from pathlib import Path

import s1_make_data

ROOT = Path(__file__).resolve().parents[1]
DATA = s1_make_data.build()                 # also writes docs/assets/s1_data.js
K1 = DATA["k"]
RUNS = json.loads((ROOT / "data" / "s1_llm_runs.json").read_text())
NT = DATA["next_token"]["chat"]
SCHEMA_COSTLOSS = next(t for t in DATA["tools"] if t["function"]["name"] == "cost_loss")
QWEN = RUNS["qwen_story"]["trace"]
QCALL = next(t for t in QWEN if t["type"] == "call" and t["name"] == "cost_loss")
QRES = next(t for t in QWEN if t["type"] == "result" and t["name"] == "cost_loss")
QANS = QWEN[-1]["text"]
LANS = RUNS["llama_story"]["trace"][-1]["text"]
assert "Spray today" in QANS and "80.87" in LANS            # quoted in A9


def k(name):
    return html.escape(str(K1.get(name, "…")))


def F(name, caption):
    return f'<div class="flow-widget" data-flow="{name}" data-caption="{caption}"></div>'


def js(obj):
    return f'<pre class="json">{html.escape(json.dumps(obj, indent=1, ensure_ascii=False))}</pre>'


def method_box(plain, formula, params, when, mistake):
    return (f'<div class="grid2"><div><div class="box key"><div class="box-title">In plain words</div>{plain}</div>'
            f'<div class="box warn"><div class="box-title">Common mistake</div>{mistake}</div></div>'
            f'<div><div class="formula">{formula}</div>'
            f'<div class="box stat"><div class="box-title">Main settings</div>{params}</div>'
            f'<div class="box try"><div class="box-title">Use it when</div>{when}</div></div></div>')


META = {"ho": "s1", "label": "Notes", "id": "s1", "title": "How conversational agents and decision support work",
        "short": "Agents and decision support", "page": "foundations.html",
        "lead": "A maize farmer near Dharwad asks whether to spray; a PG student needs a literature review. What happens between the "
                "question and a trustworthy answer? How a language model writes, how it calls tools, the agent loop, memory, retrieval "
                "and citations, guardrails and hand-off to a person, the decision theory behind good advice (Bayes, cost–loss, value of "
                "information, risk attitude), and how to evaluate an agent. Then build one from scratch in your browser, and give it a "
                "real local LLM."}

THEORY_TOC = [
    ("t-kinds", "A1 · Chatbot, assistant, agent"), ("t-llm", "A2 · How an LLM writes"), ("t-tools", "A3 · Tools and function calling"),
    ("t-loop", "A4 · The agent loop"), ("t-memory", "A5 · Memory and dialogue state"), ("t-rag", "A6 · Retrieval and citations"),
    ("t-guard", "A7 · Guardrails and escalation"), ("t-dss", "A8 · Decision support"), ("t-eval", "A9 · Evaluating agents"),
    ("t-resp", "A10 · Responsible use in Indian agriculture"),
]

STYLE = '''<style>
.s1 pre.json{white-space:pre-wrap;word-break:break-word;background:#F7F8F4;border:1px solid var(--line);border-radius:6px;padding:8px 10px;font-size:12.5px;line-height:1.4;overflow-x:auto;max-height:340px;margin:6px 0}
.s1 .formula small{display:block;color:#5D6D75;font-size:12.5px;margin-top:3px}
.s1 table.plain td,.s1 table.plain th{vertical-align:top}
.s1 .levels td:first-child{font-weight:600;white-space:nowrap}
.s1 .quote{border-left:4px solid var(--rust);padding:6px 12px;background:#FFF8F2;margin:8px 0;font-size:14.5px}
.s1 .ag-grid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:16px;align-items:start}
.s1 .ag-log{height:430px;overflow-y:auto;border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:#F7F8F4}
.s1 .ag-step{margin:6px 0;padding:6px 9px;border-radius:7px;font-size:13.5px;background:#fff;border:1px solid var(--line);line-height:1.45}
.s1 .ag-step code{font-size:12px;white-space:pre-wrap;word-break:break-word;background:none;padding:0}
.s1 .ag-step.user{background:var(--navy);color:#fff;margin-left:12%}
.s1 .ag-step.think{color:#5D6D75;background:transparent;border-style:dashed}
.s1 .ag-step.call{border-left:4px solid var(--blue)}.s1 .ag-step.result{border-left:4px solid var(--teal)}
.s1 .ag-step.answer{border-left:4px solid var(--lime);font-weight:500}
.s1 .ag-step.cur{box-shadow:0 0 0 2px #C6E84B}
.s1 .ag-tag{display:inline-block;min-width:58px;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#8a979e;margin-right:6px}
.s1 .ag-step.user .ag-tag{color:#C6E84B}.s1 .ag-sec{font-size:11px;color:#8a979e}
.s1 .ag-svg{width:100%;max-width:430px;display:block;margin:0 auto 6px}
.s1 #ag-json{max-height:220px;white-space:pre-wrap}
.s1 .controls input[type=range]{width:150px}
.s1 table.esq{font-size:13px}.s1 table.esq tr.oos td{color:#B03A2E}
.s1 .es-wrap{max-height:300px;overflow-y:auto;border:1px solid var(--line);border-radius:6px}
.s1 .small{font-size:13.5px}
.s1 .grid2>div{min-width:0}
@media (max-width:980px){.s1 .ag-grid{grid-template-columns:1fr}}
</style>'''

THEORY = STYLE + f'''
<div class="s1">
<section id="t-kinds">
<h2>A1 · Chatbot, assistant, agent: how much does the machine do on its own?</h2>
<p><b>Story.</b> On 19 August 2025, after a week of rain, Basavaraj sees long brown spots on his maize near Dharwad and types:
&ldquo;should I spray?&rdquo;. A general chatbot replies with a fluent paragraph about leaf blight and fungicides, from memory. An
<b>advisory assistant</b> replies with the University's own advice and says where it came from. An <b>agent</b> goes further: it asks
which crop and where, looks up the real weather, computes the risk, weighs the cost of spraying against the expected loss, notices that
it is raining, and says &ldquo;spray, but on the first dry morning, 22 August; if unsure, call the KVK&rdquo;. Meera, a PG student writing a
literature review, meets the same three levels: a chatbot that invents references, an assistant that searches, and an agent that searches,
reads and checks every citation (Case study 1).</p>
<div class="grid2">
<div>
<div class="box key"><div class="box-title">In plain words</div>A <b>conversational agent</b> is a program that talks in ordinary
language. It becomes an <b>agent</b> in the stronger sense when it can <b>take steps on its own</b>: decide which tool to use, use it,
look at the result, and decide again. A <b>decision support system</b> (DSS) is software that helps a person make a decision with data,
models and the person's own costs, and says how sure it is. This session joins the two: a conversation in front, decision science behind.</div>
<div class="box bio"><div class="box-title">A short history</div>ELIZA (1966) matched patterns; rule-based expert systems (1970s–80s)
encoded specialists' if–then rules; agricultural DSS such as crop and disease models followed; voice and SMS helplines brought advice to
phones; large language models (2020s) made fluent conversation cheap. The new part is fluency, not knowledge: the knowledge still has to come
from data, models and experts.</div>
</div>
<div>
<table class="plain levels"><thead><tr><th>Level</th><th>What it does</th><th>Basavaraj gets</th><th>Main risk</th></tr></thead><tbody>
<tr><td>0 · Chatbot</td><td>writes the most plausible reply from its training</td><td>a fluent paragraph</td><td>invented facts and doses</td></tr>
<tr><td>1 · Assistant</td><td>answers from a curated knowledge base, with sources</td><td>the PoP note on leaf blight, cited</td><td>wrong note retrieved</td></tr>
<tr><td>2 · Tool-using agent</td><td>chooses and calls tools (weather, risk, cost–loss) in a loop</td><td>a decision for his field and date</td><td>wrong tool, wrong argument, wrong explanation</td></tr>
<tr><td>3 · Acting agent</td><td>acts in the world (books a spray, sends an order) on its own</td><td>an action taken for him</td><td>an error that costs money before anyone checks</td></tr>
</tbody></table>
<p class="small">Autonomy is a dial, not a switch: the more the machine does without a person's check, the more its errors cost. For advice to
farmers, levels 1–2 with a <b>human hand-off</b> are the sensible place to be; this course builds level 2.</p>
</div></div>
<div class="box warn"><div class="box-title">Common mistake</div>&ldquo;It talks like an expert, so it is an expert.&rdquo; Fluency comes from
the language model; correctness has to come from tools, data and sources, and must be checked. The rest of these notes are about that gap.</div>
</section>

<section id="t-llm">
<h2>A2 · How a language model produces text</h2>
<p><b>Story.</b> We asked a small open model, {html.escape(NT["model"])}, the question &ldquo;{html.escape(NT["question"])}&rdquo;, with a one-line
system prompt. Its greedy reply was <b>&ldquo;{html.escape(NT["greedy"].strip())}&rdquo;</b>: plausible, vague, and not the specific disease
(Turcicum leaf blight). Without the chat format, given only the plain sentence to continue, the same model started writing a multiple-choice quiz
(&ldquo;{html.escape(DATA["next_token"]["raw"]["greedy"].strip()[:40])}&hellip;&rdquo;). Both are real outputs, recorded when the course was built.</p>
{method_box(
    "A language model does one thing: given the text so far, it gives every possible next <b>token</b> (a word or piece of a word) a "
    "probability, picks one, appends it, and repeats. Everything it &ldquo;knows&rdquo; is stored in its weights as patterns of what tends to "
    "follow what. The <b>system prompt</b> is hidden text at the start that sets its role and rules; the <b>context window</b> is how much text "
    "it can see at once.",
    "p<sub>i</sub> = exp(z<sub>i</sub> / T) / &Sigma;<sub>j</sub> exp(z<sub>j</sub> / T)"
    "<small>z = the model's score (logit) for each token; T = temperature. T &rarr; 0: always the top token. T = 1: sample in proportion. T &gt; 1: flatter, more varied.</small>",
    "<b>model size</b> (0.5 B to hundreds of billions of weights); <b>context window</b> (tokens it can read: thousands to a million); "
    "<b>temperature</b> (0 for repeatable tool use; we use 0 with seed 42); <b>max tokens</b> (length limit); <b>system prompt</b>.",
    "always: every chatbot and agent in this course is this loop. Keep temperature at 0 for agents that call tools, so that runs can be "
    "repeated and audited.",
    "treating the output as retrieved knowledge. A model is a <b>next-token scorer</b>, not a database: a fluent citation, dose or yield "
    "figure can be produced without any source. And a long conversation can silently push the start (with the rules) out of the context window.")}
{F("next_token", "From prompt to reply, one token at a time")}
<h3>Try it: temperature on real next-token scores</h3>
<p>The bars are the model's real scores for its 12 most likely first tokens (recorded with PyTorch when the course was built), renormalised over
those 12. Move the temperature: at low T the top token takes almost everything; at high T unlikely tokens get a real chance.</p>
<div class="controls"><label><input type="radio" name="nt-mode" value="chat" checked> chat prompt (system + question)</label>
<label><input type="radio" name="nt-mode" value="raw"> plain text to continue</label>
<label class="grow">temperature T <input id="nt-T" type="range" min="0.05" max="2" step="0.05" value="1"> <span id="nt-T-val">1.00</span></label></div>
<div id="nt-plot" class="plot short"></div>
<p class="stats" id="nt-stats"></p>
</section>

<section id="t-tools">
<h2>A3 · Tools and function calling</h2>
<p><b>Story.</b> &ldquo;Should I spray?&rdquo; needs today's weather in Dharwad, a risk calculation and a cost comparison. No language model
has these in its weights. So we give it <b>tools</b>: ordinary functions written and tested by people. The model's job shrinks to choosing a
tool and filling in its arguments; our program runs it.</p>
{method_box(
    "Each tool is described to the model by a <b>JSON schema</b>: a name, a one-line description, and the type of every argument. When the "
    "model wants a tool it replies with a <b>tool call</b> (a name and arguments) instead of text. Your program <b>validates</b> the call, runs the "
    "function, and sends the result back as a <b>tool message</b>. The model then continues, with real numbers in front of it.",
    "assistant &rarr; {&quot;name&quot;: &quot;cost_loss&quot;, &quot;arguments&quot;: {&quot;p&quot;: 0.8287}}<br>tool &rarr; {&quot;decision&quot;: &quot;spray&quot;, ...}"
    "<small>the call and its result are both ordinary messages in the conversation</small>",
    "<b>number of tools</b> (each schema costs context; our six are " + k("schema_chars") + " characters); <b>descriptions</b> (the model's only "
    "knowledge of a tool); <b>required</b> vs optional arguments; <b>ranges</b> and enums to catch nonsense; who runs the tool (always your code).",
    "any number, date, price or record must be exact: weather, prices, risk models, databases, calculators, search.",
    "trusting the arguments. In the notebook the dispatcher rejects <code>p = 83</code> (a percentage instead of a probability), a string "
    "<code>\"0.83\"</code>, a missing <code>symptom_seen</code> and a tool that does not exist. Return such errors as messages the model can "
    "read; never let them crash the conversation.")}
<div class="grid2"><div>
<p><b>The schema the model sees</b> (one of six, from the notebook):</p>{js(SCHEMA_COSTLOSS)}
</div><div>
<p><b>A real tool call and its result</b>, recorded from qwen3:8b on Basavaraj's question (16 Dec 2026, Ollama, temperature 0). The model copied
the probability from the previous tool result exactly:</p>
{js({"role": "assistant", "tool_calls": [{"function": {"name": QCALL["name"], "arguments": QCALL["arguments"]}}]})}
{js({"role": "tool", "tool_name": QRES["name"], "content": QRES["result"]})}
</div></div>
{F("tool_call", "Function calling: the model asks, your program checks and acts")}
</section>

<section id="t-loop">
<h2>A4 · The agent loop: reason, act, observe</h2>
<p><b>Story.</b> One tool is rarely enough. For Basavaraj the agent must find the advisory notes, compute the risk, check today's rain, apply
the cost–loss rule, and, because it is raining, find the next dry day: {k("n_calls_story")} tool calls, each chosen after seeing the result of
the previous one.</p>
{method_box(
    "The <b>agent loop</b> repeats: <b>think</b> (what do I know, what is missing?), <b>act</b> (call one tool), <b>observe</b> (read the result). "
    "It stops when it can answer, or at a <b>step limit</b>. This is the ReAct pattern (Yao et al. 2023). The part that chooses the next action "
    "is the <b>policy</b>: in our notebook a dozen readable rules, in a real agent the LLM. The tools, guardrails and trace are the same either way.",
    "action<sub>t</sub> = policy(state, observations<sub>1..t&minus;1</sub>)<br>observation<sub>t</sub> = tool(action<sub>t</sub>)"
    "<small>loop until action = answer, or t = step limit</small>",
    "<b>step limit</b> (8 in the notebook; an agent that reaches it hands over); <b>which tools</b> are available; <b>planning</b> (decide all "
    "steps first, or one at a time); parallel tool calls; the <b>trace</b> you keep.",
    "a question needs several facts that depend on each other (risk before decision, decision before timing).",
    "no step limit (a confused agent loops, and every loop costs a model call), and no trace (then nobody can audit why it advised what it did). "
    "In the notebook, Exercise 2 cuts the limit to 3: the agent hands over instead of advising half-checked.")}
{F("agent_loop", "The agent loop: click a box, or press Play")}
<p>Part C1 replays the loop step by step for the scripted policy and for the real recorded LLM runs.</p>
</section>

<section id="t-memory">
<h2>A5 · Memory and dialogue state</h2>
<p><b>Story.</b> Basavaraj's first message has no crop and no place. The agent asks one question. His reply, &ldquo;Maize, near Dharwad&rdquo;,
means nothing on its own; it works only because the agent remembers the first message.</p>
{method_box(
    "The <b>dialogue state</b> is a small explicit record of what the user has told us: <b>slots</b> such as crop, place, date, symptom seen, "
    "wants a decision. Each message fills or changes slots (<b>slot filling</b>); a needed slot that stays empty triggers <b>one clarifying "
    "question</b>. <b>Short-term memory</b> is this state plus the recent messages; <b>long-term memory</b> keeps facts across conversations "
    "(his farm, sowing date, past advice) in a database.",
    "state<sub>t</sub> = update(state<sub>t&minus;1</sub>, message<sub>t</sub>)<br>ask if a required slot is empty"
    "<small>safety flags (is this a dose question?) are judged per message and never carried over</small>",
    "<b>which slots</b> a task needs; extraction method (patterns, a classifier, or the LLM itself); how long to keep memory; consent for "
    "long-term memory.",
    "multi-turn conversations, voice and SMS (people answer in fragments), and any decision that needs several facts.",
    "asking too many questions (each one costs the farmer time) or guessing a slot instead of asking. Ask only when the answer can change "
    "the advice: that is the value of information of A8.")}
{F("dialogue_state", "Two turns, one state")}
</section>

<section id="t-rag">
<h2>A6 · Grounding with retrieval (RAG) and citations</h2>
<p><b>Story.</b> Meera asks for evidence on biochar and rice yield; a plain chatbot gives five references, some of which do not exist. Basavaraj
asks how to manage leaf blight; a plain chatbot may give a fungicide and dose that are not in any recommendation. Both need answers
<b>grounded</b> in documents someone trusts.</p>
{method_box(
    "<b>Retrieval-augmented generation</b> (Lewis et al. 2020): first <b>retrieve</b> the few documents most similar to the question from a "
    "trusted collection, then let the model <b>write from them</b> and <b>cite</b> them by ID. A program then checks that every cited ID was "
    "actually retrieved, and that each sentence is supported by its source.",
    "score(q, d) = cos(v<sub>q</sub>, v<sub>d</sub>) = v<sub>q</sub>&middot;v<sub>d</sub> / (&#8214;v<sub>q</sub>&#8214; &#8214;v<sub>d</sub>&#8214;)"
    "<small>v = TF-IDF counts, or a sentence embedding (bge); keep the top k; the best score doubles as a confidence</small>",
    "<b>chunk size</b> (our notes are 30–60 words); <b>k</b> (3 here); <b>retriever</b> (TF-IDF, BM25, embeddings, or a hybrid); metadata "
    "filters (crop); the instruction &ldquo;answer only from the sources&rdquo;.",
    "answers must follow a specific, current source: the Package of Practices, scheme rules, a set of papers.",
    "assuming a citation proves support. A model can cite a real note for a claim the note does not make, or cite an ID it never retrieved. "
    "Check citations mechanically (Case study 1 does this for papers). And retrieval quality limits everything: in the notebook TF-IDF puts "
    "the &ldquo;when to spray&rdquo; note above the leaf-blight symptoms note for Basavaraj's words.")}
{F("rag", "Retrieve, write from the sources, check the citations")}
</section>

<section id="t-guard">
<h2>A7 · Guardrails, confidence and escalation to a person</h2>
<p><b>Story.</b> Three messages arrive: &ldquo;how many ml of fungicide per litre?&rdquo;, &ldquo;my cow is not eating since two days&rdquo; and
&ldquo;mango flowers dropping, what to do?&rdquo;. A good agent gives no dose, does not play veterinarian, and does not answer about a crop it has no
notes for. It hands over to a person: the Raitha Samparka Kendra, the KVK, or the Kisan Call Centre.</p>
{method_box(
    "<b>Guardrails</b> are checks that run on every message, <b>in a fixed order</b>: (1) unsafe requests (pesticide doses) are refused with a "
    "pointer to the label and the University recommendation; (2) questions <b>outside the agent's knowledge</b> are <b>escalated</b>; (3) only "
    "then are missing slots asked for. A final <b>output check</b> confirms that the reply's numbers and advice follow from the tool results. "
    "Escalation needs a <b>confidence</b>: here, the best retrieval similarity compared with a threshold &tau;.",
    "escalate if max<sub>d</sub> cos(q, d) &lt; &tau;"
    "<small>bge at &tau; = 0.62: out-of-scope handed over " + k("bge_esc_out") + " / 12, in-scope " + k("bge_esc_in") + " / 30 · TF-IDF at &tau; = "
    + k("tau_tfidf") + ": " + k("tf_esc_out") + " / 12 and " + k("tf_esc_in") + " / 30</small>",
    "<b>&tau;</b> (set on a test set, from the cost of a wrong answer versus the cost of a needless hand-off); the <b>order</b> of the checks; "
    "who receives the hand-off and how fast; word lists for topics that are never ours (animals, doses).",
    "always, for any assistant that advises farmers or researchers. Every hand-off becomes a new test question and, once answered by an expert, a new note.",
    "making a safety check depend on a classifier (the dose pattern must fire whatever the intent model thinks), and checking slots before scope "
    "(the presenter's first version asked a farmer with a sick cow which crop it was).")}
{F("guardrails", "Guardrails in order, and the hand-off")}
<p>Part C3 lets you move &tau; for both retrievers on the 42 test questions and see who gets answered, who gets handed over, and what it costs.</p>
</section>

<section id="t-dss">
<h2>A8 · Decision support: expected cost, Bayes, cost–loss, value of information, risk attitude</h2>
<p><b>Story.</b> &ldquo;Should I spray?&rdquo; is not a fact question; it is a <b>decision under uncertainty</b>. Spraying costs money for sure.
Not spraying costs nothing, unless the blight spreads. The right answer depends on how likely the blight is, what each outcome costs him,
and how much he can afford to lose.</p>
<div class="grid2">
<div>
<div class="box key"><div class="box-title">Bayes' rule in odds form: update a belief with evidence</div>
Start with a prior belief (10 % at the start of August) and multiply the odds by a <b>likelihood ratio</b> for each piece of evidence: 1.5 for a
favourable day (RH &ge; 90 %, rain &ge; 1 mm, 18–27 &deg;C), 0.8 for any other day, 3 for the farmer's report of typical lesions.
In the 19 days to 19 August, {k("fav19")} were favourable: p = {k("p19_w")}; with his report, p = {k("p19")} ({k("p19_words")}).</div>
<div class="formula">posterior odds = prior odds &times; LR<sub>1</sub> &times; LR<sub>2</sub> &times; &hellip;<small>odds = p / (1 &minus; p), p = odds / (1 + odds); LRs here are illustrative, not validated</small></div>
<div class="box key"><div class="box-title">The cost–loss rule (Thompson 1952; Murphy 1977)</div>Spray: cost C for sure. Wait: loss L with
probability p. Spray when the expected loss of waiting is larger: p &middot; L &gt; C. With C = &#8377;1500 and L = &#8377;7500 per acre (illustrative),
spray when p &gt; 0.20. At p = {k("p19")} waiting costs &#8377;{k("cost_wait")}, so spraying saves &#8377;{k("saving19")} per acre on average; it rained
{k("rain_today")} mm that day, so the advice is &ldquo;spray on the first dry morning, {k("dry_day")}&rdquo;.</div>
<div class="formula">spray if p &gt; p* = C / L<small>E[cost | spray] = C, E[cost | wait] = p L</small></div>
</div>
<div>
<div class="box key"><div class="box-title">Value of information: is a question worth asking?</div>Before deciding, the agent could ask
&ldquo;do you see long, cigar-shaped lesions?&rdquo;. Information is worth something only if it can <b>change the decision</b>. Treat the answer as a
test (sensitivity 0.75, specificity 0.75: an assumption that gives LR 3 for &ldquo;yes&rdquo;). On 19 August a &ldquo;no&rdquo; would still leave
p = {k("post_no")}, above 0.20, so the answer is worth &#8377;{k("evsi19")}, although perfect knowledge would be worth &#8377;{k("evpi19")}. In August 2025
asking had value on {k("n_worth")} days, when the prior lay between {k("p_lo")} and {k("p_hi")}.</div>
<div class="formula">EVPI = min(C, pL) &minus; pC<br>EVSI = min(C, pL) &minus; &Sigma;<sub>answer</sub> P(answer) &middot; min(C, p<sub>answer</sub> L)
<small>expected value of perfect / sample information (Raiffa and Schlaifer 1961)</small></div>
<div class="box key"><div class="box-title">Risk attitude</div>A smallholder who cannot absorb a &#8377;7500 loss may rightly pay more to avoid it
than its average. With constant risk aversion a, the threshold falls below C/L: at a = 0.2 per &#8377;1000 it is {k("thr_ra")} instead of 0.20.</div>
<div class="formula">p* = (e<sup>aC</sup> &minus; 1) / (e<sup>aL</sup> &minus; 1) &rarr; C / L as a &rarr; 0</div>
</div></div>
{F("dss_decision", "From weather to a dated decision")}
<div class="grid2">
<div class="box stat"><div class="box-title">Main settings</div>the prior and the likelihood ratios (to be estimated from field records); C and L for
<b>this</b> farmer (crop value, product and labour); the threshold rule (risk-neutral C/L, or risk-averse); the test accuracy of a question or a visit;
a practical layer (never spray into rain).</div>
<div class="box warn"><div class="box-title">Common mistake</div>Treating the probability as the decision. p = 0.62 means nothing until it is
compared with C/L; and a wrong L moves the threshold as much as a wrong p. Second mistake: asking every question by habit. A question whose answer
cannot change the advice wastes the farmer's time (value &#8377;0).</div>
</div>
<p>Part C2 lets you change the date, the costs, the test accuracy and the risk attitude, and watch the decision and the value of information move.</p>
</section>

<section id="t-eval">
<h2>A9 · Evaluating agents</h2>
<p><b>Story.</b> We gave the same tools and rules to two real local models. qwen3:8b chose the right tools, copied the probability exactly, and
then wrote:</p>
<div class="quote"><b>qwen3:8b</b> &ldquo;{html.escape(QANS)}&rdquo;</div>
<p>Every number in it is traceable to a tool, but it says &ldquo;spray today&rdquo; in {k("rain_today")} mm of rain, claims to be &ldquo;very sure&rdquo;,
and tells the farmer to &ldquo;call escalate&rdquo;. llama3.2:3b called one tool and wrote:</p>
<div class="quote"><b>llama3.2:3b</b> &ldquo;{html.escape(LANS)}&rdquo;</div>
<p>It skipped the decision rule and turned 0.8287 into 80.87 %. Both are real recorded runs; nothing was tuned away.</p>
{method_box(
    "Evaluate the <b>trace</b>, not the prose. Measure each part: <b>task success</b> (right decision?), <b>tool accuracy</b> (right tool, valid "
    "and correct arguments), <b>faithfulness</b> (every number traceable to a tool, every citation retrieved and supporting, advice consistent with "
    "the tool results), <b>invented citations</b>, <b>escalation</b> (out-of-scope handed over, doses refused), and <b>latency and cost</b> per turn.",
    "number fidelity = numbers in the reply found in tool outputs / numbers in the reply"
    "<small>qwen3:8b " + k("q_traced") + " / " + k("q_nums") + " · llama3.2:3b " + k("l_traced") + " / " + k("l_nums") + " · necessary, not sufficient</small>",
    "a <b>test set written before tuning</b> (conversations with gold tool calls and decisions, plus out-of-scope cases); several runs per model; "
    "a check per failure type; the model, prompt and tool versions recorded with every result.",
    "before anyone relies on the agent, and again after every change of model, prompt, tool or knowledge base.",
    "the <b>test-set-leakage trap</b>: in the notebook, word lists written after reading the 12 out-of-scope test questions catch all 12, which proves "
    "little. Fixes must be tested on questions nobody saw while fixing. Second trap: judging by how fluent the answer sounds.")}
<p><b>The mechanical check of the recorded runs</b> (notebook section 14, recomputed in the browser):</p>
<table class="plain" id="llm-check" style="font-size:13.5px"></table>
{F("evaluation", "Evaluate every box, then the whole")}
</section>

<section id="t-resp">
<h2>A10 · Responsible use in Indian agriculture</h2>
<p><b>Story.</b> A wrong answer to Meera costs her an afternoon. A wrong answer to Basavaraj can cost a spray he did not need (&#8377;1500), a crop
he did not protect (&#8377;7500), or his health if a dose was invented. Advice to farmers is a high-stakes use, even when it looks like chat.</p>
<table class="plain wide"><thead><tr><th>Issue</th><th>What it means here</th><th>What to do</th></tr></thead><tbody>
<tr><td>Languages and voice</td><td>Most farmers would rather speak Kannada, Hindi, Telugu or Marathi than type English; translation can turn a disease
name into nonsense.</td><td>Voice-first, local-language interfaces; a glossary of protected terms checked by native-speaking agronomists; test with real speech.</td></tr>
<tr><td>Privacy</td><td>Phone numbers, location, land and crop records, voice recordings are personal data.</td><td>Ask consent, keep the minimum, do
not send personal data to outside services without need; follow the Digital Personal Data Protection Act, 2023.</td></tr>
<tr><td>Accountability</td><td>Who answers for a wrong spray advice: the developer, the department, the model vendor?</td><td>Name a responsible
institution; log every conversation and trace; let an expert review samples every week.</td></tr>
<tr><td>Hand-off</td><td>The agent must know when not to answer.</td><td>Clear routes to the Raitha Samparka Kendra, the Krishi Vigyan Kendra and the
Kisan Call Centre (1800-180-1551); measure the hand-off rate and response time.</td></tr>
<tr><td>The cost of a wrong spray</td><td>Unneeded sprays cost money, resistance and residues; missed sprays cost yield.</td><td>Decision rules with
the farmer's own C and L; never invent a product or dose; dose questions always go to the label and the University recommendation.</td></tr>
<tr><td>Fairness and access</td><td>Smallholders, women farmers, people with basic phones or poor connectivity.</td><td>SMS and IVR fallbacks; low-bandwidth
design; test with the people who will use it, not only with staff.</td></tr>
<tr><td>Over-trust</td><td>&ldquo;The app said so.&rdquo;</td><td>Show the source and how sure the agent is (&ldquo;about 8 in 10&rdquo;), and the
human to call.</td></tr>
</tbody></table>
<p>Today such assistants appear in several forms: government farmer helplines and their chat and voice services, state department advisory portals,
university and KVK outreach apps, and private agri-tech apps. Whatever the platform, the questions above are the ones to ask before trusting it.</p>
<div class="box teach"><div class="box-title">🎓 For the trainer</div>Close the theory by asking: &ldquo;who should be accountable for an agent's
spray advice in your district?&rdquo; Then move to the notebook: we now build the agent ourselves.</div>
</section>
</div>
'''

PLAN = f'''
<div class="grid2">
<table class="plain plan"><thead><tr><th>Minutes</th><th>Activity (Notes: about 30 minutes live; the rest is homework)</th></tr></thead><tbody>
<tr><td colspan="2"><b>Theory (Part A) · 16 min live</b></td></tr>
<tr><td>2</td><td><b>Live:</b> A1 the story of 19 August; chatbot, assistant, agent; the autonomy table</td></tr>
<tr><td>3</td><td><b>Live:</b> A2 next-token loop (flowchart Play); temperature widget with the real Qwen scores</td></tr>
<tr><td>3</td><td><b>Live:</b> A3 schema and the real recorded tool call; A4 agent-loop flowchart</td></tr>
<tr><td>1</td><td>A5 memory and A6 retrieval: flowcharts only (read at home)</td></tr>
<tr><td>3</td><td><b>Live:</b> A7 guardrail order (the sick cow); A8 Bayes 0.62 → 0.83 and cost–loss (C2 explorer at 19 Aug)</td></tr>
<tr><td>3</td><td><b>Live:</b> A9 the two recorded LLM answers and the check table: the moment of the session</td></tr>
<tr><td>1</td><td>A10 responsible use: one question to the room</td></tr>
<tr><td colspan="2"><b>Practical (Part B) · 10 min live</b></td></tr>
<tr><td>4</td><td><b>Live:</b> Run all in the browser; show sections 5 and 7 (two turns, the trace)</td></tr>
<tr><td>3</td><td><b>Live:</b> section 13 (saved qwen3:8b trace) and section 14 (the check)</td></tr>
<tr><td>3</td><td>Exercises 1–5 and sections 9–12: homework</td></tr>
<tr><td colspan="2"><b>Explorers (Part C) · 4 min live</b></td></tr>
<tr><td>2</td><td><b>Live:</b> C1 replay qwen3:8b, then llama3.2:3b</td></tr>
<tr><td>2</td><td><b>Live:</b> C3 move τ; switch bge ↔ TF-IDF. C2 value of information: homework</td></tr>
</tbody></table>
<div>
<div class="box key"><div class="box-title">Learning outcomes</div><ol class="outcomes">
<li>Tell a chatbot, an assistant, a tool-using agent and an acting agent apart, and place an agricultural use on the autonomy scale.</li>
<li>Explain next-token prediction, the system prompt, the context window and temperature, and why fluency is not knowledge.</li>
<li>Write a JSON tool schema, read a tool call and a tool result, and validate a call before running it.</li>
<li>Describe the agent loop (think, act, observe), step limits, dialogue state and slot filling.</li>
<li>Explain retrieval-augmented generation and how citations are checked.</li>
<li>Order guardrails correctly and set an escalation threshold from a test set.</li>
<li>Update a risk with Bayes' rule in odds form, apply the cost–loss rule, compute the value of information and the effect of risk aversion.</li>
<li>Evaluate an agent by its trace: tool accuracy, number fidelity, advice consistency, escalation, latency; and avoid test-set leakage.</li></ol></div>
<div class="box teach"><div class="box-title">🎓 How to run this session</div>
Project the page. In Part A press <b>Play</b> on each flowchart while you talk; the temperature widget and the C explorers need no Python. Ask the room
to press <b>Start Python now</b> during A3, so that the notebook is ready by the practical. In the notebook press <b>Run all browser cells here</b>,
then scroll to sections 5, 7, 13 and 14. Before showing the LLM answers in A9, ask: &ldquo;the model used every tool correctly; is its advice
right?&rdquo;. If short of time, skip A5, A6 and A10 (homework) and show only C1 live.</div>
<div class="box stat"><div class="box-title">Before the class</div>Open the page once on the projector computer with internet, so the browser caches
Python (Pyodide). The LLM cells (section 13) are not run in the browser: their real outputs, recorded with qwen3:8b and llama3.2:3b through Ollama on
16 Dec 2026, are shown. In Colab they run live if Ollama or an API key is set up, and otherwise replay the recording.</div>
</div></div>
'''

EXTRA_TITLE = "Interactive explorers"
EXTRA_TOC = [("c-loop", "C1 · Agent-loop animator"), ("c-costloss", "C2 · Cost–loss and value of information"),
             ("c-escalate", "C3 · How sure before you escalate?")]
EXTRA = f'''
<section class="part s1" id="explorer"><div class="part-head"><span class="tag">Part C</span><h1>Interactive explorers</h1></div>
<p class="part-sub">These run in your browser without Python. Every number was computed by the executed notebook, and the LLM runs are the real
recorded calls of {DATA["llm_calls"]["n"]} model requests ({DATA["llm_calls"]["seconds"]} s of model time).</p>

<h2 id="c-loop">C1 · Agent-loop animator: replay a run step by step</h2>
<p>Pick a run: the notebook's scripted policy on six conversations, or a real recorded run of qwen3:8b or llama3.2:3b with the same six tools. Press
<b>Next ▶</b> or <b>Play</b>. Left: the conversation as the agent lives it (user, think, act, observe, answer). Right: the phase of the loop and the exact
JSON passed at this step.</p>
<div class="controls"><label class="grow">run <select id="ag-run"></select></label>
<button class="btn ghost" id="ag-prev" type="button">◀ Prev</button><button class="btn" id="ag-next" type="button">Next ▶</button>
<button class="btn ghost" id="ag-play" type="button">⏵ Play</button><button class="btn ghost" id="ag-end" type="button">Show all</button>
<button class="btn ghost" id="ag-reset" type="button">Reset</button><span id="ag-count" class="small"></span></div>
<div class="ag-grid"><div id="ag-log" class="ag-log"></div>
<div><div id="ag-loop"></div><div class="small"><b id="ag-json-title">JSON at this step</b></div><pre class="json" id="ag-json"></pre></div></div>
<p class="stats" id="ag-meta"></p>
<div class="box try"><div class="box-title">Try</div>Replay the scripted Basavaraj run and the qwen3:8b run side by side: both call <code>blight_risk</code> and
<code>cost_loss</code> with p = 0.8287 and both learn that it rained {k("rain_today")} mm. Then read their final answers. Which one would you send to a farmer?</div>

<h2 id="c-costloss">C2 · Cost–loss and value of information</h2>
<p>The probability comes from the real Dharwad weather of August 2025 (the notebook's Bayes path from a 10 % prior on 1 August), or set it by hand.
Change the costs, the reliability of the farmer's answer (sensitivity, specificity) and the risk aversion. With the defaults on 19 August the
numbers equal the notebook's (checked automatically when the page is tested).</p>
<div class="controls">
<label>date <input id="cl-day" type="range" min="1" max="31" step="1" value="19"> <span id="cl-day-val"></span></label>
<label><input id="cl-les" type="checkbox"> farmer reports lesions (odds × 3)</label>
<label><input id="cl-hand" type="checkbox"> set p by hand</label>
<label>p <input id="cl-p" type="range" min="0" max="1" step="0.005" value="0.5"> <span id="cl-p-val"></span></label></div>
<div class="controls">
<label>C <input id="cl-C" type="range" min="250" max="5000" step="50" value="1500"> <span id="cl-C-val"></span></label>
<label>L <input id="cl-L" type="range" min="1000" max="20000" step="250" value="7500"> <span id="cl-L-val"></span></label>
<label>sensitivity <input id="cl-sens" type="range" min="0.5" max="0.99" step="0.01" value="0.75"> <span id="cl-sens-val"></span></label>
<label>specificity <input id="cl-spec" type="range" min="0.5" max="0.99" step="0.01" value="0.75"> <span id="cl-spec-val"></span></label>
<label>risk aversion a (per ₹1000) <input id="cl-a" type="range" min="0" max="0.6" step="0.02" value="0"> <span id="cl-a-val"></span></label>
<button class="btn ghost" id="cl-reset" type="button">Reset</button></div>
<div class="grid2"><div id="cl-plot1" class="plot"></div><div id="cl-plot2" class="plot"></div></div>
<p class="stats" id="cl-stats"></p>
<div class="box try"><div class="box-title">Try</div>Move the date to 12 August: the answer to &ldquo;do you see lesions?&rdquo; can now change the advice,
and the question has value. Raise sensitivity and specificity to 0.9 on 19 August: a trained field visit is worth something even where the farmer's
answer was not. Raise the risk aversion and watch the threshold move left.</div>

<h2 id="c-escalate">C3 · How sure before you escalate?</h2>
<p>The 42 test questions (30 in scope, 12 out of scope, written for teaching), with the best cosine to the 55 advisory notes from <b>bge</b> sentence
embeddings (computed with PyTorch at build time) or <b>TF-IDF</b> (computed in the notebook). Questions left of &tau; are handed to a person. Set what a
wrong answer and a needless hand-off cost you, and see which &tau; is cheapest.</p>
<div class="controls"><label><input type="radio" name="es-ret" value="bge" checked> bge embeddings</label>
<label><input type="radio" name="es-ret" value="tfidf"> TF-IDF</label>
<label class="grow">τ <input id="es-tau" type="range" min="0" max="1" step="0.01" value="0.62"> <span id="es-tau-val"></span></label>
<label>cost of a wrong answer <input id="es-cw" type="range" min="1" max="20" step="1" value="5"> <span id="es-cw-val"></span></label>
<label>cost of a needless hand-off <input id="es-ch" type="range" min="1" max="20" step="1" value="1"> <span id="es-ch-val"></span></label></div>
<div class="grid2"><div id="es-plot1" class="plot"></div><div id="es-plot2" class="plot"></div></div>
<p class="stats" id="es-stats"></p>
<details><summary>All 42 questions at this threshold</summary><div class="es-wrap"><table class="plain wide esq"><thead><tr><th>question</th><th>scope</th><th>best cosine</th><th>agent</th></tr></thead>
<tbody id="es-table"></tbody></table></div></details>
<div class="box warn"><div class="box-title">Read with care</div>42 questions is a small test set, and it was written for teaching. A threshold chosen on
it will look better on it than on tomorrow's questions; check it on new ones. For farmers a wrong answer is usually costlier than a call back from
the KVK, which pushes &tau; up.</div>
</section>
'''

DATA_FILES = ["weather_dharwad_2025.csv", "advisory_kb.csv", "s1_scope_questions.csv", "s1_llm_runs.json"]
PACKAGES = ["numpy", "pandas", "scipy", "matplotlib", "scikit-learn"]
MICROPIP = []
SCRIPTS = ["s1_data.js", "s1_flows.js", "s1_explorer.js"]
GA = ("GA_Notes_How_Agents_Work.png", "Graphical abstract · How an agent works: the language model, tools, the loop, memory, grounding, guardrails and the decision rule, with the real numbers of this page.")
FILES_TABLE = [
    ("weather_dharwad_2025.csv", "Real NASA POWER daily weather for Dharwad (15.46 N, 75.01 E), 2025: T2M, T2M_MAX, T2M_MIN, RH2M, PRECTOTCORR, WS2M, ALLSKY_SFC_SW_DWN."),
    ("advisory_kb.csv", "55 short advisory notes (chunk_id, crop, category, title, text): <b>paraphrased and illustrative, written for teaching</b>; verify "
                        "against the University / ICAR Package of Practices before any field use."),
    ("s1_scope_questions.csv", "42 test questions written for teaching (30 in scope with their gold notes, 12 out of scope), with the best bge-base-en-v1.5 "
                               "cosine to the notes, the note it points to and whether that note is a gold one (computed at build time)."),
    ("s1_llm_runs.json", "The recorded agent runs of qwen3:8b and llama3.2:3b (Ollama, temperature 0, seed 42, 16 Dec 2026): every tool call, tool result and final answer."),
    ("s1_replay.json", "Every recorded model request and reply, keyed by a hash of model + messages + tools; the notebook replays them when no model is connected."),
]
REFERENCES = '''
<li>Weizenbaum J. (1966) ELIZA: a computer program for the study of natural language communication between man and machine. <em>Communications of the ACM</em> 9(1): 36-45.</li>
<li>Sprague R.H. (1980) A framework for the development of decision support systems. <em>MIS Quarterly</em> 4(4): 1-26.</li>
<li>Parasuraman R., Sheridan T.B., Wickens C.D. (2000) A model for types and levels of human interaction with automation. <em>IEEE Transactions on Systems, Man, and Cybernetics A</em> 30(3): 286-297.</li>
<li>Vaswani A. et al. (2017) Attention is all you need. <em>Advances in Neural Information Processing Systems</em> 30.</li>
<li>Holtzman A., Buys J., Du L., Forbes M., Choi Y. (2020) The curious case of neural text degeneration. <em>ICLR 2020</em>.</li>
<li>Lewis P. et al. (2020) Retrieval-augmented generation for knowledge-intensive NLP tasks. <em>Advances in Neural Information Processing Systems</em> 33.</li>
<li>Yao S., Zhao J., Yu D., Du N., Shafran I., Narasimhan K., Cao Y. (2023) ReAct: synergizing reasoning and acting in language models. <em>ICLR 2023</em>.</li>
<li>Schick T. et al. (2023) Toolformer: language models can teach themselves to use tools. <em>Advances in Neural Information Processing Systems</em> 36.</li>
<li>Ji Z. et al. (2023) Survey of hallucination in natural language generation. <em>ACM Computing Surveys</em> 55(12): 1-38.</li>
<li>Thompson J.C. (1952) On the operational deficiencies in categorical weather forecasts. <em>Bulletin of the American Meteorological Society</em> 33: 223-226.</li>
<li>Murphy A.H. (1977) The value of climatological, categorical and probabilistic forecasts in the cost-loss ratio situation. <em>Monthly Weather Review</em> 105: 803-816.</li>
<li>Richardson D.S. (2000) Skill and relative economic value of the ECMWF ensemble prediction system. <em>Quarterly Journal of the Royal Meteorological Society</em> 126: 649-667.</li>
<li>Raiffa H., Schlaifer R. (1961) <em>Applied Statistical Decision Theory</em>. Harvard University, Boston.</li>
<li>Pratt J.W. (1964) Risk aversion in the small and in the large. <em>Econometrica</em> 32: 122-136.</li>
<li>Gigerenzer G., Hoffrage U. (1995) How to improve Bayesian reasoning without instruction: frequency formats. <em>Psychological Review</em> 102: 684-704.</li>
<li>Kaufman S., Rosset S., Perlich C., Stitelman O. (2012) Leakage in data mining: formulation, detection, and avoidance. <em>ACM Transactions on Knowledge Discovery from Data</em> 6(4): 15.</li>
<li>Xiao S., Liu Z., Zhang P., Muennighoff N. (2023) C-Pack: packaged resources to advance general Chinese embedding. arXiv:2309.07597 (the bge embedding models).</li>
<li>Qwen Team (2024) Qwen2.5 technical report. arXiv:2412.15115. Qwen Team (2025) Qwen3 technical report. arXiv:2505.09388. Grattafiori A. et al. (2024) The Llama 3 herd of models. arXiv:2407.21783.</li>
<li>Government of India (2023) The Digital Personal Data Protection Act, 2023.</li>
<li>NASA Langley Research Center, POWER Project (Prediction Of Worldwide Energy Resources): daily agroclimatology data through the POWER API (public domain).</li>
<li>Open-source tools: Ollama (local model server), scikit-learn, pandas, matplotlib, PyTorch and Hugging Face Transformers (build time only); Pyodide (in-browser Python); Plotly.js.</li>
'''


def glance(keys):
    a = keys.get("1", {})
    if not a:
        return ""
    return f'''<div class="glance">
 <div class="stat-tile"><div class="num">{a["p19_w"]} → {a["p19"]}</div><div class="lbl">chance of maize leaf blight at Dharwad on 19 Aug 2025: {a["fav19"]} of {a["ndays19"]} favourable days, then the farmer's lesion report (Bayes, odds × 3)</div></div>
 <div class="stat-tile"><div class="num">₹{a["saving19"]} / acre</div><div class="lbl">expected saving from spraying (C = ₹1,500, L = ₹7,500, act if p &gt; 0.20); it rained {a["rain_today"]} mm, so: spray on {a["dry_day"]}</div></div>
 <div class="stat-tile"><div class="num">₹{a["evsi19"]} vs ₹{a["evpi19"]}</div><div class="lbl">value of asking "do you see lesions?" on 19 Aug vs perfect information: the answer cannot change the decision (useful on {a["n_worth"]} days of August)</div></div>
 <div class="stat-tile"><div class="num">{a["bge_esc_out"]}/12 vs {a["tf_esc_out"]}/12</div><div class="lbl">out-of-scope test questions handed to a person by bge (τ = 0.62) vs TF-IDF (τ = {a["tau_tfidf"]}), each losing {a["bge_esc_in"]} of 30 in-scope questions</div></div>
 <div class="stat-tile"><div class="num">{a["q_traced"]}/{a["q_nums"]} traceable</div><div class="lbl">numbers in qwen3:8b's recorded answer that come from a tool, yet it advised spraying today, in the rain</div></div>
 <div class="stat-tile"><div class="num">{a["l_tools"]} tool, "{a["l_bad_num"]} %"</div><div class="lbl">llama3.2:3b called one tool, skipped the decision rule, and reported a probability found in no tool output</div></div>
</div>'''
