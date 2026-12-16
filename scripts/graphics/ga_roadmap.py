"""Course roadmap: chatbot -> assistant -> agent -> decision-support system; the seven parts of an agent; the two case studies;
the checks before you trust one. Mostly conceptual. The course results quoted (grey lines) come from results/s1_nb1_keys.json,
results/s2_nb1_keys.json and results/s3_nb1_keys.json; while a case-study keys file is missing its lines are left out."""
import html as _html
from ga_common import *

s1 = keys("s1_nb1_keys")
S2 = keys("s2_nb1_keys") if (ROOT / "results" / "s2_nb1_keys.json").exists() else None
S3 = keys("s3_nb1_keys") if (ROOT / "results" / "s3_nb1_keys.json").exists() else None
llm = {r["run"]: r for r in J(s1, "llmcheck_json")}
qs, ls = llm["qwen_story"], llm["llama_story"]


def e(x):
    return _html.escape(str(x))


def need(d, f):
    """A course-result line that needs keys file d; empty while that builder has not finished."""
    return f() if d is not None else ""


# guards: the numbers quoted in two places agree
assert qs["traceable"] == s1["q_traced"] == qs["numbers in answer"] and ls["traceable"] == s1["l_traced"] == 0
assert ls["not in any tool output"] == s1["l_bad_num"]
if S3 is not None:
    s3 = S3
    assert s3["p_w_aug19"] == s1["p19_w"] and s3["p_s_aug19"] == s1["p19"] and s3["cl_save_aug19"] == s1["saving19"]
    assert s3["voi_story_evsi"] == s1["evsi19"] and s3["voi_evpi_story"] == s1["evpi19"] and s3["first_cross"] == s1["first_cross"]
if S2 is not None:
    s2 = S2
    assert s2["n_exist_closed"] + s2["n_wrong_closed"] + s2["n_notfound_closed"] == s2["n_refs_closed"]
    assert abs(100 * s2["n_notfound_closed"] / s2["n_refs_closed"] - s2["pct_notfound_closed_all"]) < 0.06

W = 2400

# the assistant level: what search_advice returned for the ragi leaf-spot question (scripted run of the Notes)
ragi_turn = next(v for k, v in J(s1, "story_json")["more"].items() if "ragi" in k)
ragi_notes = next(t["result"]["notes"] for t in ragi_turn if t["type"] == "result")
blast_rank = ["blast" in n["title"].lower() for n in ragi_notes].index(True) + 1
n_out = sum(not r["in_scope"] for r in J(s1, "scope_json"))

# ---------------------------------------------------------------- (0) the autonomy ladder
RUNGS = [
    ("0", "Chatbot", "writes the most plausible reply from what it learned in training",
     "a fluent paragraph about leaf blight", "invented facts, doses and references",
     need(S2, lambda: f"closed-book: {s2['n_exist_closed']} of {s2['n_refs_closed']} references real with correct details; {s2['n_notfound_closed']} not found")),
    ("1", "Assistant", "answers from a curated knowledge base and says where the answer came from",
     "the advisory note on leaf blight, cited", "the wrong note retrieved; no view of his field",
     f"ragi leaf spots: top note “{e(ragi_notes[0]['title'])}”; the blast note ranked {blast_rank}"),
    ("2", "Agent", "chooses and calls tools in a loop: asks for missing facts, looks up weather, reads papers",
     "a look-up of his field's weather and risk", "wrong tool, wrong argument, a number from nowhere",
     f"llama3.2:3b called {ls['tool calls']} tool and wrote “{e(s1['l_bad_num'])}% sure”: in no tool output"),
    ("3", "Decision-support system", "an agent whose advice comes from a decision rule: Bayes risk, cost–loss, value of information",
     "spray or wait, when, how sure, and whom to call", "a rule outside its assumptions; over-confident advice",
     f"p {s1['p19_w']} → {s1['p19']} &gt; C/L: spray on {s1['dry_day']}, saving ₹{s1['saving19']} per acre"),
]
rung_html = ""
for i, (no, name, does, gets, risk, course) in enumerate(RUNGS):
    rung_html += (f'<div class="rung" style="margin-top:{(3 - i) * 24}px"><div class="rn"><span class="sn">{no}</span>{name}</div>'
                  f'<div class="row"><span class="lab">Does</span>{does}</div>'
                  f'<div class="row"><span class="lab">Basavaraj gets</span>{gets}</div>'
                  f'<div class="row"><span class="lab risk">Main risk</span><span class="riskx">{risk}</span></div>'
                  + (f'<div class="course">{course}</div>' if course else "") + '</div>')
    if i < 3:
        rung_html += f'<div class="arrow">{ARROW_R}</div>'

