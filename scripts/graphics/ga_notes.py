"""Graphical abstract, Notes (foundations.html): how a conversational agent and a decision rule work, on Basavaraj's question.
Every number comes from results/s1_nb1_keys.json (its *_json entries are JSON strings written by the notebook),
results/s1_llm_calls.json (the real recorded qwen3:8b and llama3.2:3b calls) and results/s1_precompute.json.
The few fixed settings below (bge threshold, test accuracy, risk aversion) are the notebook's own settings; each is asserted
to reproduce the keys it produced."""
import re
import html as _html
import numpy as np
import pandas as pd
from ga_common import *

a = keys("s1_nb1_keys")
pre = keys("s1_precompute")
calls = keys("s1_llm_calls")
story = J(a, "story_json")
aug = pd.DataFrame(J(a, "aug_json"))
aug["date"] = pd.to_datetime(aug["date"])
scope = pd.DataFrame(J(a, "scope_json"))
llm = {r["run"]: r for r in J(a, "llmcheck_json")}


def e(x):
    return _html.escape(str(x))


def fw(px, frac=0.75):
    return px * frac / 72


# ---------------------------------------------------------------- the story trace (turn 1 + turn 2) and its numbers
steps = story["turn1"] + story["turn2"]
res = {s["name"]: s["result"] for s in steps if s["type"] == "result"}
risk, wx, cl, dry = res["blight_risk"], res["get_weather"], res["cost_loss"], res["next_dry_day"]
assert risk["favourable_days"] == a["fav19"] and risk["days"] == a["ndays19"]
assert round(risk["p_weather"], 3) == a["p19_w"] and round(risk["p"], 3) == a["p19"] and risk["in_words"] == a["p19_words"]
assert f"{cl['expected_cost_wait']:,}" == a["cost_wait"] and f"{cl['expected_cost_spray']:,}" == a["C"]
assert f"{cl['expected_saving_if_spray']:,}" == a["saving19"] and cl["decision"] == a["decision19"]
assert wx["rain_on_end_date_mm"] == a["rain_today"] and dry["rain_mm"] == a["dry_rain"]
assert pd.Timestamp(dry["dry_day"]).strftime("%d %b") == a["dry_day"]
n_calls = sum(s["type"] == "call" for s in steps)
assert n_calls == a["n_calls_story"]

# the Bayes model's settings, read from the tool's own description string
mdl = risk["model"]
PRIOR, LR_FAV, LR_UNFAV, LR_SYM = map(float, re.search(r"prior ([\d.]+), LR ([\d.]+) / ([\d.]+) per day, ([\d.]+) for lesions", mdl).groups())
odds = PRIOR / (1 - PRIOR) * LR_FAV ** risk["favourable_days"] * LR_UNFAV ** (risk["days"] - risk["favourable_days"])
assert abs(odds / (1 + odds) - risk["p_weather"]) < 5e-4 and abs(odds * LR_SYM / (1 + odds * LR_SYM) - risk["p"]) < 5e-4

# cost-loss: threshold and C from the tool result, L = C / threshold
C = cl["expected_cost_spray"]
THR = cl["threshold"]
L = round(C / THR)
assert round(risk["p"] * L) == cl["expected_cost_wait"]
A_RISK = 0.2                                                    # notebook setting: risk aversion per Rs 1000
thr_ra = (np.exp(A_RISK / 1000 * C) - 1) / (np.exp(A_RISK / 1000 * L) - 1)
assert f"{thr_ra:.3f}" == a["thr_ra"]

# value of information: the farmer's "do you see lesions?" treated as a test (sensitivity = specificity, LR+ = 3)
SENS = SPEC = 0.75
assert abs(SENS / (1 - SPEC) - LR_SYM) < 1e-9
p_lo = (1 - SPEC) * THR / ((1 - SPEC) * THR + SENS * (1 - THR))
p_hi = SPEC * THR / (SPEC * THR + (1 - SENS) * (1 - THR))
assert round(p_lo, 3) == a["p_lo"] and round(p_hi, 3) == a["p_hi"]
r19 = aug[aug.date == "2025-08-19"].iloc[0]
assert round(r19.EVSI) == a["evsi19"] and round(r19.EVPI) == a["evpi19"] and round(r19.p_weather, 3) == a["p19_w"]
worth = aug[(aug.p_weather > p_lo) & (aug.p_weather < p_hi)]
assert len(worth) == a["n_worth"] == int((aug.EVSI > 0.5).sum())
assert ", ".join(worth.date.dt.strftime("%d %b")) == a["worth_days"]
assert int(aug.favourable.sum()) == a["fav_aug"]
assert aug[aug.p_weather > THR].date.iloc[0].strftime("%d %b") == a["first_cross"]

