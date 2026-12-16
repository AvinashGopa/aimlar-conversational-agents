"""s1 (Notes): data for the Part C explorers and the theory widgets -> docs/assets/s1_data.js; LLM call log -> results/s1_llm_calls.json.

Run automatically when scripts/s1_page.py is imported by common/sitebuild.py. Every number comes from
  results/s1_nb1_keys.json      (written when the notebook is executed: common/nbbuild.py s1)
  results/s1_next_token.json    (scripts/s1_precompute.py: real next-token probabilities of Qwen2.5-0.5B-Instruct)
  data/s1_llm_runs.json, data/s1_replay.json   (the recorded qwen3:8b / llama3.2:3b calls made when the notebook was built)
Nothing is typed in by hand.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build():
    keys = json.loads((ROOT / "results" / "s1_nb1_keys.json").read_text())
    runs = json.loads((ROOT / "data" / "s1_llm_runs.json").read_text())
    replay = json.loads((ROOT / "data" / "s1_replay.json").read_text())
    nt = json.loads((ROOT / "results" / "s1_next_token.json").read_text())
    story = json.loads(keys["story_json"])
    states = json.loads(keys["states_json"])

    # agent-loop animator: one entry per conversation (scripted policy and real LLM runs)
    conv = [{"id": "story", "label": "Scripted policy · Basavaraj, two turns (clarify, then decide)", "kind": "scripted",
             "steps": story["turn1"] + story["turn2"], "states": states[:2]}]
    labels = {"How many ml": "Scripted policy · a dose question (refuse)", "My cow": "Scripted policy · a sick cow (hand over)",
              "Mango": "Scripted policy · mango flowers dropping (hand over)",
              "How do I manage": "Scripted policy · a general maize question (answer from the notes)",
              "Long brown spots on my ragi": "Scripted policy · ragi, should I spray? (no risk model: say so)"}
    for q, tr in story["more"].items():
        lab = next(v for k, v in labels.items() if q.startswith(k))
        conv.append({"id": "more_" + str(len(conv)), "label": lab, "kind": "scripted", "steps": tr})
    names = {"qwen_story": "Real LLM · qwen3:8b, Basavaraj's question (recorded)",
             "llama_story": "Real LLM · llama3.2:3b, the same question (recorded)",
             "qwen_cow": "Real LLM · qwen3:8b, a sick cow (recorded)"}
    for rid, r in runs.items():
        conv.append({"id": rid, "label": names.get(rid, rid), "kind": "llm", "model": r["model"], "steps": r["trace"],
                     "seconds": r["seconds"], "n_model_calls": r["n_model_calls"], "backend": r["backend"]})

    calls = [{"model": v["model"], "date": v["date"], "seconds": v["seconds"], "n_messages": len(v["messages"]),
              "question": v["messages"][1]["content"][:80],
              "reply": {"content": v["reply"]["content"], "tool_calls": v["reply"]["tool_calls"]}} for v in replay.values()]
    (ROOT / "results" / "s1_llm_calls.json").write_text(json.dumps(calls, indent=1, ensure_ascii=False))

    k = {a: b for a, b in keys.items() if not a.endswith("_json")}
    k["nt_prompt_tokens"] = nt["chat"]["n_prompt_tokens"]
    out = {"k": k, "conv": conv, "aug": json.loads(keys["aug_json"]), "scope": json.loads(keys["scope_json"]),
           "llmcheck": json.loads(keys["llmcheck_json"]), "tools": json.loads(keys["tools_json"]),
           "next_token": nt,
           "const": {"C": 1500, "L": 7500, "prior": 0.10, "lr_fav": 1.5, "lr_unfav": 0.8, "lr_symptom": 3.0,
                     "sens": 0.75, "spec": 0.75, "tau_bge": 0.62, "tau_tfidf": keys["tau_tfidf"]},
           "llm_calls": {"n": len(calls), "seconds": round(sum(c["seconds"] for c in calls), 1)}}
    (ROOT / "docs" / "assets" / "s1_data.js").write_text(
        "/* s1 data, written by scripts/s1_make_data.py from the executed notebook and the recorded LLM runs. */\n"
        "window.S1_DATA = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return out


if __name__ == "__main__":
    d = build()
    print(len(d["conv"]), "conversations;", d["llm_calls"])
