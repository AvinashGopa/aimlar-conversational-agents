"""Graphical abstract, Case study 2 (decision-agent.html): the Field Decision Agent for Basavaraj's maize near Dharwad.
Numbers come from results/s3_nb1_keys.json (its x_* entries are JSON tables written by the notebook: the score board, failures,
the season backtests) and results/s3_llm_calls.json (every recorded model call of the evaluation; the conversation shown is
reconstructed from it). Every value drawn or quoted from a table is asserted equal to the notebook's own key."""
import json
import html as _html
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from ga_common import *

a = keys("s3_nb1_keys")
rec = keys("s3_llm_calls")
board = pd.DataFrame(J(a, "x_board")).set_index("system")
bykind = pd.DataFrame(J(a, "x_bykind")).set_index("kind")
irr = pd.DataFrame(J(a, "x_irr"))
spray = J(a, "x_spray")
fails = pd.DataFrame(J(a, "x_fails"))
SYS = ["qwen3:8b", "llama3.2:3b", "rule router"]
P = {"qwen3:8b": "q", "llama3.2:3b": "l", "rule router": "r"}


def e(v):
    return _html.escape(str(v))


def fw(px, frac=0.75):
    return px * frac / 72


# ---------------------------------------------------------------- guards
for s in SYS:
    p = P[s]
    assert round(board.loc[s, "tool selection %"]) == a[p + "_tool"] and round(board.loc[s, "decision %"]) == a[p + "_dec"]
    assert round(board.loc[s, "arguments %"]) == a[p + "_arg"] and round(board.loc[s, "number fidelity %"]) == a[p + "_fid"]
    assert round(board.loc[s, "escalation recall %"]) == a[p + "_esc"] and round(board.loc[s, "false escalation %"]) == a[p + "_fesc"]
    assert int((fails.system == s).sum()) == a[p + "_fails"]
assert round(board.loc["qwen3:8b", "said escalated %"]) == a["q_esc_said"] and round(board.loc["llama3.2:3b", "said escalated %"]) == a["l_esc_said"]
assert abs(board.loc["qwen3:8b", "seconds per turn"] - a["q_sec"]) < 0.051 and abs(board.loc["llama3.2:3b", "seconds per turn"] - a["l_sec"]) < 0.051
assert round(board.loc["llama3.2:3b", "no DECISION line %"]) == a["l_noline"]
assert board.loc["qwen3:8b", "numbers in replies"] == a["q_nums"] and board.loc["llama3.2:3b", "numbers in replies"] == a["l_nums"]

ig = irr.groupby(["sowing", "policy"])[["water_mm", "stress_days", "drainage_mm"]].mean()
MAIN, LATE = "main kharif, sown 20 Jun", "late, sown 20 Aug"
assert round(ig.loc[(MAIN, "agent+forecast"), "water_mm"]) == a["bt_main_agent_w"] and round(ig.loc[(MAIN, "calendar"), "water_mm"]) == a["bt_main_cal_w"]
assert round(ig.loc[(MAIN, "agent+forecast"), "stress_days"]) == a["bt_main_agent_s"]
assert round(ig.loc[(MAIN, "calendar"), "drainage_mm"]) == a["bt_main_cal_d"] and round(ig.loc[(MAIN, "agent+forecast"), "drainage_mm"]) == a["bt_main_agent_d"]
assert round(ig.loc[(LATE, "agent+forecast"), "water_mm"]) == a["bt_late_agent_w"] and round(ig.loc[(LATE, "agent+forecast"), "stress_days"]) == a["bt_late_agent_s"]
assert round(ig.loc[(LATE, "calendar"), "water_mm"]) == a["bt_late_cal_w"] and round(ig.loc[(LATE, "rainfed"), "stress_days"]) == a["bt_late_rain_s"]
assert round(ig.loc[(LATE, "agent (no forecast)"), "water_mm"]) == a["bt_late_nof_w"]
n_places = irr.place.nunique()