# escalation: best cosine of each test question to the advisory notes
TAU_BGE = 0.62                                                  # notebook setting
ins, outs = scope[scope.in_scope], scope[~scope.in_scope]
assert len(ins) == pre["n_in"] and len(outs) == pre["n_out"]
assert int((outs.best_cos_bge < TAU_BGE).sum()) == a["bge_esc_out"] == pre["esc_out_at_062"]
assert int((ins.best_cos_bge < TAU_BGE).sum()) == a["bge_esc_in"] == pre["esc_in_at_062"]
TAU_TF = a["tau_tfidf"]
assert int((outs.best_cos_tfidf < TAU_TF).sum()) == a["tf_esc_out"] and int((ins.best_cos_tfidf < TAU_TF).sum()) == a["tf_esc_in"]

# the real recorded LLM runs
q_final = next(c["reply"]["content"] for c in calls if c["model"] == "qwen3:8b" and c["reply"]["content"] and "cow" not in c["question"])
l_final = next(c["reply"]["content"] for c in calls if c["model"] == "llama3.2:3b" and c["reply"]["content"])
cow = [c for c in calls if "cow" in c["question"]]
q, l, qc = llm["qwen_story"], llm["llama_story"], llm["qwen_cow"]
assert q["tool calls"] == a["q_tools"]
assert l["tool calls"] == a["l_tools"] and q["numbers in answer"] == a["q_nums"] and q["traceable"] == a["q_traced"]
assert l["numbers in answer"] == a["l_nums"] and l["traceable"] == a["l_traced"] and l["not in any tool output"] == a["l_bad_num"]
assert a["l_bad_num"] in l_final and "Spray today" in q_final
assert cow[0]["reply"]["tool_calls"][0]["function"]["name"] == "escalate" and qc["escalated"]
q_sec = round(sum(c["seconds"] for c in calls if c["model"] == "qwen3:8b" and "cow" not in c["question"]), 1)
l_sec = round(sum(c["seconds"] for c in calls if c["model"] == "llama3.2:3b"), 1)
assert q_sec == a["q_sec"] and l_sec == a["l_sec"]

n_kb = len(pd.read_csv(DATA / "advisory_kb.csv"))
mpl_style()

# ---------------------------------------------------------------- (2) Bayes over August
XL = (pd.Timestamp("2025-07-31 12:00"), pd.Timestamp("2025-08-31 12:00"))


def date_axis(ax):
    ax.set_xlim(*XL)
    ax.xaxis.set_major_locator(matplotlib.dates.DayLocator(bymonthday=[1, 8, 15, 22, 29]))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))


fig, ax = plt.subplots(figsize=(fw(600), 2.95))
x = aug.date
fav = aug.favourable == 1
ax.bar(x[fav], [0.04] * fav.sum(), width=0.8, bottom=-0.05, color=TEAL, label="favourable day")
ax.plot(x, aug.p_weather, color=BLUE, lw=2.2, label="weather only")
ax.plot(x, aug.p_with_lesions, color=GREEN, lw=1.6, ls=(0, (4, 2)), label="+ farmer sees lesions (odds × %g)" % LR_SYM)
ax.axhline(THR, color=RED, lw=1.3, ls=":")
ax.text(pd.Timestamp("2025-08-23"), THR + 0.03, f"act if p > C/L = {THR:.2f}", color=RED, fontsize=10)
d19 = r19.date
ax.plot([d19, d19], [r19.p_weather, r19.p_with_lesions], color=GOLD, lw=2)
ax.plot(d19, r19.p_weather, "o", color=GOLD, mec=INK, mew=0.8, ms=7, zorder=5)
ax.plot(d19, r19.p_with_lesions, "o", color=GOLD, mec=INK, mew=0.8, ms=7, zorder=5)
ax.annotate(f"19 Aug: {a['p19_w']} → {a['p19']}", (d19, r19.p_weather), xytext=(9, -26), textcoords="offset points",
            fontsize=10.5, color=GOLDTXT, fontweight="bold")
