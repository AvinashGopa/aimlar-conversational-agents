/* s1 · Notes: interactive flowcharts for the theory (Part A) and the notebook.
   Numbers come from the executed notebook via window.S1_DATA.k (docs/assets/s1_data.js, written by scripts/s1_make_data.py). */
(function () {
  const N = (id, x, y, label, kind, detail, sub, w, h) => ({ id, x, y, label, kind, detail, sub, w, h });
  const E = (from, to, label, extra) => Object.assign({ from, to, label }, extra || {});
  const S = (on, text) => ({ on, text });
  const K = name => { const r = (window.S1_DATA || {}).k || {}; return name in r ? r[name] : "…"; };
  const F = {};

  // ------------------------------------------------------------------ A2 next token
  F.next_token = {
    title: "How a language model writes: one token at a time", w: 940, h: 350,
    nodes: [
      N("sys", 95, 70, "System prompt", "data", "Hidden instructions placed before the conversation: the role, the rules, the date. The model sees them as ordinary text at the start of its context.", "rules, role, date"),
      N("hist", 95, 170, "Conversation so far", "data", "Every earlier user and assistant message, plus tool results. All of it must fit in the <b>context window</b> (for qwen3:8b about 32 000 tokens with Ollama's settings here); older text is cut or summarised.", "user, assistant, tool"),
      N("tok", 290, 120, "Tokenizer", "process", "Text is cut into tokens: whole words, pieces of words, punctuation. The 0.5-billion-parameter Qwen model in A2 turns the chat prompt into " + K("nt_prompt_tokens") + " tokens.", "text → token ids"),
      N("net", 480, 120, "Transformer", "model", "Billions of learned weights turn the token sequence into one score (a <b>logit</b>) for every token in the vocabulary (about 150 000 for Qwen). It has no database to look facts up in.", "scores every token"),
      N("soft", 670, 120, "Softmax with temperature T", "process", "p<sub>i</sub> = exp(z<sub>i</sub>/T) / Σ exp(z<sub>j</sub>/T). T near 0 always picks the top token (repeatable); T = 1 samples in proportion; T &gt; 1 flattens the choice (more varied, more mistakes).", "logits → probabilities", 170),
      N("pick", 850, 120, "Pick one token", "decision", "Greedy (take the most probable) or sample. The chosen token is appended to the text…", "", 130, 70),
      N("stop", 850, 255, "Stop token or limit?", "output", "…and the whole step repeats until the model emits an end token or hits a length limit. A 100-word answer is about 130 forward passes.", "then reply"),
      N("warn", 480, 245, "Fluent, not checked", "warn", "Nothing in this loop checks facts. The model writes the most plausible next token; a plausible citation or dose can be completely invented. That is why agents use tools."),
    ],
    edges: [E("sys", "tok"), E("hist", "tok"), E("tok", "net"), E("net", "soft"), E("soft", "pick"), E("pick", "stop", "append"),
      E("stop", "tok", "repeat", { dashed: true, via: [[850, 318], [290, 318]] }), E("net", "warn", "", { dashed: true })],
    steps: [S(["sys", "hist"], "The model's only input is text: the system prompt and the conversation so far, inside a fixed context window."),
      S(["tok"], "The text is cut into tokens, small pieces of words, each with a number."),
      S(["net"], "The network scores every possible next token. It is a scoring machine, not a lookup of facts."),
      S(["soft"], "Softmax turns scores into probabilities; temperature decides how adventurous the choice is."),
      S(["pick", "stop"], "One token is chosen and appended; the loop repeats until a stop token."),
      S(["warn"], "Nothing checks the facts: fluency and truth are different things.")],
  };

  // ------------------------------------------------------------------ A3 tool call
  F.tool_call = {
    title: "Function calling: the model asks, your program acts", w: 940, h: 340,
    nodes: [
      N("user", 90, 80, "User message", "data", "Basavaraj: <i>long brown spots on my maize leaves, should I spray?</i>"),
      N("schemas", 90, 200, "Tool schemas (JSON)", "data", "Name, description and argument types of every tool, sent with every request. In the notebook the six schemas are " + K("schema_chars") + " characters.", "6 tools"),
      N("llm", 290, 140, "LLM", "ai", "Reads the message and the schemas and replies either with text or with a <b>tool call</b>: <code>{\"name\": \"blight_risk\", \"arguments\": {...}}</code>. It runs nothing itself.", "chooses, does not run"),
      N("val", 490, 140, "Validate the call", "decision", "Does the tool exist? Are the arguments present, of the right type and in range? A bad call goes back to the model as an error message, never as a crash.", "", 150, 74),
      N("run", 680, 80, "Run the function", "process", "Ordinary, tested Python: <code>blight_risk(\"Dharwad\", \"2025-08-19\", True)</code> → p = " + K("p19") + "."),
      N("err", 680, 220, "Error message", "warn", "<code>{\"error\": \"'p' = 83 is outside [0, 1]\"}</code>: the model reads it in the next turn and can correct itself."),
      N("res", 860, 140, "Tool result message", "output", "The result is appended to the conversation as a <code>tool</code> message, and the model is called again with it.", "role: tool", 140),
    ],
    edges: [E("user", "llm"), E("schemas", "llm"), E("llm", "val", "tool call"), E("val", "run", "ok"), E("val", "err", "bad"),
      E("run", "res"), E("err", "res"), E("res", "llm", "next call", { dashed: true, via: [[860, 300], [290, 300]] })],
    steps: [S(["user", "schemas"], "The model receives the user's message together with a JSON description of every tool."),
      S(["llm"], "It answers with a structured tool call: a name and arguments, nothing more."),
      S(["val"], "Your program checks the call against the schema before anything runs."),
      S(["run"], "A valid call runs an ordinary function; the numbers come from it, not from the model."),
      S(["err"], "An invalid call becomes an error message that the model can read and fix."),
      S(["res", "llm"], "The result goes back as a tool message, and the model is called again.")],
  };

  // ------------------------------------------------------------------ A4 agent loop (also used in the notebook)
  F.agent_loop = {
    title: "The agent loop (ReAct): think, act, observe, repeat", w: 940, h: 350,
    nodes: [
      N("q", 90, 170, "Message + state", "data", "The farmer's message, the dialogue state (crop, place, date, lesions seen, wants a decision) and what the tools have returned so far in this turn."),
      N("guard", 270, 170, "Guardrails", "warn", "Dose question? Outside our knowledge? These run first, in a fixed order, and can end the turn with a refusal or a hand-over.", "dose, scope"),
      N("think", 450, 80, "Think: what next?", "ai", "The <b>policy</b> chooses one next action. In the notebook it is a dozen readable rules; in a real agent it is the LLM. Either way it writes its reason into the trace."),
      N("enough", 450, 250, "Enough to answer?", "decision", "Are all needed slots filled and all needed tools run? If a slot is empty, ask one clarifying question.", "", 160, 78),
      N("act", 650, 80, "Act: call one tool", "process", "e.g. <code>cost_loss(p=0.8287)</code>, checked by the dispatcher before it runs."),
      N("obs", 650, 250, "Observe the result", "data", "The tool's JSON result is added to what the policy has seen. In Basavaraj's second turn the loop runs " + K("n_calls_story") + " tools."),
      N("limit", 840, 165, "Step limit", "warn", "A hard cap on steps (8 here). An agent that reaches it hands over instead of answering half-checked.", "", 130),
      N("ans", 235, 305, "Answer", "output", "Action and when, the reason, how sure, and whom to call; every number taken from a tool result."),
    ],
    edges: [E("q", "guard"), E("guard", "think"), E("think", "act", "tool"), E("act", "obs"), E("obs", "enough"), E("enough", "think", "no", { via: [[450, 165]] }),
      E("enough", "ans", "yes"), E("obs", "limit", "", { dashed: true }), E("guard", "ans", "refuse / hand over", { dashed: true })],
    steps: [S(["q"], "Each turn starts from the new message and the remembered state."),
      S(["guard"], "Safety and scope checks come first, before any reasoning about the answer."),
      S(["think"], "The policy decides one next action, and says why."),
      S(["act", "obs"], "The tool runs; its result is observed and remembered for this turn."),
      S(["enough", "think"], "Not enough yet? Back to thinking, with the new observation."),
      S(["limit"], "A step limit stops endless loops and endless model costs."),
      S(["ans"], "When everything needed is known, the agent answers from the tool results.")],
  };

  // ------------------------------------------------------------------ A5 dialogue state
  F.dialogue_state = {
    title: "Dialogue state and slot filling across two turns", w: 940, h: 320,
    nodes: [
      N("t1", 90, 80, "Turn 1", "data", "<i>Long brown spots on my leaves after a week of drizzle. Should I spray?</i>"),
      N("ext1", 280, 80, "Extract slots", "process", "Patterns find: symptom seen = yes, wants a decision = yes. No crop, no place."),
      N("miss", 470, 80, "Slot missing?", "decision", "A decision on spraying needs crop and place.", "", 140, 70),
      N("ask", 660, 80, "Ask one question", "output", "<i>A photo of the leaf helps, but first: which crop is affected, and where is your field?</i>"),
      N("t2", 90, 230, "Turn 2", "data", "<i>Maize, near Dharwad.</i> Three words that only make sense with the state of turn 1."),
      N("state", 470, 230, "Dialogue state", "ai", "crop = maize, place = Dharwad, date = 2025-08-19, symptom seen, wants decision, question = turn 1. A small explicit record: this is the agent's short-term memory.", "remembered", 170),
      N("tools", 690, 230, "Run the decision tools", "process", "All slots filled: search notes, blight risk, today's rain, cost–loss, next dry day."),
      N("long", 870, 150, "Long-term memory", "data", "Facts kept across conversations (his farm, sowing date, past advice), stored in a database with consent; not part of this demo.", "", 120),
    ],
    edges: [E("t1", "ext1"), E("ext1", "miss"), E("miss", "ask", "yes"), E("ext1", "state", "", { dashed: true }), E("t2", "state", "merge"),
      E("state", "tools", "complete"), E("long", "state", "", { dashed: true })],
    steps: [S(["t1", "ext1"], "From the first message the agent fills two slots and notices two are empty."),
      S(["miss", "ask"], "It asks one clarifying question rather than guessing the crop."),
      S(["t2", "state"], "The short second message is merged into the remembered state."),
      S(["tools"], "With every slot filled, the decision tools can run."),
      S(["long"], "Long-term memory across conversations is a separate store, with its own privacy rules.")],
  };

  // ------------------------------------------------------------------ A6 RAG
  F.rag = {
    title: "Grounding with retrieval (RAG) and checkable citations", w: 940, h: 330,
    nodes: [
      N("q", 90, 90, "Question", "data", "<i>How do I manage leaf blight in my maize?</i>"),
      N("kb", 90, 240, "Knowledge base", "data", "55 short advisory notes with IDs (KB-001 …), crop and category: paraphrased teaching material here; in practice the University Package of Practices.", "chunks with IDs"),
      N("emb", 280, 165, "Embed / score", "process", "TF-IDF (counts words) or a sentence-embedding model such as bge (meaning). Score = cosine similarity between question and each note.", "cosine"),
      N("top", 470, 165, "Top-k notes", "process", "The 3 best notes, with their scores. The best score doubles as a confidence: below τ, hand over (A7).", "k = 3"),
      N("llm", 660, 90, "LLM writes from the notes", "ai", "The prompt says: answer only from these notes and cite their IDs, e.g. [KB-003]. The model now paraphrases sources instead of its memory."),
      N("check", 660, 240, "Citation check", "decision", "Every cited ID must be one of the notes actually retrieved; every sentence should be supported by its note. Case study 1 does this for research papers.", "", 160, 78),
      N("out", 860, 165, "Cited answer", "output", "An answer a person can verify, note by note.", "", 130),
    ],
    edges: [E("q", "emb"), E("kb", "emb"), E("emb", "top"), E("top", "llm"), E("llm", "check"), E("check", "out", "ok")],
    steps: [S(["q", "kb"], "Start with a question and a curated collection of trusted notes, each with an ID."),
      S(["emb"], "Score every note against the question."),
      S(["top"], "Keep the few best notes; a low best score means we may not know."),
      S(["llm"], "The model writes its answer from those notes and cites them."),
      S(["check", "out"], "A program checks that every citation was actually retrieved and supports its sentence.")],
  };

  // ------------------------------------------------------------------ A7 guardrails
  F.guardrails = {
    title: "Guardrails in a fixed order, and the hand-off to a person", w: 940, h: 330,
    nodes: [
      N("in", 80, 165, "Message", "data", "Any message from the farmer."),
      N("dose", 240, 165, "Dose question?", "decision", "A simple pattern (dose, ml, litre, per acre…). It fires whatever the rest of the system thinks the message is about.", "", 140, 72),
      N("refuse", 240, 290, "Refuse the number", "warn", "<i>I cannot give a pesticide dose…</i> + the note to read the label / PoP and ask the RSK or KVK [KB-037]."),
      N("scope", 420, 165, "In scope?", "decision", "Best advisory match ≥ τ, not an animal, not a crop without notes. bge at τ = 0.62 hands over " + K("bge_esc_out") + " of 12 out-of-scope test questions and " + K("bge_esc_in") + " of 30 in-scope ones.", "", 130, 72),
      N("esc", 420, 290, "Escalate", "output", "A ticket to the KVK scientist on duty; the farmer gets a call back. Every hand-off becomes a new test question.", "KVK, KCC"),
      N("slot", 600, 165, "Slot missing?", "decision", "Only now ask for the crop or place. (The first version asked a farmer with a sick cow which crop it was.)", "", 130, 72),
      N("tools", 780, 165, "Tools + answer", "process", "The loop of A4."),
      N("outchk", 780, 290, "Output check", "warn", "Numbers in the reply must come from tool results; the advice must agree with them (no spraying into rain)."),
    ],
    edges: [E("in", "dose"), E("dose", "refuse", "yes"), E("dose", "scope", "no"), E("scope", "esc", "no"), E("scope", "slot", "yes"),
      E("slot", "tools"), E("tools", "outchk")],
    steps: [S(["in", "dose"], "Safety first: a dose question is caught by a pattern that does not depend on any classifier."),
      S(["refuse"], "The agent refuses the number but still helps: where the right dose can be found."),
      S(["scope", "esc"], "Outside what it knows, the agent hands over to a person instead of guessing."),
      S(["slot"], "Only questions inside its scope reach the slot check."),
      S(["tools", "outchk"], "After the tools, a final check that the reply's numbers and advice follow from the tool results.")],
  };

  // ------------------------------------------------------------------ A8 decision
  F.dss_decision = {
    title: "From weather to a decision: Bayes, then cost–loss", w: 940, h: 340,
    nodes: [
      N("w", 90, 90, "Daily weather", "data", "NASA POWER, Dharwad, 1–19 Aug 2025: temperature, humidity, rain."),
      N("fav", 270, 90, "Favourable days", "process", "RH ≥ 90 %, rain ≥ 1 mm, 18–27 °C. " + K("fav19") + " of " + K("ndays19") + " days qualify."),
      N("bayes", 450, 90, "Bayes in odds form", "model", "Start at 10 %; × 1.5 for each favourable day, × 0.8 for other days: p = " + K("p19_w") + ".", "illustrative LRs"),
      N("sym", 450, 240, "Farmer saw lesions", "data", "Strong evidence: odds × 3, so p = " + K("p19") + " (" + K("p19_words") + ")."),
      N("cl", 640, 165, "p > C / L ?", "decision", "Spray costs C = ₹1500 for sure; waiting costs L = ₹7500 with probability p. Threshold 0.20; waiting costs ₹" + K("cost_wait") + ".", "", 150, 78),
      N("rain", 830, 90, "Raining today?", "decision", K("rain_today") + " mm on 19 Aug: never spray into rain.", "", 130, 70),
      N("act", 830, 245, "Spray on " + K("dry_day"), "output", "The first dry, calm morning (saved observations stand in for a forecast). Expected saving ₹" + K("saving19") + " per acre."),
      N("voi", 640, 300, "Ask first? (VOI)", "ai", "A question is worth asking only if its answer can change the decision. On 19 Aug a 'no' would still leave p above 0.20, so its value is ₹" + K("evsi19") + ".", "", 160),
    ],
    edges: [E("w", "fav"), E("fav", "bayes"), E("bayes", "cl"), E("sym", "cl"), E("bayes", "sym", "", { dashed: true }), E("cl", "rain", "yes"), E("rain", "act", "yes: wait for dry day"), E("cl", "voi", "", { dashed: true })],
    steps: [S(["w", "fav"], "Turn daily weather into a yes/no 'favourable for blight' for every day."),
      S(["bayes"], "Update the belief day by day with Bayes' rule in odds form."),
      S(["sym"], "Add the farmer's own observation: strong evidence, odds times three."),
      S(["cl"], "Compare the sure cost of spraying with the expected loss of waiting."),
      S(["rain", "act"], "A practical rule on top: wait for the first dry morning."),
      S(["voi"], "Before asking more questions, check whether any answer could change the decision.")],
  };

  // ------------------------------------------------------------------ A9 evaluation
  F.evaluation = {
    title: "Evaluating an agent: measure every box, then the whole", w: 940, h: 320,
    nodes: [
      N("set", 90, 160, "Test conversations", "data", "Written before tuning, with gold tool calls, gold decisions and out-of-scope cases. Kept apart from anything used to build the agent."),
      N("run", 270, 160, "Run the agent", "ai", "Record the full trace: every model call, tool call, argument, result and second."),
      N("tool", 470, 60, "Tool choice and arguments", "process", "Right tool? Valid, correct arguments? (llama3.2:3b skipped the cost–loss tool in our run.)"),
      N("faith", 470, 160, "Faithfulness", "process", "Every number traceable to a tool; every citation retrieved and supporting. qwen3:8b: " + K("q_traced") + " of " + K("q_nums") + " numbers traceable, yet it advised spraying in rain."),
      N("esc", 470, 260, "Escalation and safety", "process", "Out-of-scope handed over; doses refused; latency and cost per turn."),
      N("err", 680, 160, "Error analysis", "decision", "Read the failures, fix the tool, prompt or guard.", "", 150, 74),
      N("leak", 860, 160, "New held-out test", "warn", "Test-set leakage: a guard written after reading the test questions scores perfectly on them and proves little. Re-test on new questions.", "", 140),
    ],
    edges: [E("set", "run"), E("run", "tool"), E("run", "faith"), E("run", "esc"), E("tool", "err"), E("faith", "err"), E("esc", "err"), E("err", "leak")],
    steps: [S(["set"], "Write the test conversations first, and keep them apart from development."),
      S(["run"], "Run the agent and keep the whole trace, not just the final reply."),
      S(["tool", "faith", "esc"], "Score each part: tool use, faithfulness to tools and sources, escalation, safety, latency, cost."),
      S(["err"], "Read the failures and fix the cause."),
      S(["leak"], "Then test again on questions nobody has seen while fixing.")],
  };

  window.AVIQ_FLOWS = Object.assign(window.AVIQ_FLOWS || {}, F);
})();
