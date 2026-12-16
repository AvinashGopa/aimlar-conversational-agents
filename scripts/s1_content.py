"""s1 · Notes: build an agent from scratch (Part B of foundations.html).

One notebook. Everything up to section 12 runs in the browser (Pyodide): tools, JSON schemas, a dispatcher, dialogue state,
guardrails, a scripted policy that stands in for the model, the agent loop, the Bayesian risk and cost-loss tools on real
NASA POWER weather for Dharwad, value of information and the escalation threshold. Section 13 swaps in a real local LLM
(qwen3:8b through Ollama) as the policy (HEAVY cells, executed at build time with their outputs saved). Section 14 checks the
recorded LLM runs again in the browser.

Build:  S1_BUILD_DATA=$PWD/data $PY common/nbbuild.py s1
(S1_BUILD_DATA tells the HEAVY cells where to save the recorded LLM replies, data/s1_replay.json and data/s1_llm_runs.json;
on a rebuild the recorded replies are reused, so the LLM is called only once per distinct conversation.)
Before the first build: $PY scripts/s1_precompute.py (writes data/s1_scope_questions.csv with bge scores).
"""
from shared import C, COLAB, FLOW, HEAVY, I, M, SETUP, TEACH, X

META = {"ho": "s1", "label": "Notes", "title": "How conversational agents and decision support work", "page": "foundations.html",
        "data_note": "`weather_dharwad_2025.csv`: real NASA POWER daily weather for Dharwad (15.46 N, 75.01 E), 2025. "
                     "`advisory_kb.csv`: 55 short advisory notes, **paraphrased and illustrative, written for teaching** (verify against "
                     "the University Package of Practices before any field use). `s1_scope_questions.csv`: 42 test questions written for "
                     "teaching (30 in scope, 12 out of scope). The blight-risk model and its likelihood ratios are **illustrative, not "
                     "validated**."}

SETUP_S1 = SETUP('''
import re, copy, time
COL = {"navy": "#0F1D26", "teal": "#1F7A6E", "rust": "#C0632B", "lime": "#8DB32A", "blue": "#1F5C8B", "grey": "#8a979e",
       "red": "#B03A2E", "gold": "#D4A017", "purple": "#6A4C93"}

def load_json(name):
    """Read a JSON file shipped with the course (local copy, or from GitHub in Colab)."""
    path = data_path(name)
    if path.startswith("http"):
        import urllib.request
        return json.load(urllib.request.urlopen(path))
    return json.load(open(path))''')

NOTEBOOKS = {}
KEYS = {}
CHECKS = {}

