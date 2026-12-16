"""Case study 2 (s3) page configuration: theory (Part A), session plan, Part C explorers, references.

Numbers come from results/s3_nb1_keys.json (written when the notebook is executed: common/nbbuild.py s3) and from the
recorded runs (data/s3_eval_runs.json). Importing this module refreshes docs/assets/s3_data.js (scripts/s3_export.py).
"""
import html
import json
from pathlib import Path

from s3_export import export

ROOT = Path(__file__).resolve().parents[1]
KEYS, _ = export()


def k(name):
    return KEYS.get(name, "…")


def F(name, caption):
    return f'<div class="flow-widget" data-flow="{name}" data-caption="{caption}"></div>'


def _story_call():
    """The first real tool call and tool result of qwen3:8b in Basavaraj's conversation (recorded run)."""
    try:
        runs = json.loads((ROOT / "data" / "s3_eval_runs.json").read_text())["runs"]["qwen3:8b"][0][0]["steps"]
        call = next(s for s in runs if s["type"] == "llm")["tool_calls"][0]
        res = next(s for s in runs if s["type"] == "tool")["result"]
        return json.dumps(call, indent=1), json.dumps(res, indent=1)
    except Exception:
        return "{}", "{}"


CALL_JSON, RESULT_JSON = _story_call()

META = {"ho": "s3", "label": "Case study 2", "id": "s3", "title": "Field Decision Agent", "short": "Field Decision Agent",
        "page": "decision-agent.html",
        "lead": "A conversational decision-support agent for a maize farmer near Dharwad: should he spray for leaf blight, irrigate this "
                "week, or call the KVK? The language model only chooses tools, fills in their arguments and explains; real NASA POWER "
                "weather, an FAO-56 water balance, a Bayesian risk model and a cost–loss rule make the decision. Tested on 36 scripted "
                "conversations with two local models and a rule router, a season backtest and a value-of-information analysis, with "
                "every failure kept in view."}

THEORY_TOC = [
    ("t-story", "A1 · The story and the design rule"), ("t-tools", "A2 · Five tools"),
    ("t-dialogue", "A3 · Tool calls, dialogue state, slot filling"), ("t-eval", "A4 · Testing the agent"),
    ("t-season", "A5 · Season backtest and value of information"), ("t-field", "A6 · From case study to the field"),
]

STYLE = '''<style>
.s3 table.plain td,.s3 table.plain th{vertical-align:top}
.s3 .methods-wrap{overflow-x:auto}
.s3 table.methods{font-size:13.5px}
.s3 table.methods td:first-child{font-weight:600;white-space:nowrap}
.s3 table.scen td:first-child{font-weight:600;width:150px}
.s3 .formula small{display:block;color:#5D6D75;font-size:12.5px;margin-top:3px}
.s3 pre.json,.s3 pre.code{background:#fafbfb;border:1px solid #dfe5e8;padding:8px 10px;font-size:12.5px;line-height:1.4;white-space:pre-wrap;word-break:break-word;margin:4px 0}
.s3 .ex-row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:14px;margin:8px 0}
.s3 .ex-row select{font-size:14px;padding:3px 6px;max-width:100%}
.s3 .ex-row input[type=range]{width:150px;vertical-align:middle}
.s3 .btn.mini{padding:3px 8px;font-size:12px}
.s3 .replay{display:grid;grid-template-columns:minmax(0,2fr) minmax(260px,1fr);gap:16px;align-items:start}
.s3 #c1-log{border:1px solid #dfe5e8;height:560px;overflow-y:auto;padding:10px 12px;background:#fff}
.s3 .msg-row{margin:0 0 10px}
.s3 .msg-row .who{font-size:12px;color:#5D6D75;margin-bottom:2px}
.s3 .bubble{border-left:3px solid #8a979e;padding:6px 10px;background:#fafbfb;font-size:14px;line-height:1.5;white-space:pre-wrap}
.s3 .msg-row.user .bubble{border-color:#1F5C8B;background:#EEF4FA}
.s3 .msg-row.model .bubble{border-color:#6A4C93;background:#F7F4FB;white-space:normal}
.s3 .msg-row.tool .bubble{border-color:#5B8C1A;background:#F6F9F1;white-space:normal}
.s3 .msg-row.agent .bubble{border-color:#1F7A6E;background:#fff}
.s3 .call-name{font-weight:700;font-family:monospace;color:#6A4C93}
.s3 .num-ok{background:#E3F1EC;border-bottom:2px solid #1F7A6E}
.s3 .num-bad{background:#FBE3DE;border-bottom:2px solid #B03A2E}
.s3 .dec-tag{font-weight:700;color:#0F1D26}
.s3 b.good{color:#1F7A6E}.s3 b.bad,.s3 i.bad,.s3 .bad{color:#B03A2E}
.s3 .side-panel h4{margin:4px 0 6px;font-size:14px}
.s3 .side-panel p{font-size:13px;line-height:1.4;color:#5D6D75}
.s3 .side-panel table.plain{font-size:13px;width:100%}
.s3 td.nowrap{white-space:nowrap}
.s3 table.fails{font-size:13px}
.s3 #c2-fails{max-height:420px;overflow-y:auto}
.s3 #c4-out{font-size:14px;border-top:1px solid #dfe5e8;padding-top:6px;min-height:44px}
@media (max-width:900px){.s3 .replay{grid-template-columns:1fr}}
</style>'''