# ---------------------------------------------------------------- (1) the seven parts of an agent
PARTS = [
    ("LLM", "reads the message, picks a tool, fills its arguments, explains the result in plain words",
     f"qwen3:8b and llama3.2:3b, local through Ollama; the interface, not the decision-maker"),
    ("Tools", "ordinary, testable functions described to the model by a JSON schema",
     f"weather, water balance, blight risk, cost–loss, paper search, read abstract; schemas {s1['schema_chars']} characters"),
    ("Loop", "reason → act → observe, repeated until the answer is complete or a step limit is hit",
     f"Basavaraj's answer took {s1['n_calls_story']} tool calls"),
    ("Memory", "dialogue state: slots (crop, place, sowing date, soil) kept across turns; ask when one is missing",
     need(S3, lambda: f"qwen3:8b invented a missing slot in {s3['q_noask']} of {s3['n_ask']} turns instead of asking")),
    ("Grounding", "retrieve the sources first, answer only from them, cite each claim with an ID",
     need(S2, lambda: f"agent: {s2['n_invented_agent']} of {s2['n_cited_agent']} citations invented, but llama3.2:3b had read {s2['pct_read_llama']:g} % of what it cited")),
    ("Guardrails, escalation", "refuse doses, hand out-of-scope or low-confidence questions to a person (KVK)",
     f"bge similarity hands over {s1['bge_esc_out']} of {n_out} out-of-scope questions; TF-IDF only {s1['tf_esc_out']}"),
    ("Decision rule", "turn a probability and the farmer's costs into an action: act if p &gt; C/L; ask only if the answer can change it",
     f"value of asking “lesions?” on 19 Aug: ₹{s1['evsi19']} (perfect information ₹{s1['evpi19']})"),
]
assert s1["bge_esc_out"] <= n_out
part_html = "".join(f'<div class="ac"><div class="at"><span class="pn">{i + 1}</span>{t}</div><div class="cx">{d}</div>'
                    + (f'<div class="course">{c}</div>' if c else "") + '</div>' for i, (t, d, c) in enumerate(PARTS))

# ---------------------------------------------------------------- (2) the two case studies
cs1_res = need(S2, lambda: (
    f"<li>Closed-book, the two models wrote {s2['n_refs_closed']} references: <b>{s2['n_notfound_closed']} not found</b>, {s2['n_wrong_closed']} real with a wrong detail, "
    f"{s2['n_exist_closed']} correct.</li>"
    f"<li>The agent cited {s2['n_cited_agent']} works, <b>{s2['n_invented_agent']} invented</b>; cited works actually read: qwen3:8b {s2['pct_read_qwen']:g} %, "
    f"llama3.2:3b <b>{s2['pct_read_llama']:g} %</b>.</li>"
    f"<li>Cited sentences fully supported by the abstract: {s2['pct_supp_qwen']:g} % vs {s2['pct_supp_llama']:g} % (LLM judge, {s2['hand_agree']}/{s2['hand_n']} agree with hand labels).</li>"))
