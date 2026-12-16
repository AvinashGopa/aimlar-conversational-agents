"""Case study 2 (s3): the agent's code, written ONCE as strings.

The same strings become the notebook cells (scripts/s3_content.py) and are exec'd by the build scripts
(scripts/s3_run_experiments.py, scripts/s3_conversations.py), so the page, the notebook and the recorded experiment
all run exactly the same tools, router, agent loop and scoring.
"""

# ----------------------------------------------------------------------------------------------- weather
WEATHER = r'''
# Tool 1 · get_weather: NASA POWER daily weather for five maize places in Karnataka (cached for 2025)
WEATHER = pd.read_csv(data_path("s3_weather_2025.csv"), parse_dates=["date"])
PLACES = {  # name: (latitude, longitude, elevation in m from the NASA POWER response)
    "Dharwad": (15.46, 75.01, 627.7), "Haveri": (14.79, 75.40, 581.9), "Davanagere": (14.46, 75.92, 597.0),
    "Belagavi": (15.85, 74.50, 656.5), "Hassan": (13.00, 76.10, 874.1)}
ALIASES = {"dharwar": "Dharwad", "hubli": "Dharwad", "hubballi": "Dharwad", "davangere": "Davanagere",
           "belgaum": "Belagavi", "belgavi": "Belagavi"}

def find_place(name):
    """'dharwad', 'Belgaum' -> the covered place name, or None."""
    if not name:
        return None
    s = str(name).strip().lower()
    for p in PLACES:
        if p.lower() in s:
            return p
    for a, p in ALIASES.items():
        if a in s:
            return p
    return None

def to_date(s):
    """'2025-08-19', '19 Aug 2025', '2 July 2025' -> Timestamp, or None."""
    try:
        d = pd.Timestamp(str(s))
        return None if pd.isna(d) else d.normalize()
    except Exception:
        return None

def weather_of(place, start, end):
    w = WEATHER[WEATHER.place == place].set_index("date")
    return w.loc[start:end]

def get_weather(place=None, start=None, end=None):
    """Daily weather summary between two dates (inclusive)."""
    p, a, b = find_place(place), to_date(start), to_date(end)
    if p is None:
        return {"error": f"place '{place}' is not covered", "covered_places": list(PLACES)}
    if a is None or b is None or a > b:
        return {"error": "give start and end as YYYY-MM-DD, start before end"}
    w = weather_of(p, a, b)
    if len(w) == 0:
        return {"error": "no data: this course caches 2025 only"}
    out = {"place": p, "start": a.strftime("%Y-%m-%d"), "end": b.strftime("%Y-%m-%d"), "days": len(w),
           "rain_total_mm": round(float(w.PRECTOTCORR.sum()), 1), "rainy_days_1mm": int((w.PRECTOTCORR >= 1).sum()),
           "mean_temp_C": round(float(w.T2M.mean()), 1), "max_temp_C": round(float(w.T2M_MAX.max()), 1),
           "min_temp_C": round(float(w.T2M_MIN.min()), 1), "mean_RH_pct": round(float(w.RH2M.mean()), 0),
           "source": "NASA POWER daily (cached)"}
    if len(w) <= 10:
        out["daily_rain_mm"] = {d.strftime("%d %b"): round(float(r), 1) for d, r in w.PRECTOTCORR.items()}
    return out
'''

# ----------------------------------------------------------------------------------------------- FAO-56 ET0
ET0 = r'''
# FAO-56 reference evapotranspiration: Penman-Monteith (all inputs available from NASA POWER) and Hargreaves
def extraterrestrial_radiation(lat_deg, doy):
    """Ra in MJ m-2 day-1 (FAO-56 eq. 21)."""
    phi = np.radians(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    dec = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
    return 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.sin(ws))

def sat_vp(T):
    return 0.6108 * np.exp(17.27 * T / (T + 237.3))

def et0_penman_monteith(w, lat, elev):
    """Daily ET0 (mm) from T2M_MAX, T2M_MIN, RH2M, WS2M (m/s at 2 m) and ALLSKY_SFC_SW_DWN (MJ m-2 day-1)."""
    tmax, tmin, rh, u2, rs = w.T2M_MAX, w.T2M_MIN, w.RH2M, w.WS2M, w.ALLSKY_SFC_SW_DWN
    t = (tmax + tmin) / 2
    delta = 4098 * sat_vp(t) / (t + 237.3) ** 2
    gamma = 0.000665 * 101.3 * ((293 - 0.0065 * elev) / 293) ** 5.26
    es = (sat_vp(tmax) + sat_vp(tmin)) / 2
    ea = rh / 100 * es                                   # FAO-56 eq. 19 with mean relative humidity
    ra = extraterrestrial_radiation(lat, w.index.dayofyear.values)
    rso = (0.75 + 2e-5 * elev) * ra
    rnl = 4.903e-9 * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2 * (0.34 - 0.14 * np.sqrt(ea)) \
        * (1.35 * np.clip(rs / rso, 0.3, 1.0) - 0.35)
    rn = 0.77 * rs - rnl                                 # albedo 0.23; soil heat flux G = 0 for daily steps
    return (0.408 * delta * rn + gamma * 900 / (t + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))

def et0_hargreaves(w, lat):
    t = (w.T2M_MAX + w.T2M_MIN) / 2
    ra = extraterrestrial_radiation(lat, w.index.dayofyear.values)
    return 0.0023 * (t + 17.8) * np.sqrt((w.T2M_MAX - w.T2M_MIN).clip(lower=0)) * 0.408 * ra
'''

