"""Build STUDENT + executed INSTRUCTOR notebooks for one hands-on.

    python common/nbbuild.py s1 [1 2]      (content in scripts/s1_content.py)

For each notebook: write the cells (Avyagraha header + footer), execute a temporary copy next to the data
(Colab-only cells disabled; a hidden last cell evaluates KEYS and CHECKS), fill the {{key}} placeholders, save
  notebooks/<file>_STUDENT.ipynb      exercises blank, no outputs, no trainer notes
  notebooks/<file>_INSTRUCTOR.ipynb   solutions + trainer notes, all outputs
  results/<ho>_nb<N>_keys.json
LLM replies met during execution are recorded in results/llm_record_<ho>.json (reused on rebuilds) and copied to
data/llm_cache.json, so the notebooks show the same real replies everywhere when no model is connected.
"""
import copy
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
sys.path.insert(0, str(ROOT / "scripts"))
import shared as S  # noqa: E402

KERNEL = "agromet-venv"
COLAB_HEAD = "# ▶ Google Colab only: this cell is not run on the web page or in Jupyter\n"


def header(meta, spec, nbkey, n_total, role):
    page = f"{S.PAGES}{meta['page']}"
    return (f'<a href="{S.SITE}"><img src="{S.LOGO_URL}" width="170" align="right" alt="Avyagraha"></a>\n\n'
            f"# {meta['label']} · Notebook {nbkey} of {n_total}: {spec['title']}\n"
            f"**{S.TOPIC}** · {meta['title']}\n\n{S.PROGRAMME_MD}\n\n"
            f"**{S.AUTHOR}** · {S.ROLE} · **{S.FIRM}** · [www.aviqlabs.com]({S.SITE})\n\n"
            f"📘 [Course web page: theory, interactive flowcharts and runnable code]({page}) · 📝 [Quiz]({S.PAGES}quiz.html)\n\n"
            f"**Data:** {meta['data_note']}\n\n"
            f"{spec['intro'].strip()}\n\n"
            + ("**How to use:** run the cells from top to bottom (Shift + Enter); fill in every `____` in the exercises."
               if role == "STUDENT" else "**Instructor copy:** exercises solved, trainer notes included, all cells executed."))


def footer():
    return (f'---\n<a href="{S.SITE}"><img src="{S.LOGO_URL}" width="110" align="left" alt="Avyagraha"></a>\n\n'
            f"**Prepared by {S.AUTHOR}**, {S.ROLE}, **{S.FIRM}**.  \n"
            "Avyagraha works on AI/ML, data analytics and decision-support tools for agriculture and research: "
            "training programmes, consulting, dashboards and AI assistants.  \n"
            f"🌐 [www.aviqlabs.com]({S.SITE}) · ✉ avinashstat@aviqlabs.com")


def quote(tag, text):
    body = "\n".join("> " + ln if ln else ">" for ln in text.splitlines())
    return f"> **{tag}**\n>\n{body}"


def make(mod, nbkey, role):
    meta, spec = mod.META, mod.NOTEBOOKS[nbkey]
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    nb.cells.append(nbf.v4.new_markdown_cell(header(meta, spec, nbkey, len(mod.NOTEBOOKS), role)))
    for c in spec["cells"]:
        kind = c[0]
        if kind == "md":
            nb.cells.append(nbf.v4.new_markdown_cell(c[1]))
        elif kind == "code":
            nb.cells.append(nbf.v4.new_code_cell(c[1]))
        elif kind == "heavy":
            cell = nbf.v4.new_code_cell(c[1])
            cell.metadata["tags"] = ["no-browser"]
            nb.cells.append(cell)
        elif kind == "colab":
            cell = nbf.v4.new_code_cell(COLAB_HEAD + c[1])
            cell.metadata["tags"] = ["colab-only"]
            nb.cells.append(cell)
        elif kind == "interp":
            nb.cells.append(nbf.v4.new_markdown_cell(quote("📖 Interpretation", c[1])))
        elif kind == "teach":
            if role == "INSTRUCTOR":
                nb.cells.append(nbf.v4.new_markdown_cell(quote("🎓 Trainer note", c[1])))
        elif kind == "ask":
            nb.cells.append(nbf.v4.new_markdown_cell(quote("💬 Prompt for the chatbot", c[1])))
        elif kind == "flow":
            _, name, caption = c
            nb.cells.append(nbf.v4.new_markdown_cell(
                f"🔀 **Interactive flowchart: {caption}** · open it on the "
                f"[course web page]({S.PAGES}{meta['page']}#flow-{name}) to click through each step."))
        elif kind == "ex":
            _, etitle, task, student, solution = c
            nb.cells.append(nbf.v4.new_markdown_cell(f"### ✍ {etitle}\n{task}"))
            cell = nbf.v4.new_code_cell(student if role == "STUDENT" else solution)
            cell.metadata["tags"] = ["exercise"] if role == "STUDENT" else ["solution"]
            nb.cells.append(cell)
        else:
            raise ValueError(kind)
    nb.cells.append(nbf.v4.new_markdown_cell(footer()))
    return nb