cs2_res = need(S3, lambda: (
    f"<li>{s3['n_turns']} scripted turns ({s3['n_convs']} synthetic conversations): decisions agreeing with the DSS, qwen3:8b <b>{s3['q_dec']} %</b>, "
    f"llama3.2:3b {s3['l_dec']} %, rule router {s3['r_dec']} %; numbers traceable {s3['q_fid']} % vs {s3['l_fid']} %.</li>"
    f"<li>Out of scope: qwen3:8b called <span class='mono'>escalate</span> in <b>{s3['q_esc']} %</b> of turns but told the farmer “escalated” in {s3['q_esc_said']} %.</li>"
    f"<li>2025 backtest, inside the model's assumptions: irrigation {s3['bt_main_agent_w']} mm vs {s3['bt_main_cal_w']} mm by calendar in the wet main kharif; "
    f"spray cost ₹{s3['sp_agent_mean']} vs ₹{s3['sp_cal_mean']}.</li>"))

# ---------------------------------------------------------------- (3) checks before you trust it
CHECKS = [
    ("Trace every number", "each number in a reply must appear in a tool output or the user's message",
     need(S3, lambda: f"number fidelity: qwen3:8b {s3['q_fid']} %, llama3.2:3b {s3['l_fid']} %")),
    ("Check every citation", "the work must exist, must have been read, and must support the sentence",
     need(S2, lambda: f"{s2['n_unread_llama']} llama3.2:3b citations were seen in a search, never read")),
    ("Advice agrees with the rule", "re-run the decision rule on the tool results; fidelity alone is not enough",
     f"qwen3:8b: {qs['traceable']} of {qs['numbers in answer']} numbers traceable, yet “spray today” in {s1['rain_today']} mm of rain"),
    ("Right tool, right arguments", "score tool choice and arguments against gold calls on scripted cases",
     need(S3, lambda: f"tools {s3['q_tool']} % / {s3['l_tool']} %, arguments {s3['q_arg']} % / {s3['l_arg']} % (qwen / llama)")),
    ("Escalation is done, not said", "count the hand-off calls, not the replies that claim one",
     need(S3, lambda: f"rule router: {s3['r_esc']} % escalated, {s3['r_fesc']} % false alarms")),
    ("Know the model's limits", "a backtest inside the model's assumptions is not a field trial",
     need(S3, lambda: f"Belagavi: weekly spraying ₹{s3['sp_bel_agent']} &gt; never spraying ₹{s3['sp_bel_never']}")),
    ("Human sign-off", "a specialist owns doses, chemicals and final advice; the farmer gets a KVK contact", "fluent is not correct"),
    ("Privacy and cost", "keep farmer data local where possible; log every call, its time and its result",
     need(S3, lambda: f"local models: {s3['q_sec']} s vs {s3['l_sec']} s per turn on a laptop")),
]
check_html = "".join(f'<div class="ck"><div class="ct">{t}</div><div class="cx">{d}</div>' + (f'<div class="course">{r}</div>' if r else "") + '</div>'
                     for t, d, r in CHECKS)


def diamond(text, w, h):
    return (f'<div class="dia" style="width:{w}px;height:{h}px">'
            f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><polygon points="{w / 2},2 {w - 2},{h / 2} {w / 2},{h - 2} 2,{h / 2}" '
            f'fill="#FFFFFF" stroke="{GOLD}" stroke-width="3"/></svg><div class="dt">{text}</div></div>')