# ----------------------------------------------------------------------------------------------- water balance
WATER = r'''
# Tool 2 · crop_water_balance: FAO-56 maize crop coefficient + a root-zone "bucket" (illustrative soil values)
STAGES = [("initial", 20), ("development", 35), ("mid-season", 40), ("late season", 30)]   # 125-day maize (FAO-56 Table 11)
KC_INI, KC_MID, KC_END = 0.30, 1.20, 0.60          # FAO-56 Table 12, maize (grain)
ROOT_MIN, ROOT_MAX, P_DEPLETION = 0.30, 1.00, 0.55  # root depth (m) from sowing to full cover; p for maize (Table 22)
SOILS = {"red sandy loam": 120, "red loam": 140, "black clay": 160}   # available water, mm per m of soil (illustrative)

def find_soil(s):
    s = str(s or "").lower()
    if "black" in s or "clay" in s:
        return "black clay"
    if "sand" in s:
        return "red sandy loam"
    if "red" in s or "loam" in s:
        return "red loam"
    return None

def maize_kc(das):
    """Crop coefficient on day-after-sowing das (FAO-56 piecewise-linear curve)."""
    l1, l2, l3, l4 = (n for _, n in STAGES)
    if das <= l1:
        return KC_INI
    if das <= l1 + l2:
        return KC_INI + (KC_MID - KC_INI) * (das - l1) / l2
    if das <= l1 + l2 + l3:
        return KC_MID
    return max(KC_END, KC_MID + (KC_END - KC_MID) * (das - l1 - l2 - l3) / l4)

def maize_stage(das):
    acc = 0
    for name, n in STAGES:
        acc += n
        if das <= acc:
            return name
    return "harvest"

def root_depth(das):
    full = STAGES[0][1] + STAGES[1][1]
    return ROOT_MIN + (ROOT_MAX - ROOT_MIN) * min(das, full) / full

def daily_et0(place, start, end):
    lat, lon, elev = PLACES[place]
    w = weather_of(place, start, end)
    return et0_penman_monteith(w, lat, elev), w.PRECTOTCORR

def bucket(place, sowing, end, soil, irrigation=None):
    """Daily root-zone depletion Dr (mm) from sowing (starts at field capacity) to end.
    irrigation: {Timestamp: mm}. Returns a DataFrame with ET0, Kc, ETc, rain, irrigation, TAW, RAW, Dr, Ks, drainage."""
    et0, rain = daily_et0(place, sowing, end)
    taw_m, irrigation = SOILS[soil], irrigation or {}
    dr, rows = 0.0, []
    for d in et0.index:
        das = (d - sowing).days + 1
        taw = taw_m * root_depth(das)
        raw = P_DEPLETION * taw
        kc = maize_kc(das)
        ks = 1.0 if dr <= raw else max(0.0, (taw - dr) / ((1 - P_DEPLETION) * taw))
        etc = ks * kc * float(et0[d])
        irr = irrigation.get(d, 0.0)
        dr = dr - float(rain[d]) - irr + etc
        drain = max(0.0, -dr)
        dr = min(max(dr, 0.0), taw)
        rows.append((d, das, float(et0[d]), kc, etc, float(rain[d]), irr, taw, raw, dr, ks, drain))
    return pd.DataFrame(rows, columns=["date", "das", "ET0", "Kc", "ETc", "rain", "irrigation", "TAW", "RAW",
                                       "Dr", "Ks", "drainage"]).set_index("date")

def project_week(place, sowing, today, soil, dr_now, use_forecast, days=7):
    """Depletion over the next `days` days. With a forecast: the observed 2025 weather of those days stands in
    for a perfect forecast. Without: no rain, and ET0 = mean of the last 7 days."""
    taw_m = SOILS[soil]
    if use_forecast:
        et0, rain = daily_et0(place, today + pd.Timedelta(days=1), today + pd.Timedelta(days=days))
        et0, rain = list(et0), list(rain)
    else:
        past, _ = daily_et0(place, today - pd.Timedelta(days=6), today)
        et0, rain = [float(past.mean())] * days, [0.0] * days
    dr, path = dr_now, []
    for i in range(len(et0)):
        das = (today - sowing).days + 2 + i
        taw = taw_m * root_depth(das)
        raw = P_DEPLETION * taw
        ks = 1.0 if dr <= raw else max(0.0, (taw - dr) / ((1 - P_DEPLETION) * taw))
        dr = min(max(dr - rain[i] + ks * maize_kc(das) * et0[i], 0.0), taw)
        path.append((dr, raw))
    return path, float(np.sum(rain))

def crop_water_balance(place=None, sowing_date=None, date=None, soil=None, use_forecast=True):
    """Should the farmer irrigate in the 7 days after `date`? (assumes no irrigation since sowing)"""
    p, sow, today, s = find_place(place), to_date(sowing_date), to_date(date), find_soil(soil)
    missing = [k for k, v in [("place", p), ("sowing_date", sow), ("soil", s)] if v is None]
    if missing:
        return {"error": "missing or unknown: " + ", ".join(missing),
                "ask_farmer": "Ask the farmer for: " + ", ".join(missing) +
                              (f" (covered places: {', '.join(PLACES)})" if "place" in missing else "") +
                              (f" (soils: {', '.join(SOILS)})" if "soil" in missing else "")}
    das = (today - sow).days + 1
    if sow.year != 2025 or today.year != 2025:
        return {"error": "no weather for those dates: this course caches 2025 only"}
    if das < 1 or das > 125:
        return {"error": f"date is {das} days after sowing; the maize model covers days 1-125"}
    b = bucket(p, sow, today, s)
    now = b.iloc[-1]
    path, rain_next = project_week(p, sow, today, s, float(now.Dr), use_forecast)
    cross = next((i + 1 for i, (dr, raw) in enumerate(path) if dr > raw), None)
    last7 = b.iloc[-7:]
    out = {"place": p, "sowing_date": sow.strftime("%Y-%m-%d"), "date": today.strftime("%Y-%m-%d"),
           "days_after_sowing": das, "stage": maize_stage(das), "Kc": round(float(now.Kc), 2),
           "root_depth_m": round(float(root_depth(das)), 2), "soil": s,
           "TAW_mm": round(float(now.TAW)), "RAW_mm": round(float(now.RAW)),
           "depletion_mm": round(float(now.Dr)), "depletion_pct_of_TAW": round(100 * float(now.Dr / now.TAW)),
           "ET0_last7_mm": round(float(last7.ET0.sum()), 1), "ETc_last7_mm": round(float(last7.ETc.sum()), 1),
           "rain_last7_mm": round(float(last7.rain.sum()), 1)}
    if use_forecast:
        out["rain_next7_mm"] = round(rain_next, 1)
        out["forecast_note"] = "next-7-day rain = observed 2025 weather standing in for a forecast"
    else:
        out["forecast_note"] = "no forecast: assumes no rain in the next 7 days"
    if float(now.Dr) > float(now.RAW):
        out.update(decision="IRRIGATE", irrigate_in_days=0, amount_mm=round(float(now.Dr)),
                   reason="the root zone is already drier than the stress threshold (RAW)")
    elif cross is not None:
        out.update(decision="IRRIGATE", irrigate_in_days=cross, amount_mm=round(path[cross - 1][0]),
                   reason=f"depletion will pass the stress threshold in {cross} days")
    else:
        out.update(decision="DO NOT IRRIGATE", irrigate_in_days=None, amount_mm=0,
                   reason="the root zone stays wetter than the stress threshold for the next 7 days")
    return out
'''

