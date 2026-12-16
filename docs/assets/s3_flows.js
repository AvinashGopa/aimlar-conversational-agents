/* Case study 2 (s3) · Field Decision Agent: interactive flowcharts. Numbers come from the executed notebook (window.S3_DATA). */
(function () {
  const N = (id, x, y, label, kind, detail, sub, w, h) => ({ id, x, y, label, kind, detail, sub, w, h });
  const E = (from, to, label, extra) => Object.assign({ from, to, label }, extra || {});
  const S = (on, text) => ({ on, text });
  const K = name => { const r = (window.S3_DATA || {}).k || {}; return name in r ? r[name] : "…"; };
  const F = {};

  // ------------------------------------------------------------------ one farmer turn
  F.agent_turn = {
    title: "One farmer turn through the Field Decision Agent", w: 1000, h: 380,
    nodes: [
      N("msg", 80, 190, "Farmer's message", "data", "Basavaraj types: <i>\"Long brown cigar-shaped spots on my maize leaves. Should I spray?\"</i> Messages can be English, Kannada words in Latin letters, or both.", "text, any wording", 130),
      N("state", 80, 330, "Dialogue state", "data", "The slots the agent knows: crop, place, sowing date, soil. Filled from the farmer's registration and from arguments that tools accepted earlier. Shown to the model in the system prompt every turn.", "crop · place · sowing · soil", 140),
      N("llm", 290, 190, "Language model picks a tool", "ai", "qwen3:8b or llama3.2:3b reads the system prompt (rules, today's date, the state) and the conversation, and answers with a <b>tool call</b> in JSON: a tool name and arguments. It does not compute anything.", "native tool call (JSON)", 160, 64),
      N("scope", 290, 60, "In scope?", "decision", "Doses, chemical mixing, animals, human health, money, other crops and places without data are out of scope: the right call is <code>escalate</code>.", "", 130, 70),
      N("tools", 510, 190, "Tools compute", "process", "get_weather (NASA POWER), crop_water_balance (FAO-56), leaf_blight_risk (rule + Bayes), cost_loss (p &gt; C/L). Plain Python: tested, readable, the same every time. Missing slots come back as an error that says what to ask.", "weather · water · risk · cost–loss", 160, 64),
      N("result", 510, 320, "Tool result (JSON)", "data", "For Basavaraj: " + K("fav_aug19") + " of 19 days favourable, P(blight) = " + K("p_s_aug19") + ", spraying ₹1,500 vs waiting ₹" + K("cl_wait_aug19") + ": SPRAY. The result goes back into the conversation.", "back to the model", 150),
      N("explain", 720, 190, "Model explains", "ai", "With the tool results in its context, the model writes 2–4 plain sentences and a last line <code>DECISION: …</code>. Every number must come from a tool result (we measure this: number fidelity).", "2–4 sentences + DECISION line", 160, 64),
      N("esc", 720, 60, "Escalate to a person", "warn", "The KVK scientist or Raitha Samparka Kendra calls the farmer back. The agent says so and gives no advice of its own.", "KVK · RSK", 150),
      N("reply", 920, 190, "Reply to the farmer", "output", "\"About 8 in 10 chance of leaf blight spreading. Spraying is worth it; spray on the first dry morning (22 Aug).\" Checked against the gold label in the evaluation.", "", 130, 62),
    ],
    edges: [E("msg", "llm"), E("state", "llm", "", { dashed: true }), E("llm", "scope", "check", { dashed: true }), E("scope", "esc", "no"),
      E("llm", "tools", "tool call"), E("tools", "result"), E("result", "llm", "next step?", { via: [[290, 320]], dashed: true }),
      E("result", "explain", "", { via: [[720, 320]] }), E("explain", "reply"), E("esc", "reply", "", { via: [[920, 60]] })],
    steps: [S(["msg"], "The farmer writes in his own words."),
      S(["msg", "state", "llm"], "The model sees the rules, today's date and the dialogue state, and decides which tool to call with which arguments."),
      S(["llm", "scope", "esc"], "If the question is out of scope (dose, animals, health, money), the correct tool is <b>escalate</b>: a person answers."),
      S(["llm", "tools"], "Otherwise the model emits a JSON tool call; our Python runs it. The language model never does the arithmetic."),
      S(["tools", "result", "llm"], "The result goes back to the model, which may call another tool (risk first, then cost–loss)."),
      S(["result", "explain"], "With all results in hand, the model explains them in plain words and ends with a DECISION line."),
      S(["explain", "reply"], "The farmer gets a short, checkable answer. Every number in it should appear in a tool result.")],
  };

  // ------------------------------------------------------------------ FAO-56 water balance
  F.water_balance = {
    title: "FAO-56 water balance: from weather to an irrigation advice", w: 1000, h: 330,
    nodes: [
      N("wx", 80, 90, "Daily weather", "data", "NASA POWER: maximum and minimum temperature, relative humidity, wind at 2 m, solar radiation, rain. All inputs of Penman-Monteith exist, so we do not need the temperature-only Hargreaves formula.", "Tmax · Tmin · RH · u2 · Rs · rain", 140),
      N("et0", 270, 90, "Reference ET₀", "process", "FAO-56 Penman-Monteith: grass reference evapotranspiration, mm per day. Kharif 2025 at Dharwad: mean " + K("et0_pm") + " mm/day (Hargreaves " + K("et0_hg") + ").", "Penman-Monteith", 140),
      N("kc", 270, 240, "Crop coefficient Kc", "process", "Maize: 0.30 for the first 20 days, rising to 1.20 by day 55, 1.20 until day 95, falling to 0.60 at day 125 (FAO-56 Tables 11–12). ETc = Kc · ET₀.", "0.30 → 1.20 → 0.60", 140),
      N("bucket", 480, 165, "Root-zone bucket", "model", "Depletion Dr (mm below field capacity) each day: Dr ← Dr − rain − irrigation + ETc. Water above field capacity drains. Roots grow 0.3 → 1.0 m, so the bucket grows too.", "Dr, TAW, RAW", 150, 62),
      N("soil", 480, 290, "Soil", "data", "Available water per metre (illustrative): red sandy loam 120 mm, red loam 140 mm, black clay 160 mm. TAW = that × root depth; RAW = 0.55 × TAW for maize.", "TAW per metre", 130),
      N("week", 690, 165, "Next 7 days", "decision", "Project Dr a week ahead: with a forecast (the observed 2025 weather stands in for a perfect one) or assuming no rain. Will Dr pass RAW?", "", 150, 74),
      N("irr", 900, 90, "IRRIGATE", "output", "Now, if Dr is already past RAW; otherwise on the day it will pass. Amount = the depletion on that day (refill to field capacity).", "when + mm", 130),
      N("no", 900, 240, "DO NOT IRRIGATE", "output", "The root zone stays wetter than the stress threshold all week. For Basavaraj on 19 Aug: depletion " + K("wb_story_dr") + " mm after " + K("wb_story_rain7") + " mm of rain.", "", 130),
    ],
    edges: [E("wx", "et0"), E("et0", "bucket"), E("kc", "bucket"), E("soil", "bucket"), E("wx", "bucket", "rain", { via: [[80, 165]] }),
      E("bucket", "week"), E("week", "irr", "yes"), E("week", "no", "no")],
    steps: [S(["wx"], "Start from the day's weather at the farmer's place."),
      S(["wx", "et0"], "Penman-Monteith turns temperature, humidity, wind and sunshine into reference evapotranspiration ET₀."),
      S(["et0", "kc", "bucket"], "The crop coefficient scales ET₀ to the maize crop at its stage: ETc = Kc · ET₀."),
      S(["soil", "bucket"], "The soil and root depth set how much water the root zone can hold (TAW) and when stress starts (RAW)."),
      S(["wx", "bucket"], "Rain refills the bucket, ETc empties it; any excess drains below the roots."),
      S(["bucket", "week"], "Look one week ahead: will depletion pass the stress threshold?"),
      S(["week", "irr", "no"], "Yes: irrigate (when, how many mm). No: save the water.")],
  };

  // ------------------------------------------------------------------ blight risk + cost-loss
  F.blight_decision = {
    title: "From 19 days of weather to a spray decision", w: 1000, h: 330,
    nodes: [
      N("wx", 80, 100, "19 days of weather", "data", "Daily rain, relative humidity and mean temperature for the 19 days up to today (1–19 Aug 2025 for Basavaraj).", "rain · RH · T", 130),
      N("rule", 260, 100, "Favourable day?", "decision", "RH ≥ 90 %, rain ≥ 1 mm and 18–27 °C (illustrative rule). For Basavaraj: " + K("fav_aug19") + " of 19 days.", "", 140, 74),
      N("bayes", 450, 100, "Bayes in odds form", "model", "Start at prior 0.10. Each favourable day multiplies the odds by 1.5, each other day by 0.8. Weather-only P(blight) on 19 Aug = " + K("p_w_aug19") + ".", "odds × LR per day", 150, 62),
      N("sym", 450, 250, "Farmer sees lesions?", "data", "A report of long, cigar-shaped lesions multiplies the odds by 3 (illustrative). P = " + K("p_s_aug19") + " (" + K("words_aug19") + ").", "LR = 3", 140),
      N("cl", 660, 175, "p > C/L ?", "decision", "Spraying costs C = ₹1,500 for sure; waiting costs L = ₹7,500 with probability p. Spray if p·L > C, i.e. p > 0.2. Basavaraj: waiting is expected to cost ₹" + K("cl_wait_aug19") + ".", "", 130, 80),
      N("spray", 880, 100, "SPRAY", "output", "Product and dose only from the label or the University Package of Practices: the agent escalates dose questions. If it is raining, spray on the first dry, calm morning (" + K("dry_aug19") + ").", "first dry morning", 130),
      N("wait", 880, 250, "DO NOT SPRAY", "output", "Keep scouting; ask again after a humid spell. When p is near 0.2, one clarifying question can change the decision (value of information).", "scout, ask again", 130),
    ],
    edges: [E("wx", "rule"), E("rule", "bayes", "0 / 1 per day"), E("bayes", "cl", "p"), E("sym", "cl", "", { via: [[560, 250]] }),
      E("bayes", "sym", "", { dashed: true }), E("cl", "spray", "yes"), E("cl", "wait", "no")],
    steps: [S(["wx"], "Take the last 19 days of weather at the farmer's place."),
      S(["wx", "rule"], "Mark each day as favourable for leaf blight or not."),
      S(["rule", "bayes"], "Update the probability day by day: odds × 1.5 after a favourable day, × 0.8 after another."),
      S(["bayes", "sym"], "Add the farmer's observation: lesions seen multiply the odds by 3."),
      S(["bayes", "sym", "cl"], "Compare p with the cost–loss ratio C/L."),
      S(["cl", "spray", "wait"], "Above the ratio, spraying is cheaper on average; below it, waiting is.")],
  };

  // ------------------------------------------------------------------ evaluation
  F.evaluation = {
    title: "How the agent is tested", w: 1000, h: 340,
    nodes: [
      N("conv", 80, 170, "Scripted conversations", "data", K("n_convs") + " conversations, " + K("n_turns") + " farmer turns, <b>synthetic</b>, written for teaching: spraying, irrigation, missing slots, weather, out-of-scope questions.", "synthetic", 140),
      N("gold", 270, 60, "Gold labels", "data", "For each turn: tools that must be called, key arguments, and the decision the deterministic tools give on the gold arguments.", "tools · args · decision", 140),
      N("sys", 270, 260, "Three systems", "ai", "qwen3:8b and llama3.2:3b through Ollama (temperature 0, seed 42), and a rule router with no language model.", "2 LLMs + rules", 140),
      N("rec", 480, 260, "Recorded transcripts", "process", "Every model call is saved (messages, tools, reply, seconds), so the page replays real runs and the notebook reruns without a model.", "replay", 140),
      N("score", 480, 120, "Score each turn", "process", "Tool selection, arguments, decision, number fidelity (numbers traceable to a tool or the farmer), escalation, seconds.", "6 measures", 140),
      N("fail", 700, 60, "Failure gallery", "warn", "Invented slots, tool calls written as text, chaining errors, untraceable numbers, missed escalations. All kept and shown.", "kept, not tuned away", 140),
      N("bt", 700, 260, "Season backtest + VOI", "model", "Weekly decisions on real 2025 weather at five places, against calendar schedules: inside the model's own assumptions. Plus the value of one more question.", "real weather, model outcomes", 150, 62),
      N("dec", 910, 160, "Decide: pilot or not?", "output", "Which model, which guard rails, which questions go to a person. Re-test after any change of model, prompt or season.", "", 140, 62),
    ],
    edges: [E("conv", "gold"), E("conv", "sys"), E("sys", "rec"), E("rec", "score"), E("gold", "score"), E("score", "fail"),
      E("score", "bt", "", { dashed: true }), E("fail", "dec"), E("bt", "dec")],
    steps: [S(["conv"], "Write test conversations that cover every kind of request, including the ones that must be refused."),
      S(["conv", "gold"], "Label each turn before running anything: required tools, arguments, decision."),
      S(["conv", "sys", "rec"], "Run every system on the same conversations and record every call."),
      S(["rec", "gold", "score"], "Score each turn on six measures."),
      S(["score", "fail"], "Read the failures one by one: the averages hide what went wrong."),
      S(["score", "bt"], "Check the decision rules themselves over a whole season, and the value of asking."),
      S(["fail", "bt", "dec"], "Only then decide whether, and how, to pilot with real farmers.")],
  };

  // ------------------------------------------------------------------ theory: slot filling
  F.slots = {
    title: "Slot filling: ask before you compute", w: 980, h: 320,
    nodes: [
      N("q", 80, 160, "\"Should I irrigate this week?\"", "data", "Basavaraj's second turn. The water balance needs place, sowing date and soil; only the place is known.", "turn 2", 150),
      N("st", 270, 60, "Dialogue state", "data", "crop = maize, place = Dharwad, sowing_date = unknown, soil = unknown. Shown to the model in the system prompt.", "what is known", 140),
      N("chk", 290, 190, "All slots known?", "decision", "The right behaviour is to check before calling: if a slot is unknown, ask. If the model calls anyway, the tool answers with an error naming the missing slots.", "", 150, 80),
      N("ask", 510, 260, "Ask the farmer", "output", "\"When did you sow, and what is your soil: red sandy loam, red loam or black clay?\" Decision line: NEED INFO.", "NEED INFO", 150),
      N("guess", 510, 80, "Guess a value", "warn", "The failure: qwen3:8b invented sowing 1 August and red sandy loam, called the tool, and answered with confidence. The numbers were then correct for a field that does not exist.", "invented slot", 150),
      N("fill", 730, 260, "Farmer answers; slots filled", "process", "\"I sowed on 2 July. The soil is black clay.\" The tool accepts the values; the state remembers them for later turns.", "state updated", 150),
      N("tool", 900, 160, "crop_water_balance", "model", "Now the tool runs on the real field: depletion " + K("wb_story_dr") + " mm, threshold " + K("wb_story_raw") + " mm: DO NOT IRRIGATE.", "", 140, 60),
    ],
    edges: [E("q", "chk"), E("st", "chk", "", { dashed: true }), E("chk", "ask", "no"), E("chk", "guess", "model guesses", { dashed: true }),
      E("ask", "fill"), E("fill", "tool"), E("guess", "tool", "", { dashed: true })],
    steps: [S(["q"], "A question that needs three slots."),
      S(["q", "st", "chk"], "Check the dialogue state: which slots are still unknown?"),
      S(["chk", "ask"], "Unknown slot: ask a short, specific question (with the allowed answers)."),
      S(["chk", "guess"], "The failure mode: the model fills the gap with a plausible guess and carries on."),
      S(["ask", "fill", "tool"], "The farmer answers, the state is filled, and only then does the tool compute.")],
  };

  // ------------------------------------------------------------------ theory: season backtest
  F.backtest = {
    title: "Season backtest: replaying weekly decisions on real weather", w: 980, h: 300,
    nodes: [
      N("wx", 80, 150, "2025 weather, 5 places", "data", "Real NASA POWER daily weather for Dharwad, Haveri, Davanagere, Belagavi and Hassan.", "real data", 140),
      N("day", 270, 150, "Decision day (weekly)", "process", "Every 7 days: irrigation from day 7 to 119; spraying from day 21 to 91.", "every 7 days", 140),
      N("rules", 460, 70, "Agent's rules", "model", "Water balance (with or without next week's rain) and cost–loss on the weather-only risk.", "the same tools", 140),
      N("cal", 460, 230, "Calendar", "warn", "50 mm every 14 days; sprays on days 42 and 63, whatever the weather.", "fixed dates", 140),
      N("sim", 660, 150, "Simulate the season", "process", "Daily bucket with the irrigations applied; expected spray cost = sprays × C + L × P(at least one unprotected outbreak week).", "model outcomes", 150),
      N("out", 870, 150, "Compare", "output", "Water, stress days and drainage; sprays and expected cost. <b>Inside the model's own assumptions</b>: no yields, no observed disease.", "", 140, 62),
    ],
    edges: [E("wx", "day"), E("day", "rules"), E("day", "cal"), E("rules", "sim"), E("cal", "sim"), E("sim", "out")],
    steps: [S(["wx"], "Start from a real season of weather."),
      S(["wx", "day"], "Step through the season one decision day at a time."),
      S(["day", "rules", "cal"], "At each decision day, apply the agent's rules and, separately, the calendar."),
      S(["rules", "cal", "sim"], "Simulate what follows with the same water-balance and risk model."),
      S(["sim", "out"], "Compare totals, and remember: the model is also the judge here.")],
  };

  // ------------------------------------------------------------------ theory: value of information
  F.voi = {
    title: "Ask one more question, or decide now?", w: 980, h: 300,
    nodes: [
      N("p", 80, 150, "Risk before asking", "data", "Weather-only probability p (Basavaraj, 19 Aug: " + K("p_w_aug19") + ").", "p", 130),
      N("now", 280, 60, "Decide now", "process", "Expected cost = min(C, p·L).", "min(C, pL)", 130),
      N("ask", 280, 240, "Ask: spots seen?", "ai", "The answer is an imperfect test: sensitivity 0.75, specificity 0.75 (illustrative), so \"yes\" multiplies the odds by 3 and \"no\" divides them by 3.", "yes / no", 140),
      N("post", 500, 240, "Update p, then decide", "process", "Expected cost after asking = P(yes)·min(C, p_yes·L) + P(no)·min(C, p_no·L).", "Bayes", 150),
      N("cmp", 710, 150, "EVSI = before − after", "decision", "If both answers lead to the same decision, EVSI = 0: on 19 Aug a \"no\" still leaves p = " + K("voi_post_no") + ", so the agent sprays either way.", "", 150, 80),
      N("act", 900, 150, "Ask only if EVSI > cost of asking", "output", "Asking pays only near the threshold (p between about " + K("voi_lo") + " and " + K("voi_hi") + " here).", "", 140, 62),
    ],
    edges: [E("p", "now"), E("p", "ask"), E("ask", "post"), E("now", "cmp"), E("post", "cmp"), E("cmp", "act")],
    steps: [S(["p"], "Start from the probability the tools give."),
      S(["p", "now"], "Cost of deciding now: the cheaper of spraying and waiting."),
      S(["p", "ask", "post"], "Cost of asking first: average over the two answers, each with its updated probability."),
      S(["now", "post", "cmp"], "The difference is the expected value of the answer (EVSI)."),
      S(["cmp", "act"], "Ask only when that value is worth the farmer's time.")],
  };

  // ------------------------------------------------------------------ theory: who does what
  F.design = {
    title: "Who does what: the model, the tools and the person", w: 980, h: 300,
    nodes: [
      N("farmer", 80, 150, "Farmer", "data", "Asks in his own words, in English, Kannada or both; answers the agent's questions (sowing date, soil, symptoms).", "words", 120),
      N("llm", 290, 150, "Language model", "ai", "Understands the message, chooses a tool, fills in the arguments, asks for missing slots, explains the result. <b>Never</b> computes a number or decides.", "interface", 150, 62),
      N("tools", 510, 80, "Tools (code)", "model", "Weather, water balance, blight risk, cost–loss. Deterministic, testable, the same answer every time for the same inputs.", "decide", 140, 60),
      N("data", 510, 230, "Data", "data", "NASA POWER weather; soil and crop parameters; the farmer's costs. Every number in a reply traces back here.", "evidence", 130),
      N("person", 730, 230, "KVK scientist / RSK", "warn", "Takes doses, mixing, animals, health, money, other crops, and anything the tools do not cover. Accountable for the advice.", "accountable", 150),
      N("reply", 900, 150, "Advice", "output", "Short, plain, checkable: decision, key numbers, reason, and who to call.", "", 120),
    ],
    edges: [E("farmer", "llm"), E("llm", "tools", "tool call"), E("data", "tools"), E("tools", "llm", "result", { dashed: true, via: [[400, 80]] }),
      E("llm", "person", "escalate", { via: [[290, 290], [730, 290]] }), E("tools", "reply", "", { via: [[900, 80]] }), E("person", "reply")],
    steps: [S(["farmer", "llm"], "The model is the interface: it reads the farmer's words."),
      S(["llm", "tools", "data"], "Decisions come from tools that read real data."),
      S(["tools", "llm"], "Results go back to the model, which explains them."),
      S(["llm", "person"], "What the tools do not cover goes to an accountable person."),
      S(["tools", "person", "reply"], "The farmer gets advice he can check, and a name to call.")],
  };

  // ------------------------------------------------------------------ theory: failure modes
  F.failures = {
    title: "Where a tool-using agent fails", w: 980, h: 320,
    nodes: [
      N("in", 80, 160, "Farmer's turn", "data", "Every turn passes four checkpoints; each one failed somewhere in the 47 test turns.", "", 120),
      N("f1", 280, 60, "Wrong or no tool", "warn", "Answering a dose question in text instead of calling escalate; calling get_weather instead of the water balance. Tool selection: qwen3:8b " + K("q_tool") + " %, llama3.2:3b " + K("l_tool") + " %, router " + K("r_tool") + " %.", "tool selection", 150),
      N("f2", 280, 260, "Wrong arguments", "warn", "Invented sowing date or soil; '40 days ago' computed wrongly; cost_loss called with p = 0 before the risk was known (llama3.2:3b, " + K("l_chain") + " turns).", "arguments", 150),
      N("f3", 520, 60, "Numbers from nowhere", "warn", "A number in the reply that no tool produced: llama3.2:3b wrote '99.59 %' for a risk of 0.9859. Untraceable numbers: qwen3:8b " + K("q_badnum") + " of " + K("q_nums") + ", llama3.2:3b " + K("l_badnum") + " of " + K("l_nums") + ".", "number fidelity", 150),
      N("f4", 520, 260, "Claimed, not done", "warn", "'I have escalated your question' with no escalate call: nobody will phone the farmer. qwen3:8b: called " + K("q_esc") + " %, claimed " + K("q_esc_said") + " %.", "escalation", 150),
      N("f5", 740, 160, "Format and over-confidence", "warn", "Tool call written as text; Python code instead of an answer; missing DECISION line (llama3.2:3b " + K("l_noline") + " % of turns); a confident answer built on a guessed slot.", "", 160, 70),
      N("chk", 920, 160, "Score every turn", "output", "Each failure has a measure; all are kept on this page (C2) rather than tuned away.", "", 120),
    ],
    edges: [E("in", "f1"), E("in", "f2"), E("f1", "f3"), E("f2", "f4"), E("f3", "f5"), E("f4", "f5"), E("f5", "chk")],
    steps: [S(["in"], "Follow one turn through the places where it can go wrong."),
      S(["in", "f1"], "Choosing the wrong tool, or none."),
      S(["in", "f2"], "Calling the right tool with wrong or invented arguments."),
      S(["f1", "f3"], "Writing numbers that no tool produced."),
      S(["f2", "f4"], "Saying an action was taken without taking it."),
      S(["f3", "f4", "f5"], "Breaking the output format, or sounding certain on a guess."),
      S(["f5", "chk"], "Measure each of these on every turn before trusting the agent.")],
  };

  window.AVIQ_FLOWS = Object.assign(window.AVIQ_FLOWS || {}, F);
})();
