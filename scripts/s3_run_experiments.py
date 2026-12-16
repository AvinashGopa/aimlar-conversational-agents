"""Case study 2 (s3): run the scripted conversations through the rule router, qwen3:8b and llama3.2:3b.

    S3_RECORD=data/s3_replay.json python scripts/s3_run_experiments.py

Every model call is recorded (model, messages, tools, reply, seconds) into data/s3_replay.json, keyed by
sha1(model + json(messages) + json(tools)); a rerun reuses the recorded replies (S3_REPLAY_FIRST=1), so the
notebook, the page and this script show the same real transcripts. Writes data/s3_eval_runs.json.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("S3_RECORD", str(ROOT / "data" / "s3_replay.json"))
os.environ.setdefault("S3_REPLAY_FIRST", "1")
from s3_env import namespace  # noqa: E402

NS = namespace(("WEATHER", "ET0", "WATER", "BLIGHT", "SCHEMAS", "ROUTER", "LLM", "AGENT", "SCORE"))
MODELS = sys.argv[1:] or ["qwen3:8b", "llama3.2:3b"]


def run_router(conv):
    state, turns = NS["new_state"](conv.get("profile")), []
    for t in conv["turns"]:
        t0 = time.time()
        reply, decision, calls = NS["rule_router"](t["user"], state, conv["today"])
        sec = round(time.time() - t0, 3)
        steps = [{"type": "tool", "name": n, "arguments": a, "used": a, "result": r, "state": dict(state)} for n, a, r in calls]
        steps.append({"type": "final", "content": f"{reply}\nDECISION: {decision}", "seconds": sec, "backend": "rule router"})
        turns.append({"user": t["user"], "steps": steps, "state_after": dict(state)})
    return turns


CALL_LOG = []
_chat = NS["chat"]


def logged_chat(messages, tools, model=None):
    """Record every model call (model, messages, reply, seconds) for results/s3_llm_calls.json."""
    reply, backend, sec = _chat(messages, tools, model)
    CALL_LOG.append({"model": model, "backend": backend, "seconds": sec, "messages": messages, "reply": reply})
    return reply, backend, sec


NS["chat"] = logged_chat


def main():
    convs = json.loads((ROOT / "data" / "s3_conversations.json").read_text())
    out_path = ROOT / "data" / "s3_eval_runs.json"
    runs = json.loads(out_path.read_text()) if out_path.exists() else {"runs": {}, "meta": {}}
    runs["runs"]["rule router"] = [run_router(c) for c in convs]
    for model in MODELS:
        t0, res = time.time(), []
        for c in convs:
            res.append(NS["run_conversation"](c, model))
            n = sum(1 for t in res[-1] for s in t["steps"] if s["type"] in ("llm", "final"))
            print(f"{model} {c['id']}: {n} calls, {time.time() - t0:.0f} s", flush=True)
        runs["runs"][model] = res
        runs["meta"][model] = {"llm_seconds": round(sum(s.get("seconds", 0) for r in res for t in r for s in t["steps"]
                                                        if s["type"] in ("llm", "final")), 1)}
        out_path.write_text(json.dumps(runs, ensure_ascii=False, default=str))
    runs["meta"]["date"] = runs["meta"].get("date") or time.strftime("%Y-%m-%d")
    (ROOT / "results" / "s3_llm_calls.json").write_text(json.dumps(
        {"tools": NS["TOOLS"], "note": "every model call of the evaluation run (replies recorded live on the date in data/s3_replay.json)",
         "calls": CALL_LOG}, ensure_ascii=False))
    out_path.write_text(json.dumps(runs, ensure_ascii=False, default=str))
    for name, run in runs["runs"].items():
        df = NS["score_run"](run, convs)
        print(name, "tool", df.tool_ok.mean().round(3), "decision", df.decision_ok.mean().round(3))


if __name__ == "__main__":
    main()