ax.set_ylim(-0.06, 1.05)
ax.set_ylabel("chance of blight, p")
date_axis(ax)
ax.legend(loc="upper left", fontsize=10, handlelength=1.8, borderaxespad=0.1)
fig.tight_layout(pad=0.3)
bayes_svg = svg(fig)

# ---------------------------------------------------------------- (3) cost-loss
fig, ax = plt.subplots(figsize=(fw(600), 2.85))
pg = np.linspace(0, 1, 101)
ax.plot(pg, np.full_like(pg, C), color=TEAL, lw=2.2, label=f"spray: ₹{C:,} for sure")
ax.plot(pg, pg * L, color=RED, lw=2.2, label=f"wait: p × ₹{L:,}")
ax.axvline(THR, color=GREY, lw=1, ls=":")
ax.axvline(thr_ra, color=GOLD, lw=1, ls=":")
wbox = dict(facecolor="white", edgecolor="none", pad=1.0)
ax.text(THR + 0.01, L * 0.93, f"C/L = {THR:.2f}", fontsize=10, color=INK, va="top", bbox=wbox)
ax.text(thr_ra + 0.01, L * 0.55, f"risk-averse {a['thr_ra']}", fontsize=10, color=GOLDTXT, va="center", bbox=wbox)
ax.plot(risk["p"], cl["expected_cost_wait"], "o", color=GOLD, mec=INK, mew=0.8, ms=8, zorder=5)
ax.annotate(f"p = {a['p19']}: waiting costs ₹{a['cost_wait']}", (risk["p"], cl["expected_cost_wait"]), xytext=(-12, 8),
            textcoords="offset points", fontsize=10.2, color=GOLDTXT, fontweight="bold", ha="right")
ax.set_xlim(0, 1); ax.set_ylim(0, L * 1.02)
ax.set_xlabel("chance of blight, p"); ax.set_ylabel("₹ per acre")
ax.text(0.985, C + 280, f"spray: ₹{C:,} for sure", ha="right", fontsize=10.2, color=TEAL, fontweight="bold")
ax.text(0.6, L * 0.42, f"wait: p × ₹{L:,}", ha="left", fontsize=10.2, color=RED, fontweight="bold")
fig.tight_layout(pad=0.3)
cost_svg = svg(fig)

# ---------------------------------------------------------------- (4) value of information over August
fig, ax = plt.subplots(figsize=(fw(600), 2.05))
ax.fill_between(x, 0, aug.EVPI, color="#E3E8EA", label="perfect information (EVPI)")
ax.bar(x, aug.EVSI, width=0.8, color=BLUE, label="asking “do you see lesions?” (EVSI)")
ax.plot(d19, r19.EVPI, "o", color=GOLD, mec=INK, mew=0.8, ms=7, zorder=5)
ax.annotate(f"19 Aug: EVSI ₹{a['evsi19']}, EVPI ₹{a['evpi19']}", (d19, r19.EVPI), xytext=(8, 14), textcoords="offset points",
            fontsize=10, color=GOLDTXT, fontweight="bold")
ax.set_ylim(0, aug.EVPI.max() * 1.35)
ax.set_ylabel("₹ per acre")
date_axis(ax)
ax.legend(loc="upper left", fontsize=9.8, handlelength=1.2, borderaxespad=0.05, ncol=1)
fig.tight_layout(pad=0.3)
voi_svg = svg(fig)

# ---------------------------------------------------------------- (5) escalation: best similarity to the notes
fig, ax = plt.subplots(figsize=(fw(600), 2.05))
rng = np.random.default_rng(0)
for row, col, tau in ((1, "best_cos_tfidf", TAU_TF), (0, "best_cos_bge", TAU_BGE)):
    ax.scatter(ins[col], row + 0.13 + rng.uniform(-0.07, 0.07, len(ins)), s=22, color=TEAL, edgecolor="white", lw=0.4, zorder=3)
    ax.scatter(outs[col], row - 0.13 + rng.uniform(-0.07, 0.07, len(outs)), s=26, color=RED, marker="s", edgecolor="white", lw=0.4, zorder=3)
    ax.plot([tau, tau], [row - 0.33, row + 0.33], color=INK, lw=1.8)
    ax.text(tau, row + 0.43, f"τ = {tau:g}", ha="center", fontsize=10, fontweight="bold")