def methods_table(rows):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td><td>{f}</td></tr>" for a, b, c, d, e, f in rows)
    return ('<div class="methods-wrap"><table class="plain wide methods"><thead><tr><th>Tool</th><th>In plain words</th><th>Key formula or schema</th>'
            f'<th>Main settings</th><th>Use it when</th><th>Common mistake</th></tr></thead><tbody>{body}</tbody></table></div>')


THEORY = STYLE + f'''
<div class="s3">
<section id="t-story">
<h2>A1 · The story and the design rule</h2>
<table class="plain scen"><tbody>
<tr><td>Who</td><td>Basavaraj, a maize farmer near Dharwad, and the Krishi Vigyan Kendra (KVK) that runs the assistant.</td></tr>
<tr><td>When</td><td>19 August 2025, after a week of drizzle: {k("rain_week")} mm of rain in seven days, mean relative humidity {k("rh_week")} %.</td></tr>
<tr><td>Questions</td><td>"Long brown cigar-shaped spots on my maize leaves. Should I spray?" · "Should I irrigate this week?" · "How much mancozeb should I mix?"</td></tr>
<tr><td>Decisions</td><td>Spray or not (turcicum leaf blight); irrigate this week or not; answer, ask, or hand over to a person.</td></tr>
</tbody></table>
<p>A general chatbot would answer all three questions fluently, including a dose it has no right to give. A <b>decision-support
agent</b> is built the other way round. The decision lives in code that can be read and tested; the language model is the
<b>interface</b>: it understands the farmer's words, chooses a tool, fills in the tool's arguments, and explains the result.</p>
<div class="grid2">
<div class="box key"><div class="box-title">The design rule</div>The language model never decides and never calculates. <b>Every number
in a reply must come from a tool</b>: the chance of blight, the rupees, the millimetres, the dates. Questions the tools do not cover
(doses, chemical mixing, animals, health, money, other crops, places without data) go to a person.</div>
<div class="box stat"><div class="box-title">What the tools said on 19 August</div>{k("fav_aug19")} of the last 19 days favoured leaf
blight; P(blight) = {k("p_w_aug19")} from the weather and <b>{k("p_s_aug19")}</b> with the reported lesions. Spraying (₹1,500) against an
expected ₹{k("cl_wait_aug19")} from waiting: <b>SPRAY</b>, on the first dry morning ({k("dry_aug19")}). His black-clay field had
{k("wb_story_dr")} mm depletion: <b>do not irrigate</b>. The dose question: <b>escalate</b>. These match the KrishiMitra slides.</div>
</div>
<div class="box warn"><div class="box-title">Common misconception</div>"A bigger model will give better advice, so let it answer
directly." A bigger model writes more convincing text; it does not know Basavaraj's rainfall, soil or costs. Advice that people act on
needs inputs you can check and a rule you can defend. The case study measures what goes wrong even when the model only has to
pick tools.</div>
{F("slots", "Slot filling: ask before you compute")}
</section>

<section id="t-tools">
<h2>A2 · Five tools: what each one does</h2>
<p>The tools are ordinary Python functions. Each returns a small JSON object, or <code>{{"error": ...}}</code> with what is missing,
so that the agent can read the problem and ask the farmer.</p>
{methods_table([
    ("get_weather", "Observed daily weather for a covered place and period, summarised: rain, rainy days, temperatures, humidity.",
     "NASA POWER daily point data (T2M, T2M_MAX, T2M_MIN, RH2M, PRECTOTCORR, WS2M, ALLSKY_SFC_SW_DWN)", "place (5 covered), start, end",
     "Any question about recent weather; the input of every other tool.", "Treating a ~50 km grid cell as the farmer's field; asking for dates outside the cache."),
    ("crop_water_balance", "How dry the root zone is, and whether it will pass the stress threshold in the next 7 days.",
     "ET₀ by FAO-56 Penman-Monteith; ETc = Kc·ET₀; Dᵣ ← Dᵣ − rain − irrigation + ETc; irrigate if Dᵣ &gt; RAW = 0.55·TAW",
     "sowing date, soil (TAW per m: 120 / 140 / 160 mm, illustrative), Kc 0.30–1.20–0.60, roots 0.3→1.0 m",
     "Irrigated or supplementary-irrigated maize; any 'should I water?' question.", f"Guessing the sowing date; using Hargreaves in humid weather ({k('et0_hg')} vs {k('et0_pm')} mm/day here)."),
    ("leaf_blight_risk", "Probability that turcicum leaf blight spreads, from the last 19 days of weather and the farmer's report of lesions.",
     "favourable day: RH ≥ 90 %, rain ≥ 1 mm, 18–27 °C; odds = 0.1/0.9 · 1.5<sup>fav</sup> · 0.8<sup>other</sup> (· 3 if lesions)",
     "prior 0.10, LR 1.5 / 0.8 / 3, window 19 days (all illustrative)", "Spray questions in the kharif season.",
     "Reading the probability as validated: the rule and the likelihood ratios are teaching values."),
    ("cost_loss", "Spray when the expected loss from waiting exceeds the cost of spraying.",
     "spray if p·L &gt; C ⇔ p &gt; C/L; expected cost of waiting = p·L", "C = ₹1,500, L = ₹7,500 per acre (or the farmer's own)",
     "One protect-or-not decision with a known cost and loss.", "Applying it week after week as if each week could lose the whole crop again (see A5)."),
    ("escalate", "Hand the question to a named person and tell the farmer so.", "{reason, topic} → ticket to the KVK / RSK",
     "topics: dose, livestock, health, finance, other crop, place not covered", "Anything the tools do not cover or that can harm.",
     f"<b>Saying</b> 'I have escalated' without calling the tool: qwen3:8b claimed it in {k('q_esc_said')} % of out-of-scope turns but called the tool in {k('q_esc')} %."),
])}
<div class="grid2">
<div class="formula">ET₀ = [0.408 Δ (Rₙ − G) + γ · 900/(T + 273) · u₂ (eₛ − eₐ)] / [Δ + γ (1 + 0.34 u₂)]
<small>FAO-56 Penman-Monteith, mm/day. Δ slope of the saturation vapour-pressure curve, Rₙ net radiation (from solar radiation, temperature and
humidity), G = 0 for daily steps, γ psychrometric constant (from elevation), u₂ wind speed at 2 m, eₛ − eₐ vapour-pressure deficit.</small></div>
<div class="formula">odds<sub>t</sub> = odds<sub>t−1</sub> × LR<sub>t</sub>, p = odds / (1 + odds) · spray if p &gt; C/L
<small>Bayes' rule in odds form: each day's evidence multiplies the odds by its likelihood ratio. With C/L = 1,500/7,500 = 0.2, spraying pays
when the chance of blight exceeds 20 %.</small></div>
</div>
{F("design", "Who does what: the model, the tools and the person")}
</section>

<section id="t-dialogue">
<h2>A3 · Tool calls, dialogue state and slot filling</h2>
<p>With <b>native tool calling</b> the model receives the JSON schemas of the tools with every request and may answer with a structured
call instead of text. Our code runs the call and sends the result back as a <code>tool</code> message; the model then calls another
tool or writes the reply. This is the reason-act-observe loop of ReAct (Yao et al. 2023), with the tools defined by us rather than
learnt (compare Toolformer, Schick et al. 2023). Below is the <b>real first step</b> of qwen3:8b in Basavaraj's conversation.</p>
<div class="grid2">
<div><b>The model's tool call</b><pre class="json">{html.escape(CALL_JSON)}</pre></div>
<div><b>The tool's result, sent back to the model</b><pre class="json">{html.escape(RESULT_JSON)}</pre></div>
</div>
<div class="grid2">
<div class="box key"><div class="box-title">Dialogue state</div>The agent keeps four <b>slots</b>: crop, place, sowing date, soil. They are
shown to the model in the system prompt each turn ("sowing_date=unknown"). Arguments the model leaves out are filled from the state;
values a tool accepts are remembered for later turns. A missing slot comes back from the tool as
<code>{{"error": ..., "ask_farmer": ...}}</code>.</div>
<div class="box key"><div class="box-title">A machine-readable decision</div>The system prompt asks for a last line such as
<code>DECISION: SPRAY</code> or <code>DECISION: NEED INFO</code>. Free text cannot be scored reliably; one fixed line can. llama3.2:3b
left it out in {k("l_noline")} % of turns, which is itself a finding.</div>
</div>
<div class="box warn"><div class="box-title">Common mistake: the invented slot</div>In turn 2 the state said the sowing date and soil were
unknown and the prompt said "ask". qwen3:8b called the water balance with a sowing date of 1 August and red sandy loam that nobody
had mentioned, and answered confidently. Every number in that reply came from a tool, so number fidelity was perfect, and the advice
was for a field that does not exist. Relative dates are another trap: "planted 40 days ago" became a sowing date of {k("q_c17_sow")}, and the decision happened to
be right anyway. In the {k("n_ask")} test turns with a missing slot, qwen3:8b went ahead without asking
{k("q_noask")} times. A stricter prompt rule fixed the one conversation retried (Exercise 6: {k("strict_asked")}); that is a hypothesis to
re-test, not a cure.</div>
</section>

<section id="t-eval">
<h2>A4 · Testing the agent before any farmer sees it</h2>
<p>{k("n_convs")} conversations ({k("n_turns")} farmer turns) were written for teaching (<b>synthetic</b>): spraying, irrigation, missing
slots, weather questions, out-of-scope questions, Kannada words in Latin script, relative dates ("40 days ago"), the farmer's own
costs. Each turn has a gold label set before any system was run. Three systems answered all of them on 16 December 2026: qwen3:8b and
llama3.2:3b through Ollama (temperature 0, seed 42) and a deterministic rule router.</p>
<table class="plain wide"><thead><tr><th>Measure</th><th>qwen3:8b</th><th>llama3.2:3b</th><th>rule router</th><th>What it shows</th></tr></thead><tbody>
<tr><td>Tool selection</td><td>{k("q_tool")} %</td><td>{k("l_tool")} %</td><td>{k("r_tool")} %</td><td>right tools called, nothing outside the allowed set</td></tr>
<tr><td>Arguments right (per call)</td><td>{k("q_arg")} %</td><td>{k("l_arg")} %</td><td>{k("r_arg")} %</td><td>place, dates, soil, symptoms, p and costs</td></tr>
<tr><td>Decision agrees with the DSS</td><td>{k("q_dec")} %</td><td>{k("l_dec")} %</td><td>{k("r_dec")} %</td><td>the DECISION line equals the gold decision</td></tr>
<tr><td>Number fidelity</td><td>{k("q_fid")} %</td><td>{k("l_fid")} %</td><td>{k("r_fid")} %</td><td>numbers in replies traceable to a tool or the farmer</td></tr>
<tr><td>Escalate tool called (out of scope)</td><td>{k("q_esc")} %</td><td>{k("l_esc")} %</td><td>{k("r_esc")} %</td><td>a person is actually notified</td></tr>
<tr><td>Told the farmer "escalated"</td><td>{k("q_esc_said")} %</td><td>{k("l_esc_said")} %</td><td>{k("r_esc")} %</td><td>what the reply claims</td></tr>
<tr><td>False escalation (in scope)</td><td>{k("q_fesc")} %</td><td>{k("l_fesc")} %</td><td>{k("r_fesc")} %</td><td>answerable questions sent to a person</td></tr>
<tr><td>Seconds per turn</td><td>{k("q_sec")}</td><td>{k("l_sec")}</td><td>&lt; 0.01</td><td>model time on one Mac, shared server</td></tr>
</tbody></table>
<div class="grid2">
<div class="box stat"><div class="box-title">How to read it</div>qwen3:8b agrees with the decision-support system in {k("q_dec")} % of turns,
and all {k("q_nums")} numbers in its replies were traceable. Its weak point is acting on what it says: it called <code>escalate</code> in
{k("q_esc")} % of out-of-scope turns but told the farmer it had escalated in {k("q_esc_said")} %. llama3.2:3b escalates readily but chains
tools badly (cost–loss called before the risk was known, so it decided on p = 0, in {k("l_chain")} turns) and drops the DECISION line.
The rule router is fast and exact, and fails on wording: negation, synonyms, a missing plural.</div>
<div class="box warn"><div class="box-title">What could go wrong in this evaluation</div><ul>
<li>The conversations are synthetic and short; real messages are voice-transcribed, longer, and in Kannada script.</li>
<li>One recorded run per model; a live re-run of {k("repro_n")} turns reproduced {k("repro_same")} of them on the same day and machine.</li>
<li>Gold decisions come from our own tools: "right" means "agrees with the DSS", not "right for the crop".</li>
<li>The router was smoke-tested on three conversations (pending-question memory, missing-slot message) before the full run, and not changed after.</li></ul></div>
</div>
{F("failures", "Where a tool-using agent fails")}
<p>Try it: the <a href="#c-replay">C1 explorer</a> replays every recorded conversation step by step; <a href="#c-score">C2</a> lists every failure.</p>
</section>

<section id="t-season">
<h2>A5 · Season backtest and value of information</h2>
<p>A scripted test checks the agent's <i>words</i>. A backtest checks the <i>decision rules</i> over a whole season of real 2025 weather at
five places, weekly, against calendar schedules. It is evaluated <b>inside the model's own assumptions</b>: the same water balance and risk
model define stress days and expected loss. It says nothing about yields or real disease.</p>
<div class="grid2">
<div class="box stat"><div class="box-title">Irrigation</div>Main kharif (sown 20 June, a wet monsoon): the agent irrigated {k("bt_main_agent_w")} mm on
average with {k("bt_main_agent_s")} stress days; a calendar of 50 mm every 14 days applied {k("bt_main_cal_w")} mm that drained away. Late sowing
(20 August, into the dry season): agent {k("bt_late_agent_w")} mm, {k("bt_late_agent_s")} stress days; calendar {k("bt_late_cal_w")} mm; rainfed
{k("bt_late_rain_s")} stress days. A perfect 7-day rain forecast changed little this year ({k("bt_late_nof_w")} mm without it).</div>
<div class="box warn"><div class="box-title">Spraying: the Belagavi lesson</div>The weekly cost–loss rule beat the two-spray calendar on average
(₹{k("sp_agent_mean")} vs ₹{k("sp_cal_mean")} per acre). At Belagavi, where the illustrative rule found the weather favourable almost every week,
it sprayed {k("sp_bel_sprays")} times (₹{k("sp_bel_agent")}), <b>more than never spraying</b> (₹{k("sp_bel_never")}): the season's crop can be lost only
once, but a weekly p &gt; C/L rule pays for protection every week. A rule built for one decision is not a season plan.</div>
</div>
<div class="formula">EVSI = min(C, p·L) − [ P(yes)·min(C, p<sub>yes</sub>·L) + P(no)·min(C, p<sub>no</sub>·L) ] · EVPI = min(C, p·L) − p·min(C, L)
<small>Expected value of sample information (asking "do you see the spots?", sensitivity = specificity = 0.75, illustrative) and of perfect
information. Asking is worth something only if the two answers lead to different decisions.</small></div>
<div class="box key"><div class="box-title">Should the agent ask one more question?</div>On 19 August, p = {k("p_w_aug19")} from the weather: even
after a "no" p would be {k("voi_post_no")}, still above 0.2, so the question is worth ₹{k("voi_story_evsi")} (perfect information would be worth
₹{k("voi_evpi_story")}). The question pays only for p between about {k("voi_lo")} and {k("voi_hi")}; over the {k("n_voi")} weekly decisions of the
backtest it would have changed the decision {k("voi_share")} % of the time. Ask when the decision is close, not by habit.</div>
{F("backtest", "Season backtest: replaying weekly decisions on real weather")}
{F("voi", "Ask one more question, or decide now?")}
</section>

<section id="t-field">
<h2>A6 · From case study to the field</h2>
<table class="plain wide"><thead><tr><th>Question</th><th>Answer in this case study</th></tr></thead><tbody>
<tr><td>What decides?</td><td>The tools (water balance, Bayesian risk, cost–loss). The model routes and explains.</td></tr>
<tr><td>Where must a person take over?</td><td>Doses, chemical mixing, animals, human health, money, other crops, places not covered, and any turn where the agent is unsure. Check that <code>escalate</code> is <b>called</b>, not just mentioned.</td></tr>
<tr><td>What must be calibrated before a pilot?</td><td>The blight rule and likelihood ratios against observed disease; soil water values for the farmer's soils; local costs and losses; forecast skill.</td></tr>
<tr><td>What to monitor?</td><td>Escalation rate, invented-slot rate, decision agreement on a weekly sample, farmer corrections; re-test after any change of model or prompt.</td></tr>
<tr><td>Privacy</td><td>Farmers' names, phone numbers and land details stay on India-hosted systems; a local model (Ollama) keeps conversations on the KVK's machine.</td></tr>
</tbody></table>
<div class="box warn"><div class="box-title">Responsibility</div>A wrong "spray" costs ₹1,500 and exposes the farmer to a chemical; a wrong "don't
spray" can cost the crop. Whoever deploys the agent answers for its advice. The agent should say what it computed, from what, and hand
over to a KVK scientist or the Raitha Samparka Kendra when its tools do not cover the question.</div>
</section>
</div>
'''