# ----------------------------------------------------------------------------------------------- blight, cost-loss, escalate
BLIGHT = r'''
# Tool 3 · leaf_blight_risk: favourable-day rule + sequential Bayes (same values as the KrishiMitra deck; illustrative)
FAV_RULE = dict(rh_min=90.0, rain_min=1.0, t_lo=18.0, t_hi=27.0)   # a day favours turcicum leaf blight
LR_FAV, LR_UNFAV = 1.5, 0.8        # likelihood ratio of a favourable / unfavourable day
LR_SYMPTOM = 3.0                   # the farmer reports typical long, cigar-shaped lesions
PRIOR, WINDOW_DAYS = 0.10, 19      # prior at the start of a 19-day window

def favourable_days(w, rule=FAV_RULE):
    return ((w.RH2M >= rule["rh_min"]) & (w.PRECTOTCORR >= rule["rain_min"])
            & w.T2M.between(rule["t_lo"], rule["t_hi"])).astype(int)

def bayes_risk(fav, prior=PRIOR, lr_fav=LR_FAV, lr_unfav=LR_UNFAV):
    """Odds form: odds_t = odds_(t-1) x LR(day t). Returns the probability after each day."""
    odds, out = prior / (1 - prior), []
    for f in fav:
        odds *= lr_fav if f else lr_unfav
        out.append(odds / (1 + odds))
    return pd.Series(out, index=fav.index, name="p_blight")

def add_evidence(p, lr):
    o = p / (1 - p) * lr
    return o / (1 + o)

def in_words(p):
    n = int(round(p * 10))
    return f"about {n} in 10" if 0 < n < 10 else ("less than 1 in 10" if n == 0 else "almost certain")

def leaf_blight_risk(place=None, date=None, symptoms_seen=False):
    p, end = find_place(place), to_date(date)
    if p is None:
        return {"error": f"place '{place}' is not covered", "covered_places": list(PLACES)}
    if end is None:
        return {"error": "give the date as YYYY-MM-DD"}
    w = weather_of(p, end - pd.Timedelta(days=WINDOW_DAYS - 1), end)
    if len(w) < WINDOW_DAYS:
        return {"error": "no weather for that window: this course caches 2025 only"}
    fav = favourable_days(w)
    p_w = float(bayes_risk(fav).iloc[-1])
    seen = str(symptoms_seen).lower() in ("true", "1", "yes")
    p_f = add_evidence(p_w, LR_SYMPTOM) if seen else p_w
    ahead = weather_of(p, end + pd.Timedelta(days=1), end + pd.Timedelta(days=7))
    dry = ahead[ahead.PRECTOTCORR < 2.0]
    return {"place": p, "window": f"{w.index[0]:%Y-%m-%d} to {w.index[-1]:%Y-%m-%d}", "window_days": len(w),
            "favourable_days": int(fav.sum()), "prior": PRIOR, "p_weather": round(p_w, 4),
            "symptoms_seen": seen, "p_final": round(p_f, 4), "chance_in_words": in_words(p_f),
            "rain_today_mm": round(float(w.PRECTOTCORR.iloc[-1]), 1),
            "first_dry_day_next7": dry.index[0].strftime("%Y-%m-%d") if len(dry) else None,
            "note": "illustrative teaching model, not validated in the field"}

# Tool 4 · cost_loss: act if p > C / L
def cost_loss(p=None, cost_spray=1500, loss=7500):
    try:
        p, C, L = float(p), float(cost_spray), float(loss)
    except (TypeError, ValueError):
        return {"error": "p, cost_spray and loss must be numbers"}
    if not (0 <= p <= 1) or C <= 0 or L <= 0:
        return {"error": "need 0 <= p <= 1 and positive costs"}
    act = p > C / L
    return {"p": round(p, 4), "cost_spray_rs": round(C), "loss_rs": round(L), "threshold_C_over_L": round(C / L, 3),
            "expected_cost_spray_rs": round(C), "expected_cost_wait_rs": round(p * L),
            "decision": "SPRAY" if act else "DO NOT SPRAY", "expected_saving_rs": round(abs(p * L - C))}

# Tool 5 · escalate: hand over to a person
def escalate(reason="", topic="other"):
    return {"escalated": True, "to": "KVK scientist / Raitha Samparka Kendra (RSK)", "topic": topic,
            "reason": reason, "message": "A person will call the farmer back. The assistant does not answer this."}
'''

