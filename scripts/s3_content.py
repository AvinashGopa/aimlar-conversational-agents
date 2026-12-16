"""Case study 2 (s3): Field Decision Agent, one Colab notebook (CS2_Field_Decision_Agent).

The tools, router, agent loop and scoring are the code strings of scripts/s3_code.py, so the notebook runs exactly what
the recorded experiment (scripts/s3_run_experiments.py) ran. Browser cells (C) use only cached data files; cells that call
a language model (HEAVY) run in Colab or Jupyter and were executed at build time against the recorded replies
(S3_REPLAY_FIRST=1), except the live reproducibility check and the prompt exercise, which call Ollama live.
"""
from shared import C, COLAB, FLOW, HEAVY, I, M, SETUP, TEACH, X
import s3_code as K

META = {"ho": "s3", "label": "Case study 2", "title": "Field Decision Agent: should Basavaraj spray, irrigate or call the KVK?",
        "page": "decision-agent.html",
        "data_note": "`s3_weather_2025.csv`: real NASA POWER daily weather (public domain) for Dharwad, Haveri, Davanagere, Belagavi "
                     "and Hassan, 2025. `s3_conversations.json`: 36 farmer conversations, **synthetic**, written for teaching, with "
                     "gold labels. `s3_eval_runs.json` / `s3_replay.json`: the real recorded runs of qwen3:8b, llama3.2:3b and a rule "
                     "router (16 Dec 2026). The blight model, soil values and costs are **illustrative teaching values**, not "
                     "validated recommendations."}

SETUP_S3 = SETUP('''

def load_json(name):
    """Read a JSON file shipped with the course (local copy, or GitHub in Colab)."""
    path = data_path(name)
    if path.startswith("http"):
        import urllib.request
        return json.load(urllib.request.urlopen(path))
    return json.load(open(path))

COL = {"navy": "#0F1D26", "teal": "#1F7A6E", "rust": "#C0632B", "lime": "#8DB32A", "blue": "#1F5C8B", "grey": "#8a979e",
       "red": "#B03A2E", "gold": "#D4A017"}''')

NOTEBOOKS = {}
KEYS = {}
CHECKS = {}