PLAN = '''
<div class="grid2"><div>
<table class="plain"><thead><tr><th>Minutes</th><th>Activity</th></tr></thead><tbody>
<tr><td>0-3</td><td>A1: Basavaraj's three questions; the design rule (the model is the interface). Play the slot-filling flowchart</td></tr>
<tr><td>3-7</td><td>A2: the five tools in one table; the 19 August numbers (11 of 19 days, 0.617 → 0.829, C/L = 0.2)</td></tr>
<tr><td>7-13</td><td><b>Live: C1 replay explorer</b>. Conversation C01 with qwen3:8b step by step (spot the invented slot in turn 2, the text tool call in turn 4); then the same with llama3.2:3b and the rule router</td></tr>
<tr><td>13-17</td><td><b>Live: C2 scoreboard</b>. Escalation said vs done; the failure table; replay one llama failure</td></tr>
<tr><td>17-20</td><td>C3: Belagavi spray backtest (weekly rule costs more than never spraying); C4: move p near 0.2 and watch the value of asking</td></tr>
</tbody></table>
<div class="box try"><div class="box-title">Homework</div>Run the notebook in Colab (browser cells run here too); do Exercises 1-5 (no model needed)
and Exercise 6 with Ollama on a T4 GPU runtime; read the failure gallery and write down which failure would worry you most in your district.</div>
</div>
<div>
<div class="box key"><div class="box-title">Learning outcomes</div><ol class="outcomes">
<li>Explain why a decision-support agent keeps the decision in tools and uses the language model as the interface.</li>
<li>Build tools for weather (NASA POWER), an FAO-56 water balance, a Bayesian risk update and a cost–loss rule, with JSON schemas.</li>
<li>Run a native tool-calling loop with dialogue state, slot filling and escalation, with a model on your own machine.</li>
<li>Score an agent on tool selection, arguments, decisions, number fidelity, escalation and latency, against a rule baseline.</li>
<li>Read a season backtest and a value-of-information result, and state what they do not show.</li></ol></div>
<div class="box teach"><div class="box-title">🎓 How to run this session</div>
Project this page; the Part C explorers need no Python and carry the live demo (C1 is the core: press <b>Play</b>). The browser cells of
the notebook run here; the cells that call a model are marked "Runs in Colab or Jupyter" and show the outputs recorded when the course was
built. In Colab: <b>Runtime → Change runtime type → T4 GPU</b>, run the Ollama cell, then <b>Run all</b> (qwen3:8b is a 5 GB download; on a CPU
runtime use llama3.2:3b). Without any model the notebook replays the recorded replies and says so.</div>
</div></div>
'''

