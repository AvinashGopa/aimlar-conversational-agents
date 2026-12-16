"""Case study 1 (s2): run the Evidence Scout experiment live and record everything.

    python scripts/s2_experiment.py [n_questions]

Runs the code blocks of scripts/s2_code.py (the same code the notebook runs) with Ollama and the network, and writes
  data/s2_replay.json           every LLM reply, keyed by sha1(model + messages + tools), for replay without a model
  data/s2_openalex_cache.json   every OpenAlex search and work (CC-licensed abstracts only)
  data/s2_crossref_cache.json   every Crossref / OpenAlex lookup used to verify references
  results/s2_experiment.json    the full records (traces, messages, verifications, judge labels)
Re-running it reuses the recorded replies and caches (nothing is called twice).
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
os.environ["LLM_RECORD"] = str(ROOT / "results" / "llm_record_s2.json")
import s2_code as K  # noqa: E402

ns = {"__name__": "s2exp"}
exec("import os, json\nimport numpy as np\nimport pandas as pd\n"
     f"def data_path(name):\n    return str({str(ROOT / 'data')!r}) + '/' + name\n", ns)
for block in ("import re\n" + K.ABSTRACT_CODE, K.LADDER, K.TOOLS_CODE, K.AGENT_CODE, K.CHECKER_CODE, K.CLASSIFY_CODE, K.CLOSED_CODE, K.JUDGE_CODE,
              K.QUESTIONS_CODE, K.EXPERIMENT_CODE):
    exec(block, ns)

if len(sys.argv) > 1:
    ns["QUESTIONS"] = ns["QUESTIONS"][:int(sys.argv[1])]
t0 = time.time()
try:
    closed, agent = ns["run_experiment"](prefer_replay=True, verbose=True)
finally:
    ns["save_cache"]()
    ns["save_crossref_cache"]()
live = [c for c in ns["CALL_LOG"] if not c["source"].startswith("replay")]
out = {"date": time.strftime("%Y-%m-%d %H:%M"), "questions": ns["QUESTIONS"], "models": ns["MODELS"],
       "system_prompt": ns["SYSTEM_PROMPT"], "closed": closed, "agent": agent,
       "llm_seconds_total": round(sum(c["seconds"] for c in ns["CALL_LOG"]), 1),
       "llm_calls_total": len(ns["CALL_LOG"]), "live_calls_this_run": len(live),
       "wall_seconds_this_run": round(time.time() - t0, 1)}
(ROOT / "results" / "s2_experiment.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
print(f"\n{len(ns['CALL_LOG'])} LLM calls ({len(live)} live this run), {out['llm_seconds_total']} s of model time, "
      f"wall {out['wall_seconds_this_run']} s")