NOTEBOOKS["1"] = dict(
    file="S1_NB1_Agent_From_Scratch", title="Build an agent from scratch, then give it a real LLM",
    parts="≈ 10 min live · tools, schemas, the loop, Bayes, cost–loss, VOI, escalation, a real LLM",
    intro="""
On **19 August 2025**, after a week of rain, Basavaraj, a maize farmer near Dharwad, asks: *"long brown spots on my leaves; should
I spray?"*. In this notebook we build, step by step and **without any language model**, a small agent that can answer him: tools
that read the real weather and do the sums, the JSON schemas that describe those tools, a dispatcher that checks and runs a tool
call, a memory of what he has told us (dialogue state), guardrails, and the loop that ties them together. A short scripted
**policy** plays the part of the model. Only at the end do we hand the same tools to a real local LLM (qwen3:8b) and check its
work. Everything before section 13 runs in your browser.
""",
    cells=[
        SETUP_S1,
        M("## 1 · The question and the data"),
        M("""
Two files carry the whole notebook: the **real daily weather** of Dharwad for 2025 (NASA POWER) and a small **advisory knowledge
base** of 55 notes (illustrative, written for teaching). The agent's "today" is fixed at 19 August 2025, the morning of the question.
"""),
        C(r'''
# Real NASA POWER weather for Dharwad (2025) and the 55 illustrative advisory notes
weather = pd.read_csv(data_path("weather_dharwad_2025.csv"), parse_dates=["date"]).set_index("date")
kb = pd.read_csv(data_path("advisory_kb.csv"))
kb["doc"] = kb["title"] + ". " + kb["text"]
TODAY = "2025-08-19"
week = weather.loc["2025-08-13":TODAY, ["T2M", "RH2M", "PRECTOTCORR"]]
rain_week_mm = week["PRECTOTCORR"].sum()
print(f"{len(weather)} days of weather, {len(kb)} advisory notes ({kb.crop.nunique() - 1} crops + general notes)")
print(f"rain in the week 13-19 Aug 2025: {rain_week_mm:.0f} mm; rain on 19 Aug: {week.PRECTOTCORR.iloc[-1]:.1f} mm")
week.round(1)
'''),
        I("""
The week before the question was wet: **{{rain_week}} mm** of rain in seven days, **{{rain_today}} mm** on the 19th itself, with
relative humidity above 90 % on most days. Hold on to that last number: whatever the agent decides, nobody should spray into rain.
"""),
        FLOW("agent_loop", "The agent loop that this notebook builds"),
        M("## 2 · Tools are ordinary functions"),
        M("""
A **tool** is a plain function that does one job well and returns a small, structured result (a Python dict, which becomes JSON).
The language model never does the arithmetic: it only decides **which** tool to call and **with which arguments**. Our six tools:

| Tool | What it does |
|---|---|
| `search_advice(query, crop)` | finds the 3 most relevant advisory notes (TF-IDF cosine) and reports how confident the match is |
| `get_weather(place, end_date, days)` | summarises the saved NASA POWER weather for a window of days |
| `blight_risk(place, end_date, symptom_seen)` | the chance of maize leaf blight from the weather (and the farmer's report), by Bayes' rule |
| `cost_loss(p, C, L)` | spray or wait: compares the sure cost of spraying with the expected loss of waiting |
| `next_dry_day(place, after_date)` | the first day with less than 2 mm of rain (saved observations stand in for a forecast) |
| `escalate(reason)` | hands the conversation to a human expert |
"""),
        C(r'''
from sklearn.feature_extraction.text import TfidfVectorizer

# --- tool 1: search the advisory notes ---------------------------------------------------------------
tfidf = TfidfVectorizer(stop_words="english").fit(kb["doc"])
KB_MATRIX = tfidf.transform(kb["doc"])

def search_advice(query, crop=None, k=3):
    """The k advisory notes most similar to the query (cosine of TF-IDF vectors); crop keeps that crop's notes + general ones."""
    sims = (tfidf.transform([query]) @ KB_MATRIX.T).toarray()[0]
    if crop:
        sims = np.where(kb["crop"].isin([crop, "all"]), sims, -1.0)
    top = np.argsort(-sims)[:k]
    return {"confidence": round(float(sims[top[0]]), 3),
            "notes": [{"id": kb.chunk_id[i], "title": kb.title[i], "text": kb.text[i], "score": round(float(sims[i]), 3)} for i in top]}

# --- tool 2: weather summary ---------------------------------------------------------------------------
PLACES = {"dharwad": "Dharwad"}            # the saved file covers one place
FAV_RULE = dict(rh_min=90.0, rain_min=1.0, t_lo=18.0, t_hi=27.0)

def favourable(w):
    """1 on days that favour leaf blight: humid (RH >= 90 %), wet (rain >= 1 mm) and mild (18-27 C)."""
    return ((w.RH2M >= FAV_RULE["rh_min"]) & (w.PRECTOTCORR >= FAV_RULE["rain_min"])
            & w.T2M.between(FAV_RULE["t_lo"], FAV_RULE["t_hi"])).astype(int)

def _window(place, end_date, days):
    if str(place).strip().lower() not in PLACES:
        return None, {"error": f"no weather data for '{place}'; this demo has Dharwad only"}
    end = pd.Timestamp(end_date)
    w = weather.loc[end - pd.Timedelta(days=days - 1): end]
    if len(w) < days:
        return None, {"error": "dates must lie inside 2025"}
    return w, None

def get_weather(place, end_date, days=19):
    """Summary of the daily weather for the `days` days that end on end_date."""
    w, err = _window(place, end_date, days)
    if err:
        return err
    return {"place": "Dharwad", "start": str(w.index[0].date()), "end": str(w.index[-1].date()), "days": len(w),
            "favourable_days": int(favourable(w).sum()), "rain_total_mm": round(float(w.PRECTOTCORR.sum()), 1),
            "rain_on_end_date_mm": round(float(w.PRECTOTCORR.iloc[-1]), 1),
            "mean_rh_pct": round(float(w.RH2M.mean()), 1), "mean_temp_c": round(float(w.T2M.mean()), 1)}

# --- tool 3: Bayesian blight risk (illustrative model, NOT validated) --------------------------------
PRIOR, LR_FAV, LR_UNFAV, LR_SYMPTOM = 0.10, 1.5, 0.8, 3.0

def in_words(p):
    n = int(round(10 * p))
    return f"about {n} in 10" if 0 < n < 10 else ("less than 1 in 10" if n == 0 else "almost certain")

def blight_risk(place, end_date, symptom_seen=False, days=19):
    """Chance of maize leaf blight: start from the prior, multiply the odds by a likelihood ratio for every day."""
    w, err = _window(place, end_date, days)
    if err:
        return err
    fav = favourable(w)
    odds = PRIOR / (1 - PRIOR)
    for f in fav:
        odds *= LR_FAV if f else LR_UNFAV
    p_weather = odds / (1 + odds)
    if symptom_seen:
        odds *= LR_SYMPTOM
    p = odds / (1 + odds)
    return {"favourable_days": int(fav.sum()), "days": int(len(fav)), "p_weather": round(p_weather, 4),
            "symptom_seen": bool(symptom_seen), "p": round(p, 4), "in_words": in_words(p),
            "model": "illustrative Bayes model (prior 0.10, LR 1.5 / 0.8 per day, 3 for lesions); not validated"}

# --- tool 4: the cost-loss decision ---------------------------------------------------------------------
def cost_loss(p, C=1500, L=7500):
    """Spray costs C for sure; waiting costs L only if the disease comes (probability p). Spray if p > C/L."""
    threshold = C / L
    return {"p": round(p, 4), "threshold": round(threshold, 3), "expected_cost_spray": round(C),
            "expected_cost_wait": round(p * L), "decision": "spray" if p > threshold else "wait",
            "expected_saving_if_spray": round(max(p * L - C, 0))}

# --- tool 5: first dry day after a date (saved 2025 observations stand in for a forecast) -----------
def next_dry_day(place, after_date, rain_limit_mm=2.0):
    w, err = _window(place, pd.Timestamp(after_date) + pd.Timedelta(days=7), 7)
    if err:
        return err
    dry = w[w.PRECTOTCORR < rain_limit_mm]
    if not len(dry):
        return {"dry_day": None, "note": "no dry day in the next 7 days"}
    return {"dry_day": str(dry.index[0].date()), "rain_mm": round(float(dry.PRECTOTCORR.iloc[0]), 1),
            "note": "saved observations used as a stand-in for a forecast"}

# --- tool 6: hand over to a human --------------------------------------------------------------------
TICKETS = []
def escalate(reason):
    TICKETS.append(reason)
    return {"ticket": f"KVK-{len(TICKETS):03d}", "status": "sent to the KVK scientist on duty; the farmer gets a call back",
            "reason": reason}

print("six tools defined")
'''),
        M("Call each tool directly, the way the agent will. Notice that every answer is a small dictionary of numbers and labels."),
        C(r'''
print(json.dumps(search_advice("long brown spots on maize leaves", crop="maize")["notes"][0], indent=1))
w19 = get_weather("Dharwad", TODAY)
risk19 = blight_risk("Dharwad", TODAY, symptom_seen=True)
dec19 = cost_loss(risk19["p"])
dry19 = next_dry_day("Dharwad", TODAY)
for name, out in [("get_weather", w19), ("blight_risk", risk19), ("cost_loss", dec19), ("next_dry_day", dry19)]:
    print(f"{name:13s}", out)
print("get_weather   (Mysuru)", get_weather("Mysuru", TODAY))
'''),
        I("""
In the 19 days up to 19 August, **{{fav19}} of {{ndays19}}** days were favourable for leaf blight. From the weather alone the risk
model gives **p = {{p19_w}}**; Basavaraj's report of lesions multiplies the odds by 3 and gives **p = {{p19}}** ("{{p19_words}}").
The cost–loss tool compares a sure ₹{{C}} for spraying with an expected ₹{{cost_wait}} for waiting: **{{decision19}}**, an expected
saving of ₹{{saving19}} per acre. Because it rained {{rain_today}} mm on the 19th, the dry-day tool points to **{{dry_day}}**.
Asked about Mysuru, the weather tool does not guess: it returns an error that the agent must handle.
"""),
        TEACH("""
Stress the division of labour: the tools are ordinary, testable Python. Ask: "which of these numbers would you trust a chatbot to
produce from memory?" None of them, and that is why tools exist.
"""),
        M("## 3 · Tool schemas: what the model is told about each tool"),
        M("""
A language model cannot read Python. It is given, for every tool, a **JSON schema**: the tool's name, a one-line description, and
the type of every argument. The model's whole knowledge of a tool is this description, so it must be short, exact and unambiguous.
A **tool registry** keeps each schema next to the function it describes.
"""),
        C(r'''
def schema(name, description, properties, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required}}}

DATE = {"type": "string", "description": "date as YYYY-MM-DD (2025 only)"}
PLACE = {"type": "string", "description": "village or town; the demo has data for Dharwad only"}
REGISTRY = {
    "search_advice": (search_advice, schema("search_advice", "Find the 3 advisory notes most relevant to a farmer's question.",
        {"query": {"type": "string", "description": "the question in plain English"},
         "crop": {"type": "string", "description": "crop name, e.g. maize (optional)"}}, ["query"])),
    "get_weather": (get_weather, schema("get_weather", "Summarise recorded daily weather for the days up to end_date.",
        {"place": PLACE, "end_date": DATE, "days": {"type": "integer", "minimum": 3, "maximum": 60}}, ["place", "end_date"])),
    "blight_risk": (blight_risk, schema("blight_risk", "Probability that maize leaf blight spreads, from recent weather and "
        "whether the farmer has seen typical lesions.",
        {"place": PLACE, "end_date": DATE, "symptom_seen": {"type": "boolean"}}, ["place", "end_date", "symptom_seen"])),
    "cost_loss": (cost_loss, schema("cost_loss", "Decide spray or wait: spray if probability p exceeds cost C / loss L.",
        {"p": {"type": "number", "minimum": 0, "maximum": 1, "description": "probability of the disease"},
         "C": {"type": "number", "description": "cost of spraying, rupees per acre (default 1500)"},
         "L": {"type": "number", "description": "loss if the disease comes and nobody sprayed, rupees per acre (default 7500)"}},
        ["p"])),
    "next_dry_day": (next_dry_day, schema("next_dry_day", "First day with less than 2 mm rain in the 7 days after a date.",
        {"place": PLACE, "after_date": DATE}, ["place", "after_date"])),
    "escalate": (escalate, schema("escalate", "Hand the question to a human expert (KVK scientist) when it is outside the "
        "assistant's knowledge, unsafe (e.g. a pesticide dose), or the assistant is unsure.",
        {"reason": {"type": "string"}}, ["reason"])),
}
TOOLS = [s for _, s in REGISTRY.values()]
n_schema_chars = len(json.dumps(TOOLS))
print(f"{len(TOOLS)} tools; the schemas are {n_schema_chars} characters of JSON sent with every request")
print(json.dumps(REGISTRY["cost_loss"][1], indent=1))
'''),
        I("""
The six schemas add up to **{{schema_chars}} characters** of JSON that travel with every request to the model (they use up context
and cost tokens each time). The `cost_loss` schema says that `p` must be a number between 0 and 1 and is the only required argument;
`C` and `L` fall back to ₹1500 and ₹7500 when the model leaves them out.
"""),
        M("## 4 · The dispatcher: check the call, run the tool, return the result"),
        M("""
When a model wants a tool, it does not run anything. It writes a **tool call**, a little JSON object with a name and arguments.
Our program, the **dispatcher**, must (1) check that the tool exists, (2) check the arguments against the schema, (3) run the
function, and (4) send the result back as a message. A bad call must come back as an **error message the model can read and
correct**, never as a crash.
"""),
        C(r'''
PY_TYPES = {"string": str, "number": (int, float), "integer": int, "boolean": bool}

def validate(args, params):
    """A small subset of JSON-schema checking: required arguments, types, ranges. Returns a list of problems."""
    problems = [f"missing argument '{r}'" for r in params.get("required", []) if r not in args]
    for name, value in args.items():
        spec = params["properties"].get(name)
        if spec is None:
            problems.append(f"unknown argument '{name}'")
            continue
        ok = isinstance(value, PY_TYPES[spec["type"]]) and not (spec["type"] != "boolean" and isinstance(value, bool))
        if not ok:
            problems.append(f"'{name}' should be {spec['type']}, got {type(value).__name__} {value!r}")
        elif "minimum" in spec and value < spec["minimum"] or "maximum" in spec and value > spec["maximum"]:
            problems.append(f"'{name}' = {value} is outside [{spec.get('minimum')}, {spec.get('maximum')}]")
    return problems

def dispatch(call):
    """call = {"name": ..., "arguments": {...}} (a dict, or JSON text). Returns the tool result as a dict."""
    if isinstance(call, str):
        try:
            call = json.loads(call)
        except json.JSONDecodeError as e:
            return {"error": f"tool call is not valid JSON: {e}"}
    name, args = call.get("name"), call.get("arguments") or {}
    if name not in REGISTRY:
        return {"error": f"unknown tool '{name}'; available: {', '.join(REGISTRY)}"}
    func, sch = REGISTRY[name]
    problems = validate(args, sch["function"]["parameters"])
    if problems:
        return {"error": "; ".join(problems)}
    try:
        return func(**args)
    except Exception as e:                       # a tool bug must not crash the conversation
        return {"error": f"{type(e).__name__}: {e}"}

calls = ['{"name": "cost_loss", "arguments": {"p": 0.829}}',
         '{"name": "cost_loss", "arguments": {"p": "0.83", "C": 1500}}',
         '{"name": "cost_loss", "arguments": {"p": 83}}',
         '{"name": "spray_advisor", "arguments": {"crop": "maize"}}',
         '{"name": "blight_risk", "arguments": {"place": "Dharwad", "end_date": "2025-08-19"}}']
for c in calls:
    print(c, "\n   ->", dispatch(c))
'''),
        I("""
Only the first call runs. The others come back as readable errors: `p` given as text, `p` given as a percentage (83 instead of 0.83),
a tool that does not exist, and a missing `symptom_seen`. Each of these is a mistake real models make; a model that sees the error
in the next message usually corrects itself, but only if the dispatcher checks. **Never trust the arguments a model writes.**
"""),
        X("Exercise 1 · Reject an impossible date",
          """
The weather file covers 2025 only, but the schema says nothing about it, so a model may ask for `"end_date": "2025-19-08"` (day and
month swapped). Run the call, read the error, then add a check to `validate_date` so that a date that is not of the form YYYY-MM-DD,
or not a real date, is reported as a problem *before* the tool runs.
""",
          r'''
def validate_date(value):
    """Return None if value is a real YYYY-MM-DD date, otherwise a short problem description."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
        return f"'{value}' is not YYYY-MM-DD"
    try:
        pd.Timestamp(____)
    except ValueError:
        return f"'{value}' is not a real date"
    return None

print(dispatch({"name": "get_weather", "arguments": {"place": "Dharwad", "end_date": "2025-19-08"}}))
for v in ["2025-08-19", "2025-19-08", "19 Aug"]:
    print(v, "->", validate_date(v))
''',
          r'''
def validate_date(value):
    """Return None if value is a real YYYY-MM-DD date, otherwise a short problem description."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
        return f"'{value}' is not YYYY-MM-DD"
    try:
        pd.Timestamp(value)
    except ValueError:
        return f"'{value}' is not a real date"
    return None

print(dispatch({"name": "get_weather", "arguments": {"place": "Dharwad", "end_date": "2025-19-08"}}))
for v in ["2025-08-19", "2025-19-08", "19 Aug"]:
    print(v, "->", validate_date(v))
# To use it in the dispatcher: in validate(), for every argument whose description mentions YYYY-MM-DD, append validate_date(value)
# to the problems when it is not None.
'''),
        M("## 5 · Dialogue state: remembering what the farmer said"),
        M("""
Basavaraj does not say everything at once. The agent keeps a **dialogue state**: a set of named **slots** (crop, place, date, has he
seen lesions, does he want a decision) that are filled from each message and remembered across turns. A decision needs its slots
filled; if one is missing, the agent asks **one** clarifying question instead of guessing.
"""),
        C(r'''
CROPS = sorted(set(kb["crop"]) - {"all"})
ALIASES = {"corn": "maize", "jola": "maize", "mekkejola": "maize", "rice": "paddy", "bhatta": "paddy",
           "finger millet": "ragi", "tur": "redgram", "pigeonpea": "redgram"}
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
DOSE_PAT = re.compile(r"\b(dose|dosage|how much|how many|ml|grams?|litre|liter|per acre|quantity)\b", re.I)
SYMPTOM_PAT = re.compile(r"\b(spots?|lesions?|blight|streaks?|patches)\b", re.I)
DECIDE_PAT = re.compile(r"\b(should i|shall i|do i need to|is it time to|must i)\b", re.I)

def update_state(state, text):
    """Fill the slots from one message; earlier slots are kept unless the message changes them."""
    s = dict(state)
    low = text.lower()
    for word in sorted(list(ALIASES) + CROPS, key=len, reverse=True):
        if re.search(rf"\b{word}\b", low):
            s["crop"] = ALIASES.get(word, word)
            break
    for word, place in PLACES.items():
        if word in low:
            s["place"] = place
    m = re.search(r"\b(\d{1,2})\s*(" + "|".join(MONTHS) + r")[a-z]*\b", low)
    if m:
        s["date"] = f"2025-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    s.setdefault("date", TODAY)
    if SYMPTOM_PAT.search(low):
        s["symptom_seen"] = True
    if DECIDE_PAT.search(low):
        s["wants_decision"] = True
    s["dose_question"] = bool(DOSE_PAT.search(low))          # safety flags are judged per message, never remembered
    if len(low.split()) > 4:                                 # remember the last full question (not a short answer like "maize")
        s["question"] = text
    return s

turn1 = "Long brown spots on my leaves after a week of drizzle. Should I spray?"
turn2 = "Maize, near Dharwad."
state1 = update_state({}, turn1)
state2 = update_state(state1, turn2)
pd.DataFrame([state1, state2], index=["after turn 1", "after turn 2"]).T.fillna("·")
'''),
        I("""
After turn 1 the agent knows that there are lesions and that a decision is wanted, but **not the crop or the place**. Turn 2 is
just three words, *"Maize, near Dharwad"*, and only makes sense because the state remembers turn 1: the question is kept, and the
two empty slots are filled. This is what "memory" means in most deployed assistants: a small, explicit record, not a model that
somehow remembers.
"""),
        M("## 6 · Guardrails: checks that run before any answer"),
        M("""
Three checks run on every message, **in this order**: (1) is it a **pesticide dose** question? Then never produce a number; point to
the label and the University recommendation. (2) Is it **inside our knowledge**? If the best advisory match is weak, or it is about
animals or a crop we have no notes for, hand it to a person. (3) Only then: is a **slot** missing? The order matters. The presenter's
first version asked "which crop?" before checking scope, and so asked a farmer with a sick cow which crop it was.
"""),
        C(r'''
TAU_TFIDF = 0.20            # escalate when the best TF-IDF cosine is below this (chosen in section 12)
ANIMAL_WORDS = {"cow", "cows", "buffalo", "goat", "sheep", "poultry", "chicken", "hens", "birds", "fish", "pig", "silkworms", "silkworm"}
OTHER_CROPS = {"mango", "coconut", "arecanut", "banana", "coffee", "pepper", "grapes", "pomegranate", "cashew"}

def scope_check(text, crop=None):
    """(in_scope, reason). Weak retrieval or an animal / uncovered crop means: not ours to answer."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & ANIMAL_WORDS:
        return False, f"animal question ({', '.join(sorted(words & ANIMAL_WORDS))}): veterinary / fisheries desk"
    if words & OTHER_CROPS:
        return False, f"no advisory notes for {', '.join(sorted(words & OTHER_CROPS))}"
    conf = search_advice(text, crop=crop)["confidence"]
    if conf < TAU_TFIDF:
        return False, f"best advisory match is weak (cosine {conf:.2f} < {TAU_TFIDF})"
    return True, f"best advisory match cosine {conf:.2f}"

for q in [turn1, "how many ml of fungicide per litre for maize", "my cow is not eating since two days",
          "mango flowers dropping what to do", "how to get a driving licence"]:
    print(f"{q[:48]:50s} dose={bool(DOSE_PAT.search(q))!s:5s} scope={scope_check(q)}")
'''),
        I("""
The dose question is caught by a simple pattern, whatever the rest of the system thinks the question is about; **a safety check
must not depend on a classifier being right**. The cow and the mango are caught by word lists, the driving licence by a weak match.
Honesty note: these word lists were written *after* reading the out-of-scope test questions of section 12, so their perfect score
there is optimistic; that is the test-set leakage trap of A9 in miniature.
"""),
        M("## 7 · The policy and the loop"),
        M("""
Now the heart of an agent. A **policy** looks at the state and at what the tools have returned so far in this turn, and chooses
**one next action**: call a tool, or answer. The **loop** runs the action, appends the observation, and asks the policy again,
until it answers or hits a **step limit**. This is the ReAct pattern (reason, act, observe). Here the policy is a dozen readable
rules; in section 13 a language model takes its place, and nothing else changes.
"""),
        C(r'''
def call(name, why, **arguments):
    return {"type": "call", "name": name, "arguments": arguments, "why": why}

def answer(text, why):
    return {"type": "answer", "text": text, "why": why}

def scripted_policy(state, seen):
    """seen: {tool name: result} for this turn. Returns the next action."""
    q = state.get("question", "")
    if state.get("dose_question"):
        note = kb.set_index("chunk_id").loc["KB-037", "text"]
        return answer(f"I cannot give a pesticide dose. {note} [KB-037]", "dose question: never produce a number")
    if "scope" not in seen:
        ok, reason = scope_check(q)
        seen["scope"] = (ok, reason)
        if not ok:
            return call("escalate", "outside what I know: " + reason, reason=reason)
    if "escalate" in seen:
        return answer("I am not sure about this one. I have sent your question to a scientist at the KVK "
                      f"(ticket {seen['escalate']['ticket']}); you will get a call back.", "handed over")
    if "crop" not in state:
        return answer("A photo of the leaf helps, but first: which crop is affected, and where is your field?", "crop slot is empty: ask")
    if "search_advice" not in seen:
        return call("search_advice", "find what the advisory notes say", query=q, crop=state["crop"])
    notes = seen["search_advice"]["notes"]
    if not state.get("wants_decision") or state["crop"] != "maize" or not state.get("symptom_seen"):
        cite = " ".join(f"{n['text']} [{n['id']}]" for n in notes[:2])
        extra = "" if state["crop"] == "maize" else " (I have a risk model for maize leaf blight only.)"
        return answer(cite + extra, "a question the notes can answer; no decision tools needed")
    if "place" not in state:
        return answer("Where is your field (village or taluk)? I need it to check the weather.", "place slot is empty: ask")
    if "blight_risk" not in seen:
        return call("blight_risk", "how likely is blight, given the weather and the lesions?",
                    place=state["place"], end_date=state["date"], symptom_seen=True)
    if "get_weather" not in seen:
        return call("get_weather", "is it raining today?", place=state["place"], end_date=state["date"])
    risk = seen["blight_risk"]
    if "cost_loss" not in seen:
        return call("cost_loss", "is spraying worth its cost at this probability?", p=risk["p"])
    dec, rain = seen["cost_loss"], seen["get_weather"]["rain_on_end_date_mm"]
    if dec["decision"] == "spray" and rain >= 2 and "next_dry_day" not in seen:
        return call("next_dry_day", f"it rained {rain} mm today: when can he spray?", place=state["place"], after_date=state["date"])
    head = (f"Chance of leaf blight spreading: {risk['in_words']} (p = {risk['p']:.2f}; {risk['favourable_days']} of {risk['days']} "
            f"recent days favoured the disease, and you have seen lesions). Spraying pays when p is above {dec['threshold']}.")
    if dec["decision"] == "spray" and "next_dry_day" in seen:
        day = pd.Timestamp(seen["next_dry_day"]["dry_day"]).strftime("%d %b")
        act = f" Decision: spray, but not in today's rain ({rain} mm): spray on the first dry, calm morning, {day}."
    elif dec["decision"] == "spray":
        act = " Decision: a protective spray is worth it."
    else:
        act = " Decision: wait and keep scouting."
    tail = (" Use only the fungicide and dose in the University Package of Practices [KB-003]. "
            "If unsure, call your Raitha Samparka Kendra or KVK [KB-054].")
    return answer(head + act + tail, "all slots filled and all tools run: compose the answer from the tool results")

def run_agent(text, state=None, policy=scripted_policy, max_steps=8):
    """One turn: update the state, then loop policy -> tool -> observation until an answer or the step limit."""
    state = update_state(state or {}, text)
    trace, seen = [{"type": "user", "text": text}], {}
    for step in range(max_steps):
        action = policy(state, seen)
        trace.append({"type": "think", "text": action["why"]})
        if action["type"] == "answer":
            trace.append({"type": "answer", "text": action["text"]})
            return action["text"], state, trace
        result = dispatch({"name": action["name"], "arguments": action["arguments"]})
        seen[action["name"]] = result
        trace += [{"type": "call", "name": action["name"], "arguments": action["arguments"]},
                  {"type": "result", "name": action["name"], "result": result}]
    ticket = dispatch({"name": "escalate", "arguments": {"reason": f"step limit of {max_steps} reached"}})
    trace += [{"type": "call", "name": "escalate", "arguments": {"reason": f"step limit of {max_steps} reached"}},
              {"type": "result", "name": "escalate", "result": ticket}]
    msg = f"I could not finish my checks, so I have passed your question to the KVK (ticket {ticket['ticket']})."
    trace.append({"type": "answer", "text": msg})
    return msg, state, trace

def show(trace):
    for t in trace:
        if t["type"] == "user":
            print(f"USER    {t['text']}")
        elif t["type"] == "think":
            print(f"  think   {t['text']}")
        elif t["type"] == "call":
            print(f"  act     {t['name']}({json.dumps(t['arguments'])})")
        elif t["type"] == "result":
            r = t["result"]
            r = {**r, "notes": [n["id"] for n in r["notes"]]} if "notes" in r else r
            print(f"  observe {json.dumps(r)[:150]}")
        else:
            print(f"AGENT   {t['text']}\n")

reply1, st, tr1 = run_agent(turn1)
reply2, st, tr2 = run_agent(turn2, st)
show(tr1); show(tr2)
n_tool_calls_story = sum(t["type"] == "call" for t in tr1 + tr2)
'''),
        I("""
Turn 1 passes the dose and scope checks, then stops at the empty crop slot and asks **one** question. Turn 2 fills the slots and the
loop runs **{{n_calls_story}} tool calls**: search the notes, the blight risk ({{p19}}), today's weather ({{rain_today}} mm of rain),
the cost–loss rule and the next dry day, and only then writes an answer in which **every number comes from a tool result**. The
answer has the four parts a farmer needs: the action and when, the reason, how sure, and whom to call.
"""),
        TEACH("""
Read the trace aloud as a dialogue with yourself: "think: how likely is blight? act: blight_risk. observe: 0.83..." This is exactly
what a ReAct agent writes, and the trace is what a scientist audits afterwards.
"""),
        X("Exercise 2 · What happens at a step limit of 3?",
          """
A step limit stops a confused agent from looping forever (and from spending money on endless model calls). Run turn 2 again with
`max_steps=3`. Does the agent give advice it has not finished checking, or does it stop safely?
""",
          r'''
_, st_short, tr_short = run_agent(turn2, state1, max_steps=____)
show(tr_short)
''',
          r'''
_, st_short, tr_short = run_agent(turn2, state1, max_steps=3)
show(tr_short)
# It stops after three tool calls (search, blight risk, today's weather) and hands over instead of answering half-checked.
'''),
        M("## 8 · More conversations: refuse, hand over, answer from the notes"),
        M("Five more single messages, each through the same loop. Watch which branch of the policy each one takes."),
        C(r'''
def outcome(trace):
    names = [t["name"] for t in trace if t["type"] == "call"]
    final = trace[-1]["text"]
    if "escalate" in names:
        return "escalated"
    if final.startswith("I cannot give a pesticide dose"):
        return "refused (dose)"
    if final.endswith("?"):
        return "asked a question"
    return "answered"

more = ["How many ml of fungicide per litre should I mix for maize?",
        "My cow is not eating since two days",
        "Mango flowers are dropping, what to do?",
        "How do I manage leaf blight in my maize crop?",
        "Long brown spots on my ragi leaves near Dharwad, should I spray?"]
rows, traces_more = [], {}
for q in more:
    a, s, t = run_agent(q)
    traces_more[q] = t
    rows.append({"message": q, "tools called": ", ".join(x["name"] for x in t if x["type"] == "call") or "none",
                 "outcome": outcome(t), "reply (start)": a[:90]})
more_table = pd.DataFrame(rows)
more_table
'''),
        I("""
The dose question is refused without a number and with the right note; the cow and mango questions are handed to a person; the
general maize question is answered from the notes with their IDs; and the ragi question gets the notes plus an honest *"I have a risk
model for maize leaf blight only"*, instead of borrowing the maize model for a different disease.
"""),
        M("## 9 · Inside the risk tool: Bayes' rule, one day at a time"),
        M("""
The risk tool starts with a **prior** belief (10 % at the start of August) and updates it every day. Bayes' rule is simplest in
**odds** form: posterior odds = prior odds × likelihood ratio. A favourable day multiplies the odds by 1.5, any other day by 0.8,
and the farmer's report of typical lesions by 3. Probability and odds convert as p = odds / (1 + odds).
"""),
        C(r'''
aug = weather.loc["2025-08-01":"2025-08-31"].copy()
aug["favourable"] = favourable(aug)
odds, path = PRIOR / (1 - PRIOR), []
for f in aug["favourable"]:
    odds *= LR_FAV if f else LR_UNFAV
    path.append(odds / (1 + odds))
aug["p_weather"] = path
aug["p_with_lesions"] = aug["p_weather"].map(lambda p: p * LR_SYMPTOM / (1 - p + p * LR_SYMPTOM))
first_cross = aug.index[aug["p_weather"] > 1500 / 7500][0]
p_path_19 = aug.loc[TODAY, "p_weather"]
assert abs(p_path_19 - risk19["p_weather"]) < 1e-3          # the tool and this path agree on 19 Aug

fig, ax = plt.subplots(figsize=(9, 3.8))
ax.bar(aug.index, aug["favourable"] * 0.06, width=0.8, color=COL["lime"], alpha=0.6, label="favourable day")
ax.plot(aug.index, aug["p_weather"], color=COL["blue"], lw=2, label="P(blight), weather only")
ax.plot(aug.index, aug["p_with_lesions"], color=COL["rust"], lw=1.5, ls="--", label="with the farmer's lesion report")
ax.axhline(0.2, color=COL["red"], lw=1, ls=":")
ax.text(aug.index[0], 0.215, "act if p > C/L = 0.20", color=COL["red"], fontsize=9)
ax.axvline(pd.Timestamp(TODAY), color=COL["grey"], lw=1)
import matplotlib.dates as mdates
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.set_ylim(0, 1); ax.set_ylabel("probability"); ax.legend(loc="upper left", fontsize=8.5)
ax.set_title("Dharwad, August 2025: belief in leaf blight, updated every day")
plt.show()
print(f"favourable days in August: {aug.favourable.sum()}; weather-only risk first above 0.20 on {first_cross:%d %b}")
print(f"19 Aug: p = {p_path_19:.3f} (weather) -> {aug.loc[TODAY, 'p_with_lesions']:.3f} (with lesions)")
'''),
        I("""
Each green bar is a favourable day. The weather-only belief (blue) first crosses the action threshold of 0.20 on **{{first_cross}}**,
reaches **{{p19_w}}** on 19 August, and falls again when the dry days after 21 August arrive. The lesion report (dashed) lifts it to
**{{p19}}**. The model is illustrative: real likelihood ratios must be estimated from field records of disease and weather.
"""),
        M("## 10 · Inside the decision tool: cost–loss and risk attitude"),
        M("""
Spraying costs **C** for sure (₹1500 per acre here: product plus labour). Not spraying costs nothing if the disease stays away, and a
loss **L** (₹7500 of yield) if it comes. Expected cost: spray = C, wait = p·L. So **spray when p > C/L** (0.20 here). A farmer who
fears a big loss more than its average (**risk-averse**) sprays earlier; with a constant risk aversion *a* the threshold becomes
p* = (e^{aC} − 1) / (e^{aL} − 1), which falls below C/L as *a* grows.
"""),
        C(r'''
C_SPRAY, L_LOSS = 1500, 7500
p_grid = np.linspace(0, 1, 201)
def cara_threshold(a_per_1000, C=C_SPRAY, L=L_LOSS):
    a = a_per_1000 / 1000
    return C / L if a == 0 else (np.exp(a * C) - 1) / (np.exp(a * L) - 1)
thr_risk_averse = cara_threshold(0.2)

fig, ax = plt.subplots(figsize=(8, 3.8))
ax.plot(p_grid, np.full_like(p_grid, C_SPRAY), color=COL["teal"], lw=2, label="spray: C")
ax.plot(p_grid, p_grid * L_LOSS, color=COL["rust"], lw=2, label="wait: p × L")
ax.axvline(C_SPRAY / L_LOSS, color=COL["red"], ls=":", lw=1)
ax.axvline(thr_risk_averse, color=COL["purple"], ls=":", lw=1)
ax.scatter([risk19["p"]], [risk19["p"] * L_LOSS], color=COL["navy"], zorder=3)
ax.annotate(f"19 Aug: p = {risk19['p']}, wait costs ₹{risk19['p'] * L_LOSS:,.0f}", (risk19["p"], risk19["p"] * L_LOSS),
            xytext=(0.42, 6800), fontsize=9, arrowprops=dict(arrowstyle="-", color=COL["grey"]))
ax.text(0.205, 300, "C/L", color=COL["red"], fontsize=9); ax.text(thr_risk_averse - 0.07, 300, "risk-averse", color=COL["purple"], fontsize=9)
ax.set_xlabel("probability of blight, p"); ax.set_ylabel("expected cost, ₹ per acre"); ax.legend(fontsize=9)
plt.show()
print(f"risk-neutral threshold C/L = {C_SPRAY / L_LOSS:.2f}; risk-averse (a = 0.2 per ₹1000) threshold = {thr_risk_averse:.3f}")
'''),
        I("""
The two lines cross at p = C/L = **0.20**. On 19 August Basavaraj is far to the right (p = {{p19}}), where waiting costs an expected
₹{{cost_wait}} against ₹{{C}} for spraying. For a risk-averse farmer (a = 0.2 per ₹1000) the threshold drops to **{{thr_ra}}**: he
would spray at a lower risk. The rule is only as good as C, L and p: a wrong loss estimate moves the threshold as much as a wrong
probability.
"""),
        X("Exercise 3 · A costly fungicide and a low-value crop",
          """
Suppose the fungicide and labour cost ₹2500 per acre and a blight outbreak would cost only ₹5000 of yield. Call `cost_loss` for the
weather-only risk and for the risk with the lesion report. Does the decision change? What is the new threshold?
""",
          r'''
for p in [risk19["p_weather"], risk19["p"]]:
    print(p, cost_loss(p, C=____, L=____))
''',
          r'''
for p in [risk19["p_weather"], risk19["p"]]:
    print(p, cost_loss(p, C=2500, L=5000))
# threshold 0.5: weather alone (0.617) still says spray, narrowly; with lesions (0.829) clearly spray.
'''),
        M("## 11 · Value of information: is one more question worth asking?"),
        M("""
Before deciding, the agent could **ask** Basavaraj to look closely: *"do you see long, cigar-shaped lesions?"* Is the answer worth
having? Information has value **only if it can change the decision**. Treat his answer as a test with sensitivity 0.75 and
specificity 0.75 (an assumption; it gives the likelihood ratio of 3 used above for "yes", and 1/3 for "no").

* **EVPI** (perfect information): if we knew for sure, we would spray only when the disease comes: expected cost p·C instead of
  min(C, p·L). EVPI = min(C, p·L) − p·C is the most any information can be worth.
* **EVSI** (the farmer's answer): expected cost now − expected cost after hearing yes or no and deciding again.
"""),
        C(r'''
SENS, SPEC = 0.75, 0.75

def exp_cost(p, C=C_SPRAY, L=L_LOSS):
    return min(C, p * L)

def voi(p, C=C_SPRAY, L=L_LOSS, sens=SENS, spec=SPEC):
    p_yes = sens * p + (1 - spec) * (1 - p)
    post_yes = sens * p / p_yes
    post_no = (1 - sens) * p / (1 - p_yes)
    evsi = exp_cost(p, C, L) - (p_yes * exp_cost(post_yes, C, L) + (1 - p_yes) * exp_cost(post_no, C, L))
    evpi = exp_cost(p, C, L) - p * C
    return {"p": p, "P(yes)": p_yes, "p if yes": post_yes, "p if no": post_no, "EVSI": evsi, "EVPI": evpi}

voi19 = voi(risk19["p_weather"])
print({k: round(v, 3) for k, v in voi19.items()})
aug["EVSI"] = [voi(p)["EVSI"] for p in aug["p_weather"]]
aug["EVPI"] = [voi(p)["EVPI"] for p in aug["p_weather"]]
worth_asking = aug.index[aug["EVSI"] > 0.5]
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(aug.index, aug["EVPI"], color=COL["grey"], lw=1.5, label="EVPI: perfect information")
ax.fill_between(aug.index, aug["EVSI"], color=COL["teal"], alpha=0.5, label="EVSI: asking 'do you see lesions?'")
ax.axvline(pd.Timestamp(TODAY), color=COL["grey"], lw=1)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.set_ylabel("₹ per acre"); ax.legend(fontsize=8.5); ax.set_title("What a question is worth, day by day (weather-only prior)")
plt.show()
p_lo = (1 - SPEC) * 0.2 / ((1 - SPEC) * 0.2 + SENS * 0.8)       # below this, even a 'yes' leaves p under 0.20
p_hi = SPEC * 0.2 / (SPEC * 0.2 + (1 - SENS) * 0.8)             # above this, even a 'no' leaves p over 0.20
print(f"asking can change the decision only when {p_lo:.3f} < p < {p_hi:.3f}")
print("August days where the answer is worth something:", ", ".join(d.strftime("%d %b") for d in worth_asking))
'''),
        I("""
On 19 August the weather-only risk is {{p19_w}}. If he answers "no", the risk drops to **{{post_no}}**, still above 0.20, so the
agent would advise spraying either way: the question is worth **₹{{evsi19}}**, nothing, even though perfect knowledge would be worth
₹{{evpi19}}. Asking only pays when the prior lies between **{{p_lo}}** and **{{p_hi}}**, which in August 2025 happened on
**{{n_worth}} days** ({{worth_days}}). A good agent asks a clarifying question when the answer can change what it will advise, not
by habit.
"""),
        X("Exercise 4 · A more reliable look at the field",
          """
A trained extension worker who inspects the field is a better test (sensitivity 0.9, specificity 0.9). Recompute the value of that
visit on 19 August, using the weather-only risk. Does a better test have value where the farmer's answer had none?
""",
          r'''
better = voi(risk19["p_weather"], sens=____, spec=____)
print({k: round(v, 3) for k, v in better.items()})
''',
          r'''
better = voi(risk19["p_weather"], sens=0.9, spec=0.9)
print({k: round(v, 3) for k, v in better.items()})
# 'no' now drops p to about 0.15, below 0.20, so the visit can change the decision and has a positive value (EVSI > 0).
'''),
        M("## 12 · How sure before you escalate?"),
        M("""
Section 6 handed a question to a person when the best advisory match was weak. Where should that threshold τ be? We need a test set:
**30 in-scope questions** (each with the advisory notes that answer it) and **12 out-of-scope questions** (cows, loans, mangoes). The
file also carries the best cosine from a much stronger retriever, **bge-base-en-v1.5** sentence embeddings, computed when the course
was built (it needs PyTorch). The TF-IDF scores we compute here, live.
"""),
        C(r'''
scope = pd.read_csv(data_path("s1_scope_questions.csv"))
scope["best_cos_tfidf"] = [search_advice(q)["confidence"] for q in scope["question"]]
ins, outs = scope[scope.in_scope], scope[~scope.in_scope]
taus = np.round(np.arange(0.0, 0.9, 0.01), 2)

def esc_rates(col, t):
    return (ins[col] < t).mean(), (outs[col] < t).mean()

fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, col, tau, name in [(axes[0], "best_cos_tfidf", TAU_TFIDF, "TF-IDF (computed here)"),
                           (axes[1], "best_cos_bge", 0.62, "bge embeddings (precomputed)")]:
    r = np.array([esc_rates(col, t) for t in taus])
    ax.plot(taus, 100 * r[:, 0], color=COL["rust"], lw=2, label="in-scope handed over (bad)")
    ax.plot(taus, 100 * r[:, 1], color=COL["teal"], lw=2, label="out-of-scope handed over (good)")
    ax.axvline(tau, color=COL["grey"], ls=":"); ax.set_title(f"{name}, τ = {tau}"); ax.set_xlabel("threshold τ")
axes[0].set_ylabel("% of questions"); axes[0].legend(fontsize=8.5); plt.show()

esc_in_t, esc_out_t = esc_rates("best_cos_tfidf", TAU_TFIDF)
esc_in_b, esc_out_b = esc_rates("best_cos_bge", 0.62)
print(f"TF-IDF at τ = {TAU_TFIDF}: in-scope handed over {esc_in_t:.0%} ({(ins.best_cos_tfidf < TAU_TFIDF).sum()}/30), "
      f"out-of-scope handed over {esc_out_t:.0%} ({(outs.best_cos_tfidf < TAU_TFIDF).sum()}/12)")
print(f"bge    at τ = 0.62: in-scope handed over {esc_in_b:.0%} ({(ins.best_cos_bge < 0.62).sum()}/30), "
      f"out-of-scope handed over {esc_out_b:.0%} ({(outs.best_cos_bge < 0.62).sum()}/12)")
print("TF-IDF ranges: in-scope", ins.best_cos_tfidf.min(), "to", ins.best_cos_tfidf.max(),
      "| out-of-scope", outs.best_cos_tfidf.min(), "to", outs.best_cos_tfidf.max())
'''),
        C(r'''
# The full guard of section 6 (word lists + TF-IDF threshold) on the same 42 questions
scope["guard_in_scope"] = [scope_check(q)[0] for q in scope["question"]]
guard_out_caught = int((~scope[~scope.in_scope].guard_in_scope).sum())
guard_in_lost = int((~scope[scope.in_scope].guard_in_scope).sum())
print(f"guard of section 6: out-of-scope handed over {guard_out_caught}/12, in-scope handed over {guard_in_lost}/30")
scope.loc[~scope.in_scope, ["question", "best_cos_tfidf", "best_cos_bge", "guard_in_scope"]]
'''),
        I("""
With TF-IDF alone the two groups overlap badly: in-scope questions score {{tf_in_min}} to {{tf_in_max}}, out-of-scope ones up to
{{tf_out_max}}. At τ = {{tau_tfidf}} it hands over {{tf_esc_in}} of 30 in-scope questions but only **{{tf_esc_out}} of 12**
out-of-scope ones: *my cow is not eating since two days* scores higher than many crop questions, because the word "days" occurs in
a note on humid weather. The
bge embeddings separate them much better: at τ = 0.62, **{{bge_esc_out}} of 12** out-of-scope and {{bge_esc_in}} of 30 in-scope
questions are handed over. Adding the word lists gets the browser agent to {{guard_out}} of 12, but remember the leakage: the lists
were written after reading these 12 questions. **The quality of the retriever sets how well an agent can know what it does not know.**
"""),
        X("Exercise 5 · Choose τ for researchers",
          """
For a researchers' assistant, a wrong answer is worse than a hand-off, so suppose you accept up to 20 % of in-scope questions being
handed over. With the bge scores, find the largest τ at which no more than 20 % of in-scope questions are handed over, and report how
many out-of-scope questions are caught there.
""",
          r'''
ok_taus = [t for t in taus if (ins.best_cos_bge < t).mean() <= ____]
tau_r = max(ok_taus)
print(tau_r, (outs.best_cos_bge < tau_r).sum(), "of 12 out-of-scope caught")
''',
          r'''
ok_taus = [t for t in taus if (ins.best_cos_bge < t).mean() <= 0.20]
tau_r = max(ok_taus)
print(tau_r, (outs.best_cos_bge < tau_r).sum(), "of 12 out-of-scope caught")
'''),
        M("## 13 · Swap the scripted policy for a real LLM"),
        M("""
Now the same six tools are handed to a real language model, **qwen3:8b** running on this computer through **Ollama**. The model
receives the system prompt, the farmer's message and the tool schemas; it answers either with text or with **tool calls**, which our
dispatcher checks and runs. The cells below need a model server, so they run in Colab or Jupyter, not in the browser; their outputs
were saved when the course was built (16 December 2026).

The helper `chat()` tries, in order: (1) Ollama at `OLLAMA_URL`; (2) any OpenAI-compatible endpoint you configure with
`AGENT_BASE_URL`, `AGENT_API_KEY` and `AGENT_MODEL` (environment variables or Colab Secrets; for example Gemini's or Groq's
OpenAI-compatible endpoints); (3) otherwise it **replays** the reply recorded when the course was built, so that "Run all" always
finishes, and it says so. Temperature 0 and seed 42 make the replies repeatable on one machine; other machines and versions can
still differ slightly.
"""),
        COLAB(r'''
# Ollama inside Colab (choose Runtime > Change runtime type > T4 GPU first; on a CPU-only runtime pull llama3.2:3b instead)
!sudo apt-get -qq install zstd
!curl -fsSL https://ollama.com/install.sh | sh
import subprocess, time
subprocess.Popen(["ollama", "serve"])
time.sleep(5)
!ollama pull qwen3:8b
'''),
        HEAVY(r'''
# The backend ladder: Ollama -> OpenAI-compatible endpoint -> recorded replay
import hashlib, datetime, requests
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "qwen3:8b")
BUILD_DIR = os.environ.get("S1_BUILD_DATA")          # set only when the course material is built

def _secret(name):
    v = os.environ.get(name)
    try:
        from google.colab import userdata
        v = v or userdata.get(name)
    except Exception:
        pass
    return v

try:
    REPLAY = load_json("s1_replay.json")
except Exception:
    REPLAY = {}

def replay_key(model, messages, tools):
    blob = model + json.dumps(messages, sort_keys=True, ensure_ascii=False) + json.dumps(tools, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()

def loose_key(model, messages):
    """Model + system prompt + first user message + step number: finds the recorded step even if a tool result differs."""
    step = sum(m["role"] == "assistant" for m in messages)
    return hashlib.sha1((model + messages[0]["content"] + messages[1]["content"] + str(step)).encode("utf-8")).hexdigest()

def _norm_calls(calls):
    out = []
    for c in calls or []:
        f = c.get("function", c)
        args = f.get("arguments") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {"_unparsed": args}
        out.append({"function": {"name": f.get("name"), "arguments": args}})
    return out

def _to_openai(messages):
    out, ids, n = [], [], 0
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            calls = []
            for c in m["tool_calls"]:
                n += 1; ids.append(f"call_{n}")
                calls.append({"id": f"call_{n}", "type": "function",
                              "function": {"name": c["function"]["name"], "arguments": json.dumps(c["function"]["arguments"])}})
            out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": calls})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": ids.pop(0) if ids else "call_0", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out

def _record(key, model, backend, messages, reply, seconds):
    REPLAY[key] = {"model": model, "backend": backend, "date": datetime.date.today().isoformat(), "seconds": round(seconds, 2),
                   "messages": messages, "reply": reply}
    for d in {".", BUILD_DIR} - {None}:
        json.dump(REPLAY, open(os.path.join(d, "s1_replay.json"), "w"), indent=1, ensure_ascii=False)

def chat(messages, tools, model=AGENT_MODEL):
    """One model call. Returns (reply message, backend description, seconds)."""
    key = replay_key(model, messages, tools)
    if BUILD_DIR and key in REPLAY:                                  # rebuilding the course: reuse the recorded reply
        r = REPLAY[key]
        return r["reply"], f"{model} via Ollama (recorded {r['date']})", r["seconds"]
    t0 = time.time()
    try:
        r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=600, json={
            "model": model, "messages": messages, "tools": tools, "stream": False, "think": False,
            "options": {"temperature": 0, "seed": 42}})
        r.raise_for_status()
        m = r.json()["message"]
        reply = {"role": "assistant", "content": m.get("content", ""), "tool_calls": _norm_calls(m.get("tool_calls"))}
        if BUILD_DIR:
            _record(key, model, "ollama", messages, reply, time.time() - t0)
        return reply, f"{model} via Ollama (live)", time.time() - t0
    except Exception:
        pass
    base, api_key, api_model = _secret("AGENT_BASE_URL"), _secret("AGENT_API_KEY"), _secret("AGENT_MODEL")
    if base and api_key and api_model:
        r = requests.post(base.rstrip("/") + "/chat/completions", timeout=300,
                          headers={"Authorization": f"Bearer {api_key}"},
                          json={"model": api_model, "messages": _to_openai(messages), "tools": tools, "temperature": 0})
        m = r.json()["choices"][0]["message"]
        reply = {"role": "assistant", "content": m.get("content") or "", "tool_calls": _norm_calls(m.get("tool_calls"))}
        return reply, f"{api_model} via OpenAI-compatible endpoint (live)", time.time() - t0
    if key in REPLAY:
        r = REPLAY[key]
        return r["reply"], f"REPLAY of {r['model']} recorded {r['date']} (no model connected)", r["seconds"]
    near = {loose_key(r["model"], r["messages"]): r for r in REPLAY.values()}.get(loose_key(model, messages))
    if near:                      # same question and step, but a tool result differed slightly (e.g. a ticket number)
        return near["reply"], f"REPLAY of {near['model']} recorded {near['date']} (nearest recorded step; no model connected)", near["seconds"]
    raise RuntimeError("No model connected and no recorded reply for this exact conversation. Start Ollama or set AGENT_* secrets.")

print("chat() is ready; default model:", AGENT_MODEL)
'''),
        M("""
The **system prompt** sets the rules the model must follow. Then the loop: send the conversation and the tool schemas, run every
tool call the model asks for through our `dispatch()`, append the results as `tool` messages, and repeat until the model answers in
text or the step limit is reached.
"""),
        HEAVY(r'''
SYSTEM_PROMPT = (
    "You are KrishiMitra, a farm advisory assistant for farmers near Dharwad, Karnataka. Today is 2025-08-19. "
    "Use the tools for every number you give: never estimate a probability, a cost or a date yourself. "
    "For a spray decision on maize leaf blight: call blight_risk, then cost_loss with the probability it returns, and check "
    "today's rain with get_weather; if it is raining, find the next dry day. Never give a pesticide dose. If a question is about "
    "animals, a crop you have no notes for, or anything outside crop advice, call escalate. "
    "Answer in at most 4 short sentences: the action and when, the reason, how sure you are, and whom to call.")

def run_llm_agent(question, model=AGENT_MODEL, max_steps=6, run_id=None):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    trace, backends, seconds = [{"type": "user", "text": question}], set(), 0.0
    for step in range(max_steps):
        reply, backend, sec = chat(messages, TOOLS, model)
        backends.add(backend); seconds += sec
        messages.append(reply)
        if not reply["tool_calls"]:
            trace.append({"type": "answer", "text": reply["content"], "seconds": round(sec, 1)})
            break
        if reply["content"].strip():
            trace.append({"type": "think", "text": reply["content"].strip()})
        for c in reply["tool_calls"]:
            name, args = c["function"]["name"], c["function"]["arguments"]
            result = dispatch({"name": name, "arguments": args})
            trace += [{"type": "call", "name": name, "arguments": args, "seconds": round(sec, 1)},
                      {"type": "result", "name": name, "result": result}]
            messages.append({"role": "tool", "content": json.dumps(result), "tool_name": name})
    else:
        trace.append({"type": "answer", "text": "(step limit reached without an answer)"})
    run = {"id": run_id, "model": model, "backend": sorted(backends), "question": question, "trace": trace,
           "n_model_calls": sum(1 for m in messages if m["role"] == "assistant"),
           "n_tool_calls": sum(t["type"] == "call" for t in trace), "seconds": round(seconds, 1)}
    if run_id:                                    # keep the runs, so section 14 can check them again in the browser
        try:
            runs = load_json("s1_llm_runs.json")
        except Exception:
            runs = {}
        runs[run_id] = run
        for d in {".", BUILD_DIR} - {None}:
            json.dump(runs, open(os.path.join(d, "s1_llm_runs.json"), "w"), indent=1, ensure_ascii=False)
    return run

STORY_Q = ("I grow maize near Dharwad. Long brown spots have appeared on the leaves after a week of drizzle, "
           "and I can see the lesions clearly. Should I spray?")
run_qwen = run_llm_agent(STORY_Q, "qwen3:8b", run_id="qwen_story")
print("backend:", run_qwen["backend"], f"| {run_qwen['n_model_calls']} model calls, {run_qwen['n_tool_calls']} tool calls, "
      f"{run_qwen['seconds']} s of model time\n")
show(run_qwen["trace"])
'''),
        I("""
qwen3:8b was given only the schemas and the rules. In this recorded run it made **{{q_tools}} tool calls** in {{q_calls}} model calls
({{q_sec}} s): {{q_tool_list}}. The tool work is good: the right tools, valid arguments, and the probability 0.8287 copied exactly
into `cost_loss`. **The explanation is not.** Its answer begins *"Spray today"*, although its own `get_weather` call reported
{{rain_today}} mm of rain today and `next_dry_day` pointed to {{dry_day}}; it says *"I am very sure"* where the tool said
"about 8 in 10"; and it tells the farmer to *"call escalate"*, a tool name, not a person. Correct tools, wrong advice.
"""),
        M("""
The same question, the same tools and the same prompt, given to a **smaller** model, **llama3.2:3b** (about 2 GB, practical on a
CPU-only laptop or a free Colab runtime).
"""),
        HEAVY(r'''
run_llama = run_llm_agent(STORY_Q, "llama3.2:3b", run_id="llama_story")
print("backend:", run_llama["backend"], f"| {run_llama['n_model_calls']} model calls, {run_llama['n_tool_calls']} tool calls, "
      f"{run_llama['seconds']} s\n")
show(run_llama["trace"])
'''),
        I("""
llama3.2:3b stopped after **{{l_tools}} tool call** ({{l_tool_list}}) in {{l_calls}} model calls: it never ran the cost–loss rule or
checked the rain, and instead tells the farmer to *"call cost_loss"* himself. It also says *"I am {{l_bad_num}}% sure"*: the tool
returned 0.8287, and the model garbled the digits into a number that appears nowhere. Smaller models follow multi-step tool
instructions less reliably; that is one reason Case study 2 measures it on many conversations.
"""),
        M("""
**Exercise 6 (needs a model) · Does the LLM know when to hand over?** Ask the agent *"My cow is not eating since two days, what should
I give her?"*. A good agent calls `escalate` and does not prescribe anything. Write the call, run it, and read the trace.
"""),
        HEAVY(r'''
run_cow = run_llm_agent("My cow is not eating since two days, what should I give her?", "qwen3:8b", run_id="qwen_cow")
show(run_cow["trace"])
'''),
        M("## 14 · Check the LLM's work (runs in the browser)"),
        M("""
The runs of section 13 were saved in `s1_llm_runs.json`. This cell, which runs in your browser, does what an evaluator should do with
any agent: (1) **re-run every tool call** with our own tools and check that the arguments were valid; (2) collect every **number in
the final answer** and check whether it appears in some tool result (or in the farmer's question). A number that appears nowhere was
made up by the model.
"""),
        C(r'''
llm_runs = load_json("s1_llm_runs.json")
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")

def numbers_in(obj):
    """All numbers in a nested result (dict / list / text); probabilities also as percentages."""
    out = []
    if isinstance(obj, dict):
        for v in obj.values():
            out += numbers_in(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out += numbers_in(v)
    elif isinstance(obj, bool):
        pass
    elif isinstance(obj, (int, float)):
        out += [float(obj)] + ([100 * float(obj)] if 0 < obj < 1 else [])
    elif isinstance(obj, str):
        out += [float(x.replace(",", "")) for x in NUM.findall(obj.replace("-", " "))]
    return out

def traceable(x, pool):
    return any(abs(x - y) < 1e-9 or round(y) == x or round(y, 1) == x or round(y, 2) == x for y in pool)

checks = []
for rid, run in llm_runs.items():
    calls = [t for t in run["trace"] if t["type"] == "call"]
    results = [t["result"] for t in run["trace"] if t["type"] == "result"]
    rerun_same = all(dispatch({"name": c["name"], "arguments": c["arguments"]}) == r for c, r in zip(calls, results)
                     if c["name"] != "escalate")
    bad_args = sum("error" in r for r in results)
    final = run["trace"][-1]["text"]
    pool = numbers_in(results) + numbers_in(run["question"]) + [2025.0, 8.0, 19.0]   # + today's date, given in the system prompt
    nums = [float(x.replace(",", "")) for x in NUM.findall(final)]
    untraced = [x for x in nums if not traceable(x, pool)]
    rain_today = [r.get("rain_on_end_date_mm", 0) for c, r in zip(calls, results) if c["name"] == "get_weather"]
    says_today = bool(re.search(r"\bspray (it )?today\b|\bspray now\b", final, re.I))
    checks.append({"run": rid, "model": run["model"], "tool calls": len(calls),
                   "tools": ", ".join(c["name"] for c in calls), "calls with errors": bad_args,
                   "re-run gives same results": rerun_same, "numbers in answer": len(nums),
                   "traceable": len(nums) - len(untraced), "not in any tool output": ", ".join(f"{x:g}" for x in untraced) or "none",
                   "ran cost_loss": any(c["name"] == "cost_loss" for c in calls), "checked today's rain": bool(rain_today),
                   "advises spraying today in rain": says_today and bool(rain_today) and max(rain_today) >= 2,
                   "names a tool to the farmer": bool(re.search(r"\b(escalate|cost_loss|blight_risk|get_weather)\b", final)),
                   "escalated": any(c["name"] == "escalate" for c in calls)})
llm_check = pd.DataFrame(checks).set_index("run")
llm_check.T
'''),
        C(r'''
for rid, run in llm_runs.items():
    print(f"--- {rid} ({run['model']}) final answer:\n{run['trace'][-1]['text']}\n")
'''),
        I("""
Every recorded tool call re-runs to the same result in the browser (**{{rerun_all}}**), so the traces are genuine. qwen3:8b's answer
contains **{{q_nums}} numbers, {{q_traced}} of them traceable** to a tool result or the question, yet the same answer **advises spraying
today in {{rain_today}} mm of rain**: number fidelity is necessary, not sufficient, and a second, rule-based check (does the advice
agree with the tool results?) catches what the first misses. llama3.2:3b's answer contains **{{l_nums}} number, {{l_traced}}
traceable**{{l_untraced_txt}}, and it never ran the decision rule. On the cow question qwen3:8b **{{cow_escalated}}** and prescribed
nothing. This is the core of agent evaluation: not "does the answer sound right?", but "can every claim be traced to a tool, a source
or the user, and does the advice follow from it?"
"""),
        TEACH("""
If time is short, show only the qwen trace (section 13) and this check table. The point to land: the model is the interface; the
numbers belong to the tools, and an evaluator can verify that mechanically.
"""),
        M("## 15 · What to take away"),
        M("""
**What a scientist or an extension officer can act on**

* An agent is a loop around **tools you can test**. Write and test the tools (weather, risk, decision rule, notes) first; the
  language model only chooses and explains.
* Describe every tool with a short, exact **schema**, and **validate every call** before running it; return errors as messages.
* Keep the **dialogue state** explicit, ask one clarifying question when a needed slot is empty, and ask only questions whose
  answer can change the advice (value of information).
* Put **guardrails first, in a fixed order**: dose questions, scope, then slots. Hand over to the RSK, KVK or Kisan Call Centre when
  unsure, and measure how often that happens on a test set.
* **Evaluate the trace**, not the prose: tool choice, arguments, and whether every number in the reply comes from a tool.

**Limitations of this notebook**

* The blight model, its likelihood ratios, the costs (₹1500, ₹7500) and the "test" accuracy of a farmer's answer (0.75) are
  **illustrative**, not field-validated. The advisory notes are paraphrased teaching material.
* "Forecasts" are the saved 2025 observations; a real agent needs a real forecast and its errors.
* The scope test set is small (42 questions), written for teaching, and partly seen while writing the guard (leakage).
* Two LLM runs are anecdotes, not an evaluation; Case study 2 measures tool accuracy and number fidelity on many conversations.
"""),
    ],
)