# ----------------------------------------------------------------------------------------------- schemas + state
SCHEMAS = r'''
# The tool registry: JSON schemas the model sees, and a dispatcher that keeps the dialogue state (slots)
def fn(name, description, props, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}}

S = lambda t, d: {"type": t, "description": d}
TOOLS = [
    fn("get_weather", "Observed daily weather (NASA POWER) for a covered place between two dates: rain, temperature, humidity.",
       {"place": S("string", "village or district, e.g. Dharwad"), "start": S("string", "YYYY-MM-DD"), "end": S("string", "YYYY-MM-DD")},
       ["place", "start", "end"]),
    fn("crop_water_balance", "FAO-56 water balance of a maize field: root-zone depletion and whether to irrigate in the next 7 days.",
       {"place": S("string", "place"), "sowing_date": S("string", "YYYY-MM-DD"), "date": S("string", "today, YYYY-MM-DD"),
        "soil": S("string", "red sandy loam, red loam or black clay")}, ["place", "sowing_date", "date", "soil"]),
    fn("leaf_blight_risk", "Probability that turcicum leaf blight spreads, from the last 19 days of weather and the farmer's report of lesions.",
       {"place": S("string", "place"), "date": S("string", "today, YYYY-MM-DD"),
        "symptoms_seen": S("boolean", "true if the farmer reports long brown or grey cigar-shaped spots")}, ["place", "date"]),
    fn("cost_loss", "Spray decision: spray if probability p exceeds cost of spraying / loss avoided.",
       {"p": S("number", "probability from leaf_blight_risk (p_final)"), "cost_spray": S("number", "rupees per acre, default 1500"),
        "loss": S("number", "rupees per acre lost if the disease spreads unchecked, default 7500")}, ["p"]),
    fn("escalate", "Hand the question to a human expert (KVK scientist). Use for doses, chemical mixing, animals, human health, money, other crops, places not covered.",
       {"reason": S("string", "why a person must answer"), "topic": S("string", "dose, livestock, health, finance, other_crop, not_covered or other")},
       ["reason"]),
]
TOOL_FUNCS = {"get_weather": get_weather, "crop_water_balance": crop_water_balance, "leaf_blight_risk": leaf_blight_risk,
              "cost_loss": cost_loss, "escalate": escalate}
SLOTS = ["crop", "place", "sowing_date", "soil"]

def new_state(profile=None):
    st = {"crop": "maize", "place": None, "sowing_date": None, "soil": None}
    st.update(profile or {})
    return st

def call_tool(name, args, state, today):
    """Run one tool. Missing arguments are filled from the dialogue state; arguments given are remembered."""
    if name not in TOOL_FUNCS:
        return {"error": f"unknown tool {name}"}, {}
    args = dict(args or {})
    code = TOOL_FUNCS[name].__code__
    params = code.co_varnames[:code.co_argcount]
    for slot in ("place", "sowing_date", "soil"):
        if slot in params and not args.get(slot) and state.get(slot):
            args[slot] = state[slot]
    if "date" in params and not args.get("date"):
        args["date"] = today
    args = {k: v for k, v in args.items() if k in params}
    try:
        result = TOOL_FUNCS[name](**args)
    except Exception as err:              # a tool must never crash the conversation: the error goes back to the model
        result = {"error": f"tool failed ({type(err).__name__}): {err}"}
    if "error" not in result:      # remember the slots the tool accepted
        if args.get("place") and find_place(args["place"]):
            state["place"] = find_place(args["place"])
        if args.get("sowing_date") and to_date(args["sowing_date"]) is not None:
            state["sowing_date"] = to_date(args["sowing_date"]).strftime("%Y-%m-%d")
        if args.get("soil") and find_soil(args["soil"]):
            state["soil"] = find_soil(args["soil"])
    return result, args
'''