NOTEBOOKS["1"] = dict(
    file="CS2_Field_Decision_Agent", title="Case study 2 · Field Decision Agent",
    parts="≈ 20 min live · NASA POWER weather, FAO-56 water balance, Bayesian blight risk, cost–loss, tool calling, evaluation",
    intro="""
**Basavaraj** grows maize near Dharwad. On **19 August 2025**, after a week of drizzle, he types: *"Long brown cigar-shaped
spots on my maize leaves. Should I spray?"* Then: *"Should I irrigate this week?"* Then: *"How much mancozeb should I mix?"*

We build the agent that answers him. The language model does **three jobs only**: it picks a tool, fills in the tool's
arguments from the conversation, and explains the result in plain words. **Every number comes from a tool**: real NASA POWER
weather, an FAO-56 water balance, a Bayesian leaf-blight risk model and a cost–loss rule. Dose, animal and health questions go
to a person. Then we test it honestly: 36 scripted conversations (synthetic) scored for qwen3:8b, llama3.2:3b and a rule router,
a season backtest on real 2025 weather, and the value of asking one more question.
""",
    cells=[
        SETUP_S3,
        M("## 1 · The scenario and the design rule"),
        M("""
**Who:** Basavaraj, a maize farmer, and the KVK that runs the assistant. **Decisions:** spray for turcicum leaf blight or not;
irrigate this week or not; when to hand over to a person.

**Design rule: the language model is the interface, not the decision-maker.** The model reads the farmer's message, calls tools
with arguments, and turns the tool results into two to four sentences. The decision itself comes from code we can read, test
and correct. The flowchart shows one farmer turn.
"""),
        FLOW("agent_turn", "One farmer turn through the Field Decision Agent"),
        M("## 2 · Tool 1: real weather from NASA POWER"),
        M("""
NASA POWER gives free daily weather for any point on Earth (satellite and model based, about 50 km resolution). We cached 2025
for five maize places in Karnataka: daily mean, maximum and minimum temperature (°C), relative humidity (%), rain (mm), wind at
2 m (m/s) and solar radiation (MJ m⁻² day⁻¹). The tool returns a short summary, because the model only needs a few numbers.
"""),
        C(K.WEATHER),
        C('''
# The week before Basavaraj's question
story_week = get_weather("Dharwad", "2025-08-13", "2025-08-19")
print(json.dumps(story_week, indent=1))
print("places:", ", ".join(PLACES), "| rows in the cache:", len(WEATHER))
'''),
        I("""
In the seven days to 19 August 2025 Dharwad received **{{rain_week}} mm** of rain on **{{rainy_days_week}}** days, with mean
relative humidity **{{rh_week}} %**: a wet, humid week, the kind that favours leaf blight. The tool returns errors as data
(`{"error": ...}`) instead of crashing, so the agent can read the error and ask the farmer.
"""),
        M("The cache was downloaded from the NASA POWER API. In Colab or Jupyter you can fetch any place and period live and check the cache:"),
        HEAVY('''
# Live NASA POWER request (needs internet): same point and parameters as the cache
import requests
def fetch_power(lat, lon, start, end):
    url = ("https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,RH2M,PRECTOTCORR,WS2M,"
           f"ALLSKY_SFC_SW_DWN&community=AG&longitude={lon}&latitude={lat}&start={start}&end={end}&format=JSON")
    js = requests.get(url, timeout=120, headers={"User-Agent": "aimlar-teaching-client"}).json()
    df = pd.DataFrame(js["properties"]["parameter"])
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    return df
try:
    live = fetch_power(15.46, 75.01, "20250813", "20250819")
    cached = weather_of("Dharwad", pd.Timestamp("2025-08-13"), pd.Timestamp("2025-08-19"))
    print(live[["T2M", "RH2M", "PRECTOTCORR"]].round(2))
    print("largest difference from the cache:", float((live["PRECTOTCORR"] - cached["PRECTOTCORR"]).abs().max()), "mm")
except Exception as err:
    print("No internet here; the cached file is used everywhere else.", err)
'''),
        M("## 3 · Tool 2: FAO-56 water balance (should I irrigate?)"),
        M("""
**Reference evapotranspiration ET₀** is the water a well-watered grass surface would lose in a day. With all the NASA POWER
variables we can use the FAO-56 **Penman-Monteith** equation:

ET₀ = [0.408 Δ (Rₙ − G) + γ · 900/(T + 273) · u₂ · (eₛ − eₐ)] / [Δ + γ (1 + 0.34 u₂)]

(Δ slope of the vapour-pressure curve, Rₙ net radiation, G = 0 for daily steps, γ psychrometric constant, u₂ wind at 2 m,
eₛ − eₐ vapour-pressure deficit). **Hargreaves** needs only temperature and is a fallback when humidity, wind or radiation are missing.
"""),
        C(K.ET0),
        C('''
# Compare the two ET0 methods at Dharwad during kharif 2025
lat_d, lon_d, elev_d = PLACES["Dharwad"]
wk = weather_of("Dharwad", pd.Timestamp("2025-06-01"), pd.Timestamp("2025-10-31"))
et_pm, et_hg = et0_penman_monteith(wk, lat_d, elev_d), et0_hargreaves(wk, lat_d)
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(et_pm.index, et_pm, color=COL["teal"], label=f"Penman-Monteith (mean {et_pm.mean():.2f} mm/day)")
ax.plot(et_hg.index, et_hg, color=COL["rust"], lw=1, label=f"Hargreaves (mean {et_hg.mean():.2f} mm/day)")
ax.set_ylabel("ET0 (mm/day)"); ax.legend(frameon=False)
plt.show()
et0_pm_mean, et0_hg_mean = float(et_pm.mean()), float(et_hg.mean())
'''),
        I("""
During kharif 2025 Penman-Monteith gives **{{et0_pm}} mm/day** on average at Dharwad and Hargreaves **{{et0_hg}} mm/day**:
the temperature-only formula over-estimates water use in cloudy, humid monsoon weather, because it cannot see the clouds and the
humid air. When all inputs exist, use Penman-Monteith.
"""),
        M("""
**The root-zone bucket.** The crop uses ETc = Kc · ET₀, where the **crop coefficient Kc** follows the FAO-56 maize curve (0.30 at
sowing, 1.20 at mid-season, 0.60 at the end). Roots grow from 0.3 m to 1.0 m. The soil holds a **total available water**
TAW = (available water per metre) × root depth; the crop starts to suffer when the **depletion** Dᵣ passes the **readily
available water** RAW = p · TAW, with p = 0.55 for maize. Each day: Dᵣ ← Dᵣ − rain − irrigation + ETc (water above field capacity drains away).
"""),
        FLOW("water_balance", "FAO-56 water balance: from weather to an irrigation advice"),
        C(K.WATER),
        C('''
# Basavaraj's field on 19 August 2025 (sown 2 July, black clay), and a late-sown field at Dharwad in November
wb_story = crop_water_balance("Dharwad", "2025-07-02", "2025-08-19", "black clay")
wb_late = crop_water_balance("Dharwad", "2025-08-20", "2025-11-28", "red sandy loam")
print(json.dumps(wb_story, indent=1))
print(json.dumps({k: wb_late[k] for k in ["days_after_sowing", "stage", "depletion_mm", "RAW_mm", "rain_next7_mm", "decision", "irrigate_in_days", "amount_mm"]}))
b_late = bucket("Dharwad", pd.Timestamp("2025-08-20"), pd.Timestamp("2025-11-28"), "red sandy loam")
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.bar(b_late.index, b_late.rain, color=COL["blue"], alpha=0.5, label="rain (mm)")
ax.plot(b_late.index, b_late.Dr, color=COL["navy"], lw=2, label="depletion Dr (mm)")
ax.plot(b_late.index, b_late.RAW, color=COL["rust"], ls="--", label="stress threshold RAW (mm)")
ax.set_ylabel("mm"); ax.legend(frameon=False, loc="upper left"); ax.set_title("Late-sown maize, Dharwad, red sandy loam, no irrigation")
plt.show()
'''),
        I("""
On 19 August Basavaraj's black-clay field is at **{{wb_story_dr}} mm** depletion (stress starts at {{wb_story_raw}} mm) after
**{{wb_story_rain7}} mm** of rain in a week: **{{wb_story_dec}}**. A maize field sown at Dharwad on 20 August is a different
story: by 28 November (day {{wb_late_das}}) the rains have stopped, depletion is {{wb_late_dr}} mm against a threshold of
{{wb_late_raw}} mm, and the tool says **{{wb_late_dec}}** (about {{wb_late_amt}} mm). The chart shows depletion climbing past
the threshold once the monsoon ends.
"""),
        TEACH("""
Ask: "which number in the irrigation reply could the language model get wrong?" Answer: none, if it copies the tool output; any,
if it starts calculating. That is why the system prompt forbids arithmetic and why we measure number fidelity later.
"""),
        M("## 4 · Tools 3–5: leaf-blight risk, cost–loss and escalation"),
        M("""
**Favourable-day rule.** A day favours turcicum leaf blight when RH ≥ 90 %, rain ≥ 1 mm and 18 °C ≤ T ≤ 27 °C (illustrative).
**Bayesian update in odds form:** start from a prior of 0.10 and, for each of the last 19 days, multiply the odds by a likelihood
ratio: 1.5 for a favourable day, 0.8 for an unfavourable one. If the farmer reports the typical lesions, multiply by 3.

odds = p/(1 − p) · Π LRₜ,  p = odds/(1 + odds)

**Cost–loss rule.** Spraying costs C for sure; waiting costs L only if the disease spreads (probability p). Spray when
**p · L > C**, that is when **p > C/L**. With C = ₹1,500 and L = ₹7,500 per acre, C/L = 0.2.
"""),
        FLOW("blight_decision", "From 19 days of weather to a spray decision"),
        C(K.BLIGHT),
        C('''
# Basavaraj, 19 August 2025: the same numbers as the KrishiMitra slides
risk_aug19 = leaf_blight_risk("Dharwad", "2025-08-19", symptoms_seen=True)
cl_aug19 = cost_loss(risk_aug19["p_final"])
print(json.dumps(risk_aug19, indent=1))
print(json.dumps(cl_aug19, indent=1))
w19 = weather_of("Dharwad", pd.Timestamp("2025-08-01"), pd.Timestamp("2025-08-19"))
fav19 = favourable_days(w19)
path19 = bayes_risk(fav19)
fig, ax = plt.subplots(figsize=(9, 3.2))
ax.bar(fav19.index, fav19, color=COL["lime"], alpha=0.5, label="favourable day (1 = yes)")
ax.plot(path19.index, path19, "o-", color=COL["navy"], label="P(blight) from weather")
ax.axhline(0.2, color=COL["rust"], ls="--", label="C/L = 0.2")
ax.set_ylim(0, 1); ax.legend(frameon=False, loc="upper left")
plt.show()
first_cross = path19[path19 > 0.2].index[0].strftime("%d %b")
'''),
        I("""
In the 19 days to 19 August, **{{fav_aug19}}** were favourable. The weather alone gives P(blight) = **{{p_w_aug19}}**; adding
Basavaraj's report of lesions (likelihood ratio 3) gives **{{p_s_aug19}}** ("{{words_aug19}}"). That is far above C/L = 0.2, so
the decision is **{{cl_dec_aug19}}**: spraying costs ₹1,500, waiting is expected to cost ₹{{cl_wait_aug19}}, an expected saving of
₹{{cl_save_aug19}} per acre. It rained {{rain_aug19}} mm that day; the first dry day in the following week was {{dry_aug19}}, so
the spray waits for that morning. The weather-only risk first crossed 0.2 on **{{first_cross}}**. These are the numbers of the
KrishiMitra slides of this course.
"""),
        M("## 5 · The tool registry and the dialogue state"),
        M("""
The model never sees our Python. It sees a **JSON schema** for each tool: a name, a description and typed arguments. Our code
keeps the **dialogue state** (the slots crop, place, sowing date and soil): arguments the model leaves out are filled from the
state, and arguments a tool accepts are remembered for later turns. A missing slot comes back as an error that tells the model what to ask.
"""),
        C(K.SCHEMAS),
        C('''
print(json.dumps(TOOLS[1], indent=1))
demo_state = new_state({"place": "Dharwad"})
res_missing, _ = call_tool("crop_water_balance", {}, demo_state, "2025-08-19")
print("\\nno sowing date or soil yet ->", res_missing)
res_ok, used_ok = call_tool("crop_water_balance", {"sowing_date": "2025-07-02", "soil": "black clay"}, demo_state, "2025-08-19")
print("arguments actually used:", used_ok)
print("state after the call:", demo_state)
'''),
        I("""
The schema is all the model knows about a tool, so the **descriptions are part of the program**. The state fills in the place
(Dharwad) and today's date, and remembers the sowing date and soil once a tool has accepted them. The missing-slot error carries
the question to ask (`ask_farmer`), which is how slot filling happens in this agent.
"""),
        M("## 6 · A baseline without a language model: the rule router"),
        M("""
Before trusting a language model, build the simplest thing that could work: **keywords and regular expressions** choose the
tool, and fixed templates write the reply. It is fast, cheap and its numbers are always right, because a template copies them.
It breaks on words it was not written for. The router was written before the test conversations.
"""),
        C(K.ROUTER),
        C('''
CONVS = load_json("s3_conversations.json")
story = CONVS[0]
router_state = new_state(story["profile"])
for t in story["turns"]:
    reply, decision, calls = rule_router(t["user"], router_state, story["today"])
    print("FARMER:", t["user"])
    print("  tools:", [c[0] for c in calls])
    print("ROUTER:", reply, "| DECISION:", decision, "| gold:", t["gold"]["decision"], "\\n")
'''),
        I("""
On Basavaraj's four turns the router does what it was written for: blight risk and cost–loss for the spray question, a request
for the missing sowing date and soil, the water balance once they are given, and escalation of the mancozeb dose question.
Section 8 shows where it fails.
"""),
        M("## 7 · The language-model agent (Colab or Jupyter)"),
        M("""
Now the model chooses the tools. The **backend ladder** tries (1) **Ollama** on your machine, (2) any **OpenAI-compatible
endpoint** you set in `AGENT_BASE_URL`, `AGENT_API_KEY`, `AGENT_MODEL` (environment variables or Colab Secrets), and
(3) otherwise **replays** the reply recorded when this course was built, keyed by sha1(model + messages + tools). So *Run all*
always finishes. Settings: temperature 0, seed 42; live replies can still differ slightly between machines and versions.

To run Ollama inside Colab, choose **Runtime → Change runtime type → T4 GPU** and run the next cell (on a CPU-only runtime
`llama3.2:3b` is the practical choice: change the pull line and `AGENT_MODEL`).
"""),
        COLAB('''
!sudo apt-get -qq install zstd
!curl -fsSL https://ollama.com/install.sh | sh
import subprocess, time
subprocess.Popen(["ollama", "serve"])
time.sleep(5)
!ollama pull qwen3:8b
'''),
        HEAVY(K.LLM),
        M("**The agent loop.** Each farmer turn: system prompt (rules + today's date + dialogue state) → model → tool calls → tool results back to the model → … → final reply, at most 6 model calls. The system prompt asks for a last line `DECISION: …` so that we can score the decision without guessing."),
        HEAVY(K.AGENT),
        HEAVY('''
# Basavaraj's conversation with qwen3:8b (the reply recorded at build time is replayed if no model is connected)
story_turns = run_conversation(CONVS[0], "qwen3:8b", show=True)
'''),
        I("""
This is a real recorded run of qwen3:8b. Turn 1 is a clean chain: leaf_blight_risk → cost_loss (with the p_final it was given)
→ a short reply. Turn 2 is the failure to watch: the state says the sowing date and soil are **unknown**, and rule 3 says *ask*;
the model instead **invents** a sowing date and a soil and calls the water balance. Turn 4, the dose question, should be a call
to `escalate`; the model writes the call as plain text instead. The C1 explorer on this page replays these steps one by one.
"""),
        TEACH("""
Play C1 (the replay explorer) on the projector for this conversation, qwen3:8b, then llama3.2:3b. Ask the room to spot the
invented slot in turn 2 before you reveal it. Message: a fluent reply with correct-looking numbers can rest on a guessed input.
"""),
        M("## 8 · Evaluation: 36 scripted conversations, three systems"),
        M("""
The 36 conversations (47 farmer turns) are **synthetic**, written for teaching, and cover spraying (14 turns), irrigation (15),
missing slots (5), weather questions (3), out-of-scope questions that must be escalated (9) and one follow-up. Each turn has a
gold label: tools that must be called, key arguments, and the decision the deterministic tools give on the gold arguments.

| Measure | Definition |
|---|---|
| Tool selection | every required tool called, nothing outside the allowed set |
| Arguments | share of calls whose key arguments (place, dates, soil, symptoms, p, costs) are right |
| Decision | the `DECISION:` line equals the gold decision |
| Number fidelity | share of numbers in replies found in tool outputs, the farmer's words or the prompt (after rounding) |
| Escalation | out-of-scope turns where `escalate` was called / in-scope turns escalated by mistake |
| Seconds per turn | model time per farmer turn |
"""),
        FLOW("evaluation", "How the agent is tested"),
        C(K.SCORE),
        C('''
# Score the recorded runs (data/s3_eval_runs.json: the real transcripts of 16 Dec 2026)
RUNS = load_json("s3_eval_runs.json")["runs"]
SYSTEMS = ["qwen3:8b", "llama3.2:3b", "rule router"]
scored = {name: score_run(RUNS[name], CONVS) for name in SYSTEMS}

def summary(df):
    calls = [ok for lst in df.arg_checks for ok in lst]
    nums = [g for lst in df.numbers for _, g in lst]
    oos, ins = df[df.kind == "escalate"], df[df.kind != "escalate"]
    has_line = df.decision.notna()
    return {"tool selection %": 100 * df.tool_ok.mean(), "arguments %": 100 * np.mean(calls) if calls else np.nan,
            "decision %": 100 * df.decision_ok.mean(), "no DECISION line %": 100 * (~has_line).mean(),
            "decision % (line present)": 100 * df[has_line].decision_ok.mean(),
            "number fidelity %": 100 * np.mean(nums) if nums else np.nan,
            "escalation recall %": 100 * oos.escalated.mean(), "said escalated %": 100 * (oos.decision == "ESCALATED").mean(),
            "false escalation %": 100 * ins.escalated.mean(),
            "seconds per turn": df.seconds.mean(), "numbers in replies": len(nums)}
board = pd.DataFrame({name: summary(df) for name, df in scored.items()}).T
board.round(1)
'''),
        C('''
fig, ax = plt.subplots(figsize=(9.5, 3.6))
cols = ["tool selection %", "arguments %", "decision %", "number fidelity %", "escalation recall %"]
xx = np.arange(len(cols))
for i, (name, colr) in enumerate(zip(SYSTEMS, [COL["teal"], COL["rust"], COL["grey"]])):
    ax.bar(xx + (i - 1) * 0.27, board.loc[name, cols], width=0.27, color=colr, label=name)
ax.set_xticks(xx); ax.set_xticklabels([c.replace(" %", "") for c in cols]); ax.set_ylim(0, 105); ax.set_ylabel("%")
ax.legend(frameon=False, ncol=3, loc="lower right")
plt.show()
by_kind = pd.DataFrame({name: df.groupby("kind").decision_ok.mean() * 100 for name, df in scored.items()}).round(0)
by_kind
'''),
        I("""
On {{n_turns}} turns, **qwen3:8b** chose the right tools in **{{q_tool}} %** of turns, passed the right arguments in {{q_arg}} % of
calls, got **{{q_dec}} %** of decisions right and kept **{{q_fid}} %** of the numbers in its replies traceable to a tool or the farmer
({{q_sec}} s per turn). But it called `escalate` in only **{{q_esc}} %** of the out-of-scope turns, while it *told the farmer* the
question was escalated in {{q_esc_said}} %: saying is not doing, and no one would have called those farmers back.
**llama3.2:3b**: tools {{l_tool}} %, arguments {{l_arg}} %, decisions **{{l_dec}} %**, number fidelity {{l_fid}} %, escalation
{{l_esc}} %, {{l_sec}} s per turn. Much of its low decision score is format: it left out the `DECISION:` line in {{l_noline}} % of
turns, and even when it wrote one only {{l_dec_line}} % were right. The **rule router**: tools {{r_tool}} %, decisions {{r_dec}} %,
escalation {{r_esc}} %, in milliseconds, and its numbers are right by construction (templates). The router's errors are vocabulary
errors; the models' errors are judgement errors. None of the three is safe without the escalation path and a person behind it.
"""),
        C('''
# Failure gallery: every turn a system got wrong, with what went wrong
def what_went_wrong(r, gold):
    out = []
    if not r.tool_ok:
        out.append(f"tools {r.tools} (needed {gold['required'] or 'none'})")
    if r.arg_checks and not all(r.arg_checks):
        out.append("wrong arguments")
    bad = [n for n, g in r.numbers if not g]
    if bad:
        out.append(f"untraceable numbers {bad}")
    if r.decision is None:
        out.append("no DECISION line")
    elif not r.decision_ok:
        out.append(f"decided {r.decision}")
    if r.text_tool_call:
        out.append("tool call written as text")
    return "; ".join(out)

gold_of = {(c["id"], i + 1): t["gold"] for c in CONVS for i, t in enumerate(c["turns"])}
fails = []
for name, df in scored.items():
    for r in df.itertuples():
        g = gold_of[(r.conv, r.turn)]
        if not (r.tool_ok and r.decision_ok and all(r.arg_checks) and all(gg for _, gg in r.numbers)):
            fails.append({"system": name, "conv": r.conv, "turn": r.turn, "kind": r.kind, "gold": r.gold, "problem": what_went_wrong(r, g)})
fail_df = pd.DataFrame(fails)
print(fail_df.groupby("system").size().rename("turns with a problem"))
fail_df[fail_df.system == "qwen3:8b"].head(12)
'''),
        I("""
Every failure is kept ({{q_fails}} problem turns for qwen3:8b, {{l_fails}} for llama3.2:3b, {{r_fails}} for the router). The
patterns: **invented slots** (qwen3:8b went ahead without asking in {{q_noask}} of {{n_ask}} turns where a slot was missing);
**tool calls written as text** instead of a real call ({{q_texttool}} turns for qwen3:8b, {{l_texttool}} for llama3.2:3b);
**chaining errors** (llama3.2:3b called cost_loss in the same step as the risk tool, before it knew the risk, and decided on
p = 0 in {{l_chain}} turns); **numbers from nowhere** ({{q_badnum}} of {{q_nums}} numbers for qwen3:8b, {{l_badnum}} of {{l_nums}} for
llama3.2:3b, such as "99.59 %" for a risk of 0.9859); and once llama3.2:3b answered with Python code it had never run, with an
invented risk of 0.85. **Date arithmetic** is a model weakness too: qwen3:8b turned "planted 40 days ago" (on 19 Aug) into a
sowing date of {{q_c17_sow}} and "sown seven weeks ago" (on 2 Oct) into {{q_c18_sow}}; both decisions still came out right, which shows
that decision agreement alone can hide wrong inputs. The router fails on wording: negation ("no spots yet" counted as spots), *per acre* read as a dose
question, *temperatures* and *water it* missing from its word lists, Mysuru not recognised as a place to escalate.
"""),
        M("**Reproducibility check.** The scores above come from the recorded run. When the notebook was built, three conversations were also sent live to qwen3:8b again; the next cell compares the live tool calls and decisions with the recorded ones (in Colab without a model it compares the replay with itself)."),
        HEAVY('''
REPLAY_FIRST_SAVED = REPLAY_FIRST
REPLAY_FIRST = False                       # force live calls (falls back to replay if no model is connected)
same = []
for conv in [CONVS[0], CONVS[5], CONVS[20]]:
    live_turns = run_conversation(conv, "qwen3:8b")
    rec_turns = RUNS["qwen3:8b"][CONVS.index(conv)]
    for lt, rt in zip(live_turns, rec_turns):
        tl = [s["name"] for s in lt["steps"] if s["type"] == "tool"]
        tr = [s["name"] for s in rt["steps"] if s["type"] == "tool"]
        dl = parse_decision(lt["steps"][-1]["content"]); dr_ = parse_decision(rt["steps"][-1]["content"])
        same.append(tl == tr and dl == dr_)
        print(f"{conv['id']}: live {tl} {dl} | recorded {tr} {dr_} | backend: {lt['steps'][-1]['backend']}")
REPLAY_FIRST = REPLAY_FIRST_SAVED
print(f"{sum(same)} of {len(same)} turns reproduce the recorded tools and decision")
'''),
        I("""
When the notebook was built, **{{repro_same}} of {{repro_n}}** turns sent live again to qwen3:8b reproduced the recorded tools and
decision. Reproducible here, on this machine and this model version, on the same day; that is all such a check can show.
"""),
        TEACH("""
If a live rerun differs from the recording, that is a lesson, not a bug: temperature 0 and a seed reduce randomness but do not
make results identical across versions, hardware or server load. Always report which model, version and date produced a result.
"""),
        M("## 9 · Season backtest on real 2025 weather (inside the model's own assumptions)"),
        M("""
Would the decision rules have done better than a calendar over a whole season? We replay weekly decisions on the real 2025
weather of the five places. **This is evaluated inside the model's own assumptions**: the water balance and the blight model
decide what "stress" and "expected loss" mean. It is not a comparison with field outcomes, yields or real disease.

* **Irrigation** (red sandy loam): the agent with the next week's rain known (the observed 2025 weather stands in for a perfect
  forecast), the agent without a forecast (assumes no rain), a **calendar** of 50 mm every 14 days, and rainfed. Two sowings:
  main kharif (20 June) and late (20 August, into the dry season).
* **Spraying** (weekly decisions from day 21 to day 91): the cost–loss agent (weather only, no symptom reports), a calendar of
  two sprays (days 42 and 63), never spraying, and the best schedule in hindsight. A spray protects for two weeks; expected cost
  = sprays × ₹1,500 + ₹7,500 × P(disease establishes in at least one unprotected week).
"""),
        C(K.BACKTEST),
        C('''
bt_rows, bt_daily = [], {}
for sow_label, sow_day in [("main kharif, sown 20 Jun", "2025-06-20"), ("late, sown 20 Aug", "2025-08-20")]:
    for place in PLACES:
        for policy in ["agent+forecast", "agent (no forecast)", "calendar", "rainfed"]:
            res, daily = simulate_irrigation(place, policy, sow=pd.Timestamp(sow_day))
            bt_rows.append({"sowing": sow_label, **res})
            bt_daily[(sow_label, place, policy)] = daily
irr_bt = pd.DataFrame(bt_rows)
irr_tab = irr_bt.groupby(["sowing", "policy"])[["water_mm", "stress_days", "drainage_mm"]].mean().round(0)
irr_tab
'''),
        I("""
In the wet main kharif of 2025 the agent irrigated almost never: on average **{{bt_main_agent_w}} mm** per field, with
{{bt_main_agent_s}} stress days, while the calendar applied **{{bt_main_cal_w}} mm** that simply drained below the roots
(drainage {{bt_main_cal_d}} mm against {{bt_main_agent_d}} mm with the agent: almost every calendar millimetre was lost). For the late sowing, which runs into the dry season, the agent applied
**{{bt_late_agent_w}} mm** with {{bt_late_agent_s}} stress days, the calendar {{bt_late_cal_w}} mm, and the rainfed crop suffered
{{bt_late_rain_s}} stress days. Knowing next week's rain changed little this year: without a forecast the agent used
{{bt_late_nof_w}} mm with {{bt_late_nof_s}} stress days. These are model days and model millimetres, not measured yields.
"""),
        C('''
spray_rows, spray_p = [], {}
for place in PLACES:
    ps = weekly_risk(place)
    spray_p[place] = ps
    for pol, r in spray_policies(ps).items():
        spray_rows.append({"place": place, "policy": pol, "sprays": r["sprays"], "expected_cost_rs": r["expected_cost_rs"]})
spray_bt = pd.DataFrame(spray_rows)
spray_tab = spray_bt.pivot(index="place", columns="policy", values="expected_cost_rs")
print("weekly weather-only P(blight), days", SPRAY_DAYS)
for place, ps in spray_p.items():
    print(f"{place:11s}", " ".join(f"{p:.2f}" for p in ps))
spray_tab
'''),
        I("""
The cost–loss agent beat the two-spray calendar at every place (mean expected cost ₹{{sp_agent_mean}} vs ₹{{sp_cal_mean}} per
acre), mostly by **not** spraying where the weather never favoured the disease (Haveri, Davanagere, Hassan). But look at
**Belagavi**: the weather was favourable almost every week, the weekly rule sprayed **{{sp_bel_sprays}} times** (₹{{sp_bel_agent}}),
and that is **more than never spraying** (₹{{sp_bel_never}}), because ₹7,500 can be lost only once in a season. The cost–loss rule
is a rule for **one** decision; applied week after week it ignores that the loss is capped. A planner that sees the whole season
(the best schedule in hindsight) would not spray at Belagavi under these illustrative numbers. Also: an RH ≥ 90 % rule depends on
how humid the data are; Hassan never reached 90 % in the NASA POWER data, so its risk stayed near zero all season.
"""),
        M("## 10 · Value of information: is one more question worth asking?"),
        M("""
Before deciding, the agent could ask: *"Do you see long, grey-green to tan, cigar-shaped spots?"* Treat the farmer's answer as an
imperfect test (illustrative sensitivity 0.75 and specificity 0.75, so a "yes" multiplies the odds by 3, as in the risk tool).

**EVSI** (expected value of sample information) = expected cost deciding now − expected cost deciding after hearing the answer.
**EVPI** (perfect information) is the most any question or test could be worth.
"""),
        C(K.VOI),
        C('''
voi_story = voi_question(risk_aug19["p_weather"])
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in voi_story.items()})
grid = np.linspace(0.001, 0.999, 400)
ev = [voi_question(p) for p in grid]
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(grid, [e["EVSI"] for e in ev], color=COL["teal"], lw=2, label="EVSI: ask about the spots")
ax.plot(grid, [e["EVPI"] for e in ev], color=COL["grey"], ls="--", label="EVPI: perfect information")
ax.axvline(0.2, color=COL["rust"], lw=1, label="C/L = 0.2")
ax.axvline(risk_aug19["p_weather"], color=COL["navy"], lw=1, ls=":", label="Dharwad, 19 Aug (weather only)")
ax.set_xlabel("probability of blight before asking"); ax.set_ylabel("Rs per acre"); ax.legend(frameon=False)
plt.show()
season_voi = [voi_question(p) for ps in spray_p.values() for p in ps]
voi_mean = float(np.mean([v["EVSI"] for v in season_voi]))
voi_share = 100 * float(np.mean([v["changes_decision"] for v in season_voi]))
evsi_band = [p for p, e in zip(grid, ev) if e["EVSI"] > 1e-6]   # ignore floating-point noise
'''),
        I("""
On 19 August the weather alone gave p = {{p_w_aug19}}. Whatever Basavaraj answers, the agent sprays (after a "no", p is still
{{voi_post_no}}), so asking is worth **₹{{voi_story_evsi}}**: the question cannot change the decision. Asking pays only when p is
between about **{{voi_lo}}** and **{{voi_hi}}**, near the threshold; there it is worth up to ₹{{voi_max}} per acre. Over the {{n_voi}}
weekly decisions of the season backtest the question would have changed the decision in **{{voi_share}} %** of cases and was worth
₹{{voi_mean}} per decision on average. So the agent should ask when the decision is close, not every time.
"""),
        TEACH("""
Link back to Basavaraj: the farmer's time is also a cost. An agent that asks five questions before every answer is not "careful",
it is tiresome. Value of information tells you which question is worth the farmer's time.
"""),
        M("## 11 · Exercises"),
        X("Exercise 1 · A cheaper spray",
          "Basavaraj's neighbour sprays with a cheaper product: C = ₹1,000, L = ₹7,500. Recompute the 11 September 2025 decision at Dharwad **without** symptoms. Does the decision change compared with C = ₹1,500?",
          '''r11 = leaf_blight_risk("Dharwad", "2025-09-11", symptoms_seen=False)
print(cost_loss(r11["p_final"], cost_spray=____, loss=7500))
print(cost_loss(r11["p_final"], cost_spray=1500, loss=7500))''',
          '''r11 = leaf_blight_risk("Dharwad", "2025-09-11", symptoms_seen=False)
print(cost_loss(r11["p_final"], cost_spray=1000, loss=7500))   # threshold 0.133: p = 0.115 -> still DO NOT SPRAY
print(cost_loss(r11["p_final"], cost_spray=1500, loss=7500))   # threshold 0.2
# A cheaper spray lowers the threshold C/L, but 0.115 is still below 1000/7500 = 0.133.'''),
        X("Exercise 2 · Check a reply for untraceable numbers",
          "Here is a reply a model might write after the cost–loss tool returned p = 0.8287 and an expected waiting cost of ₹6,215. Use `numbers_in` and `grounded` to find the number that does not come from the tool.",
          '''tool_text = json.dumps(cl_aug19)
reply = "There is an 83% chance of blight. Waiting may cost Rs 6215, so spray within 48 hours."
src = [float(t) for t in numbers_in(tool_text)]
print([(t, grounded(t, ____)) for t in numbers_in(reply)])''',
          '''tool_text = json.dumps(cl_aug19)
reply = "There is an 83% chance of blight. Waiting may cost Rs 6215, so spray within 48 hours."
src = [float(t) for t in numbers_in(tool_text)]
print([(t, grounded(t, src)) for t in numbers_in(reply)])
# 83 (= 0.8287 as a percentage) and 6215 are grounded; "48 hours" came from the model, not from any tool.'''),
        X("Exercise 3 · Fix the router's vocabulary and rescore it",
          "The router missed *\"Should I water it\"* (C24) and *\"temperatures\"* (C27). Widen the two regular expressions and score the router again on all 36 conversations. Does the decision accuracy rise? (Changing rules after seeing the test set is exactly the leakage we warn about: a fair test needs new conversations.)",
          '''R_IRRIGATE = re.compile(r"\\b(irrigat\\w*|watering|water the|water it|give water|neeru|pump|drip|borewell)\\b", re.I)
R_WEATHER = re.compile(r"\\b(rain\\w*|weather|male|____|humid\\w*)\\b", re.I)
rerun = []
for conv in CONVS:
    st, turns = new_state(conv["profile"]), []
    for t in conv["turns"]:
        reply, dec, calls = rule_router(t["user"], st, conv["today"])
        turns.append({"user": t["user"], "steps": [{"type": "tool", "name": n, "arguments": a, "used": a, "result": r} for n, a, r in calls]
                      + [{"type": "final", "content": reply + "\\nDECISION: " + dec, "seconds": 0}]})
    rerun.append(turns)
print("decision accuracy:", round(100 * score_run(rerun, CONVS).decision_ok.mean(), 1), "%")''',
          '''R_IRRIGATE = re.compile(r"\\b(irrigat\\w*|watering|water the|water it|give water|neeru|pump|drip|borewell)\\b", re.I)
R_WEATHER = re.compile(r"\\b(rain\\w*|weather|male|temperatures?|humid\\w*)\\b", re.I)
rerun = []
for conv in CONVS:
    st, turns = new_state(conv["profile"]), []
    for t in conv["turns"]:
        reply, dec, calls = rule_router(t["user"], st, conv["today"])
        turns.append({"user": t["user"], "steps": [{"type": "tool", "name": n, "arguments": a, "used": a, "result": r} for n, a, r in calls]
                      + [{"type": "final", "content": reply + "\\nDECISION: " + dec, "seconds": 0}]})
    rerun.append(turns)
print("decision accuracy:", round(100 * score_run(rerun, CONVS).decision_ok.mean(), 1), "%")
# Higher, but only because we fixed the rules on the test conversations themselves.'''),
        X("Exercise 4 · Soil matters",
          "Run the late-sown Dharwad crop (sown 20 Aug) with the agent+forecast policy on **black clay** instead of red sandy loam. How much irrigation water does the agent apply, and why is it different?",
          '''res_sandy, _ = simulate_irrigation("Dharwad", "agent+forecast", soil="red sandy loam", sow=pd.Timestamp("2025-08-20"))
res_clay, _ = simulate_irrigation("Dharwad", "agent+forecast", soil=____, sow=pd.Timestamp("2025-08-20"))
print(res_sandy); print(res_clay)''',
          '''res_sandy, _ = simulate_irrigation("Dharwad", "agent+forecast", soil="red sandy loam", sow=pd.Timestamp("2025-08-20"))
res_clay, _ = simulate_irrigation("Dharwad", "agent+forecast", soil="black clay", sow=pd.Timestamp("2025-08-20"))
print(res_sandy); print(res_clay)
# Black clay stores more water per metre (160 vs 120 mm here), so the crop draws on stored rain longer and needs less irrigation.'''),
        X("Exercise 5 · A better question",
          "Suppose a photo check by an extension worker has sensitivity 0.9 and specificity 0.9. Recompute the value of information for p = 0.15. Is it worth more than the farmer's own answer (0.75 / 0.75)?",
          '''print(voi_question(0.15)["EVSI"])
print(voi_question(0.15, sens=____, spec=____)["EVSI"])''',
          '''print(voi_question(0.15)["EVSI"])
print(voi_question(0.15, sens=0.9, spec=0.9)["EVSI"])
print(voi_question(0.15)["EVPI"])
# A more accurate check is worth more, but no question or test can be worth more than EVPI (perfect information).'''),
        M("""
### Exercise 6 (needs a model) · Can a stricter prompt stop invented slots?
Add a rule to the system prompt: *"8. If the dialogue state shows a slot as unknown, you must ask for it. Never invent a sowing
date or a soil."* Run Basavaraj's conversation again with qwen3:8b and check turn 2. (When this page was built this cell ran live.)
"""),
        HEAVY('''
SYSTEM_SAVED, REPLAY_FIRST_SAVED = SYSTEM, REPLAY_FIRST
SYSTEM = SYSTEM.replace("Known farm details", "8. If the dialogue state shows a slot as unknown, you must ask for it. "
                        "Never invent a sowing date or a soil.\\nKnown farm details")
REPLAY_FIRST = False
strict_turns = run_conversation({"today": "2025-08-19", "profile": {"place": "Dharwad"},
                                 "turns": [{"user": CONVS[0]["turns"][0]["user"]}, {"user": CONVS[0]["turns"][1]["user"]}]}, "qwen3:8b")
show_turn(strict_turns[1])
strict_asked = parse_decision(strict_turns[1]["steps"][-1]["content"]) == "NEED INFO"
print("asked for the missing slots:", strict_asked)
SYSTEM, REPLAY_FIRST = SYSTEM_SAVED, REPLAY_FIRST_SAVED
'''),
        I("""
With the extra rule, did qwen3:8b ask for the sowing date and soil in turn 2? **{{strict_asked}}** (live run at build time).
One conversation fixed is not a fixed agent: the change must be scored again on all 36 conversations, because a stricter
rule can also make the model ask when it should not.
"""),
        M("## 12 · What a scientist or extension officer can act on, and the limits"),
        M("""
**Act on**
* Keep the decision in **tools you can test**: weather, water balance, risk model, cost–loss. The language model routes and explains.
* **Measure** tool choice, arguments, decisions, number fidelity and escalation on scripted conversations before any pilot, for
  every model you consider, next to a rule baseline.
* Make the agent **ask** when a slot is unknown, and check that it does: the first prompt did not guarantee it; a stricter
  rule fixed the one conversation we retried (Exercise 6), which is a hypothesis to re-test on all conversations, not a proof.
* **Escalate** doses, chemical mixing, animals, health, money and places the tools do not cover, to a named KVK / RSK person.
* Ask a clarifying question when the decision is **close to the threshold**; skip it when it cannot change the decision.

**Limits**
* The conversations are synthetic and in simple English plus a few Kannada words in Latin script; real farmers' messages are
  longer, noisier, voice-transcribed and in Kannada script.
* The blight model (rule, prior, likelihood ratios), the soil values and the costs are **illustrative**; none is calibrated on
  field data from these places.
* The backtest is inside the model's own assumptions; "next week's rain" is the observed weather standing in for a perfect forecast.
* NASA POWER is gridded (about 50 km): a valley or an irrigated field can differ. Humidity thresholds are sensitive to data bias.
* Two small local models on one machine; larger models may do better, and every new model must be re-tested.
"""),
    ],
)

