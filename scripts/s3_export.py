"""Case study 2 (s3): write docs/assets/s3_data.js for the Part C explorers and the flowcharts.

    python scripts/s3_export.py      (also run when common/sitebuild.py imports scripts/s3_page.py)

Reads results/s3_nb1_keys.json (written by common/nbbuild.py s3), data/s3_conversations.json and the recorded
transcripts data/s3_eval_runs.json. Exports window.S3_DATA = {k: scalar keys, board, scores, fails, bykind, irr, daily,
spray, convs, runs}.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def slim_runs(runs):
    out = {}
    for name, convs in runs.items():
        out[name] = []
        for turns in convs:
            tt = []
            for t in turns:
                steps = []
                for s in t["steps"]:
                    b = s.get("backend", "")
                    m = re.match(r"replay of (\S+) recorded (\S+)", b)
                    if m:
                        b = f"{m.group(1)} via Ollama, recorded {m.group(2)}"
                    if s["type"] == "llm":
                        steps.append({"t": "llm", "calls": s["tool_calls"], "content": s.get("content", ""), "sec": s["seconds"], "backend": b})
                    elif s["type"] == "tool":
                        steps.append({"t": "tool", "name": s["name"], "args": s["arguments"], "used": s["used"], "result": s["result"],
                                      "state": {k: v for k, v in (s.get("state") or {}).items() if not k.startswith("_")}})
                    else:
                        steps.append({"t": "final", "content": s["content"], "sec": s.get("seconds", 0), "backend": b})
                tt.append({"user": t["user"], "steps": steps,
                           "state": {k: v for k, v in (t.get("state_after") or {}).items() if not k.startswith("_")}})
            out[name].append(tt)
    return out


def export():
    f = ROOT / "results" / "s3_nb1_keys.json"
    keys = json.loads(f.read_text()) if f.exists() else {}
    data = {"k": {a: b for a, b in keys.items() if not a.startswith("x_")}}
    for a, b in keys.items():
        if a.startswith("x_"):
            data[a[2:]] = json.loads(b)
    convs = json.loads((ROOT / "data" / "s3_conversations.json").read_text())
    data["convs"] = [{"id": c["id"], "today": c["today"], "profile": c["profile"], "note": c["note"],
                      "turns": [{"user": t["user"], "gold": {k: v for k, v in t["gold"].items() if k in ("kind", "required", "decision", "missing", "topic")}}
                                for t in c["turns"]]} for c in convs]
    runs = json.loads((ROOT / "data" / "s3_eval_runs.json").read_text())
    data["runs"] = slim_runs(runs["runs"])
    data["meta"] = runs["meta"]
    js = ("/* Case study 2 (s3): numbers, recorded transcripts and explorer data exported by scripts/s3_export.py from the executed\n"
          "   notebook (results/s3_nb1_keys.json) and the recorded runs (data/s3_eval_runs.json). */\n"
          "window.S3_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")
    (ROOT / "docs" / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "assets" / "s3_data.js").write_text(js, encoding="utf-8")
    return keys, len(js)


if __name__ == "__main__":
    _, n = export()
    print(f"docs/assets/s3_data.js: {n / 1e3:.0f} kB")