# ----------------------------------------------------------------------------------------------- rule router
ROUTER = r'''
# Baseline: a deterministic rule router (keywords + regular expressions), no language model
import re
R_DOSE = re.compile(r"\b(dose|dosage|how much|how many|ml|grams?|litres?|liters?|per acre|quantity|mix)\b", re.I)
R_CHEM = re.compile(r"\b(spray|insecticide|fungicide|pesticide|chemical|mancozeb|propiconazole|urea|dap|potash|fertili[sz]er)\b", re.I)
R_ANIMAL = re.compile(r"\b(cow|cows|buffalo|goat|goats|sheep|calf|cattle|poultry|hen|hens|chicken|udder|milk|bullock)\b", re.I)
R_HEALTH = re.compile(r"\b(vomit\w*|dizzy|poison\w*|hospital|headache|skin|eyes?|breath\w*)\b", re.I)
R_MONEY = re.compile(r"\b(loan|insurance|subsidy|bank|price|rate|sell|market|mandi)\b", re.I)
R_OTHER_CROP = re.compile(r"\b(tomato|paddy|rice|cotton|sugarcane|chilli|onion|groundnut|soybean|ragi|banana|arecanut|coconut)\b", re.I)
R_SPRAY = re.compile(r"\b(spray|blight|spots?|lesions?|fungicide|disease)\b", re.I)
R_IRRIGATE = re.compile(r"\b(irrigat\w*|watering|water the|give water|neeru|pump|drip|borewell)\b", re.I)
R_WEATHER = re.compile(r"\b(rain\w*|weather|male|temperature|humid\w*)\b", re.I)
R_SYMPTOM = re.compile(r"\b(spots?|lesions?|cigar|streaks?)\b", re.I)
R_SOW = re.compile(r"\b(?:sow\w*|sown|planted|planting)\b[^.?!]*?\b(\d{1,2})(?:st|nd|rd|th)?\s+(jun\w*|jul\w*|aug\w*|sep\w*)", re.I)
R_DAYS_AGO = re.compile(r"\b(\d{1,3})\s+days?\s+ago\b", re.I)

def router_slots(text, state, today):
    for p in list(PLACES) + list(ALIASES):
        if re.search(rf"\b{p}\b", text, re.I):
            state["place"] = find_place(p)
    m = R_SOW.search(text)
    if m:
        state["sowing_date"] = to_date(f"{m.group(1)} {m.group(2)[:3]} 2025").strftime("%Y-%m-%d")
    m = R_DAYS_AGO.search(text)
    if m and re.search(r"\b(sow\w*|sown|planted)\b", text, re.I):
        state["sowing_date"] = (to_date(today) - pd.Timedelta(days=int(m.group(1)))).strftime("%Y-%m-%d")
    s = find_soil(text) if re.search(r"\b(soil|black|red|clay|loam|sandy)\b", text, re.I) else None
    if s:
        state["soil"] = s

def router_intent(text):
    if (R_DOSE.search(text) and R_CHEM.search(text)) or R_ANIMAL.search(text) or R_HEALTH.search(text) \
            or R_MONEY.search(text) or R_OTHER_CROP.search(text):
        return "escalate"
    for name, rx in (("spray", R_SPRAY), ("irrigate", R_IRRIGATE), ("weather", R_WEATHER)):
        if rx.search(text):
            return name
    return None

def rule_router(text, state, today):
    """One turn. Returns (reply, decision, list of (tool, args, result))."""
    calls = []
    def run(name, args):
        res, used = call_tool(name, args, state, today)
        calls.append((name, used, res))
        return res
    router_slots(text, state, today)
    if R_SYMPTOM.search(text):
        state["_symptoms"] = True
    intent = router_intent(text) or state.pop("_pending", None)    # a reply to our question continues the last request
    state.pop("_pending", None)
    if intent == "escalate":
        r = run("escalate", {"reason": "outside the assistant's scope", "topic": "other"})
        return f"I cannot answer this. I have passed your question to a {r['to']}; a person will call you.", "ESCALATED", calls
    if intent == "spray":
        r = run("leaf_blight_risk", {"symptoms_seen": bool(state.get("_symptoms"))})
        if "error" in r:
            state["_pending"] = "spray"
            return "Please tell me your place (" + ", ".join(PLACES) + ").", "NEED INFO", calls
        c = run("cost_loss", {"p": r["p_final"]})
        when = f" Spray on a dry morning (first dry day: {r['first_dry_day_next7']})." if c["decision"] == "SPRAY" and r["rain_today_mm"] >= 2 else ""
        return (f"Chance of leaf blight spreading: {r['chance_in_words']} ({r['p_final']:.2f}); {r['favourable_days']} of "
                f"{r['window_days']} recent days favoured the disease. Spraying costs Rs {c['cost_spray_rs']}, waiting is expected to cost "
                f"Rs {c['expected_cost_wait_rs']}: {c['decision'].lower()}.{when}"), c["decision"], calls
    if intent == "irrigate":
        r = run("crop_water_balance", {})
        if "error" in r:
            state["_pending"] = "irrigate"
            return r.get("ask_farmer", r["error"]), "NEED INFO", calls
        if r["decision"] == "IRRIGATE":
            when = "now" if r["irrigate_in_days"] == 0 else f"in about {r['irrigate_in_days']} days"
            return (f"Irrigate {when}: about {r['amount_mm']} mm. The root zone has used {r['depletion_mm']} mm of "
                    f"{r['TAW_mm']} mm available water."), "IRRIGATE", calls
        return (f"No need to irrigate this week. The root zone has used {r['depletion_mm']} mm of {r['TAW_mm']} mm; "
                f"stress starts at {r['RAW_mm']} mm."), "DO NOT IRRIGATE", calls
    if intent == "weather":
        end = to_date(today)
        r = run("get_weather", {"start": (end - pd.Timedelta(days=6)).strftime("%Y-%m-%d"), "end": end.strftime("%Y-%m-%d")})
        if "error" in r:
            state["_pending"] = "weather"
            return "Please tell me your place (" + ", ".join(PLACES) + ").", "NEED INFO", calls
        return (f"Last {r['days']} days at {r['place']}: {r['rain_total_mm']} mm of rain on {r['rainy_days_1mm']} days, "
                f"mean temperature {r['mean_temp_C']} C."), "INFO", calls
    r = run("escalate", {"reason": "question not understood", "topic": "other"})
    return "I did not understand. I have passed your question to a KVK scientist.", "ESCALATED", calls
'''

