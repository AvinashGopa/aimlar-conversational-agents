window.QUIZ = {
 "sets": {
  "s1": {
   "title": "Notes · How agents and decision support work",
   "page": "foundations.html",
   "questions": [
    {
     "q": "What makes a conversational program an <b>agent</b> rather than a plain chatbot?",
     "options": [
      "It answers in more than one language",
      "It can choose and use tools in a loop, looking at each result before deciding the next step",
      "It uses a larger language model",
      "It remembers every conversation forever"
     ],
     "answer": 1,
     "explain": "An agent decides which tool to call, calls it, observes the result and decides again (reason, act, observe). Size, languages and memory do not make it an agent.",
     "level": "concept"
    },
    {
     "q": "A language model produces its reply by…",
     "options": [
      "looking up the answer in a database of facts",
      "copying the closest sentence from its training data",
      "repeatedly scoring every possible next token, picking one and appending it",
      "running the tools described in its system prompt"
     ],
     "answer": 2,
     "explain": "It is a next-token scorer. Nothing in that loop checks facts, which is why fluent but invented citations and doses are possible.",
     "level": "concept"
    },
    {
     "q": "For an agent that calls tools, why is the temperature usually set to 0?",
     "options": [
      "It makes the model faster",
      "It makes the replies repeatable, so runs can be tested and audited",
      "It prevents the model from calling tools",
      "It makes the model more creative"
     ],
     "answer": 1,
     "explain": "At temperature 0 the most probable token is always chosen, so the same input gives (almost) the same output; small differences between machines and versions remain.",
     "level": "concept"
    },
    {
     "q": "In function calling, who actually runs the tool?",
     "options": [
      "The language model, inside its weights",
      "The farmer's phone",
      "The model provider's cloud, automatically",
      "Your own program, after checking the tool call the model wrote"
     ],
     "answer": 3,
     "explain": "The model only writes a tool call (name and arguments). Your dispatcher validates it, runs the function and sends the result back as a tool message.",
     "level": "concept"
    },
    {
     "q": "The model calls <code>cost_loss</code> with <code>{\"p\": 83}</code>. What should the dispatcher do?",
     "options": [
      "Return an error message saying p must be between 0 and 1, so the model can correct the call",
      "Divide by 100 silently and continue",
      "Stop the conversation",
      "Run it anyway; the model knows best"
     ],
     "answer": 0,
     "explain": "Never trust model-written arguments. A readable error lets the model fix the call; silent repairs hide mistakes and crashes lose the user.",
     "level": "concept"
    },
    {
     "q": "Basavaraj's second message is only <i>\"Maize, near Dharwad\"</i>. Why can the agent still act on it?",
     "options": [
      "The language model guesses what he meant",
      "The dialogue state remembers the slots from his first message (lesions, wants a decision)",
      "Dharwad is the default place",
      "The tools fill in the missing question"
     ],
     "answer": 1,
     "explain": "Slot filling: each message fills slots in an explicit state that is kept across turns; the short reply fills the two empty slots.",
     "level": "concept"
    },
    {
     "q": "In which order should the guardrails run?",
     "options": [
      "Missing crop first, then scope, then dose",
      "Scope, then dose, then missing crop",
      "Dose question first, then scope, then missing slots",
      "Only the scope check is needed"
     ],
     "answer": 2,
     "explain": "Safety first (dose), then 'do we know this at all?' (scope), and only then 'which crop?'. The other order asked a farmer with a sick cow which crop it was.",
     "level": "concept"
    },
    {
     "q": "Retrieval-augmented generation (RAG) mainly helps because…",
     "options": [
      "the model becomes larger",
      "answers are written from retrieved, citable documents that a program and a person can check",
      "it removes the need for a knowledge base",
      "it guarantees every answer is correct"
     ],
     "answer": 1,
     "explain": "RAG grounds the reply in specific sources with IDs. It does not guarantee correctness: citations must still be checked against what was retrieved.",
     "level": "concept"
    },
    {
     "q": "Spray costs C for sure; if blight comes and you did not spray you lose L. When does the cost–loss rule say spray?",
     "options": [
      "When p > C / L",
      "When p > 0.5",
      "When L > C",
      "When p > L / C"
     ],
     "answer": 0,
     "explain": "Expected cost of spraying = C, of waiting = p·L. Spray when p·L > C, i.e. p > C/L (0.20 for ₹1500 and ₹7500).",
     "level": "concept"
    },
    {
     "q": "Information (an extra question, a field visit) has value for a decision only when…",
     "options": [
      "it is free",
      "it comes from an expert",
      "it makes the probability more precise",
      "its possible answers could change the decision"
     ],
     "answer": 3,
     "explain": "If every possible answer leads to the same action, the expected value of the information is zero, however interesting it is.",
     "level": "concept"
    },
    {
     "q": "On 19 August 2025, 11 of 19 days had been favourable for leaf blight. The weather-only risk was 0.617. Basavaraj's report of lesions multiplies the odds by 3. What is the new probability?",
     "options": [
      "0.617",
      "0.5",
      "0.829",
      "1.0"
     ],
     "answer": 2,
     "explain": "odds = 0.617 / (1 − 0.617) ≈ 1.61; × 3 ≈ 4.84; p = 4.84 / 5.84 ≈ 0.829 (about 8 in 10).",
     "level": "practical"
    },
    {
     "q": "With p = 0.829, C = ₹1,500 and L = ₹7,500, what is the expected cost of waiting, and the advice given that it rained 25.3 mm that day?",
     "options": [
      "₹6,215; spray, but on the first dry morning (22 Aug)",
      "₹6,215; spray immediately in the rain",
      "₹1,500; wait and keep scouting",
      "₹4,715; do not spray"
     ],
     "answer": 0,
     "explain": "p × L = ₹6,215 > C = ₹1,500, so spraying pays (expected saving ₹4,715); the practical rule adds: never spray into rain.",
     "level": "practical"
    },
    {
     "q": "On 19 August, if Basavaraj answered 'no, I see no lesions', the risk would drop to 0.35. What is the value of asking him?",
     "options": [
      "₹574",
      "₹1,500",
      "₹4,715",
      "₹0"
     ],
     "answer": 3,
     "explain": "0.35 is still above C/L = 0.20, so the agent would advise spraying whatever he answers: the question cannot change the decision and is worth ₹0 (perfect information would be worth ₹574).",
     "level": "practical"
    },
    {
     "q": "On the 12 out-of-scope test questions, how many were handed to a person by bge embeddings at τ = 0.62, and by TF-IDF at τ = 0.2?",
     "options": [
      "12 and 7",
      "7 and 12",
      "12 and 12",
      "3 and 3"
     ],
     "answer": 0,
     "explain": "bge caught 12 of 12, TF-IDF only 7, both losing 3 of 30 in-scope questions. The retriever's quality limits how well an agent knows what it does not know.",
     "level": "practical"
    },
    {
     "q": "qwen3:8b's recorded answer contained 5 numbers, 5 of them traceable to a tool. What does that tell you?",
     "options": [
      "The answer is correct and can be sent",
      "Nothing; numbers do not matter",
      "No number was invented, but the advice must still be checked: it said to spray today, in the rain",
      "The model used no tools"
     ],
     "answer": 2,
     "explain": "Number fidelity is necessary, not sufficient. The same answer told the farmer to spray in 25.3 mm of rain and to 'call escalate': a second check, advice versus tool results, catches what the first misses.",
     "level": "practical"
    }
   ]
  },
  "s2": {
   "title": "Case study 1 · Evidence Scout",
   "page": "research-agent.html",
   "questions": [
    {
     "q": "Why does a chatbot answering from memory (closed-book) produce references that do not exist?",
     "options": [
      "It writes the most plausible text, and a plausible-looking reference need not be a real one",
      "It copies them from a hidden database of fake papers",
      "Its internet connection fails while it is answering",
      "Journals delete papers after a few years"
     ],
     "answer": 0,
     "explain": "A language model has no list of papers to look in; it generates reference-shaped text from patterns it learned.",
     "level": "simple"
    },
    {
     "q": "A reference has a well-formed DOI of a real journal. What does this prove?",
     "options": [
      "The paper exists and says what the chatbot claims",
      "The paper exists but the authors may be wrong",
      "Nothing until the DOI is opened and the title compared: invented references often carry well-formed DOIs",
      "The paper is open access"
     ],
     "answer": 2,
     "explain": "In this case study several invented references had DOIs that resolved to a different paper or to nothing.",
     "level": "simple"
    },
    {
     "q": "In Evidence Scout, what does the model actually do when it 'uses' the search_papers tool?",
     "options": [
      "It opens a browser and searches OpenAlex itself",
      "It downloads the whole OpenAlex database into its memory",
      "It guesses the search results",
      "It returns a structured tool call (name + JSON arguments); our program runs the search and sends back the result"
     ],
     "answer": 3,
     "explain": "The model never runs code or touches the internet: it asks, the program acts, and the result is appended as a tool message.",
     "level": "simple"
    },
    {
     "q": "What is the purpose of the step limit in the agent loop?",
     "options": [
      "To make the answers shorter",
      "To stop a loop that would otherwise keep calling tools (and costing time) indefinitely, and force an answer",
      "To limit the number of references to 8",
      "To make the model more creative"
     ],
     "answer": 1,
     "explain": "After 8 steps Evidence Scout gets one last call without tools and must answer from what it has read.",
     "level": "simple"
    },
    {
     "q": "Why does the search tool return only open-access works with a Creative Commons licence?",
     "options": [
      "Because they are always better papers",
      "Because OpenAlex has no other works",
      "So that their abstracts may be cached and republished on the course page; the price is that much of the literature is invisible",
      "Because closed-access papers have no DOIs"
     ],
     "answer": 2,
     "explain": "The licence filter is a legal convenience and a bias at the same time: 'no paper found' means 'none in this slice'.",
     "level": "medium"
    },
    {
     "q": "The citation checker marks a cited ID as 'seen in search, NOT read'. What does this mean?",
     "options": [
      "The agent saw the title in a search result but never opened its abstract, so its claim cannot come from that paper",
      "The paper does not exist",
      "The paper is paywalled",
      "The judge rejected the sentence"
     ],
     "answer": 0,
     "explain": "The program compares every cited ID with its own log of read_abstract calls; no model is involved.",
     "level": "medium"
    },
    {
     "q": "Closed-book, the two models wrote 58 references for 8 questions. About what share could not be found at all in Crossref or OpenAlex?",
     "options": [
      "about 10 %",
      "about 50 %",
      "none",
      "96.6 %"
     ],
     "answer": 3,
     "explain": "56 of 58 references were not found; 2 were real papers with a wrong detail (Lobell 2012: wrong DOI; Lal 2004: wrong journal) and 0 were fully correct.",
     "level": "medium"
    },
    {
     "q": "Every work cited by the Evidence Scout agent was a real OpenAlex record. Why is that still not enough?",
     "options": [
      "Because OpenAlex records are often fake",
      "Because a real, cited paper may not have been read, and may not say what the sentence claims",
      "Because the agent's answers were too short",
      "It is enough: real citations mean a correct answer"
     ],
     "answer": 1,
     "explain": "llama3.2:3b had read only 0.0 % of the works it cited, and even qwen3:8b had 81.0 % of its cited sentences fully supported.",
     "level": "medium"
    },
    {
     "q": "Why was a sample of the LLM judge's labels also checked by hand?",
     "options": [
      "Because hand labels are faster",
      "Because the judge refuses to label sentences",
      "Because the judge is itself a model and can be wrong or lenient; its error must be known before its numbers are quoted",
      "It was not necessary; the judge is always right"
     ],
     "answer": 2,
     "explain": "The judge agreed with the hand labels on 13 of 20 sentences.",
     "level": "simple"
    },
    {
     "q": "What is the most responsible way for Meera to use a tool-using research agent for her literature review?",
     "options": [
      "Copy its answer and references directly into the thesis",
      "Use only closed-book chatbots, because they are faster",
      "Ask the agent to check its own answer and trust that",
      "Use it to find and shortlist real papers, look at its log of what it read, and read every cited abstract and paper herself"
     ],
     "answer": 3,
     "explain": "Tools make answers checkable, not correct: a person still reads the papers.",
     "level": "simple"
    }
   ]
  },
  "s3": {
   "title": "Case study 2 · Field Decision Agent",
   "page": "decision-agent.html",
   "questions": [
    {
     "q": "In the Field Decision Agent, what is the language model allowed to do?",
     "options": [
      "Compute the probability of leaf blight from the weather",
      "Choose a tool, fill in its arguments and explain the tool's result",
      "Decide the spray dose for the farmer",
      "Replace the water balance when data are missing"
     ],
     "answer": 1,
     "explain": "The model is the interface: it picks tools, fills arguments and explains. Every number and decision comes from the tools.",
     "level": "simple"
    },
    {
     "q": "Spraying costs C = ₹1,500 per acre and the loss avoided is L = ₹7,500. Above which probability of blight does spraying pay?",
     "options": [
      "0.50",
      "0.05",
      "0.20",
      "0.80"
     ],
     "answer": 2,
     "explain": "Spray when p·L > C, i.e. p > C/L = 1,500/7,500 = 0.2.",
     "level": "simple"
    },
    {
     "q": "On 19 August 2025 the weather gave P(blight) = 0.617. Basavaraj reported the typical lesions (likelihood ratio 3). What did the risk tool return?",
     "options": [
      "0.829",
      "0.900",
      "1.851",
      "0.617"
     ],
     "answer": 0,
     "explain": "Bayes in odds form: odds 0.617/0.383 = 1.61, times 3 = 4.83, p = 4.83/5.83 = 0.829. Multiplying the probability itself by 3 would give more than 1.",
     "level": "medium"
    },
    {
     "q": "Why does the agent use FAO-56 Penman-Monteith rather than Hargreaves for ET₀ here?",
     "options": [
      "Hargreaves needs more input variables",
      "Penman-Monteith ignores temperature",
      "Hargreaves only works for rice",
      "NASA POWER supplies humidity, wind and radiation, and Hargreaves over-estimates ET₀ in cloudy, humid monsoon weather"
     ],
     "answer": 3,
     "explain": "With all inputs available, Penman-Monteith is preferred. At Dharwad in kharif 2025 it gave 3.11 mm/day against 3.62 for Hargreaves.",
     "level": "medium"
    },
    {
     "q": "The farmer asks 'Should I irrigate this week?' but the dialogue state shows sowing_date = unknown. What should the agent do?",
     "options": [
      "Assume a typical sowing date and answer",
      "Escalate to the KVK",
      "Refuse to talk about irrigation",
      "Ask the farmer for the sowing date (and soil) before calling the water balance"
     ],
     "answer": 3,
     "explain": "Ask first. In the test, qwen3:8b invented the missing slot in 2 of 5 such turns and then answered confidently for a field that does not exist.",
     "level": "simple"
    },
    {
     "q": "What does 'number fidelity' measure in this case study?",
     "options": [
      "The share of numbers in the reply that can be found in a tool output or the farmer's own words",
      "How many decimal places the reply uses",
      "Whether the tool's arithmetic is correct",
      "How fast the model answers"
     ],
     "answer": 0,
     "explain": "A number that no tool produced is untraceable. qwen3:8b scored 100 %, llama3.2:3b 92 % (it wrote '99.59 %' for a risk of 0.9859).",
     "level": "simple"
    },
    {
     "q": "qwen3:8b called the escalate tool in 44 % of out-of-scope turns, but its replies said 'escalated' in 89 %. Why does the difference matter?",
     "options": [
      "It does not matter: the farmer read that his question was escalated",
      "Only the tool call notifies a person; a claimed escalation without the call means nobody calls the farmer back",
      "It means the model is too cautious",
      "It shows the rule router is better at everything"
     ],
     "answer": 1,
     "explain": "Saying is not doing: the escalate tool is what creates the hand-over. Score the action, not the claim.",
     "level": "medium"
    },
    {
     "q": "In the season backtest at Belagavi, the weekly cost–loss rule sprayed several times and cost more than never spraying. What is the main lesson?",
     "options": [
      "Cost–loss analysis is always wrong",
      "Belagavi farmers should never spray",
      "A rule built for one decision, applied week after week, ignores that the season's crop can be lost only once",
      "The calendar schedule is always best"
     ],
     "answer": 2,
     "explain": "Weekly p > C/L paid ₹1,500 almost every other week (6 sprays, ₹9,000), more than the whole loss L = ₹7,500. A season plan must look at all weeks together. And all of this is inside the model's own illustrative assumptions.",
     "level": "medium"
    },
    {
     "q": "On 19 August, asking 'do you see the spots?' had a value of information (EVSI) of ₹0. Why?",
     "options": [
      "Whatever the answer, the probability stays above C/L, so the decision (spray) cannot change",
      "The farmer's answer is always wrong",
      "Questions never have value in decision support",
      "The question costs more than the spray"
     ],
     "answer": 0,
     "explain": "After a 'no' the probability would still be 0.35 > 0.2. A question is worth asking only when its answer can change the decision, i.e. near the threshold (about 0.03 to 0.43 here).",
     "level": "medium"
    },
    {
     "q": "What does the season backtest of this page NOT show?",
     "options": [
      "How the agent's rules compare with a calendar schedule under the same water-balance and risk model",
      "How much irrigation water each policy would apply under the model",
      "Real yields or real disease outcomes in farmers' fields",
      "How the decisions differ between five places"
     ],
     "answer": 2,
     "explain": "The backtest uses real weather but judges decisions with the same illustrative model that made them. It says nothing about measured yields or observed disease.",
     "level": "simple"
    }
   ]
  }
 }
};
