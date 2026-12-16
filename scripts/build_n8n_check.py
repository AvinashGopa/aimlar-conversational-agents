"""Check that the JavaScript tools of the CS2 n8n workflow give the same numbers as the Python tools (s3_code.py).

    python scripts/build_n8n_check.py      -> results/n8n_js_vs_python.json

The exact Code-node strings (scripts/build_n8n_js.py) are run in Node.js with a tiny stand-in for n8n's $input / $()
helpers, on the live NASA POWER response that the n8n HTTP Request node would receive. The Python tools run on the
cached 2025 file data/s3_weather_2025.csv. No personal data is sent anywhere.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_n8n_js as J  # noqa: E402
from s3_env import namespace  # noqa: E402

HARNESS = r'''
const fs = require('fs');
const [code, inputJson, refsJson] = [fs.readFileSync(process.argv[2], 'utf8'), process.argv[3], process.argv[4]];
const refs = JSON.parse(refsJson);
const $input = { first: () => ({ json: JSON.parse(inputJson) }) };
const $ = name => ({ first: () => ({ json: refs[name] }) });
const query = JSON.parse(inputJson);
(async () => { const f = new Function('$input', '$', 'query', `return (async () => {${code}})();`);
  const out = await f($input, $, query); process.stdout.write(typeof out === 'string' ? out : JSON.stringify(out)); })();
'''

CASES = [
    ("leaf_blight_risk", {"place": "Dharwad", "date": "2025-08-19", "symptoms_seen": False}),
    ("leaf_blight_risk", {"place": "near Dharwad", "date": "2025-08-19", "symptoms_seen": True}),
    ("crop_water_balance", {"place": "Dharwad", "sowing_date": "1 July 2025", "date": "2025-08-19", "soil": "red loam"}),
    ("crop_water_balance", {"place": "Haveri", "sowing_date": "2025-06-20", "date": "2025-09-10", "soil": "red sandy loam"}),
    ("crop_water_balance", {"place": "Davanagere", "sowing_date": "2025-06-20", "date": "2025-10-08", "soil": "red sandy loam"}),
    ("crop_water_balance", {"place": "Dharwad", "sowing_date": "2025-08-20", "date": "2025-11-28", "soil": "red sandy loam"}),
    ("crop_water_balance", {"place": "Hassan", "sowing_date": "15 July 2025", "date": "2025-10-09", "soil": "red sandy loam"}),
    ("get_weather", {"place": "Dharwad", "start": "2025-08-12", "end": "2025-08-19"}),
]


def node_run(code, inp, refs=None):
    with tempfile.TemporaryDirectory() as d:
        f, h = Path(d) / "code.js", Path(d) / "h.js"
        f.write_text(code)
        h.write_text(HARNESS)
        out = subprocess.run(["node", str(h), str(f), json.dumps(inp), json.dumps(refs or {})],
                             capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise RuntimeError(out.stderr)
        return json.loads(out.stdout)


def main():
    ns = namespace(("WEATHER", "ET0", "WATER", "BLIGHT"))
    rows = []
    for tool, args in CASES:
        prep = node_run(J.CS2_PREPARE, {"tool": tool, **args})[0]["json"]
        resp = requests.get(prep["url"], timeout=120, headers={"User-Agent": "aimlar-course-n8n"}).json()
        js = node_run(J.CS2_RUN_TOOL, resp, {"Prepare NASA POWER request": prep})[0]["json"]
        py = ns[tool](**args)
        diffs = {k: (py.get(k), js.get(k)) for k in sorted(set(py) | set(js))
                 if k not in ("source", "forecast_note") and py.get(k) != js.get(k)}
        rows.append({"tool": tool, "args": args, "python": py, "javascript_n8n": js, "differences": diffs,
                     "agree": not diffs})
        print(f"{tool:20s} {json.dumps(args)[:70]:72s} agree={not diffs}  {diffs if diffs else ''}")
    cl = node_run(J.CS2_COST_LOSS, {"p": 0.8287})
    rows.append({"tool": "cost_loss", "args": {"p": 0.8287}, "python": ns["cost_loss"](0.8287),
                 "javascript_n8n": json.loads(cl) if isinstance(cl, str) else cl})
    rows[-1]["agree"] = rows[-1]["python"] == rows[-1]["javascript_n8n"]
    print("cost_loss agree =", rows[-1]["agree"])
    (ROOT / "results" / "n8n_js_vs_python.json").write_text(json.dumps(rows, indent=1))
    print("all agree:", all(r["agree"] for r in rows))


if __name__ == "__main__":
    main()