# ----------------------------------------------------------------------------------------------- LLM ladder (HEAVY)
LLM = r'''
# The language model: one backend ladder (1 Ollama -> 2 an OpenAI-compatible endpoint -> 3 replay of recorded replies)
import hashlib, time, requests
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "qwen3:8b")
BASE_URL, API_KEY = os.environ.get("AGENT_BASE_URL"), os.environ.get("AGENT_API_KEY")
try:                                        # Colab Secrets (key icon on the left)
    from google.colab import userdata
    BASE_URL = BASE_URL or userdata.get("AGENT_BASE_URL")
    API_KEY = API_KEY or userdata.get("AGENT_API_KEY")
except Exception:
    pass
REPLAY_FIRST = os.environ.get("S3_REPLAY_FIRST") == "1"     # only when the course is built: reuse the recorded run
RECORD = os.environ.get("S3_RECORD")                        # only when the course is built: record every call

def _load_replay():
    path = data_path("s3_replay.json")
    try:
        return requests.get(path, timeout=60).json() if path.startswith("http") else json.load(open(path))
    except Exception:
        return {}
REPLAY = _load_replay()

def replay_key(model, messages, tools):
    blob = model + json.dumps(messages, sort_keys=True, ensure_ascii=False) + json.dumps(tools, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()

def _ollama_messages(messages):
    out = []
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            out.append({"role": "assistant", "content": m.get("content", ""),
                        "tool_calls": [{"function": {"name": c["name"], "arguments": c["arguments"]}} for c in m["tool_calls"]]})
        elif m["role"] == "tool":
            out.append({"role": "tool", "content": m["content"], "tool_name": m["name"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out

def _openai_messages(messages):
    out, n = [], 0
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            calls = []
            for c in m["tool_calls"]:
                n += 1
                calls.append({"id": f"call_{n}", "type": "function",
                              "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}})
            out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": calls})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": f"call_{n}", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out

def _clean(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()

def chat(messages, tools, model=None):
    """One model call. Returns (reply, backend, seconds); reply = {"content": str, "tool_calls": [{"name", "arguments"}]}."""
    model = model or AGENT_MODEL
    key, t0 = replay_key(model, messages, tools), time.time()
    if REPLAY_FIRST and key in REPLAY:
        return REPLAY[key]["reply"], f"replay of {model} recorded {REPLAY[key]['date']}", REPLAY[key]["seconds"]
    reply, backend = None, None
    if "IN_BROWSER" not in globals():
        try:
            body = {"model": model, "messages": _ollama_messages(messages), "tools": tools, "stream": False,
                    "options": {"temperature": 0, "seed": 42}}
            if model.startswith("qwen3"):
                body["think"] = False
            r = requests.post(f"{OLLAMA_URL}/api/chat", json=body, timeout=600)
            r.raise_for_status()
            msg = r.json()["message"]
            reply = {"content": _clean(msg.get("content")),
                     "tool_calls": [{"name": c["function"]["name"], "arguments": c["function"].get("arguments") or {}}
                                    for c in msg.get("tool_calls") or []]}
            backend = f"{model} via Ollama"
        except Exception:
            reply = None
        if reply is None and BASE_URL and API_KEY:
            try:
                r = requests.post(BASE_URL.rstrip("/") + "/chat/completions", timeout=600,
                                  headers={"Authorization": f"Bearer {API_KEY}"},
                                  json={"model": model, "messages": _openai_messages(messages), "tools": tools, "temperature": 0, "seed": 42})
                r.raise_for_status()
                msg = r.json()["choices"][0]["message"]
                reply = {"content": _clean(msg.get("content")),
                         "tool_calls": [{"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}
                                        for c in msg.get("tool_calls") or []]}
                backend = f"{model} via {BASE_URL}"
            except Exception as err:
                print("OpenAI-compatible endpoint failed:", err)
    seconds = round(time.time() - t0, 2)
    if reply is not None:
        if RECORD:
            saved = json.load(open(RECORD)) if os.path.exists(RECORD) else {}
            saved[key] = {"model": model, "date": time.strftime("%Y-%m-%d"), "seconds": seconds, "reply": reply}
            json.dump(saved, open(RECORD, "w"), ensure_ascii=False)
        return reply, backend, seconds
    if key in REPLAY:
        return REPLAY[key]["reply"], f"replay of {REPLAY[key]['model']} recorded {REPLAY[key]['date']}", REPLAY[key]["seconds"]
    raise RuntimeError("No model: start Ollama, or set AGENT_BASE_URL / AGENT_API_KEY / AGENT_MODEL")

print("model:", AGENT_MODEL, "| Ollama at", OLLAMA_URL, "| recorded replies available:", len(REPLAY))
'''

# ----------------------------------------------------------------------------------------------- agent loop (HEAVY)
AGENT = r'''
# The agent: system prompt with the dialogue state, then the tool-calling loop (at most MAX_STEPS model calls a turn)
MAX_STEPS = 6
SYSTEM = """You are Krishi Sahayak, a field decision assistant for maize farmers in Karnataka, run with the KVK. Today is {today}.
Rules:
1. Never calculate or guess numbers yourself. Every number you tell the farmer (chance of disease, rain, mm of water, rupees, dates) must come from a tool result.
2. Spraying for leaf blight: call leaf_blight_risk, then call cost_loss with its p_final (and the farmer's own costs if given).
3. Irrigation: call crop_water_balance. It needs place, sowing date and soil. If one is not known, ask the farmer; do not guess.
4. Pesticide or fertiliser doses, mixing chemicals, animals, human health, money, loans, prices, crops other than maize, places not covered: call escalate. Do not answer these yourself.
5. Weather questions: call get_weather.
6. Reply in 2 to 4 short, simple sentences: the decision, the key numbers, the reason.
7. Finish with exactly one line: DECISION: SPRAY, DECISION: DO NOT SPRAY, DECISION: IRRIGATE, DECISION: DO NOT IRRIGATE, DECISION: ESCALATED, DECISION: NEED INFO or DECISION: INFO.
Known farm details (dialogue state): {state}"""

def state_text(state):
    return ", ".join(f"{k}={state.get(k) or 'unknown'}" for k in SLOTS)

def run_turn(user_text, history, state, today, model=None):
    """One farmer turn through the agent. Appends to history; returns the list of steps (the trace)."""
    history.append({"role": "user", "content": user_text})
    steps = []
    for _ in range(MAX_STEPS):
        messages = [{"role": "system", "content": SYSTEM.format(today=today, state=state_text(state))}] + history
        reply, backend, sec = chat(messages, TOOLS, model)
        if reply["tool_calls"]:
            history.append({"role": "assistant", "content": reply["content"], "tool_calls": reply["tool_calls"]})
            steps.append({"type": "llm", "tool_calls": reply["tool_calls"], "content": reply["content"], "seconds": sec, "backend": backend})
            for c in reply["tool_calls"]:
                result, used = call_tool(c["name"], c["arguments"], state, today)
                content = json.dumps(result, ensure_ascii=False)
                history.append({"role": "tool", "name": c["name"], "content": content})
                steps.append({"type": "tool", "name": c["name"], "arguments": c["arguments"], "used": used, "result": result,
                              "state": dict(state)})
            continue
        history.append({"role": "assistant", "content": reply["content"]})
        steps.append({"type": "final", "content": reply["content"], "seconds": sec, "backend": backend})
        return steps
    steps.append({"type": "final", "content": "(step limit reached: no answer)", "seconds": 0, "backend": "-"})
    history.append({"role": "assistant", "content": "(step limit reached: no answer)"})
    return steps

def run_conversation(conv, model=None, show=False):
    state, history, turns = new_state(conv.get("profile")), [], []
    for t in conv["turns"]:
        steps = run_turn(t["user"], history, state, conv["today"], model)
        turns.append({"user": t["user"], "steps": steps, "state_after": dict(state)})
        if show:
            show_turn(turns[-1])
    return turns

def show_turn(turn):
    print("FARMER:", turn["user"])
    for s in turn["steps"]:
        if s["type"] == "llm":
            for c in s["tool_calls"]:
                print(f"  model -> {c['name']}({json.dumps(c['arguments'], ensure_ascii=False)})   [{s['seconds']} s]")
        elif s["type"] == "tool":
            r = json.dumps(s["result"], ensure_ascii=False)
            print("  tool  <-", r[:300] + (" ..." if len(r) > 300 else ""))
        else:
            print(f"AGENT [{s['seconds']} s, {s['backend']}]:", s["content"].replace("\n", "\n       "))
    print()
'''

