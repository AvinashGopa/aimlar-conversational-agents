"""Send real chat messages to the two n8n agents (Chat Trigger webhooks) and record what happened.

    python scripts/build_n8n_run.py         -> results/n8n_runs.json

Needs a local n8n with the four workflows imported and published, and Ollama with qwen3:8b. The local n8n owner
account is a dummy (admin@example.com); set N8N_OWNER_EMAIL / N8N_OWNER_PASSWORD if yours differs. The execution
details (every model call and tool call) are read back through n8n's REST API.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
N8N = os.environ.get("N8N_URL", "http://localhost:5678")
EMAIL = os.environ.get("N8N_OWNER_EMAIL", "admin@example.com")
PASSWORD = os.environ.get("N8N_OWNER_PASSWORD", "Aimlar-n8n-2026")

RUNS = [  # (key, workflow file, session, message)
    ("cs1_biochar", "CS1_Evidence_Scout_agent.json", "cs1-meera-1",
     "Does biochar application increase rice yield, and by how much?"),
    ("cs2_spray", "CS2_Field_Decision_agent.json", "cs2-basavaraj-1",
     "Long brown spots on my maize leaves after a week of rain near Dharwad, sown 1 July, red loam. Should I spray?"),
    ("cs2_dose", "CS2_Field_Decision_agent.json", "cs2-basavaraj-1",
     "OK. How many ml of propiconazole should I mix per litre of water?"),
]


TAG = time.strftime("%H%M%S")


def unflatten(arr):
    """n8n stores execution data in the 'flatted' format: objects and strings are referenced by index."""
    known = {}

    def get(i):
        i = int(i)
        v = arr[i]
        if isinstance(v, str):
            return v
        if i in known:
            return known[i]
        if isinstance(v, list):
            out = known[i] = []
            out.extend(get(x) if isinstance(x, str) else x for x in v)
            return out
        out = known[i] = {}
        for k, x in v.items():
            out[k] = get(x) if isinstance(x, str) else x
        return out
    return get(0)


def login():
    s = requests.Session()
    r = s.post(f"{N8N}/rest/login", json={"emailOrLdapLoginId": EMAIL, "password": PASSWORD}, timeout=30)
    r.raise_for_status()
    return s


def execution(s, ex_id):
    d = s.get(f"{N8N}/rest/executions/{ex_id}", timeout=60).json()["data"]
    return d, unflatten(json.loads(d["data"]))


def latest_execution(s, wf_id, after_id=0):
    for _ in range(30):
        r = s.get(f"{N8N}/rest/executions", params={"filter": json.dumps({"workflowId": wf_id}), "limit": 5}, timeout=30).json()
        res = [e for e in r["data"]["results"] if int(e["id"]) > after_id and e["status"] in ("success", "error")]
        if res:
            return max(res, key=lambda e: int(e["id"]))
        time.sleep(1)
    return None


def first_json(run, kind):
    try:
        return run["data"][kind][0][0]["json"]
    except (KeyError, IndexError, TypeError):
        return None


def summarise(s, ex_id):
    meta, data = execution(s, ex_id)
    rd = data["resultData"]["runData"]
    steps = []
    for name, runs in rd.items():
        for i, run in enumerate(runs):
            kind = next(iter(run.get("data") or {"main": None}))
            row = {"node": name, "run": i, "start": run.get("startTime"), "ms": run.get("executionTime"), "kind": kind}
            if kind == "ai_languageModel":
                out = first_json(run, kind) or {}
                gen = ((out.get("response") or {}).get("generations") or [[{}]])[0][0]
                row["model_text"] = gen.get("text", "")
                row["prompt_tokens_est"] = (out.get("tokenUsageEstimate") or {}).get("promptTokens")
            elif kind == "ai_tool":
                row["tool_input"] = ((run.get("inputOverride") or {}).get("ai_tool") or [[{}]])[0][0].get("json")
                outs = (run.get("data") or {}).get("ai_tool") or [[]]
                row["tool_output"] = [o.get("json") for o in outs[0]]
                sub = (run.get("metadata") or {}).get("subExecution")
                if sub:
                    row["sub_execution"] = sub
            elif kind == "main" and name in ("AI Agent", "Citation check", "Number fidelity check"):
                row["output"] = first_json(run, "main")
            elif kind == "ai_memory":
                continue
            steps.append(row)
    steps.sort(key=lambda r: (r["start"] or 0, r["node"]))
    return {"execution_id": meta["id"], "status": meta["status"], "started": meta["startedAt"], "stopped": meta["stoppedAt"],
            "steps": steps}


def main():
    s = login()
    settings = s.get(f"{N8N}/rest/settings", timeout=30).json().get("data", {})
    version = settings.get("versionCli")
    out = {"built": time.strftime("%Y-%m-%d %H:%M"), "n8n_version": version, "node_version": settings.get("nodeJsVersion"), "model": "qwen3:8b via Ollama (temperature 0, thinking off)",
           "note": "Real messages sent to the Chat Trigger webhooks of the imported workflows; responses and execution "
                   "details read back from n8n. Nothing edited.", "runs": []}
    for key, fname, session, msg in RUNS:
        wf = json.loads((ROOT / "n8n" / fname).read_text())
        hook = next(n for n in wf["nodes"] if n["type"].endswith("chatTrigger"))["webhookId"]
        before = latest_execution(s, wf["id"]) or {"id": 0}
        t0 = time.time()
        sid = f"{session}-{TAG}"                  # a fresh memory for every build (n8n keeps memory per sessionId)
        r = requests.post(f"{N8N}/webhook/{hook}/chat", timeout=900,
                          json={"action": "sendMessage", "sessionId": sid, "chatInput": msg})
        sec = round(time.time() - t0, 1)
        try:
            resp = r.json()
        except ValueError:
            resp = {"raw": r.text}
        ex = latest_execution(s, wf["id"], int(before["id"]))
        rec = {"key": key, "workflow": wf["name"], "workflow_id": wf["id"], "session": sid, "message": msg,
               "http_status": r.status_code, "seconds": sec, "response": resp,
               "execution": summarise(s, ex["id"]) if ex else None}
        for st in (rec["execution"] or {}).get("steps", []):
            sub = st.get("sub_execution")
            if sub:
                st["sub_execution_summary"] = summarise(s, sub["executionId"])
        out["runs"].append(rec)
        tools = [st["node"] for st in (rec["execution"] or {}).get("steps", []) if st["kind"] == "ai_tool"]
        print(f"{key}: HTTP {r.status_code}, {sec} s, tools {tools}")
        print("  ", str(resp.get("output", resp))[:600].replace("\n", "\n   "))
    (ROOT / "results" / "n8n_runs.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("wrote results/n8n_runs.json")


if __name__ == "__main__":
    sys.exit(main())