ax.set_yticks([0, 1]); ax.set_yticklabels(["bge\nembeddings", "TF-IDF\nwords"], fontsize=10.5)
ax.set_ylim(-0.45, 2.05); ax.set_xlim(-0.02, 0.9)
ax.set_xlabel("best similarity of the question to any advisory note")
ax.scatter([], [], s=22, color=TEAL, label=f"in scope ({len(ins)})")
ax.scatter([], [], s=26, color=RED, marker="s", label=f"out of scope ({len(outs)})")
ax.legend(loc="upper left", fontsize=9.8, ncol=2, handletextpad=0.2, columnspacing=0.8, borderaxespad=0.0)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3)
esc_svg = svg(fig)


# ---------------------------------------------------------------- (1) trace rows
def args_txt(d):
    return ", ".join(f"{k}={v}" for k, v in d.items() if k != "query")


def result_txt(name, r):
    if name == "search_advice":
        n0 = r["notes"][0]
        return f"top note {n0['id']} “{n0['title']}”, confidence {r['confidence']}"
    if name == "blight_risk":
        return f"{r['favourable_days']} of {r['days']} days favourable: p = {r['p_weather']} → {r['p']} with lesions"
    if name == "get_weather":
        return f"rain today {r['rain_on_end_date_mm']} mm, mean RH {r['mean_rh_pct']} %"
    if name == "cost_loss":
        return f"wait ₹{r['expected_cost_wait']:,} &gt; spray ₹{r['expected_cost_spray']:,}: <b>{r['decision']}</b>"
    if name == "next_dry_day":
        return f"first dry day {pd.Timestamp(r['dry_day']).strftime('%d %b')} ({r['rain_mm']} mm)"
    return ""


rows = []
for s in steps:
    t = s["type"]
    if t == "user":
        rows.append(("user", "Farmer", f"“{e(s['text'])}”"))
    elif t == "think":
        continue
    elif t == "call":
        rows.append(("call", "Act", f"<span class='mono'>{s['name']}</span>({e(args_txt(s['arguments']))})"))
    elif t == "result":
        rows.append(("obs", "Observe", result_txt(s["name"], s["result"])))
    elif t == "answer":
        rows.append(("ans", "Answer", e(s["text"])))
# merge each call with its observation into one row
merged = []
for r in rows:
    if r[0] == "obs" and merged and merged[-1][0] == "call":
        merged[-1] = ("call", "Act → observe", merged[-1][2] + "<br><span class='obs'>→ " + r[2] + "</span>")
    else:
        merged.append(r)
merged[1] = ("ask", "Ask", merged[1][2])            # turn 1: the crop slot was empty, so the agent asks
trace_html = "".join(f'<tr class="{k}"><td class="tg">{lab}</td><td>{txt}</td></tr>' for k, lab, txt in merged)