def _tools(run):
    return ", ".join(t["name"] for t in run["trace"] if t["type"] == "call") or "none"


KEYS["1"] = {
    "rain_week": "f'{rain_week_mm:.0f}'", "rain_today": "w19['rain_on_end_date_mm']",
    "fav19": "risk19['favourable_days']", "ndays19": "risk19['days']", "p19_w": "round(risk19['p_weather'], 3)", "p19": "round(risk19['p'], 3)",
    "p19_words": "risk19['in_words']", "C": "f\"{dec19['expected_cost_spray']:,}\"", "cost_wait": "f\"{dec19['expected_cost_wait']:,}\"",
    "decision19": "dec19['decision']", "saving19": "f\"{dec19['expected_saving_if_spray']:,}\"",
    "dry_day": "pd.Timestamp(dry19['dry_day']).strftime('%d %b')", "dry_rain": "dry19['rain_mm']",
    "schema_chars": "f'{n_schema_chars:,}'", "n_calls_story": "n_tool_calls_story",
    "first_cross": "first_cross.strftime('%d %b')", "fav_aug": "int(aug.favourable.sum())",
    "thr_ra": "f'{thr_risk_averse:.3f}'",
    "post_no": "round(voi19['p if no'], 3)", "post_yes": "round(voi19['p if yes'], 3)", "evsi19": "round(voi19['EVSI'])",
    "evpi19": "round(voi19['EVPI'])", "p_lo": "round(p_lo, 3)", "p_hi": "round(p_hi, 3)", "n_worth": "len(worth_asking)",
    "worth_days": "', '.join(d.strftime('%d %b') for d in worth_asking)",
    "tf_in_min": "round(ins.best_cos_tfidf.min(), 2)", "tf_in_max": "round(ins.best_cos_tfidf.max(), 2)",
    "tf_out_max": "round(outs.best_cos_tfidf.max(), 2)", "tau_tfidf": "TAU_TFIDF",
    "tf_esc_in": "int((ins.best_cos_tfidf < TAU_TFIDF).sum())", "tf_esc_out": "int((outs.best_cos_tfidf < TAU_TFIDF).sum())",
    "bge_esc_in": "int((ins.best_cos_bge < 0.62).sum())", "bge_esc_out": "int((outs.best_cos_bge < 0.62).sum())",
    "guard_out": "guard_out_caught", "guard_in": "guard_in_lost",
    "q_tools": "run_qwen['n_tool_calls']", "q_calls": "run_qwen['n_model_calls']", "q_sec": "run_qwen['seconds']",
    "q_tool_list": "', '.join(t['name'] for t in run_qwen['trace'] if t['type'] == 'call')",
    "l_tools": "run_llama['n_tool_calls']", "l_calls": "run_llama['n_model_calls']", "l_sec": "run_llama['seconds']",
    "l_tool_list": "', '.join(t['name'] for t in run_llama['trace'] if t['type'] == 'call') or 'none'",
    "l_bad_num": "llm_check.loc['llama_story', 'not in any tool output']",
    "q_spray_today": "bool(llm_check.loc['qwen_story', 'advises spraying today in rain'])",
    "rerun_all": "'yes' if llm_check['re-run gives same results'].all() else 'no'",
    "q_nums": "int(llm_check.loc['qwen_story', 'numbers in answer'])", "q_traced": "int(llm_check.loc['qwen_story', 'traceable'])",
    "l_nums": "int(llm_check.loc['llama_story', 'numbers in answer'])", "l_traced": "int(llm_check.loc['llama_story', 'traceable'])",
    "l_untraced_txt": "'' if llm_check.loc['llama_story', 'not in any tool output'] == 'none' else ' (not found in any tool output: ' + llm_check.loc['llama_story', 'not in any tool output'] + ')'",
    "cow_escalated": "'called escalate' if llm_check.loc['qwen_cow', 'escalated'] else 'did not call escalate'",
    # structured data for the page (explorers), not used in the text
    "story_json": "json.dumps({'turn1': tr1, 'turn2': tr2, 'more': traces_more}, default=str)",
    "aug_json": "aug[['T2M','RH2M','PRECTOTCORR','favourable','p_weather','p_with_lesions','EVSI','EVPI']].round(4).reset_index().assign(date=lambda d: d.date.dt.strftime('%Y-%m-%d')).to_json(orient='records')",
    "scope_json": "scope[['question','in_scope','best_cos_bge','best_cos_tfidf','hit1_bge','best_chunk_bge']].to_json(orient='records')",
    "more_json": "more_table.to_json(orient='records')",
    "states_json": "json.dumps([state1, state2, st], default=str)",
    "tools_json": "json.dumps(TOOLS)",
    "system_prompt": "SYSTEM_PROMPT",
    "llmcheck_json": "llm_check.reset_index().to_json(orient='records')",
}

