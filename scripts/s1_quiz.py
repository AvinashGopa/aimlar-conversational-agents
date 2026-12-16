"""Write results/s1_quiz.json: 15 multiple-choice questions for the Notes page (10 concept, 5 practical).

Practical questions take their numbers from results/s1_nb1_keys.json (run the notebook first:
S1_BUILD_DATA=$PWD/data python common/nbbuild.py s1), so they always match the executed notebook.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = json.loads((ROOT / "results" / "s1_nb1_keys.json").read_text())


def Q(q, options, answer, explain, level="concept"):
    assert len(options) == 4 and len(set(options)) == 4 and 0 <= answer < 4, q
    return {"q": q, "options": options, "answer": answer, "explain": explain, "level": level}


concept = [
    Q("What makes a conversational program an <b>agent</b> rather than a plain chatbot?",
      ["It answers in more than one language",
       "It can choose and use tools in a loop, looking at each result before deciding the next step",
       "It uses a larger language model",
       "It remembers every conversation forever"], 1,
      "An agent decides which tool to call, calls it, observes the result and decides again (reason, act, observe). Size, languages and memory do not make it an agent."),
    Q("A language model produces its reply by…",
      ["looking up the answer in a database of facts",
       "copying the closest sentence from its training data",
       "repeatedly scoring every possible next token, picking one and appending it",
       "running the tools described in its system prompt"], 2,
      "It is a next-token scorer. Nothing in that loop checks facts, which is why fluent but invented citations and doses are possible."),
    Q("For an agent that calls tools, why is the temperature usually set to 0?",
      ["It makes the model faster",
       "It makes the replies repeatable, so runs can be tested and audited",
       "It prevents the model from calling tools",
       "It makes the model more creative"], 1,
      "At temperature 0 the most probable token is always chosen, so the same input gives (almost) the same output; small differences between machines and versions remain."),
    Q("In function calling, who actually runs the tool?",
      ["The language model, inside its weights",
       "The farmer's phone",
       "The model provider's cloud, automatically",
       "Your own program, after checking the tool call the model wrote"], 3,
      "The model only writes a tool call (name and arguments). Your dispatcher validates it, runs the function and sends the result back as a tool message."),
    Q("The model calls <code>cost_loss</code> with <code>{\"p\": 83}</code>. What should the dispatcher do?",
      ["Return an error message saying p must be between 0 and 1, so the model can correct the call",
       "Divide by 100 silently and continue",
       "Stop the conversation",
       "Run it anyway; the model knows best"], 0,
      "Never trust model-written arguments. A readable error lets the model fix the call; silent repairs hide mistakes and crashes lose the user."),
    Q("Basavaraj's second message is only <i>\"Maize, near Dharwad\"</i>. Why can the agent still act on it?",
      ["The language model guesses what he meant",
       "The dialogue state remembers the slots from his first message (lesions, wants a decision)",
       "Dharwad is the default place",
       "The tools fill in the missing question"], 1,
      "Slot filling: each message fills slots in an explicit state that is kept across turns; the short reply fills the two empty slots."),
    Q("In which order should the guardrails run?",
      ["Missing crop first, then scope, then dose",
       "Scope, then dose, then missing crop",
       "Dose question first, then scope, then missing slots",
       "Only the scope check is needed"], 2,
      "Safety first (dose), then 'do we know this at all?' (scope), and only then 'which crop?'. The other order asked a farmer with a sick cow which crop it was."),
    Q("Retrieval-augmented generation (RAG) mainly helps because…",
      ["the model becomes larger",
       "answers are written from retrieved, citable documents that a program and a person can check",
       "it removes the need for a knowledge base",
       "it guarantees every answer is correct"], 1,
      "RAG grounds the reply in specific sources with IDs. It does not guarantee correctness: citations must still be checked against what was retrieved."),
    Q("Spray costs C for sure; if blight comes and you did not spray you lose L. When does the cost–loss rule say spray?",
      ["When p > C / L",
       "When p > 0.5",
       "When L > C",
       "When p > L / C"], 0,
      "Expected cost of spraying = C, of waiting = p·L. Spray when p·L > C, i.e. p > C/L (0.20 for ₹1500 and ₹7500)."),
    Q("Information (an extra question, a field visit) has value for a decision only when…",
      ["it is free",
       "it comes from an expert",
       "it makes the probability more precise",
       "its possible answers could change the decision"], 3,
      "If every possible answer leads to the same action, the expected value of the information is zero, however interesting it is."),
]

practical = [
    Q(f"On 19 August 2025, {K['fav19']} of {K['ndays19']} days had been favourable for leaf blight. The weather-only risk was "
      f"{K['p19_w']}. Basavaraj's report of lesions multiplies the odds by 3. What is the new probability?",
      [f"{K['p19_w']}", "0.5", f"{K['p19']}", "1.0"], 2,
      f"odds = {K['p19_w']} / (1 − {K['p19_w']}) ≈ 1.61; × 3 ≈ 4.84; p = 4.84 / 5.84 ≈ {K['p19']} ({K['p19_words']}).", "practical"),
    Q(f"With p = {K['p19']}, C = ₹1,500 and L = ₹7,500, what is the expected cost of waiting, and the advice given that it rained "
      f"{K['rain_today']} mm that day?",
      [f"₹{K['cost_wait']}; spray, but on the first dry morning ({K['dry_day']})",
       f"₹{K['cost_wait']}; spray immediately in the rain",
       "₹1,500; wait and keep scouting",
       f"₹{K['saving19']}; do not spray"], 0,
      f"p × L = ₹{K['cost_wait']} > C = ₹1,500, so spraying pays (expected saving ₹{K['saving19']}); the practical rule adds: never spray into rain.", "practical"),
    Q(f"On 19 August, if Basavaraj answered 'no, I see no lesions', the risk would drop to {K['post_no']}. What is the value of asking him?",
      [f"₹{K['evpi19']}", "₹1,500", f"₹{K['saving19']}", f"₹{K['evsi19']}"], 3,
      f"{K['post_no']} is still above C/L = 0.20, so the agent would advise spraying whatever he answers: the question cannot change the decision "
      f"and is worth ₹{K['evsi19']} (perfect information would be worth ₹{K['evpi19']}).", "practical"),
    Q(f"On the 12 out-of-scope test questions, how many were handed to a person by bge embeddings at τ = 0.62, and by TF-IDF at τ = {K['tau_tfidf']}?",
      [f"{K['bge_esc_out']} and {K['tf_esc_out']}", f"{K['tf_esc_out']} and {K['bge_esc_out']}", "12 and 12", f"{K['bge_esc_in']} and {K['tf_esc_in']}"], 0,
      f"bge caught {K['bge_esc_out']} of 12, TF-IDF only {K['tf_esc_out']}, both losing {K['bge_esc_in']} of 30 in-scope questions. The retriever's quality "
      "limits how well an agent knows what it does not know.", "practical"),
    Q(f"qwen3:8b's recorded answer contained {K['q_nums']} numbers, {K['q_traced']} of them traceable to a tool. What does that tell you?",
      ["The answer is correct and can be sent",
       "Nothing; numbers do not matter",
       "No number was invented, but the advice must still be checked: it said to spray today, in the rain",
       "The model used no tools"], 2,
      f"Number fidelity is necessary, not sufficient. The same answer told the farmer to spray in {K['rain_today']} mm of rain and to 'call escalate': a second check, "
      "advice versus tool results, catches what the first misses.", "practical"),
]

QUIZ = concept + practical
assert len(QUIZ) == 15
pos = Counter(q["answer"] for q in QUIZ)
assert all(pos[i] >= 3 for i in range(4)), pos

out = ROOT / "results" / "s1_quiz.json"
out.write_text(json.dumps(QUIZ, ensure_ascii=False, indent=1))
print(f"wrote {out} ({len(QUIZ)} questions; answer positions {dict(sorted(pos.items()))})")