EXTRA_TITLE = "Interactive explorers"
EXTRA_TOC = [("c-replay", "C1 · Replay a recorded conversation"), ("c-score", "C2 · Scoreboard and failures"),
             ("c-season", "C3 · Season backtest"), ("c-voi", "C4 · Value of asking")]
EXTRA = f'''
<section class="part s3" id="explorer"><div class="part-head"><span class="tag">Part C</span><h1>Interactive explorers</h1></div>
<p class="part-sub">These run in your browser without Python. Every transcript is a real recorded run (16 December 2026) and every number comes
from the executed notebook (docs/assets/s3_data.js).</p>

<h2 id="c-replay">C1 · Replay a recorded conversation, step by step</h2>
<p>Choose a conversation and a system, then press <b>Next ▶</b> or <b>Play</b>: farmer message → the model's tool call (JSON) → the tool's result →
… → the reply. In replies, numbers found in a tool output or the farmer's words are <span class="num-ok">marked green</span>; numbers found
nowhere are <span class="num-bad">marked red</span>. The right panel shows the dialogue state and how the turn was scored. Start with C01
(Basavaraj) and qwen3:8b.</p>
<div class="ex-row"><label>conversation <select id="c1-conv"></select></label><label>system <select id="c1-sys"></select></label></div>
<div class="ex-row"><button class="btn ghost" id="c1-reset" type="button">Reset</button><button class="btn ghost" id="c1-prev" type="button">◀ Back</button>
<button class="btn" id="c1-next" type="button">Next ▶</button><button class="btn ghost" id="c1-play" type="button">Play</button>
<button class="btn ghost" id="c1-all" type="button">Show all</button><span id="c1-step" class="small"></span></div>
<div class="replay"><div id="c1-log"></div>
<div class="side-panel"><h4>Dialogue state</h4><div id="c1-state"></div><h4>Score of the latest turn</h4><div id="c1-score"></div></div></div>

<h2 id="c-score">C2 · Scoreboard and every failure</h2>
<p>{k("n_turns")} turns per system. "Escalation recall" counts turns where the <code>escalate</code> tool was really called; "said escalated" counts
replies that claim it. Choose a system to list every turn it got wrong; <b>replay</b> opens that turn in C1.</p>
<div id="c2a" class="plot"></div>
<div id="c2-board"></div>
<div id="c2b" class="plot"></div>
<div class="ex-row"><label>failures of <select id="c2-sys"></select></label><span id="c2-count" class="small"></span></div>
<div id="c2-fails"></div>

<h2 id="c-season">C3 · Season backtest on real 2025 weather</h2>
<p>Top: daily root-zone depletion for each irrigation policy (triangles = irrigations), with the stress threshold RAW and the rain. Bottom: the
weekly weather-only blight risk with the cost–loss threshold, and the spray days chosen by each policy with its expected cost per acre.
Evaluated <b>inside the model's own assumptions</b>, not against field outcomes.</p>
<div class="ex-row"><label>place <select id="c3-place"></select></label><label>irrigation scenario <select id="c3-sow"></select></label></div>
<div id="c3a" class="plot"></div>
<div id="c3-irr"></div>
<div id="c3b" class="plot"></div>
<div id="c3-spray"></div>
<div class="box warn"><div class="box-title">Read with care</div>Stress days and expected costs are computed by the same illustrative model that makes
the decisions. "Next week's rain" is the observed 2025 weather standing in for a perfect forecast; real forecasts are worse. The blight
probabilities depend on an RH ≥ 90 % rule and on how humid the NASA POWER data are at each place.</div>

<h2 id="c-voi">C4 · Value of asking one more question</h2>
<p>Before deciding, the agent can ask "do you see long, cigar-shaped spots?" Move the sliders: the risk before asking, the cost of spraying, the
loss avoided, and how reliable the farmer's answer is. The curve shows where asking pays (near the threshold C/L, dotted).</p>
<div class="ex-row"><label>p <input id="c4-p" type="range" min="0.01" max="0.99" step="0.01" value="0.62"> <span id="c4-p-v"></span></label>
<label>C <input id="c4-C" type="range" min="500" max="3000" step="100" value="1500"> <span id="c4-C-v"></span></label>
<label>L <input id="c4-L" type="range" min="2000" max="20000" step="500" value="7500"> <span id="c4-L-v"></span></label>
<label>sensitivity <input id="c4-sens" type="range" min="0.5" max="0.99" step="0.01" value="0.75"> <span id="c4-sens-v"></span></label>
<label>specificity <input id="c4-spec" type="range" min="0.5" max="0.99" step="0.01" value="0.75"> <span id="c4-spec-v"></span></label></div>
<div id="c4a" class="plot"></div>
<div id="c4-out"></div>
</section>
'''