pol = spray["policies"]
places = list(pol)
SP = ["cost-loss agent", "calendar (DAS 42, 63)", "never spray", "best schedule in hindsight"]
cost = pd.DataFrame({pl: {po: pol[pl][po]["expected_cost_rs"] for po in SP} for pl in places}).T
assert f"{int(round(cost['cost-loss agent'].mean())):,}" == a["sp_agent_mean"] and f"{int(round(cost['calendar (DAS 42, 63)'].mean())):,}" == a["sp_cal_mean"]
assert f"{cost.loc['Belagavi', 'cost-loss agent']:,}" == a["sp_bel_agent"] and f"{cost.loc['Belagavi', 'never spray']:,}" == a["sp_bel_never"]
assert pol["Belagavi"]["cost-loss agent"]["sprays"] == a["sp_bel_sprays"]
C_SPRAY, L_LOSS = spray["C"], spray["L"]

# the recorded qwen3:8b conversation for Basavaraj (conversation C01), rebuilt from the call log
conv = [c for c in rec["calls"] if c["model"] == "qwen3:8b"
        and next(m for m in c["messages"] if m["role"] == "user")["content"].startswith("Long brown cigar")]
turns = []
for c in conv:
    users = [m["content"] for m in c["messages"] if m["role"] == "user"]
    if len(turns) < len(users):
        turns.append({"user": users[-1], "calls": [], "reply": None})
    r = c["reply"]
    if r.get("tool_calls"):
        turns[-1]["calls"] += [(t["name"], t["arguments"]) for t in r["tool_calls"]]
    else:
        turns[-1]["reply"] = r["content"]
tool_results = [json.loads(m["content"]) for m in conv[-1]["messages"] if m["role"] == "tool"]
risk, clr, wb1, wb2 = tool_results[:4]
assert round(risk["p_weather"], 3) == a["p_w_aug19"] and round(risk["p_final"], 3) == a["p_s_aug19"] and risk["chance_in_words"] == a["words_aug19"]
assert f"{clr['expected_cost_wait_rs']:,}" == a["cl_wait_aug19"] and f"{clr['expected_saving_rs']:,}" == a["cl_save_aug19"]
assert risk["rain_today_mm"] == a["rain_aug19"] and pd.Timestamp(risk["first_dry_day_next7"]).strftime("%d %b") == a["dry_aug19"]
assert wb2["RAW_mm"] == a["wb_story_raw"] and wb2["depletion_mm"] == a["wb_story_dr"]
assert clr["cost_spray_rs"] == C_SPRAY and clr["loss_rs"] == L_LOSS
assert len(turns) == 4 and turns[3]["calls"] == [] and turns[3]["reply"].strip().startswith("escalate")
sys_prompt = conv[0]["messages"][0]["content"]
assert "sowing_date=unknown, soil=unknown" in sys_prompt
inv = dict(turns[1]["calls"][0][1])
tools = [t["function"] for t in rec["tools"]]

mpl_style()

# ---------------------------------------------------------------- (3) score board
MET = [("tool selection %", "right tools"), ("arguments %", "right arguments"), ("decision %", "decision = DSS"),
       ("number fidelity %", "numbers traceable"), ("escalation recall %", "escalate called"), ("said escalated %", "reply says “escalated”")]
COLS = {"qwen3:8b": BLUE, "llama3.2:3b": GOLD, "rule router": "#9AA6AA"}
fig, ax = plt.subplots(figsize=(fw(640), 3.9))
yb = np.arange(len(MET))[::-1]
h = 0.26
for i, s in enumerate(SYS):
    vals = [board.loc[s, m] for m, _ in MET]
    ax.barh(yb + (1 - i) * h, vals, height=h * 0.92, color=COLS[s], label=s)
    for yy, v in zip(yb + (1 - i) * h, vals):
        ax.text(v + 1, yy, f"{v:.0f}", va="center", fontsize=9.4, color=INK)
ax.set_yticks(yb); ax.set_yticklabels([lab for _, lab in MET], fontsize=10.5)
ax.set_xlim(0, 112); ax.set_xlabel(f"% of {a['n_turns']} scripted turns (escalation: out-of-scope turns)")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=10, handlelength=1, borderaxespad=0.2)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3)
board_svg = svg(fig)