css = f"""
.main {{ display: grid; grid-template-columns: 790px 620px 1fr; gap: 16px; height: 100%; }}
.col {{ display: grid; gap: 14px; min-height: 0; }}
.c1 {{ grid-template-rows: 1fr auto; }}
.c2 {{ grid-template-rows: 1fr 1fr; }}
.c3 {{ grid-template-rows: auto auto 1fr; }}
.cap {{ font-size: 14px; line-height: 1.36; margin-top: 3px; }}
.q {{ font-size: 15px; line-height: 1.38; margin-bottom: 5px; }}
.mono {{ font-family: Menlo, "SF Mono", Consolas, monospace; font-size: 13px; }}
.formula {{ font-size: 15px; padding: 5px 9px; background: #F4F6F5; margin: 4px 0 4px; line-height: 1.38; }}
.f {{ font-family: "Times New Roman", Times, serif; font-style: italic; font-size: 17px; }}
table.tr td {{ font-size: 13.8px; line-height: 1.32; padding: 4px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; }}
table.tr td.tg {{ width: 1%; white-space: nowrap; font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: {BLUE}; padding-top: 6px; }}
table.tr tr.user td.tg, table.tr tr.ask td.tg {{ color: {GREEN}; }}
table.tr tr.ans td.tg {{ color: {OKGREEN}; }}
table.tr tr.ans td {{ background: #F1F6F2; }}
.obs {{ color: {GREY}; }}
.loop {{ display: flex; gap: 12px; align-items: center; margin-bottom: 6px; }}
.loop svg {{ flex: 0 0 auto; }}
table.lm {{ margin-top: 2px; }}
table.lm th {{ font-size: 13px; text-align: left; color: {GREY}; font-weight: 600; padding: 3px 6px; border-bottom: 1.2px solid {INK}; }}
table.lm td {{ font-size: 14px; padding: 3.5px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; line-height: 1.3; }}
table.lm td:first-child {{ color: {GREY}; }}
.quote {{ border-left: 4px solid {RED}; background: #FBF3F1; padding: 5px 9px; font-size: 13.8px; line-height: 1.36; margin-top: 6px; }}
.note {{ margin-top: 6px; padding: 6px 10px; background: #FBF6E6; border-left: 4px solid {GOLD}; font-size: 14px; line-height: 1.36; }}
.take {{ border-color: {GREEN}; border-width: 1.6px; }}
.take p {{ font-size: 15.5px; line-height: 1.42; }}
"""

loop_svg = f"""<svg width="190" height="112" viewBox="0 0 190 112">
<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{GOLD}"/></marker></defs>
<circle cx="95" cy="56" r="40" fill="none" stroke="{GOLD}" stroke-width="2.4" stroke-dasharray="70 14" marker-end="url(#ah)"/>
<text x="95" y="11" text-anchor="middle" font-size="13" font-weight="700" fill="{GREEN}">reason</text>
<text x="188" y="84" text-anchor="end" font-size="13" font-weight="700" fill="{BLUE}">act</text>
<text x="2" y="84" text-anchor="start" font-size="13" font-weight="700" fill="{TEAL}">observe</text>
<text x="95" y="60" text-anchor="middle" font-size="12" fill="{INK}">LLM or</text>
<text x="95" y="74" text-anchor="middle" font-size="12" fill="{INK}">script</text></svg>"""