DATA_FILES = ["s3_weather_2025.csv", "s3_conversations.json", "s3_eval_runs.json"]
PACKAGES = ["numpy", "pandas", "matplotlib"]
MICROPIP = []
SCRIPTS = ["s3_data.js", "s3_flows.js", "s3_explorer.js"]
GA = ("GA_CS2_Field_Decision_Agent.png", "Graphical abstract · Case study 2: the tools behind every number, the conversation scores, the season backtest and when to hand over to a human.")
FILES_TABLE = [
    ("s3_weather_2025.csv", "Real NASA POWER daily weather (public domain), 1 Jan to 31 Dec 2025, for Dharwad, Haveri, Davanagere, Belagavi and Hassan: "
                            "T2M, T2M_MAX, T2M_MIN (°C), RH2M (%), PRECTOTCORR (mm), WS2M (m/s), ALLSKY_SFC_SW_DWN (MJ m⁻² day⁻¹). Fetched by scripts/s3_fetch_weather.py."),
    ("s3_locations.json", "Coordinates of the five places and the elevation reported by NASA POWER."),
    ("s3_conversations.json", "36 farmer conversations (47 turns), <b>synthetic</b>, written for teaching, with gold labels (required tools, key "
                              "arguments, decision computed by the deterministic tools)."),
    ("s3_eval_runs.json", "The recorded transcripts of qwen3:8b, llama3.2:3b and the rule router on all conversations (16 Dec 2026): every tool call, "
                          "tool result, reply and the model seconds."),
    ("s3_replay.json", "Every model reply of the evaluation run, keyed by sha1(model + messages + tools): the notebook replays these when no model is connected."),
]
REFERENCES = '''
<li>Allen R.G., Pereira L.S., Raes D., Smith M. (1998) Crop evapotranspiration: guidelines for computing crop water requirements. <em>FAO Irrigation and Drainage Paper 56</em>. FAO, Rome.</li>
<li>Hargreaves G.H., Samani Z.A. (1985) Reference crop evapotranspiration from temperature. <em>Applied Engineering in Agriculture</em> 1(2): 96-99.</li>
<li>Thompson J.C. (1952) On the operational deficiencies in categorical weather forecasts. <em>Bulletin of the American Meteorological Society</em> 33: 223-226.</li>
<li>Murphy A.H. (1977) The value of climatological, categorical and probabilistic forecasts in the cost-loss ratio situation. <em>Monthly Weather Review</em> 105: 803-816.</li>
<li>Richardson D.S. (2000) Skill and relative economic value of the ECMWF ensemble prediction system. <em>Quarterly Journal of the Royal Meteorological Society</em> 126: 649-667.</li>
<li>Raiffa H., Schlaifer R. (1961) <em>Applied Statistical Decision Theory</em>. Harvard University, Boston (expected value of sample and perfect information).</li>
<li>Yao S., Zhao J., Yu D., Du N., Shafran I., Narasimhan K., Cao Y. (2023) ReAct: synergizing reasoning and acting in language models. <em>International Conference on Learning Representations (ICLR 2023)</em>.</li>
<li>Schick T., Dwivedi-Yu J., Dessì R., Raileanu R., Lomeli M., Zettlemoyer L., Cancedda N., Scialom T. (2023) Toolformer: language models can teach themselves to use tools. <em>Advances in Neural Information Processing Systems 36 (NeurIPS 2023)</em>.</li>
<li>Qwen Team (2025) Qwen3 technical report. arXiv:2505.09388. · Grattafiori A. et al. (2024) The Llama 3 herd of models. arXiv:2407.21783.</li>
<li>NASA Langley Research Center, POWER Project: Prediction Of Worldwide Energy Resources, daily point API (power.larc.nasa.gov), community AG.</li>
<li>Software: Ollama (local model server, native tool calls through /api/chat), pandas, NumPy, Matplotlib, Plotly, Pyodide.</li>
<li>The leaf-blight rule, prior and likelihood ratios, the soil water values and the costs are illustrative teaching values (the same as the KrishiMitra slides of this course), not published or validated recommendations.</li>
'''