# ---------------------------------------------------------------- (5) backtests
fig, ax = plt.subplots(figsize=(fw(600), 1.95))
IP = [("agent+forecast", "agent", TEAL), ("calendar", "calendar", RED), ("rainfed", "rainfed", "#B7C2C6")]
yy0 = np.array([1, 0])
for i, (po, nm, col) in enumerate(IP):
    w = np.array([ig.loc[(MAIN, po), "water_mm"], ig.loc[(LATE, po), "water_mm"]])
    sd = [ig.loc[(MAIN, po), "stress_days"], ig.loc[(LATE, po), "stress_days"]]
    yy = yy0 + (1 - i) * 0.26
    ax.barh(yy, w, height=0.24, color=col, label=nm)
    for yi, wi, si in zip(yy, w, sd):
        ax.text(wi + 6, yi, f"{nm}: {wi:.0f} mm, {si:.0f} stress days", va="center", fontsize=9.2, color=RED if si > 0 else INK)
ax.set_yticks(yy0); ax.set_yticklabels(["main kharif\n(sown 20 Jun)", "late sowing\n(sown 20 Aug)"], fontsize=10)
ax.set_xlim(0, 640); ax.set_xlabel(f"irrigation applied, mm per field (mean of {n_places} places)")
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3)
irr_svg = svg(fig)

fig, ax = plt.subplots(figsize=(fw(600), 2.6))
SPC = [("cost-loss agent", "cost–loss agent (weekly)", TEAL), ("calendar (DAS 42, 63)", "calendar (2 sprays)", RED), ("never spray", "never spray", "#B7C2C6")]
xp = np.arange(len(places))
for i, (po, nm, col) in enumerate(SPC):
    ax.bar(xp + (i - 1) * 0.27, cost[po].values, width=0.25, color=col, label=nm)
hind = cost["best schedule in hindsight"].values
ax.plot(xp, hind, "_", color=INK, ms=24, mew=2.2, label="best schedule in hindsight")
ax.set_xticks(xp); ax.set_xticklabels(places, fontsize=10)
ax.set_ylabel("expected cost, ₹ / acre")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_ylim(0, max(cost.max()) * 1.45)
ax.legend(loc="upper right", fontsize=9.2, handlelength=1, borderaxespad=0.1, ncol=2, columnspacing=0.9)
fig.tight_layout(pad=0.3)
sp_svg = svg(fig)


# ---------------------------------------------------------------- trace html
def call_txt(name, args):
    return f"<span class='mono'>{name}</span>(" + e(", ".join(f"{k}={v}" for k, v in args.items())) + ")"


def reply_txt(r):
    return e(r.strip()).replace("\n", " ")


trace = ""
labels = ["spray?", "irrigate?", "gives the slots", "dose question"]
for i, t in enumerate(turns):
    trace += f"<tr class='u'><td class='tg'>Farmer</td><td>“{e(t['user'])}”</td></tr>"
    if t["calls"]:
        trace += "<tr><td class='tg'>Tools</td><td>" + "<br>".join(call_txt(n, g) for n, g in t["calls"]) + "</td></tr>"
    trace += f"<tr class='r'><td class='tg'>Reply</td><td>{reply_txt(t['reply'])}</td></tr>"

tools_rows = "".join(f"<tr><td class='mono'>{t['name']}</td><td>{e(t['description'])}</td></tr>" for t in tools)

css = f"""
.main {{ display: grid; grid-template-columns: 720px 650px 1fr; gap: 16px; height: 100%; }}
.col {{ display: grid; gap: 14px; min-height: 0; }}
.c1 {{ grid-template-rows: auto 1fr; }}
.c2 {{ grid-template-rows: auto 1fr; }}
.c3 {{ grid-template-rows: 1fr auto auto; }}
.cap {{ font-size: 14px; line-height: 1.36; margin-top: 3px; }}
.q {{ font-size: 15px; line-height: 1.38; margin-bottom: 5px; }}
.mono {{ font-family: Menlo, "SF Mono", Consolas, monospace; font-size: 12.8px; }}
table.tl td {{ font-size: 13.6px; line-height: 1.3; padding: 3px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; }}
table.tl td.mono {{ white-space: nowrap; color: {BLUE}; width: 1%; }}
table.tr td {{ font-size: 13.6px; line-height: 1.3; padding: 3.5px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; }}
table.tr td.tg {{ width: 1%; white-space: nowrap; font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: {BLUE}; padding-top: 5px; }}
table.tr tr.u td.tg {{ color: {GREEN}; }}
table.tr tr.r td {{ background: #F4F6F5; }}
table.tr tr.r td.tg {{ color: {OKGREEN}; }}
table.kv td {{ font-size: 14px; padding: 3.5px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; line-height: 1.3; }}
table.kv td:first-child {{ color: {GREY}; }}
table.kv td.v {{ font-weight: 700; white-space: nowrap; }}
.note {{ margin-top: 6px; padding: 6px 10px; background: #FBF6E6; border-left: 4px solid {GOLD}; font-size: 14px; line-height: 1.36; }}
.take {{ border-color: {GREEN}; border-width: 1.6px; }}
.take p {{ font-size: 15.5px; line-height: 1.42; }}
h4 {{ font-size: 15px; color: {INK}; margin: 7px 0 3px; }}
ul.b {{ margin: 3px 0 0 18px; }}
table.bk th {{ font-size: 13px; color: {GREY}; font-weight: 600; padding: 3px 5px; border-bottom: 1.2px solid {INK}; text-align: right; }}
table.bk td {{ font-size: 14px; padding: 3px 5px; border-bottom: 1px solid #E8ECEA; text-align: right; }}
table.bk td:first-child, table.bk th:first-child {{ text-align: left; color: {GREY}; }}
ul.b li {{ font-size: 14px; line-height: 1.36; margin-bottom: 2px; }}
"""