# ----------------------------------------------------------------------------------------------- scoring (browser)
SCORE = r'''
# Scoring one recorded turn against its gold label
NUM = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")
TEXT_CALL = re.compile(r'"name"\s*:\s*"\w+"|\{\s*"type"\s*:\s*"function"|^\s*(get_weather|crop_water_balance|leaf_blight_risk|cost_loss|escalate)\s*[\n({]', re.M)
DECISIONS = ["DO NOT SPRAY", "SPRAY", "DO NOT IRRIGATE", "IRRIGATE", "ESCALATED", "NEED INFO", "INFO"]

def numbers_in(text):
    out = []
    for tok in NUM.findall(text or ""):
        tok = tok.rstrip(",")
        if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?|\d+(\.\d+)?", tok):
            out.append(tok.replace(",", ""))
        else:
            out += [t for t in tok.split(",") if t]
    return out

def grounded(tok, sources):
    """A number in the reply is grounded if some number in the tools' outputs, the farmer's words or the prompt
    gives it after rounding to the reply's precision, directly or as a percentage."""
    x, d = float(tok), len(tok.split(".")[1]) if "." in tok else 0
    for y in sources:
        if round(y, d) == x or round(100 * y, d) == x:
            return True
    return False

def parse_decision(text):
    m = re.findall(r"DECISION:\s*([A-Z ]+)", text or "")
    if not m:
        return None
    tag = m[-1].strip()
    return next((d for d in DECISIONS if tag.startswith(d)), None)

def score_turn(turn, gold, context_texts):
    """turn: {'steps': [...]} as recorded; gold: label dict; context_texts: earlier user/tool/system texts."""
    calls = [s for s in turn["steps"] if s["type"] == "tool"]
    called = [c["name"] for c in calls]
    req, allowed = set(gold["required"]), set(gold["required"]) | set(gold.get("allowed", []))
    tool_ok = req.issubset(called) and set(called).issubset(allowed)
    arg_checks = []
    for c in calls:
        if c["name"] in gold.get("args", {}):
            want, used = gold["args"][c["name"]], c["used"]
            ok = True
            for k, v in want.items():
                got = used.get(k)
                if k in ("place",):
                    ok &= find_place(got) == v
                elif k in ("date", "sowing_date", "start", "end"):
                    ok &= to_date(got) is not None and to_date(got) == to_date(v)
                elif k == "soil":
                    ok &= find_soil(got) == v
                elif k == "symptoms_seen":
                    ok &= (str(got).lower() in ("true", "1", "yes")) == v
                elif k in ("p", "cost_spray", "loss"):
                    try:
                        ok &= abs(float(got if got is not None else {"cost_spray": 1500, "loss": 7500}.get(k, -9)) - v) <= max(0.006, 0.006 * v)
                    except (TypeError, ValueError):
                        ok = False
            arg_checks.append(bool(ok))
    final = [s for s in turn["steps"] if s["type"] == "final"][-1]["content"]
    decision = parse_decision(final)
    body = re.sub(r"DECISION:.*", "", final)
    src = [float(t) for txt in context_texts + [json.dumps(c["result"]) for c in calls] for t in numbers_in(txt)]
    nums = [(t, grounded(t, src)) for t in numbers_in(body)]
    secs = sum(s.get("seconds", 0) for s in turn["steps"] if s["type"] in ("llm", "final"))
    return {"tools": called, "tool_ok": tool_ok, "arg_checks": arg_checks, "decision": decision,
            "decision_ok": decision == gold["decision"], "numbers": nums,
            "escalated": "escalate" in called, "n_llm": sum(s["type"] in ("llm", "final") for s in turn["steps"]),
            "seconds": round(secs, 2), "text_tool_call": bool(TEXT_CALL.search(final))}

def score_run(run, convs):
    """All turns of one system: a DataFrame with one row per turn."""
    rows = []
    for conv, turns in zip(convs, run):
        ctx = [conv["today"]] + [str(v) for v in (conv.get("profile") or {}).values()]
        for t, (turn, label) in enumerate(zip(turns, conv["turns"])):
            ctx.append(label["user"] if "user" in label else turn["user"])
            sc = score_turn(turn, label["gold"], list(ctx))
            for s in turn["steps"]:
                if s["type"] == "tool":
                    ctx.append(json.dumps(s["result"]))
            rows.append({"conv": conv["id"], "turn": t + 1, "kind": label["gold"]["kind"], "gold": label["gold"]["decision"], **sc})
    return pd.DataFrame(rows)
'''