def execute(mod, nbkey, nb, ho):
    RECORD = ROOT / "results" / f"llm_record_{ho}.json"
    tmp = Path(tempfile.mkdtemp())
    for f in (ROOT / "data").glob("*"):
        if f.is_file():
            shutil.copy(f, tmp)
    run = copy.deepcopy(nb)
    for cell in run.cells:
        if "colab-only" in cell.metadata.get("tags", []):
            cell.source = "pass  # Colab-only cell skipped"
    keys, checks = mod.KEYS.get(nbkey, {}), mod.CHECKS.get(nbkey, [])
    hidden = ("import json as _json, numpy as _np\n"
              "def _py(v):\n    return v.item() if isinstance(v, _np.generic) else v\n"
              f"_K = {{k: _py(eval(e)) for k, e in {keys!r}.items()}}\n"
              f"_C = {{e: bool(eval(e)) for e in {checks!r}}}\n"
              "_json.dump({'keys': _K, 'checks': _C}, open('_keys.json', 'w'), default=str)")
    run.cells.append(nbf.v4.new_code_cell(hidden))
    RECORD.parent.mkdir(exist_ok=True)
    if not RECORD.exists():
        RECORD.write_text("{}")
    os.environ["LLM_RECORD"] = str(RECORD)
    try:
        ExecutePreprocessor(timeout=1800, kernel_name=KERNEL).preprocess(run, {"metadata": {"path": str(tmp)}})
    finally:
        os.environ.pop("LLM_RECORD", None)
    res = json.loads((tmp / "_keys.json").read_text())
    run.cells.pop()
    errors = [o for c in run.cells if c.cell_type == "code" for o in c.get("outputs", []) if o.output_type == "error"]
    if errors:
        raise RuntimeError(f"notebook {nbkey}: {len(errors)} error output(s): {errors[0].get('evalue')}")
    bad = [e for e, ok in res["checks"].items() if not ok]
    if bad:
        raise AssertionError(f"notebook {nbkey}: interpretation checks failed: {bad}")
    for cell, orig in zip(run.cells, nb.cells):
        if "colab-only" in orig.metadata.get("tags", []):
            cell.source, cell.outputs, cell.execution_count = orig.source, [], None
    # never publish local paths
    for cell in run.cells:
        for o in cell.get("outputs", []):
            if "text" in o:
                o["text"] = re.sub(r"/(?:Users|private|var|tmp)/[^\s'\"]*", "<local path>", o["text"])
    shutil.rmtree(tmp)
    return run, res["keys"]


def fill(nb, keys):
    def rep(m):
        k = m.group(1)
        if k not in keys:
            raise KeyError(f"missing key {k}")
        return str(keys[k])
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            cell.source = re.sub(r"\{\{(\w+)\}\}", rep, cell.source)
    left = [c.source[:80] for c in nb.cells if c.cell_type == "markdown" and "{{" in c.source]
    assert not left, left


def build(ho, nbkey):
    mod = importlib.import_module(f"{ho}_content")
    spec = mod.NOTEBOOKS[nbkey]
    inst, stud = make(mod, nbkey, "INSTRUCTOR"), make(mod, nbkey, "STUDENT")
    inst_run, keys = execute(mod, nbkey, inst, ho)
    fill(inst_run, keys)
    fill(stud, keys)
    (ROOT / "notebooks").mkdir(exist_ok=True)
    nbf.write(inst_run, ROOT / "notebooks" / f"{spec['file']}_INSTRUCTOR.ipynb")
    nbf.write(stud, ROOT / "notebooks" / f"{spec['file']}_STUDENT.ipynb")
    json.dump(keys, open(ROOT / "results" / f"{ho}_nb{nbkey}_keys.json", "w"), indent=1, default=str)
    # publish the recorded LLM replies as the cache the notebooks read when no model is connected
    merged = {}
    for f in sorted((ROOT / "results").glob("llm_record_*.json")):
        merged.update(json.loads(f.read_text()))
    (ROOT / "data" / "llm_cache.json").write_text(json.dumps(merged, indent=1, ensure_ascii=False))
    n_code = sum(c.cell_type == "code" for c in inst_run.cells)
    print(f"{ho.upper()} NB{nbkey}: {n_code} code cells, 0 errors, {len(keys)} keys")
    return keys


if __name__ == "__main__":
    ho = sys.argv[1]
    mod = importlib.import_module(f"{ho}_content")
    for k in (sys.argv[2:] or list(mod.NOTEBOOKS)):
        print(json.dumps(build(ho, k), indent=1, default=str)[:4000])