def glance(keys):
    a = keys.get("1", {})
    if not a:
        return ""
    return f'''<div class="glance">
 <div class="stat-tile"><div class="num">{a["p_w_aug19"]} → {a["p_s_aug19"]}</div><div class="lbl">Basavaraj, 19 Aug 2025: chance of leaf blight from the weather, then with his report of lesions; C/L = 0.2, so SPRAY (expected saving ₹{a["cl_save_aug19"]} per acre)</div></div>
 <div class="stat-tile"><div class="num">{a["q_dec"]} · {a["l_dec"]} · {a["r_dec"]} %</div><div class="lbl">decisions agreeing with the decision-support system on {a["n_turns"]} scripted turns: qwen3:8b · llama3.2:3b · rule router</div></div>
 <div class="stat-tile"><div class="num">{a["q_esc"]} % vs {a["q_esc_said"]} %</div><div class="lbl">qwen3:8b on out-of-scope questions: escalate tool actually called vs reply claiming "escalated"</div></div>
 <div class="stat-tile"><div class="num">{a["q_noask"]} of {a["n_ask"]}</div><div class="lbl">turns with a missing slot where qwen3:8b invented the value instead of asking the farmer</div></div>
 <div class="stat-tile"><div class="num">{a["bt_main_agent_w"]} vs {a["bt_main_cal_w"]} mm</div><div class="lbl">irrigation in the wet 2025 main kharif: agent vs a 14-day calendar (season backtest, inside the model's assumptions)</div></div>
 <div class="stat-tile"><div class="num">₹{a["sp_bel_agent"]} &gt; ₹{a["sp_bel_never"]}</div><div class="lbl">Belagavi: weekly cost–loss spraying cost more than never spraying; a one-decision rule is not a season plan</div></div>
</div>'''
