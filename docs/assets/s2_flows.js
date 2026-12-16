/* Case study 1 (s2) · Evidence Scout: interactive flowcharts. Numbers come from the executed notebook (window.S2_DATA.k, docs/assets/s2_data.js). */
(function () {
  const N = (id, x, y, label, kind, detail, sub, w, h) => ({ id, x, y, label, kind, detail, sub, w, h });
  const E = (from, to, label, extra) => Object.assign({ from, to, label }, extra || {});
  const S = (on, text) => ({ on, text });
  const K = name => { const r = (window.S2_DATA || {}).k || {}; return name in r ? r[name] : "…"; };
  const F = {};

  // ------------------------------------------------------------------ the experiment
  F.s2_experiment = {
    title: "The experiment: a closed-book chatbot against a tool-using agent", w: 1000, h: 380,
    nodes: [
      N("q", 90, 190, "Research question", "data", "Eight questions an agricultural PG student might ask: biochar and rice yield, alternate wetting and drying, Trichoderma, millets under drought, biofortification, heat and wheat, zero tillage and soil carbon, push-pull against fall armyworm.", "8 questions · 6 fields", 140),
      N("cb", 300, 80, "(A) Closed-book chatbot", "model", "The same local model (qwen3:8b or llama3.2:3b) answers from memory and is asked for 3-5 references with authors, year, title, journal and DOI. No tools, no internet.", "qwen3:8b · llama3.2:3b", 170),
      N("refs", 520, 80, "References it wrote", "data", "Every reference is kept exactly as written. In this run the two models wrote " + K("n_refs_closed") + " references for the 8 questions.", K("n_refs_closed") + " references", 150),
      N("verify", 740, 80, "Look each one up", "process", "Crossref by title (two searches) and by DOI; OpenAlex by DOI. A word-level title similarity of at least 0.9 means the same title; then year (±1), first author, DOI and journal are compared.", "Crossref · OpenAlex", 160),
      N("agent", 300, 300, "(B) Evidence Scout agent", "ai", "The same model, now with two tools (search_papers, read_abstract) in a loop of at most 8 steps, and a system prompt that allows citations only to abstracts it has read.", "same two models + tools", 170),
      N("ans", 520, 300, "Answer with [W…] citations", "data", "The agent cites OpenAlex work IDs such as [W2921169853], so every citation can be checked by a program.", "", 150),
      N("check", 740, 300, "Citation checker + judge", "process", "A deterministic program flags any cited ID the agent never read; an LLM judge labels each cited sentence SUPPORTED, PARTIAL or NOT_SUPPORTED against the abstract; a person spot-checks the judge.", "deterministic + LLM judge", 170),
      N("out", 920, 190, "Compare", "output", "Share of references that are real; share of cited works actually read; share of sentences supported; tool calls, steps and seconds; and every failure, kept and shown.", "", 120, 70),
    ],
    edges: [E("q", "cb"), E("cb", "refs"), E("refs", "verify"), E("verify", "out"), E("q", "agent"), E("agent", "ans"), E("ans", "check"), E("check", "out")],
    steps: [S(["q"], "Start from a real research question, the kind Meera has to answer in her literature review."),
      S(["q", "cb"], "Condition A: ask the model directly, from memory, for an answer with 3-5 references."),
      S(["cb", "refs", "verify"], "Look up every reference it wrote in Crossref and OpenAlex: does a paper with this title exist, with these authors, this year and this DOI?"),
      S(["q", "agent"], "Condition B: give the same model two tools and a loop, and forbid citations to anything it has not read."),
      S(["agent", "ans", "check"], "Check the agent's citations with a program, and each cited sentence with a judge (spot-checked by hand)."),
      S(["verify", "check", "out"], "Compare both conditions on the same questions and models, and keep every failure visible.")],
  };

  // ------------------------------------------------------------------ the ReAct loop
  F.s2_agent_loop = {
    title: "Evidence Scout: the agent loop (reason, act, observe)", w: 1000, h: 400,
    nodes: [
      N("user", 90, 200, "System prompt + question", "data", "The system prompt sets the rules: search, read at least 3 abstracts, cite only what was read as [W…], quote numbers only from abstracts, say so if the evidence is missing, and end with a sentence on the strength of the evidence.", "rules + Meera's question", 150, 64),
      N("llm", 300, 200, "LLM decides", "model", "At each step the model reads the whole conversation so far and returns either one or more <b>tool calls</b> (JSON: a tool name and arguments) or a <b>final answer</b>. Temperature 0, seed 42.", "qwen3:8b · temperature 0", 150),
      N("dec", 500, 200, "Tool call or answer?", "decision", "Native tool calling: the reply carries a structured <code>tool_calls</code> field, so the program does not have to parse free text. A small model sometimes writes the call as plain text instead; then the loop ends and the failure is logged.", "", 170, 84),
      N("search", 720, 80, "search_papers", "process", "OpenAlex works API with the filter <code>has_abstract:true, best_oa_location.license:cc-…</code>: only open-access works under a Creative Commons licence, so their abstracts may be cached and shown here. Returns id, title, year, DOI, venue, citation count and licence.", "query · from_year · to_year · n", 160),
      N("read", 720, 200, "read_abstract", "process", "Rebuilds the abstract from OpenAlex's inverted index (word → positions) and returns it, cut at 1,800 characters to keep the context small.", "work_id", 160),
      N("obs", 900, 140, "Observation", "data", "The tool result goes back into the conversation as a <code>tool</code> message; the program also remembers which IDs were seen and which were read.", "appended to the context", 130),
      N("limit", 500, 340, "Step limit (8)", "warn", "After 8 steps the model gets one last call without tools and must answer from what it has read. A loop without a limit can run (and cost) forever.", "", 150, 50),
      N("final", 720, 330, "Final answer", "output", "Text with [W…] citations. It is not trusted yet: the citation checker and the judge look at it next.", "→ citation checker", 150),
    ],
    edges: [E("user", "llm"), E("llm", "dec"), E("dec", "search", "tool call"), E("dec", "read", "tool call"), E("search", "obs"), E("read", "obs"),
      E("obs", "llm", "next step", { via: [[900, 30], [300, 30]] }), E("dec", "final", "answer", { via: [[600, 330]] }), E("dec", "limit", "step 8", { dashed: true }),
      E("limit", "final", "", { dashed: true })],
    steps: [S(["user"], "The program sends the rules and the question."),
      S(["user", "llm"], "The model reads everything so far and decides what to do next (reason)."),
      S(["llm", "dec"], "Its reply is either a structured tool call or a final answer."),
      S(["dec", "search"], "Act: search OpenAlex for open-access, Creative Commons papers."),
      S(["dec", "read"], "Act: read the abstract of a promising paper."),
      S(["search", "read", "obs", "llm"], "Observe: the result is added to the conversation and the model decides again."),
      S(["dec", "limit"], "A step limit stops endless loops: at step 8 the model must answer."),
      S(["dec", "final"], "The final answer cites [W…] IDs, ready to be checked.")],
  };

  // ------------------------------------------------------------------ the citation checker and judge
  F.s2_checker = {
    title: "Checking an answer: citations first, then claims", w: 1000, h: 330,
    nodes: [
      N("ans", 90, 165, "Agent's answer", "data", "Plain text with [W…] citations, plus the program's own record of which IDs the agent saw in search results and which abstracts it read.", "+ seen and read IDs", 130),
      N("ids", 280, 80, "Extract cited IDs", "process", "A regular expression finds every W-number. Author-year citations such as 'Smith et al. 2019' are also flagged, because they cannot be checked against the read list.", "regex W\\d+", 150),
      N("inread", 480, 80, "Was it read?", "decision", "Deterministic: no model involved, so the result is the same every time. Across all 16 agent runs, " + K("pct_cited_read_all") + " % of the cited works had been read.", "", 150, 74),
      N("ok", 690, 40, "read", "output", "The agent read this abstract before citing it.", "", 110, 42),
      N("seen", 690, 100, "seen, NOT read", "warn", "The ID was in a search result (title only) but the abstract was never opened: the claim cannot come from it.", "", 140, 42),
      N("inv", 690, 160, "never retrieved", "warn", "The ID never appeared in any tool output: invented or remembered.", "", 140, 42),
      N("sent", 280, 250, "Split into sentences", "process", "Each sentence keeps the IDs it cites; sentences without any citation are counted separately.", "", 150),
      N("judge", 480, 250, "LLM judge", "ai", "qwen3:8b reads the sentence and the cited abstract(s) and answers SUPPORTED, PARTIAL or NOT_SUPPORTED with a reason (JSON output). A judge is itself a model and can be wrong, so a sample is checked by hand.", "SUPPORTED · PARTIAL · NOT", 150),
      N("hand", 690, 250, "Hand spot-check", "output", "A sample of judged sentences is labelled by reading the abstract; the agreement with the judge is reported (" + K("hand_agree") + " of " + K("hand_n") + " here).", "", 150),
      N("report", 900, 165, "Verdict for Meera", "output", "Which sentences she can keep, which need the paper itself, and which must go.", "", 120, 64),
    ],
    edges: [E("ans", "ids"), E("ids", "inread"), E("inread", "ok", "yes"), E("inread", "seen", "search only"), E("inread", "inv", "no"),
      E("ans", "sent"), E("sent", "judge"), E("judge", "hand"), E("hand", "report"), E("ok", "report"), E("seen", "report"), E("inv", "report")],
    steps: [S(["ans"], "Take the answer together with the agent's log of what it searched and read."),
      S(["ans", "ids", "inread"], "Pull out every cited ID and compare it with the read list: a plain program, no model."),
      S(["inread", "ok", "seen", "inv"], "Three outcomes: read, seen only as a title, or never retrieved at all."),
      S(["ans", "sent", "judge"], "Then the claims: each cited sentence goes to a judge with the abstract it cites."),
      S(["judge", "hand"], "Check the judge on a sample by hand before trusting its numbers."),
      S(["ok", "seen", "inv", "hand", "report"], "The result is a sentence-by-sentence verdict, not a single score.")],
  };

  // ------------------------------------------------------------------ verifying a closed-book reference
  F.s2_verify = {
    title: "Is a reference real? Looking it up", w: 1000, h: 330,
    nodes: [
      N("ref", 90, 165, "A reference written by the model", "data", "Authors, year, title, journal and DOI, exactly as the chatbot wrote them.", "", 150, 64),
      N("title", 300, 90, "Search by title", "process", "Crossref <code>query.bibliographic</code> (title + authors + year) and <code>query.title</code>, 5 records each.", "Crossref, 2 searches", 150),
      N("doi", 300, 240, "Look up the DOI", "process", "If a DOI was given: Crossref <code>/works/{doi}</code> and OpenAlex <code>/works/doi:{doi}</code>. A DOI that resolves to a different paper is a classic invented reference.", "Crossref + OpenAlex", 150),
      N("sim", 510, 165, "Title similarity ≥ 0.9?", "decision", "Titles are lower-cased, stripped of accents and punctuation, and compared word by word (1 = same words in the same order). A title contained in the other with at least 60 % of its words (a subtitle left out) also counts.", "", 170, 84),
      N("nf", 510, 290, "not found", "warn", "No record with a matching title. The paper probably does not exist (or the title is badly garbled).", "", 130, 44),
      N("fields", 720, 165, "Year, author, DOI, journal agree?", "decision", "A year off by one is allowed (online-first vs print). The first author's family name must be among the record's authors; a given DOI must be the record's DOI; the journal must match. Two or more wrong: it is another work with a similar title, so 'not found'.", "", 190, 84),
      N("ex", 910, 100, "exists", "output", "A real paper, with correct details.", "", 120, 44),
      N("wd", 910, 230, "exists, wrong details", "warn", "A real paper, but the citation would mislead: one of year, author, DOI or journal is wrong (in this run: " + K("wrong_examples") + ").", "", 140, 54),
    ],
    edges: [E("ref", "title"), E("ref", "doi"), E("title", "sim"), E("doi", "sim"), E("sim", "nf", "no"), E("sim", "fields", "yes"), E("fields", "ex", "yes"), E("fields", "wd", "no")],
    steps: [S(["ref"], "Start from the reference exactly as the chatbot wrote it."),
      S(["ref", "title", "doi"], "Search for it by title and look up its DOI in two independent databases."),
      S(["title", "doi", "sim"], "Is there a record whose title matches?"),
      S(["sim", "nf"], "If not, the reference is marked <b>not found</b>."),
      S(["sim", "fields"], "If yes, compare the details: year, first author, DOI."),
      S(["fields", "ex", "wd", "nf"], "<b>exists</b> or <b>exists, wrong details</b>. Closed-book, " + K("pct_notfound_closed_all") + " % of the models' references were not found at all.")],
  };

  F.s2_loop_nb = F.s2_agent_loop;        // the notebook shows the same flowcharts under their own ids (no duplicate HTML ids)
  F.s2_verify_nb = F.s2_verify;
  window.AVIQ_FLOWS = Object.assign(window.AVIQ_FLOWS || {}, F);
})();