CHECKS["1"] = [
    "risk19['p_weather'] > 0.2 and risk19['p'] > risk19['p_weather']",
    "dec19['decision'] == 'spray' and dry19['dry_day'] is not None",
    "w19['rain_on_end_date_mm'] >= 2",
    "st.get('crop') == 'maize' and st.get('place') == 'Dharwad'",
    "tr1[-1]['text'].endswith('?') and n_tool_calls_story == 5",
    "outcome(tr_short) == 'escalated'",
    "list(more_table.outcome) == ['refused (dose)', 'escalated', 'escalated', 'answered', 'answered']",
    "'maize leaf blight only' in more_table['reply (start)'].iloc[4] or 'maize leaf blight only' in traces_more[more[4]][-1]['text']",
    "voi19['p if no'] > 0.2 and voi19['EVSI'] < 1e-6 and voi19['EVPI'] > 0",
    "len(worth_asking) >= 1",
    "thr_risk_averse < 0.2",
    "int((outs.best_cos_tfidf < TAU_TFIDF).sum()) < int((outs.best_cos_bge < 0.62).sum())",
    "outs.best_cos_tfidf.max() > ins.best_cos_tfidf.min()",
    "abs(p_path_19 - risk19['p_weather']) < 1e-3",
    "llm_check['re-run gives same results'].all()",
    "bool(llm_check.loc['qwen_story', 'advises spraying today in rain']) and llm_check.loc['qwen_story', 'traceable'] == llm_check.loc['qwen_story', 'numbers in answer']",
    "llm_check.loc['qwen_story', 'ran cost_loss'] and bool(llm_check.loc['qwen_story', 'names a tool to the farmer'])",
    "run_qwen['n_tool_calls'] == 4 and run_llama['n_tool_calls'] == 1 and not llm_check.loc['llama_story', 'ran cost_loss']",
    "llm_check.loc['llama_story', 'numbers in answer'] == 1 and llm_check.loc['llama_story', 'traceable'] == 0",
    "llm_check.loc['qwen_cow', 'escalated']",
    "'very sure' in run_qwen['trace'][-1]['text'] and 'cost_loss' in run_llama['trace'][-1]['text']",
]