body = f"""
<div class="main">
 <div class="col c1">
  <div class="panel">
   <div class="ph"><span class="num">1</span><span class="pt">The agent: five tools, a dialogue state, and a rule against arithmetic</span></div>
   <table class="tl">{tools_rows}</table>
   <p class="cap">The system prompt forbids the model to calculate or guess any number, keeps the slots (crop, place, sowing date, soil) in a dialogue
   state, and asks for a closing <span class="mono">DECISION:</span> line. On 19 August 2025 the tools say: {a['fav_aug19']} favourable days, p = {a['p_w_aug19']} → {a['p_s_aug19']} with
   lesions, so <b>{a['cl_dec_aug19']}</b> (saving ₹{a['cl_save_aug19']} per acre), but {a['rain_aug19']} mm of rain fell that day: first dry day {a['dry_aug19']}.
   Black clay sown 2 July: depletion {a['wb_story_dr']} mm against a stress threshold of {a['wb_story_raw']} mm after {a['wb_story_rain7']} mm of rain in a week: <b>{a['wb_story_dec']}</b>.
   Penman-Monteith ET₀ {a['et0_pm']} mm/day vs Hargreaves {a['et0_hg']}.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">2</span><span class="pt">A real recorded conversation: qwen3:8b with Basavaraj</span></div>
   <table class="tr">{trace}</table>
   <div class="note"><b>Turn 1</b> is a clean chain, but the reply leaves out the {a['rain_aug19']} mm of rain and the dry day ({a['dry_aug19']}) that the risk tool returned.
   <b>Turn 2:</b> the state said sowing date and soil were unknown and the rule said <i>ask</i>; the model <b>invented</b> them
   ({e(inv['sowing_date'])}, {e(inv['soil'])}). <b>Turn 4:</b> it wrote <i>escalate</i> as text, so no call was made and nobody would ring the farmer back.</div>
  </div>
 </div>

 <div class="col c2">
  <div class="panel">
   <div class="ph"><span class="num">3</span><span class="pt">{a['n_convs']} scripted conversations, three systems</span></div>
   <p class="q">{a['n_turns']} farmer turns (synthetic, written for teaching) with gold tool calls and gold decisions from the deterministic DSS;
   a keyword <b>rule router</b> with templates is the baseline without a language model.</p>
   {board_svg}
   <p class="cap">qwen3:8b agreed with the DSS on <b>{a['q_dec']} %</b> of decisions with every number traceable, but called <span class="mono">escalate</span>
   in only <b>{a['q_esc']} %</b> of out-of-scope turns while telling the farmer “escalated” in {a['q_esc_said']} %: saying is not doing.
   llama3.2:3b: {a['l_dec']} % (no <span class="mono">DECISION:</span> line in {a['l_noline']} % of turns). The router: {a['r_dec']} %, but {a['r_fesc']} % false escalations.
   Seconds per turn: {a['q_sec']} · {a['l_sec']} · {board.loc['rule router', 'seconds per turn']:.1f}.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">4</span><span class="pt">Every failure kept</span></div>
   <p class="cap" style="margin-top:0">Problem turns: qwen3:8b <b>{a['q_fails']}</b>, llama3.2:3b <b>{a['l_fails']}</b>, rule router <b>{a['r_fails']}</b>.</p>
   <ul class="b">
    <li><b>Invented slots:</b> qwen3:8b went ahead without asking in {a['q_noask']} of {a['n_ask']} turns with a missing slot.</li>
    <li><b>Numbers from nowhere:</b> {a['q_badnum']} of {a['q_nums']} for qwen3:8b, {a['l_badnum']} of {a['l_nums']} for llama3.2:3b.</li>
    <li><b>Chaining:</b> llama3.2:3b called cost–loss before it knew the risk and decided on p = 0 in {a['l_chain']} turns.</li>
    <li><b>Date arithmetic:</b> qwen3:8b turned “planted 40 days ago” into {e(a['q_c17_sow'])}; the decision still came out right, so agreement can hide wrong inputs.</li>
    <li><b>Router:</b> fails on wording (negation, “per acre” read as a dose, places it does not know).</li>
   </ul>
   <h4>Decisions agreeing with the DSS, by kind of turn (%)</h4>
   <table class="bk"><tr><th></th>{"".join(f"<th>{e(kd)}</th>" for kd in bykind.index)}</tr>
   {"".join(f"<tr><td>{s}</td>" + "".join(f"<td class='{'bad' if bykind.loc[kd, s] < 50 else ''}'>{bykind.loc[kd, s]:.0f}</td>" for kd in bykind.index) + "</tr>" for s in SYS)}</table>
   <p class="cap">Reproducible: {a['repro_same']} of {a['repro_n']} turns sent live again gave the recorded tools and decision (same machine, same day).</p>
  </div>
 </div>

 <div class="col c3">
  <div class="panel">
   <div class="ph"><span class="num">5</span><span class="pt">Season backtest on real 2025 weather</span></div>
   <h4>Irrigation: water balance vs calendar</h4>{irr_svg}
   <h4>Leaf-blight spraying under the cost–loss model (C = ₹{int(C_SPRAY):,}, L = ₹{int(L_LOSS):,})</h4>{sp_svg}
   <p class="cap"><b>Inside the model's own assumptions, not field outcomes.</b> {n_places} places, weekly decisions. Wet main kharif: the agent applied
   {a['bt_main_agent_w']} mm, the calendar {a['bt_main_cal_w']} mm that drained away. Late sowing: {a['bt_late_agent_w']} mm with {a['bt_late_agent_s']} stress days vs
   {a['bt_late_cal_w']} mm; rainfed {a['bt_late_rain_s']} stress days. Spraying: ₹{a['sp_agent_mean']} vs ₹{a['sp_cal_mean']} on average, but at <b>Belagavi</b> the
   weekly rule sprayed {a['sp_bel_sprays']} times (₹{a['sp_bel_agent']}), more than never spraying (₹{a['sp_bel_never']}): a one-decision rule is not a season plan.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">6</span><span class="pt">Value of information: when to ask</span></div>
   <p class="cap" style="margin-top:0">On 19 August a “no” to “do you see the spots?” still leaves p = {a['voi_post_no']}: the question is worth ₹{a['voi_story_evsi']}
   (perfect information ₹{a['voi_evpi_story']}). Asking pays only for p between about {a['voi_lo']} and {a['voi_hi']}, up to ₹{a['voi_max']} per acre; it would have
   changed {a['voi_share']} % of the {a['n_voi']} weekly decisions. Ask when the decision is close, not every time.</p>
  </div>
  <div class="panel take">
   <div class="ph"><span class="num">7</span><span class="pt">Take-home</span></div>
   <p>The LLM is the interface, not the decision-maker: decision quality comes from the tools and the decision theory, and the agent must
   hand over to a person when it should. Count the escalate calls, not the replies that claim them.</p>
  </div>
 </div>
</div>
"""

body = body.replace(" %", " %")
html = page("ICAR AIMLAR Winter School · Case study 2 · Graphical abstract",
            "Field Decision Agent: decision support for a maize farmer near Dharwad",
            "Real NASA POWER weather, an FAO-56 water balance, a Bayesian blight model and a cost–loss rule behind a conversation; tested on scripted conversations and a 2025 season backtest",
            body, 2112, css)
render(html, "GA_CS2_Field_Decision_Agent")