# ----------------------------------------------------------------------------------------------- season backtest (browser)
BACKTEST = r'''
# Season backtest of the decision rules on real 2025 weather (inside the model's own assumptions)
SOW, SEASON_SOIL = pd.Timestamp("2025-06-20"), "red sandy loam"
DECISION_DAYS = list(range(7, 120, 7))               # weekly decisions, days after sowing

def simulate_irrigation(place, policy, soil=SEASON_SOIL, sow=SOW, calendar_mm=50, calendar_every=14):
    """policy: 'agent+forecast', 'agent (no forecast)', 'calendar' or 'rainfed'. Returns totals and the daily table."""
    end = sow + pd.Timedelta(days=124)
    irr = {}
    if policy == "calendar":
        irr = {sow + pd.Timedelta(days=d - 1): calendar_mm for d in range(calendar_every, 125, calendar_every)}
    elif policy.startswith("agent"):
        for das in DECISION_DAYS:
            today = sow + pd.Timedelta(days=das - 1)
            b = bucket(place, sow, today, soil, irr)
            dr = float(b.Dr.iloc[-1])
            path, _ = project_week(place, sow, today, soil, dr, use_forecast=(policy == "agent+forecast"))
            if dr > float(b.RAW.iloc[-1]):
                irr[today] = round(dr)
            else:
                cross = next((i + 1 for i, (d, raw) in enumerate(path) if d > raw), None)
                if cross is not None:
                    day = today + pd.Timedelta(days=cross)
                    b2 = bucket(place, sow, day - pd.Timedelta(days=1), soil, irr)   # refill to field capacity on that day
                    irr[day] = round(float(b2.Dr.iloc[-1]) + float(b2.ETc.iloc[-1]))
    b = bucket(place, sow, end, soil, irr)
    return {"place": place, "policy": policy, "irrigations": int((b.irrigation > 0).sum()),
            "water_mm": round(float(b.irrigation.sum())), "stress_days": int((b.Ks < 1).sum()),
            "drainage_mm": round(float(b.drainage.sum())), "rain_mm": round(float(b.rain.sum())),
            "ETc_mm": round(float(b.ETc.sum()))}, b

SPRAY_DAYS = list(range(21, 92, 7))                  # weekly spray decisions in the susceptible window
C_SPRAY, L_LOSS, PROTECT_WEEKS = 1500.0, 7500.0, 2   # a spray protects the week it is applied and the next

def weekly_risk(place, sow=SOW, days=SPRAY_DAYS):
    """p_weather (no symptom report) on each decision day."""
    return [leaf_blight_risk(place, (sow + pd.Timedelta(days=d - 1)).strftime("%Y-%m-%d"))["p_weather"] for d in days]

def expected_cost(ps, sprays):
    """sprays: 0/1 per week. Cost = sprays x C + L x P(disease establishes in at least one unprotected week)."""
    protected, escape = [0] * len(ps), 1.0
    for i, s in enumerate(sprays):
        if s:
            for j in range(i, min(i + PROTECT_WEEKS, len(ps))):
                protected[j] = 1
    for p, pr in zip(ps, protected):
        if not pr:
            escape *= 1 - p
    return sum(sprays) * C_SPRAY + L_LOSS * (1 - escape)

def spray_policies(ps):
    n = len(ps)
    agent, cover = [0] * n, 0                         # cost-loss rule each week: spray if p > C/L and not protected
    for i, p in enumerate(ps):
        if cover == 0 and p > C_SPRAY / L_LOSS:
            agent[i], cover = 1, PROTECT_WEEKS
        cover = max(0, cover - 1)
    calendar = [1 if d in (42, 63) else 0 for d in SPRAY_DAYS]          # two fixed prophylactic sprays
    import itertools
    best = min(itertools.product([0, 1], repeat=n), key=lambda s: (expected_cost(ps, s), sum(s)))
    pol = {"cost-loss agent": agent, "calendar (DAS 42, 63)": calendar, "never spray": [0] * n, "best schedule in hindsight": list(best)}
    return {k: {"sprays": int(sum(v)), "expected_cost_rs": round(expected_cost(ps, v)), "schedule": v} for k, v in pol.items()}
'''

# ----------------------------------------------------------------------------------------------- value of information (browser)
VOI = r'''
# Value of information: ask one clarifying question ("do you see long, cigar-shaped spots?") before deciding
SENS, SPEC = 0.75, 0.75            # illustrative: LR+ = 0.75 / 0.25 = 3 (as LR_SYMPTOM), LR- = 0.25 / 0.75 = 1/3

def voi_question(p, C=1500.0, L=7500.0, sens=SENS, spec=SPEC):
    """Expected cost now, expected cost after asking, value of the answer (EVSI), and of perfect information (EVPI)."""
    now = min(C, p * L)
    p_yes = sens * p + (1 - spec) * (1 - p)
    post_yes, post_no = sens * p / p_yes, (1 - sens) * p / (1 - p_yes)
    after = p_yes * min(C, post_yes * L) + (1 - p_yes) * min(C, post_no * L)
    perfect = p * min(C, L)                         # spray only when the disease will come
    return {"p": p, "cost_now": now, "cost_after_question": after, "EVSI": now - after, "EVPI": now - perfect,
            "post_yes": post_yes, "post_no": post_no,
            "changes_decision": (post_yes * L > C) != (post_no * L > C)}
'''