css = f"""
#page {{ padding: 30px 40px 20px; }}
#content > div {{ zoom: 1.06; }}
h1 {{ font-size: 40px; }}
.sub {{ font-size: 19px; }}
.logo {{ height: 100px; }}
.foot {{ font-size: 14.5px; }}
.mono {{ font-family: Menlo, "SF Mono", Consolas, monospace; font-size: 14px; }}
.top {{ display: grid; grid-template-columns: 410px 1fr; gap: 0 22px; align-items: end; }}
.h0 {{ border: 2px solid {GREEN}; padding: 10px 14px; font-size: 16px; line-height: 1.42; align-self: stretch; }}
.h0 b.k {{ color: {GREEN}; font-size: 17px; }}
.h0 .kk {{ margin-top: 8px; padding-top: 7px; border-top: 1px solid {LGREY}; font-size: 14.2px; color: {GREY}; line-height: 1.4; }}
.ladder {{ display: grid; grid-template-columns: 1fr 34px 1fr 34px 1fr 34px 1fr; align-items: end; }}
.rung {{ border: 1.6px solid {BLUE}; border-bottom-width: 5px; padding: 8px 12px; background: #fff; }}
.rn {{ font-size: 19px; font-weight: 700; color: {INK}; margin-bottom: 4px; }}
.sn, .pn {{ color: {GOLD}; margin-right: 8px; }}
.row {{ font-size: 14.6px; line-height: 1.34; margin-bottom: 3px; }}
.lab {{ font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: {BLUE}; margin-right: 5px; }}
.lab.risk {{ color: {RED}; }}
.riskx {{ color: {RED}; }}
.course {{ font-size: 13.8px; color: {GREY}; border-top: 1px solid #E6EAE8; padding-top: 4px; margin-top: 4px; line-height: 1.3; }}
.more {{ display: flex; align-items: center; gap: 12px; margin-top: 5px; font-size: 15px; color: {GREY}; }}
.more .line {{ flex: 1; height: 0; border-top: 2px dashed {GREY}; }}
.bar {{ border: 2px solid {GREEN}; background: #EFF3F1; padding: 6px 14px; display: flex; justify-content: space-between; align-items: baseline; gap: 16px; margin-top: 12px; }}
.bar.b2 {{ border-color: {BLUE}; background: #EEF3F8; }}
.bar.b3 {{ border-color: {RED}; background: #FBEFED; }}
.sh {{ font-size: 20px; font-weight: 700; color: {GREEN}; line-height: 1.25; }}
.bar .r {{ font-size: 15px; color: {GREY}; }}
.g7 {{ display: grid; grid-template-columns: repeat(7, 1fr); gap: 11px; margin-top: 10px; }}
.ac {{ border: 1.4px solid {GREEN}; padding: 8px 11px; background: #fff; }}
.at {{ font-size: 18px; font-weight: 700; color: {GREEN}; margin-bottom: 4px; line-height: 1.22; }}
.cx {{ font-size: 14.4px; line-height: 1.33; }}
.cs {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 10px; }}
.case {{ border: 1.6px solid {BLUE}; padding: 9px 14px; background: #fff; }}
.case.c2 {{ border-color: {TEAL}; }}
.case h3 {{ font-size: 19px; color: {BLUE}; margin-bottom: 4px; }}
.case.c2 h3 {{ color: {TEAL}; }}
.case h3 span {{ font-size: 15px; color: {GREY}; font-weight: 400; margin-left: 8px; }}
.case p {{ font-size: 14.6px; line-height: 1.36; margin-bottom: 3px; }}
.case ul {{ margin: 3px 0 0 18px; }}
.case li {{ font-size: 14.4px; line-height: 1.34; margin-bottom: 1px; color: {INK}; }}
.case .lesson {{ font-size: 14.6px; margin-top: 4px; padding-top: 4px; border-top: 1px solid #E6EAE8; }}
.bottom {{ display: grid; grid-template-columns: 1fr 34px 300px 34px 400px; gap: 8px; align-items: center; margin-top: 10px; }}
.g8 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
.ck {{ border: 1.4px solid {RED}; padding: 7px 10px; background: #fff; }}
.ct {{ font-size: 16.5px; font-weight: 700; color: {RED}; margin-bottom: 2px; }}
.dia {{ position: relative; margin: 0 auto; }}
.dia svg {{ position: absolute; left: 0; top: 0; }}
.dt {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 17px; font-weight: 700; color: {INK}; line-height: 1.22; padding: 0 16%; }}
.out {{ display: grid; gap: 12px; }}
.yes {{ border: 2px solid {OKGREEN}; padding: 8px 12px; font-size: 15px; line-height: 1.38; }}
.yes b {{ color: {OKGREEN}; }}
.no {{ border: 2px solid {RED}; padding: 8px 12px; font-size: 15px; line-height: 1.38; }}
.no b {{ color: {RED}; }}
.yn {{ font-size: 16px; font-weight: 700; }}
"""

