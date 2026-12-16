"""Case study 1 (s2) · Evidence Scout: 10 quiz questions -> results/s2_quiz.json.

    python scripts/s2_quiz.py      (after common/nbbuild.py s2: the practical questions read results/s2_nb1_keys.json)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
k = json.loads((ROOT / "results" / "s2_nb1_keys.json").read_text())


def Q(q, options, answer, explain, level):
    assert len(options) == 4 and 0 <= answer < 4
    return {"q": q, "options": options, "answer": answer, "explain": explain, "level": level}


QUIZ = [
    Q("Why does a chatbot answering from memory (closed-book) produce references that do not exist?",
      ["It copies them from a hidden database of fake papers",
       "It writes the most plausible text, and a plausible-looking reference need not be a real one",
       "Its internet connection fails while it is answering",
       "Journals delete papers after a few years"],
      1, "A language model has no list of papers to look in; it generates reference-shaped text from patterns it learned.", "simple"),
    Q("A reference has a well-formed DOI of a real journal. What does this prove?",
      ["The paper exists and says what the chatbot claims",
       "The paper exists but the authors may be wrong",
       "Nothing until the DOI is opened and the title compared: invented references often carry well-formed DOIs",
       "The paper is open access"],
      2, "In this case study several invented references had DOIs that resolved to a different paper or to nothing.", "simple"),
    Q("In Evidence Scout, what does the model actually do when it 'uses' the search_papers tool?",
      ["It opens a browser and searches OpenAlex itself",
       "It returns a structured tool call (name + JSON arguments); our program runs the search and sends back the result",
       "It downloads the whole OpenAlex database into its memory",
       "It guesses the search results"],
      1, "The model never runs code or touches the internet: it asks, the program acts, and the result is appended as a tool message.", "simple"),
    Q("What is the purpose of the step limit in the agent loop?",
      ["To make the answers shorter",
       "To stop a loop that would otherwise keep calling tools (and costing time) indefinitely, and force an answer",
       "To limit the number of references to 8",
       "To make the model more creative"],
      1, "After 8 steps Evidence Scout gets one last call without tools and must answer from what it has read.", "simple"),
    Q("Why does the search tool return only open-access works with a Creative Commons licence?",
      ["Because they are always better papers",
       "So that their abstracts may be cached and republished on the course page; the price is that much of the literature is invisible",
       "Because OpenAlex has no other works",
       "Because closed-access papers have no DOIs"],
      1, "The licence filter is a legal convenience and a bias at the same time: 'no paper found' means 'none in this slice'.", "medium"),
    Q("The citation checker marks a cited ID as 'seen in search, NOT read'. What does this mean?",
      ["The paper does not exist",
       "The agent saw the title in a search result but never opened its abstract, so its claim cannot come from that paper",
       "The paper is paywalled",
       "The judge rejected the sentence"],
      1, "The program compares every cited ID with its own log of read_abstract calls; no model is involved.", "medium"),
    Q(f"Closed-book, the two models wrote {k['n_refs_closed']} references for 8 questions. About what share could not be found at all in Crossref or OpenAlex?",
      ["about 10 %", f"{k['pct_notfound_closed_all']} %", "about 50 %", "none"],
      1, f"{k['n_notfound_closed']} of {k['n_refs_closed']} references were not found; {k['n_wrong_closed']} were real papers with a wrong detail "
         f"({k['wrong_examples']}) and {k['n_exist_closed']} were fully correct.", "medium"),
    Q("Every work cited by the Evidence Scout agent was a real OpenAlex record. Why is that still not enough?",
      ["Because OpenAlex records are often fake",
       "Because a real, cited paper may not have been read, and may not say what the sentence claims",
       "Because the agent's answers were too short",
       "It is enough: real citations mean a correct answer"],
      1, f"llama3.2:3b had read only {k['pct_read_llama']} % of the works it cited, and even qwen3:8b had {k['pct_supp_qwen']} % of its cited sentences fully supported.", "medium"),
    Q("Why was a sample of the LLM judge's labels also checked by hand?",
      ["Because the judge is itself a model and can be wrong or lenient; its error must be known before its numbers are quoted",
       "Because hand labels are faster",
       "Because the judge refuses to label sentences",
       "It was not necessary; the judge is always right"],
      0, f"The judge agreed with the hand labels on {k['hand_agree']} of {k['hand_n']} sentences.", "simple"),
    Q("What is the most responsible way for Meera to use a tool-using research agent for her literature review?",
      ["Copy its answer and references directly into the thesis",
       "Use it to find and shortlist real papers, look at its log of what it read, and read every cited abstract and paper herself",
       "Use only closed-book chatbots, because they are faster",
       "Ask the agent to check its own answer and trust that"],
      1, "Tools make answers checkable, not correct: a person still reads the papers.", "simple"),
]

TARGET = [0, 2, 3, 1, 2, 0, 3, 1, 2, 3]          # vary the position of the correct answer
for q, t in zip(QUIZ, TARGET):
    right = q["options"][q["answer"]]
    rest = [o for i, o in enumerate(q["options"]) if i != q["answer"]]
    q["options"] = rest[:t] + [right] + rest[t:]
    q["answer"] = t

out = ROOT / "results" / "s2_quiz.json"
out.write_text(json.dumps(QUIZ, ensure_ascii=False, indent=1))
print(f"{out.relative_to(ROOT)}: {len(QUIZ)} questions, answer positions {[q['answer'] for q in QUIZ]}")
