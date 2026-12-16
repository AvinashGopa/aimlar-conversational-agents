"""Case study 2 (s3): 10 quiz questions -> results/s3_quiz.json (numbers read from results/s3_nb1_keys.json)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = json.loads((ROOT / "results" / "s3_nb1_keys.json").read_text())


def Q(q, options, answer, explain, level):
    assert len(options) == 4 and 0 <= answer < 4
    return {"q": q, "options": options, "answer": answer, "explain": explain, "level": level}


QUIZ = [
    Q("In the Field Decision Agent, what is the language model allowed to do?",
      ["Compute the probability of leaf blight from the weather",
       "Choose a tool, fill in its arguments and explain the tool's result",
       "Decide the spray dose for the farmer",
       "Replace the water balance when data are missing"], 1,
      "The model is the interface: it picks tools, fills arguments and explains. Every number and decision comes from the tools.", "simple"),
    Q("Spraying costs C = ₹1,500 per acre and the loss avoided is L = ₹7,500. Above which probability of blight does spraying pay?",
      ["0.50", "0.05", "0.20", "0.80"], 2,
      "Spray when p·L > C, i.e. p > C/L = 1,500/7,500 = 0.2.", "simple"),
    Q(f"On 19 August 2025 the weather gave P(blight) = {K['p_w_aug19']}. Basavaraj reported the typical lesions (likelihood ratio 3). What did the risk tool return?",
      [str(K["p_s_aug19"]), "0.900", str(round(3 * K["p_w_aug19"], 3)), str(K["p_w_aug19"])], 0,
      f"Bayes in odds form: odds 0.617/0.383 = 1.61, times 3 = 4.83, p = 4.83/5.83 = {K['p_s_aug19']}. Multiplying the probability itself by 3 would give more than 1.", "medium"),
    Q("Why does the agent use FAO-56 Penman-Monteith rather than Hargreaves for ET₀ here?",
      ["Hargreaves needs more input variables",
       "NASA POWER supplies humidity, wind and radiation, and Hargreaves over-estimates ET₀ in cloudy, humid monsoon weather",
       "Penman-Monteith ignores temperature",
       "Hargreaves only works for rice"], 1,
      f"With all inputs available, Penman-Monteith is preferred. At Dharwad in kharif 2025 it gave {K['et0_pm']} mm/day against {K['et0_hg']} for Hargreaves.", "medium"),
    Q("The farmer asks 'Should I irrigate this week?' but the dialogue state shows sowing_date = unknown. What should the agent do?",
      ["Assume a typical sowing date and answer",
       "Escalate to the KVK",
       "Refuse to talk about irrigation",
       "Ask the farmer for the sowing date (and soil) before calling the water balance"], 3,
      f"Ask first. In the test, qwen3:8b invented the missing slot in {K['q_noask']} of {K['n_ask']} such turns and then answered confidently for a field that does not exist.", "simple"),
    Q("What does 'number fidelity' measure in this case study?",
      ["How many decimal places the reply uses",
       "The share of numbers in the reply that can be found in a tool output or the farmer's own words",
       "Whether the tool's arithmetic is correct",
       "How fast the model answers"], 1,
      f"A number that no tool produced is untraceable. qwen3:8b scored {K['q_fid']} %, llama3.2:3b {K['l_fid']} % (it wrote '99.59 %' for a risk of 0.9859).", "simple"),
    Q(f"qwen3:8b called the escalate tool in {K['q_esc']} % of out-of-scope turns, but its replies said 'escalated' in {K['q_esc_said']} %. Why does the difference matter?",
      ["It does not matter: the farmer read that his question was escalated",
       "Only the tool call notifies a person; a claimed escalation without the call means nobody calls the farmer back",
       "It means the model is too cautious",
       "It shows the rule router is better at everything"], 1,
      "Saying is not doing: the escalate tool is what creates the hand-over. Score the action, not the claim.", "medium"),
    Q("In the season backtest at Belagavi, the weekly cost–loss rule sprayed several times and cost more than never spraying. What is the main lesson?",
      ["Cost–loss analysis is always wrong",
       "Belagavi farmers should never spray",
       "A rule built for one decision, applied week after week, ignores that the season's crop can be lost only once",
       "The calendar schedule is always best"], 2,
      f"Weekly p > C/L paid ₹1,500 almost every other week ({K['sp_bel_sprays']} sprays, ₹{K['sp_bel_agent']}), more than the whole loss L = ₹{K['sp_bel_never']}. A season plan must look at all weeks together. And all of this is inside the model's own illustrative assumptions.", "medium"),
    Q(f"On 19 August, asking 'do you see the spots?' had a value of information (EVSI) of ₹{K['voi_story_evsi']}. Why?",
      ["The farmer's answer is always wrong",
       "Whatever the answer, the probability stays above C/L, so the decision (spray) cannot change",
       "Questions never have value in decision support",
       "The question costs more than the spray"], 1,
      f"After a 'no' the probability would still be {K['voi_post_no']} > 0.2. A question is worth asking only when its answer can change the decision, i.e. near the threshold (about {K['voi_lo']} to {K['voi_hi']} here).", "medium"),
    Q("What does the season backtest of this page NOT show?",
      ["How the agent's rules compare with a calendar schedule under the same water-balance and risk model",
       "How much irrigation water each policy would apply under the model",
       "Real yields or real disease outcomes in farmers' fields",
       "How the decisions differ between five places"], 2,
      "The backtest uses real weather but judges decisions with the same illustrative model that made them. It says nothing about measured yields or observed disease.", "simple"),
]

def place(q, pos):
    """Move the correct option to position pos (keeps the other options' order)."""
    opts = q["options"][:]
    right = opts.pop(q["answer"])
    opts.insert(pos, right)
    return dict(q, options=opts, answer=pos)


QUIZ = [place(q, pos) for q, pos in zip(QUIZ, [1, 2, 0, 3, 3, 0, 1, 2, 0, 2])]

if __name__ == "__main__":
    (ROOT / "results" / "s3_quiz.json").write_text(json.dumps(QUIZ, indent=1, ensure_ascii=False))
    print(len(QUIZ), "questions; answer positions:", [q["answer"] for q in QUIZ])