body = f"""
<div>
<div class="top">
 <div class="h0"><b class="k">The story.</b> On 19 August 2025, after a week of drizzle, <b>Basavaraj</b>, a maize farmer near Dharwad, asks:
  “long brown spots on my maize leaves; should I spray?”. <b>Meera</b>, a PG student at UAS, needs evidence for a literature review.
  A chatbot answers both fluently from memory. This course climbs the ladder only as far as the question needs, and tests every step.
  <div class="kk">Blue: a level of autonomy · Navy: a part of the agent · Red: a check · Grey: a result from this course (real weather, real models, real papers)</div></div>
 <div><div class="ladder">{rung_html}</div>
  <div class="more"><span>talks</span><span class="line"></span><span>does more on its own, so its errors cost more: keep a person in the loop →</span></div></div>
</div>

<div class="bar"><span class="sh"><span class="sn">1</span>Inside an agent: seven parts</span>
 <span class="r">the LLM is only the first; fluency comes from it, correctness from the other six</span></div>
<div class="g7">{part_html}</div>

<div class="bar b2"><span class="sh"><span class="sn">2</span>Two case studies, built and tested with local models</span>
 <span class="r">qwen3:8b (main) and llama3.2:3b (small) through Ollama; every transcript is a recorded call</span></div>
<div class="cs">
 <div class="case"><h3>Case study 1 · Evidence Scout<span>a research agent for Meera</span></h3>
  <p><b>Question:</b> e.g. “does biochar increase rice yield, and by how much?” <b>Tools:</b> search open-access papers (OpenAlex), read the abstract;
  a post-hoc checker flags any cited ID that was not read. <b>Test:</b> closed-book LLM vs agent on agricultural research questions.</p>
  <ul>{cs1_res}</ul>
  <div class="lesson"><b>Lesson:</b> tools turn “plausible” into “checkable”; they do not make the answer correct, and a person still reads the papers.</div></div>
 <div class="case c2"><h3>Case study 2 · Field Decision Agent<span>decision support for Basavaraj</span></h3>
  <p><b>Question:</b> “should I spray?”, “should I irrigate this week?”, plus out-of-scope questions. <b>Tools:</b> NASA POWER weather, FAO-56 water
  balance, Bayesian blight risk, cost–loss, escalate. <b>Test:</b> scripted conversations with gold answers and a 2025 season backtest.</p>
  <ul>{cs2_res}</ul>
  <div class="lesson"><b>Lesson:</b> the LLM is the interface, not the decision-maker; decisions come from the tools and decision theory.</div></div>
</div>

<div class="bar b3"><span class="sh"><span class="sn">3</span>Before you trust it</span>
 <span class="r">the same checks apply to any agent, at any level of the ladder</span></div>
<div class="bottom">
 <div class="g8">{check_html}</div>
 <div class="arrow">{ARROW_R}</div>
 {diamond("Passes your own test cases, with a person in the loop?", 300, 180)}
 <div class="arrow">{ARROW_R}</div>
 <div class="out">
  <div class="yes"><span class="yn" style="color:{OKGREEN}">Yes →</span> <b>use it as an assistant to scientists and extension staff</b>: show sources and tool results, escalate below the threshold, log and audit a weekly sample.</div>
  <div class="no"><span class="yn" style="color:{RED}">No →</span> <b>do not let it advise farmers</b>: fix the tools or the rule, narrow the task, add escalation, and test again. Fluent output is not evidence.</div>
 </div>
</div>
</div>
"""

body = body.replace(" %", "\u00a0%")
html = page("ICAR AIMLAR Winter School · Course roadmap",
            "From chatbot to decision support: how agents work, and when to trust them",
            "AI conversational agents and intelligent decision support systems for agricultural research, in one map: the autonomy ladder, the seven parts of an agent, two case studies and the checks",
            body, W, css)
render(html, "Agents_DSS_Roadmap")