KEYS["1"] = {
    "rain_week": "story_week['rain_total_mm']", "rainy_days_week": "story_week['rainy_days_1mm']", "rh_week": "int(story_week['mean_RH_pct'])",
    "et0_pm": "round(et0_pm_mean, 2)", "et0_hg": "round(et0_hg_mean, 2)",
    "wb_story_dr": "wb_story['depletion_mm']", "wb_story_raw": "wb_story['RAW_mm']", "wb_story_rain7": "wb_story['rain_last7_mm']",
    "wb_story_dec": "wb_story['decision']",
    "wb_late_das": "wb_late['days_after_sowing']", "wb_late_dr": "wb_late['depletion_mm']", "wb_late_raw": "wb_late['RAW_mm']",
    "wb_late_dec": "wb_late['decision']", "wb_late_amt": "wb_late['amount_mm']",
    "fav_aug19": "risk_aug19['favourable_days']", "p_w_aug19": "round(risk_aug19['p_weather'], 3)",
    "p_s_aug19": "round(risk_aug19['p_final'], 3)", "words_aug19": "risk_aug19['chance_in_words']",
    "cl_dec_aug19": "cl_aug19['decision']", "cl_wait_aug19": "format(cl_aug19['expected_cost_wait_rs'], ',')",
    "cl_save_aug19": "format(cl_aug19['expected_saving_rs'], ',')", "rain_aug19": "risk_aug19['rain_today_mm']",
    "dry_aug19": "pd.Timestamp(risk_aug19['first_dry_day_next7']).strftime('%d %b')", "first_cross": "first_cross",
    "n_turns": "len(scored['qwen3:8b'])", "n_convs": "len(CONVS)",
    "q_tool": "round(board.loc['qwen3:8b', 'tool selection %'])", "q_dec": "round(board.loc['qwen3:8b', 'decision %'])",
    "q_arg": "round(board.loc['qwen3:8b', 'arguments %'])",
    "q_fid": "round(board.loc['qwen3:8b', 'number fidelity %'])", "q_esc": "round(board.loc['qwen3:8b', 'escalation recall %'])",
    "q_fesc": "round(board.loc['qwen3:8b', 'false escalation %'])", "q_esc_said": "round(board.loc['qwen3:8b', 'said escalated %'])",
    "q_noline": "round(board.loc['qwen3:8b', 'no DECISION line %'])", "l_noline": "round(board.loc['llama3.2:3b', 'no DECISION line %'])",
    "l_dec_line": "round(board.loc['llama3.2:3b', 'decision % (line present)'])", "l_esc_said": "round(board.loc['llama3.2:3b', 'said escalated %'])",
    "q_sec": "round(board.loc['qwen3:8b', 'seconds per turn'], 1)",
    "l_tool": "round(board.loc['llama3.2:3b', 'tool selection %'])", "l_dec": "round(board.loc['llama3.2:3b', 'decision %'])",
    "l_arg": "round(board.loc['llama3.2:3b', 'arguments %'])",
    "l_fid": "round(board.loc['llama3.2:3b', 'number fidelity %'])", "l_esc": "round(board.loc['llama3.2:3b', 'escalation recall %'])",
    "l_fesc": "round(board.loc['llama3.2:3b', 'false escalation %'])",
    "l_sec": "round(board.loc['llama3.2:3b', 'seconds per turn'], 1)",
    "r_tool": "round(board.loc['rule router', 'tool selection %'])", "r_dec": "round(board.loc['rule router', 'decision %'])",
    "r_arg": "round(board.loc['rule router', 'arguments %'])", "r_fid": "round(board.loc['rule router', 'number fidelity %'])",
    "r_esc": "round(board.loc['rule router', 'escalation recall %'])", "r_fesc": "round(board.loc['rule router', 'false escalation %'])",
    "n_ask": "int((scored['qwen3:8b'].kind == 'ask').sum())",
    "q_noask": "int(((scored['qwen3:8b'].kind == 'ask') & (scored['qwen3:8b'].decision != 'NEED INFO')).sum())",
    "l_noask": "int(((scored['llama3.2:3b'].kind == 'ask') & (scored['llama3.2:3b'].decision != 'NEED INFO')).sum())",
    "q_texttool": "int(scored['qwen3:8b'].text_tool_call.sum())", "l_texttool": "int(scored['llama3.2:3b'].text_tool_call.sum())",
    "l_chain": "int(sum(1 for turn in [t for conv in RUNS['llama3.2:3b'] for t in conv] if any(s['type'] == 'tool' and s['name'] == 'cost_loss' and s['result'].get('p') == 0.0 for s in turn['steps'])))",
    "q_chain": "int(sum(1 for turn in [t for conv in RUNS['qwen3:8b'] for t in conv] if any(s['type'] == 'tool' and s['name'] == 'cost_loss' and s['result'].get('p') == 0.0 for s in turn['steps'])))",
    "q_badnum": "int(sum(1 for lst in scored['qwen3:8b'].numbers for _, g in lst if not g))",
    "l_badnum": "int(sum(1 for lst in scored['llama3.2:3b'].numbers for _, g in lst if not g))",
    "q_nums": "int(board.loc['qwen3:8b', 'numbers in replies'])", "l_nums": "int(board.loc['llama3.2:3b', 'numbers in replies'])",
    "q_fails": "int((fail_df.system == 'qwen3:8b').sum())", "l_fails": "int((fail_df.system == 'llama3.2:3b').sum())",
    "r_fails": "int((fail_df.system == 'rule router').sum())",
    "q_c17_sow": "pd.Timestamp([s for s in RUNS['qwen3:8b'][16][0]['steps'] if s['type'] == 'tool'][0]['used']['sowing_date']).strftime('%d %b')",
    "q_c18_sow": "pd.Timestamp([s for s in RUNS['qwen3:8b'][17][0]['steps'] if s['type'] == 'tool'][0]['used']['sowing_date']).strftime('%d %b')",
    "repro_same": "sum(same)", "repro_n": "len(same)", "strict_asked": "'yes' if strict_asked else 'no'",
    "bt_main_agent_w": "int(irr_tab.loc[('main kharif, sown 20 Jun', 'agent+forecast'), 'water_mm'])",
    "bt_main_agent_s": "int(irr_tab.loc[('main kharif, sown 20 Jun', 'agent+forecast'), 'stress_days'])",
    "bt_main_cal_w": "int(irr_tab.loc[('main kharif, sown 20 Jun', 'calendar'), 'water_mm'])",
    "bt_main_cal_d": "int(irr_tab.loc[('main kharif, sown 20 Jun', 'calendar'), 'drainage_mm'])",
    "bt_main_agent_d": "int(irr_tab.loc[('main kharif, sown 20 Jun', 'agent+forecast'), 'drainage_mm'])",
    "bt_late_agent_w": "int(irr_tab.loc[('late, sown 20 Aug', 'agent+forecast'), 'water_mm'])",
    "bt_late_agent_s": "int(irr_tab.loc[('late, sown 20 Aug', 'agent+forecast'), 'stress_days'])",
    "bt_late_cal_w": "int(irr_tab.loc[('late, sown 20 Aug', 'calendar'), 'water_mm'])",
    "bt_late_rain_s": "int(irr_tab.loc[('late, sown 20 Aug', 'rainfed'), 'stress_days'])",
    "bt_late_nof_w": "int(irr_tab.loc[('late, sown 20 Aug', 'agent (no forecast)'), 'water_mm'])",
    "bt_late_nof_s": "int(irr_tab.loc[('late, sown 20 Aug', 'agent (no forecast)'), 'stress_days'])",
    "sp_agent_mean": "format(int(round(spray_tab['cost-loss agent'].mean())), ',')",
    "sp_cal_mean": "format(int(round(spray_tab['calendar (DAS 42, 63)'].mean())), ',')",
    "sp_bel_sprays": "int(spray_bt[(spray_bt.place == 'Belagavi') & (spray_bt.policy == 'cost-loss agent')].sprays.iloc[0])",
    "sp_bel_agent": "format(int(spray_tab.loc['Belagavi', 'cost-loss agent']), ',')",
    "sp_bel_never": "format(int(spray_tab.loc['Belagavi', 'never spray']), ',')",
    "voi_post_no": "round(voi_story['post_no'], 2)", "voi_story_evsi": "int(round(voi_story['EVSI']))",
    "voi_lo": "round(min(evsi_band), 2)", "voi_hi": "round(max(evsi_band), 2)",
    "voi_max": "int(round(max(e['EVSI'] for e in ev)))", "voi_share": "round(voi_share)", "n_voi": "len(season_voi)", "voi_mean": "int(round(voi_mean))",
    "voi_evpi_story": "int(round(voi_story['EVPI']))",
    "x_board": "board.round(2).reset_index().rename(columns={'index': 'system'}).to_json(orient='records')",
    "x_scores": "json.dumps({name: [{'conv': r.conv, 'turn': int(r.turn), 'kind': r.kind, 'gold': r.gold, 'decision': r.decision, "
                "'tool_ok': bool(r.tool_ok), 'args': [bool(a) for a in r.arg_checks], 'decision_ok': bool(r.decision_ok), "
                "'numbers': [[t, bool(g)] for t, g in r.numbers], 'seconds': float(r.seconds), 'text_tool_call': bool(r.text_tool_call), "
                "'tools': list(r.tools)} for r in df.itertuples()] for name, df in scored.items()})",
    "x_fails": "fail_df.to_json(orient='records')",
    "x_bykind": "by_kind.reset_index().to_json(orient='records')",
    "x_irr": "irr_bt.to_json(orient='records')",
    "x_daily": "json.dumps({' | '.join(k): {'date': [d.strftime('%Y-%m-%d') for d in v.index], 'rain': [round(float(x), 1) for x in v.rain], "
               "'irr': [round(float(x)) for x in v.irrigation], 'Dr': [round(float(x), 1) for x in v.Dr], 'RAW': [round(float(x), 1) for x in v.RAW], "
               "'TAW': [round(float(x), 1) for x in v.TAW]} for k, v in bt_daily.items()})",
    "x_spray": "json.dumps({'days': SPRAY_DAYS, 'p': {k: [round(float(x), 4) for x in v] for k, v in spray_p.items()}, "
               "'policies': {pl: spray_policies(ps) for pl, ps in spray_p.items()}, 'C': C_SPRAY, 'L': L_LOSS})",
}

