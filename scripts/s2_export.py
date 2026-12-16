"""Case study 1 (s2): turn the recorded experiment into the files the notebook and the page read.

    python scripts/s2_export.py runs     -> data/s2_runs.json (compact results for the browser cells of the notebook)
    python scripts/s2_export.py          -> docs/assets/s2_data.js (also run when common/sitebuild.py imports s2_page)

Input: results/s2_experiment.json (scripts/s2_experiment.py) and results/s2_nb1_keys.json (common/nbbuild.py s2).
Nothing is invented here: every answer, tool call and verification is copied from the recorded run.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "results" / "s2_experiment.json"


def _cand(c):
    return {k: c.get(k) for k in ("title", "year", "doi", "authors", "venue", "via", "db")}


def make_runs():
    exp = json.loads(EXP.read_text())
    cache = json.loads((ROOT / "data" / "s2_openalex_cache.json").read_text())["works"]
    closed = []
    for c in exp["closed"]:
        refs = []
        for r in c["refs_checked"]:
            refs.append({k: r.get(k) for k in ("authors", "year", "title", "journal", "doi", "status", "wrong", "sim")}
                        | {"best": _cand(r["best"]) if r.get("best") else None,
                           "candidates": [_cand(x) for x in r["candidates"]]})
        closed.append({"q_idx": c["q_idx"], "topic": c["topic"], "model": c["model"], "answer": c["answer"],
                       "seconds": c["seconds"], "references": refs})
    agent, ids = [], set()
    for a in exp["agent"]:
        agent.append({k: a[k] for k in ("q_idx", "topic", "model", "answer", "status", "n_steps", "n_tool_calls", "seconds",
                                        "read_ids", "seen_ids", "tool_calls", "sentences")})
        ids |= set(a["seen_ids"]) | set(a["read_ids"])
    works = {i: {k: cache[i][k] for k in ("title", "year", "doi", "venue", "licence", "cited_by")} for i in sorted(ids) if i in cache}
    out = {"built": exp["date"], "questions": exp["questions"], "models": exp["models"], "closed": closed, "agent": agent,
           "works": works}
    (ROOT / "data" / "s2_runs.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print(f"data/s2_runs.json: {len(closed)} closed-book + {len(agent)} agent runs, {len(works)} works")


def _short_result(res):
    if isinstance(res, list):
        return res
    if isinstance(res, dict) and "abstract" in res:
        ab = res["abstract"]
        return dict(res, abstract=ab if len(ab) <= 700 else ab[:700].rsplit(" ", 1)[0] + " …")
    return res


def export():
    keys = {}
    f = ROOT / "results" / "s2_nb1_keys.json"
    if f.exists():
        keys = json.loads(f.read_text())
    data = {"k": {a: b for a, b in keys.items() if not a.startswith("x_")}}
    if EXP.exists():
        exp = json.loads(EXP.read_text())
        runs = json.loads((ROOT / "data" / "s2_runs.json").read_text())
        traces = []
        for a, r in zip(exp["agent"], runs["agent"]):
            tr = [dict(t, result=_short_result(t["result"])) if t["kind"] == "result" else t for t in a["trace"]]
            traces.append({"q_idx": a["q_idx"], "model": a["model"], "status": a["status"], "trace": tr,
                           "read_ids": a["read_ids"], "seen_ids": a["seen_ids"], "sentences": r["sentences"],
                           "n_tool_calls": a["n_tool_calls"], "n_steps": a["n_steps"], "seconds": a["seconds"]})
        closed = [{"q_idx": c["q_idx"], "model": c["model"], "answer": c["answer"], "seconds": c["seconds"],
                   "refs": [{k: r[k] for k in ("authors", "year", "title", "journal", "doi", "status", "wrong", "sim")}
                            | {"best": r["best"]} for r in c["references"]]} for c in runs["closed"]]
        data |= {"questions": runs["questions"], "models": runs["models"], "traces": traces, "closed": closed,
                 "works": runs["works"], "system_prompt": exp["system_prompt"]}
    js = ("/* Case study 1 (s2): recorded agent traces, closed-book answers and results, exported by scripts/s2_export.py. */\n"
          "window.S2_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")
    (ROOT / "docs" / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "assets" / "s2_data.js").write_text(js, encoding="utf-8")
    return keys, len(js)


if __name__ == "__main__":
    if sys.argv[1:] == ["runs"]:
        make_runs()
    else:
        _, n = export()
        print(f"docs/assets/s2_data.js: {n / 1e3:.0f} kB")