body = f"""
<div class="main">
 <div class="col c1">
  <div class="panel">
   <div class="ph"><span class="num">1</span><span class="pt">The agent loop on Basavaraj's question</span></div>
   <div class="loop">{loop_svg}
    <p class="q">19 August 2025, maize near Dharwad, after a week of drizzle. A scripted policy stands in for the language model: it asks for
    the missing slots (crop, place), then calls one tool at a time and reads each result before choosing the next.
    <b>Every number in the answer comes from a tool</b> ({n_calls} calls, real NASA POWER weather).</p></div>
   <table class="tr">{trace_html}</table>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">6</span><span class="pt">The same tools with real local LLMs (recorded runs)</span></div>
   <table class="lm">
    <tr><th></th><th>qwen3:8b</th><th>llama3.2:3b</th></tr>
    <tr><td>tool calls</td><td>{q['tool calls']}: {e(q['tools'])}</td><td>{l['tool calls']}: {e(l['tools'])}</td></tr>
    <tr><td>numbers traceable to a tool</td><td class="ok">{q['traceable']} of {q['numbers in answer']}</td><td class="bad">{l['traceable']} of {l['numbers in answer']} (“{e(l['not in any tool output'])}” from nowhere)</td></tr>
    <tr><td>ran the cost–loss rule</td><td class="ok">yes</td><td class="bad">no</td></tr>
    <tr><td>advice agrees with the tools</td><td class="bad">no: “spray today” in {a['rain_today']} mm of rain</td><td class="bad">no decision rule run</td></tr>
   </table>
   <div class="quote"><b>qwen3:8b:</b> “{e(q_final)}”</div>
   <div class="quote"><b>llama3.2:3b:</b> “{e(l_final)}”</div>
   <p class="cap">Model time {q_sec} s vs {l_sec} s. Number fidelity is necessary, not sufficient: a rule-based check of the advice against the
   tool results catches what it misses. On the cow question qwen3:8b called <span class="mono">escalate</span> and prescribed nothing.</p>
  </div>
 </div>

 <div class="col c2">
  <div class="panel">
   <div class="ph"><span class="num">2</span><span class="pt">Bayesian risk: update the belief one day at a time</span></div>
   <div class="formula">posterior odds = prior odds × <span class="f">LR</span><sub>day 1</sub> × … × <span class="f">LR</span><sub>day n</sub> × <span class="f">LR</span><sub>lesions</sub>
    <br><span class="small">prior {PRIOR:g}; favourable day (RH ≥ 90 %, rain ≥ 1 mm, 18–27 °C) × {LR_FAV:g}, other day × {LR_UNFAV:g}; lesions seen × {LR_SYM:g}</span></div>
   {bayes_svg}
   <p class="cap">{a['fav19']} of the {a['ndays19']} days before 19 August were favourable: the weather alone gives <b>p = {a['p19_w']}</b>;
   Basavaraj's report of lesions lifts it to <b>{a['p19']}</b> ({e(a['p19_words'])}). The weather-only belief first crossed the action line on
   {a['first_cross']}. An illustrative teaching model, not validated in the field.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">3</span><span class="pt">Cost–loss: spray when p &gt; C/L</span></div>
   <div class="formula">spray costs <span class="f">C</span> for sure; waiting costs <span class="f">L</span> only if blight comes, expected <span class="f">p·L</span>.
    &nbsp;Spray if <span class="f">p·L &gt; C</span>, i.e. <span class="f">p &gt; C/L</span> = {C:,} / {L:,} = <b>{THR:.2f}</b></div>
   {cost_svg}
   <p class="cap">At p = {a['p19']} waiting costs ₹{a['cost_wait']} against ₹{a['C']}: <b>{a['decision19']}</b>, an expected saving of
   <b>₹{a['saving19']} per acre</b>. But it rained {a['rain_today']} mm that day, so the agent advises the first dry morning, <b>{a['dry_day']}</b>.
   A risk-averse farmer's threshold falls to {a['thr_ra']}.</p>
  </div>
 </div>

 <div class="col c3">
  <div class="panel">
   <div class="ph"><span class="num">4</span><span class="pt">Value of information: worth one more question?</span></div>
   {voi_svg}
   <p class="cap">On 19 August a “no” would still leave p = {a['post_no']}, above {THR:.2f}: the advice is “spray” either way, so the question is worth
   <b>₹{a['evsi19']}</b>, although perfect knowledge would be worth ₹{a['evpi19']}. Asking pays only when the prior lies between {a['p_lo']} and {a['p_hi']}:
   on <b>{a['n_worth']} days</b> of August 2025. Ask when the answer can change the advice.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">5</span><span class="pt">How sure before it answers? Escalate to a person</span></div>
   {esc_svg}
   <p class="cap">If no advisory note is similar enough (below τ), the agent hands the question to the KVK. Word overlap separates the groups badly:
   TF-IDF hands over only <b>{a['tf_esc_out']} of {len(outs)}</b> out-of-scope questions. bge embeddings hand over <b>{a['bge_esc_out']} of {len(outs)}</b>, losing
   {a['bge_esc_in']} of {len(ins)} in-scope ones. Dose questions are refused by a fixed rule, never by similarity.</p>
  </div>
  <div class="panel take">
   <div class="ph"><span class="num">7</span><span class="pt">Take-home</span></div>
   <p>The LLM is the interface; the numbers come from tools and the decision from decision theory (Bayes, C/L, value of information).
   Test the agent, not its fluency: re-run every tool call, trace every number, and check that the advice agrees with the tools.</p>
   <p class="small" style="margin-top:6px">Limits: the {n_kb} advisory notes are paraphrased and written for teaching; the risk model is illustrative
   and not validated; saved 2025 observations stand in for a forecast; the out-of-scope word lists were written after seeing the test questions.</p>
  </div>
 </div>
</div>
"""

body = body.replace(" %", "\u00a0%")
html = page("ICAR AIMLAR Winter School · Notes · Graphical abstract",
            "How conversational agents and decision support work",
            "One farmer's question, answered by a tool-using agent: the loop, Bayesian risk, the cost–loss rule, value of information, escalation, and two real local LLMs",
            body, 2112, css)
render(html, "GA_Notes_How_Agents_Work")