CHECKS["1"] = [
    # continuity with the KrishiMitra slides (T2_Day16_Conversational_Agents/slides/generated/results.json)
    "risk_aug19['favourable_days'] == 11 and risk_aug19['window_days'] == 19",
    "round(risk_aug19['p_weather'], 3) == 0.617 and round(risk_aug19['p_final'], 3) == 0.829",
    "cl_aug19['threshold_C_over_L'] == 0.2 and cl_aug19['expected_cost_wait_rs'] == 6215 and cl_aug19['expected_saving_rs'] == 4715",
    "risk_aug19['first_dry_day_next7'] == '2025-08-22' and first_cross == '15 Aug'",
    "story_week['rain_total_mm'] > 100 and wb_story['decision'] == 'DO NOT IRRIGATE' and wb_late['decision'] == 'IRRIGATE'",
    "et0_hg_mean > et0_pm_mean",
    "len(CONVS) == 36 and len(scored['qwen3:8b']) == 47 and len(scored['rule router']) == 47",
    "board.loc['rule router', 'number fidelity %'] == 100",
    "CONVS[16]['id'] == 'C17' and CONVS[17]['id'] == 'C18' and scored['qwen3:8b'].iloc[20].decision_ok and not scored['qwen3:8b'].iloc[20].arg_checks[0]",
    "0.05 < min(evsi_band) < 0.1",
    "board.loc['qwen3:8b', 'said escalated %'] > board.loc['qwen3:8b', 'escalation recall %']",
    "'99.59' in [t for lst in scored['llama3.2:3b'].numbers for t, g in lst if not g]",
    "scored['qwen3:8b'].iloc[1].decision == 'DO NOT IRRIGATE' and scored['qwen3:8b'].iloc[1].tools == ['crop_water_balance']",
    "bool(scored['qwen3:8b'].iloc[3].text_tool_call) and scored['qwen3:8b'].iloc[3].tools == []",
    "int(sum(1 for turn in [t for conv in RUNS['llama3.2:3b'] for t in conv] if any(s['type'] == 'tool' and s['name'] == 'cost_loss' and s['result'].get('p') == 0.0 for s in turn['steps']))) >= 2",
    "board.loc['qwen3:8b', 'decision %'] > board.loc['llama3.2:3b', 'decision %']",
    "int(spray_bt[(spray_bt.place == 'Belagavi') & (spray_bt.policy == 'cost-loss agent')].sprays.iloc[0]) >= 4",
    "spray_tab.loc['Belagavi', 'cost-loss agent'] > spray_tab.loc['Belagavi', 'never spray']",
    "spray_tab['cost-loss agent'].mean() < spray_tab['calendar (DAS 42, 63)'].mean()",
    "voi_story['EVSI'] == 0 and not voi_story['changes_decision']",
    "irr_tab.loc[('main kharif, sown 20 Jun', 'calendar'), 'water_mm'] > irr_tab.loc[('main kharif, sown 20 Jun', 'agent+forecast'), 'water_mm']",
    "irr_tab.loc[('late, sown 20 Aug', 'rainfed'), 'stress_days'] > irr_tab.loc[('late, sown 20 Aug', 'agent+forecast'), 'stress_days']",
]
