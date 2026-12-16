"""Build the web pages (GitHub Pages, docs/).

    python common/sitebuild.py s1         -> docs/ensemble.html (page config: scripts/s1_page.py)
    python common/sitebuild.py hub quiz   -> docs/index.html, docs/quiz.html

A page = hero + session plan + Part A theory (with interactive flowcharts) + Part B notebooks (every code cell
runs in the browser through Pyodide, docs/assets/runner.js) + Part C interactive explorer + Part D downloads.
"""
import html
import importlib
import json
import re
import shutil
import sys
from pathlib import Path

import mistune
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
sys.path.insert(0, str(ROOT / "scripts"))
import shared as S  # noqa: E402

DOCS = ROOT / "docs"
COLAB = f"https://colab.research.google.com/github/{S.REPO}/blob/main/notebooks/"
md = mistune.create_markdown(escape=False, plugins=["table", "strikethrough"])
PYFMT = HtmlFormatter(nowrap=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def unquote(s, skip=2):
    return "\n".join(re.sub(r"^> ?", "", ln) for ln in s.splitlines()[skip:])


def render_md(src, nb, toc):
    s = src.strip()
    if s.startswith("> **📖 Interpretation**"):
        return f'<div class="box interp"><div class="box-title">Interpretation</div>{md(unquote(s))}</div>'
    if s.startswith("> **🎓 Trainer note**"):
        return f'<div class="box teach"><div class="box-title">🎓 For the trainer</div>{md(unquote(s))}</div>'
    if s.startswith("> **💬 Prompt for the chatbot**"):
        return ('<div class="box prompt"><div class="box-title">Prompt for the chatbot</div>'
                f'<button class="copy-prompt" type="button">Copy prompt</button><pre>{html.escape(unquote(s).strip())}</pre></div>')
    if s.startswith("🔀 **Interactive flowchart:"):
        name = re.search(r"#flow-([\w-]+)\)", s).group(1)
        cap = re.search(r"Interactive flowchart: (.*?)\*\*", s).group(1)
        return flow_block(name, cap)
    if s.startswith("### ✍"):
        head, _, task = s.partition("\n")
        return f'<div class="box exercise-task"><div class="box-title">{html.escape(head[5:].strip())}</div>{md(task)}</div>'
    if s.startswith("---\n<a href"):                 # notebook footer: shown once in the page footer instead
        return ""
    out = md(s)

    def anchor(m):
        level, text = m.group(1), m.group(2)
        plain = html.unescape(re.sub("<[^>]+>", "", text))
        aid = f"nb{nb}-{slug(plain)[:48]}"
        if level == "2":
            toc.append((aid, plain))
        return f'<h{level} id="{aid}">{text}</h{level}>'
    return re.sub(r"<h([23])>(.*?)</h\1>", anchor, out)


def flow_block(name, caption):
    return (f'<div class="flow-block" id="flow-{name}"><div class="flow-cap">🔀 Interactive flowchart · {html.escape(caption)}</div>'
            f'<div class="flow-widget" data-flow="{name}"></div></div>')


def saved_outputs(outputs):
    parts = []
    for o in outputs:
        t = o["output_type"]
        if t == "stream":
            if o.get("name") == "stderr":
                continue
            txt = "".join(o["text"]).rstrip()
            if txt:
                parts.append(f'<pre class="out-text">{html.escape(txt)}</pre>')
        elif t in ("execute_result", "display_data"):
            d = o["data"]
            if "image/png" in d:
                parts.append(f'<figure><img loading="lazy" alt="figure" src="data:image/png;base64,{d["image/png"].strip()}"></figure>')
            elif "text/html" in d:
                h = re.sub(r"<style scoped>.*?</style>", "", "".join(d["text/html"]), flags=re.S).replace(' border="1"', "")
                parts.append(f'<div class="table-wrap">{h}</div>')
            elif "text/markdown" in d:
                parts.append(f'<div class="md-out">{md("".join(d["text/markdown"]))}</div>')
            elif "text/plain" in d:
                txt = "".join(d["text/plain"])
                if re.match(r"^(<Figure|<matplotlib|Text\(|\[<matplotlib|<Axes|<IPython)", txt):
                    continue
                parts.append(f'<pre class="out-text">{html.escape(txt)}</pre>')
        elif t == "error":
            raise RuntimeError("executed notebook contains an error output")
    if not parts:
        return ""
    return ('<div class="output saved-out"><div class="out-label">Output · saved from the executed notebook '
            '(press ▶ to run it yourself)</div>' + "".join(parts) + "</div>")


def render_code(src, outputs, nb, idx, kind):
    if kind == "heavy":
        return (f'<div class="cell heavy"><div class="cell-bar"><span class="badge heavy-b">Runs in Colab or Jupyter '
                f'(calls a language model, the internet or a downloaded model) · the output below was saved when the notebook was executed</span></div>'
                f'<pre class="static"><code>{highlight(src, PythonLexer(), PYFMT)}</code></pre>{saved_outputs(outputs).replace("(press ▶ to run it yourself)", "(open the notebook in Colab to run it)")}</div>')
    if kind == "colab":
        return (f'<div class="cell colab"><div class="cell-bar"><span class="badge colab-b">Google Colab only</span></div>'
                f'<pre class="static"><code>{highlight(src, PythonLexer(), PYFMT)}</code></pre></div>')
    cls = "cell exercise" if kind == "solution" else "cell"
    bar = (f'<div class="cell-bar"><button class="run" type="button" title="Run (Shift+Enter)">▶ Run</button>'
           f'<span class="cell-no">[{idx}]</span><span class="grow"></span>'
           f'<button class="reset-code" type="button" title="Undo your edits">Reset</button>'
           f'<button class="copy" type="button">Copy</button></div>')
    block = (f'<div class="{cls}" data-nb="{nb}" data-idx="{idx}">{bar}'
             f'<textarea class="src" spellcheck="false">{html.escape(src)}</textarea>{saved_outputs(outputs)}</div>')
    if kind == "solution":
        return f'<details class="solution"><summary>Show the solution (editable and runnable)</summary>{block}</details>'
    return block


def render_notebook(page, nbkey, spec, n_total):
    nbid = f"{page.META['id']}-{nbkey}"
    data = json.loads((ROOT / "notebooks" / f"{spec['file']}_INSTRUCTOR.ipynb").read_text())
    toc, body, idx = [], [], 0
    for c in data["cells"][1:]:
        src = "".join(c["source"])
        if c["cell_type"] == "markdown":
            body.append(render_md(src, nbid, toc))
            continue
        tags = c.get("metadata", {}).get("tags", [])
        kind = ("colab" if "colab-only" in tags else "heavy" if "no-browser" in tags
                else "solution" if "solution" in tags else "code")
        if kind not in ("colab", "heavy"):
            idx += 1
        body.append(render_code(src, c.get("outputs", []), nbid, idx, kind))
    f = spec["file"]
    head = f'''
<section class="part nb" id="nb{nbid}">
<div class="part-head"><span class="tag">Notebook {nbkey} of {n_total} · {html.escape(spec.get("parts", ""))}</span><h1>{html.escape(spec["title"])}</h1></div>
<div class="nb-intro">{md(spec["intro"])}</div>
<div class="nb-actions">
  <a class="btn colab" href="{COLAB}{f}_STUDENT.ipynb" target="_blank" rel="noopener">Open in Colab (participant copy)</a>
  <a class="btn ghost" href="{COLAB}{f}_INSTRUCTOR.ipynb" target="_blank" rel="noopener">Open in Colab (with solutions)</a>
  <a class="btn ghost" href="notebooks/{f}_STUDENT.ipynb" download>Download .ipynb</a>
  <span class="grow"></span>
  RUNALL
</div>'''
    runall = (f'<button class="btn run-all" data-nb="{nbid}" type="button">▶ Run all browser cells here</button>'
              f'<button class="btn ghost restart" data-nb="{nbid}" type="button">Restart</button>') if idx else \
        '<span class="small">All code in this notebook calls a language model or the internet: run it in Colab or Jupyter (outputs below were saved when it was executed).</span>'
    return toc, head.replace("RUNALL", runall) + "\n".join(body) + "</section>", idx


CSS = (ROOT / "common" / "site.css").read_text() if (ROOT / "common" / "site.css").exists() else ""

JS_NAV = r'''
document.addEventListener("DOMContentLoaded",()=>{
 const links=[...document.querySelectorAll("nav#side a[href^='#']")];
 const targets=links.map(a=>[a,document.getElementById(a.getAttribute("href").slice(1))]).filter(p=>p[1]);
 let ticking=false;
 function update(){ticking=false;let cur=targets[0];for(const p of targets){if(p[1].getBoundingClientRect().top<=140)cur=p;}
  links.forEach(l=>l.classList.remove("active"));if(cur){cur[0].classList.add("active");const r=cur[0].getBoundingClientRect();
  if(r.top<60||r.bottom>window.innerHeight-20)cur[0].scrollIntoView({block:"nearest"});}}
 window.addEventListener("scroll",()=>{if(!ticking){ticking=true;requestAnimationFrame(update);}},{passive:true});update();
 const m=document.getElementById("menu");if(m)m.addEventListener("click",()=>document.getElementById("side").classList.toggle("open"));
 links.forEach(a=>a.addEventListener("click",()=>document.getElementById("side").classList.remove("open")));
 document.querySelectorAll("details.solution").forEach(d=>d.addEventListener("toggle",()=>d.querySelectorAll(".CodeMirror").forEach(c=>c.CodeMirror&&c.CodeMirror.refresh())));
});
'''


PARTNER_LOGOS = ""          # Avyagraha branding only (no partner logos)


def brand_footer():
    return f'''<footer><div class="wrap foot">
<a href="{S.SITE}" target="_blank" rel="noopener"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha" class="foot-logo"></a>
<div><strong>{S.AUTHOR}</strong> · {S.ROLE} · <strong>{S.FIRM}</strong><br>
AI/ML, data analytics and decision-support tools for agriculture and research: training, consulting, dashboards and AI assistants.<br>
<a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a> · avinashstat@aviqlabs.com<br>
<span class="small">{S.PROGRAMME}. Data: {S.DATA_CREDIT}. In-browser Python: Pyodide · charts: Plotly.</span></div>
</div></footer>'''


def ga_figure(fname, caption, cls="ga"):
    """A graphical abstract (docs/assets/ga/, made by scripts/graphics/make_all.py) that links to the full-size PNG."""
    return (f'<figure class="{cls}"><a href="assets/ga/{fname}" target="_blank" rel="noopener">'
            f'<img src="assets/ga/{fname}" alt="{html.escape(caption)}" loading="lazy"></a>'
            f'<figcaption>{html.escape(caption)}</figcaption></figure>')


def page_shell(title, desc, side, body, body_attrs="", scripts=""):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<meta name="author" content="{S.AUTHOR}, {S.FIRM}">
<link rel="icon" href="assets/avyagraha_logo_blue.png">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.16/codemirror.min.css">
<link rel="stylesheet" href="assets/site.css"></head>
<body {body_attrs}>
<button id="menu" aria-label="Contents">☰</button>
{side}
<main>{body}{brand_footer()}</main>
{scripts}
<script>{JS_NAV}</script>
</body></html>'''


def build_page(name):
    page = importlib.import_module(f"{name}_page")
    content = importlib.import_module(f"{name}_content")
    meta = page.META
    keys = {}
    for k in content.NOTEBOOKS:
        f = ROOT / "results" / f"{name}_nb{k}_keys.json"
        keys[k] = json.loads(f.read_text()) if f.exists() else {}
    nb_html, nb_toc, n_cells = [], [], 0
    for k, spec in content.NOTEBOOKS.items():
        toc, body, n = render_notebook(page, k, spec, len(content.NOTEBOOKS))
        nb_html.append(body)
        nb_toc.append((f"{meta['id']}-{k}", k, spec["title"], toc))
        n_cells += n
    theory = re.sub(r'<div class="flow-widget" data-flow="([\w-]+)" data-caption="([^"]*)"></div>',
                    lambda m: flow_block(m.group(1), m.group(2)), page.THEORY)

    side = [f'<nav id="side"><a class="brand" href="index.html"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha">'
            f'<b>{meta["label"]}<br><span>{html.escape(meta["short"])}</span></b></a>',
            '<a class="nbh" href="#top">Overview</a><a href="#plan">Session plan</a>', '<div class="grp">Part A · Theory</div>']
    side += [f'<a href="#{i}">{html.escape(t)}</a>' for i, t in page.THEORY_TOC]
    side.append('<div class="grp">Part B · Practical</div>')
    for nbid, k, title, toc in nb_toc:
        side.append(f'<a class="nbh" href="#nb{nbid}">Notebook {k} · {html.escape(title)}</a>')
        side += [f'<a href="#{i}">{html.escape(t)}</a>' for i, t in toc]
    if getattr(page, "EXTRA_TOC", None):
        side.append(f'<div class="grp">Part C · {html.escape(page.EXTRA_TITLE)}</div>')
        side += [f'<a href="#{i}">{html.escape(t)}</a>' for i, t in page.EXTRA_TOC]
    side.append('<div class="grp">Part D</div><a href="#downloads">Downloads &amp; references</a>'
                '<div class="grp">More</div><a href="index.html">Course home</a><a href="quiz.html">📝 Quiz</a>'
                f'<a href="{S.SITE}" target="_blank" rel="noopener">Avyagraha · aviqlabs.com</a></nav>')

    rows = "".join(
        f'<tr><td>Notebook {k}: {html.escape(s["title"])}</td><td><a href="notebooks/{s["file"]}_STUDENT.ipynb" download>participant</a> · '
        f'<a href="notebooks/{s["file"]}_INSTRUCTOR.ipynb" download>with solutions</a></td>'
        f'<td><a href="{COLAB}{s["file"]}_STUDENT.ipynb" target="_blank" rel="noopener">Open in Colab</a></td></tr>'
        for k, s in content.NOTEBOOKS.items())
    files = "".join(f'<tr><td><a href="data/{f}" download>{f}</a></td><td>{d}</td></tr>' for f, d in page.FILES_TABLE)
    downloads = f'''<section class="part" id="downloads"><div class="part-head"><span class="tag">Part D</span><h1>Downloads, data and references</h1></div>
<h2>Notebooks</h2><table class="plain wide"><thead><tr><th>Notebook</th><th>Download</th><th>Colab</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Data files</h2><table class="plain wide"><thead><tr><th>File</th><th>Contents</th></tr></thead><tbody>{files}</tbody></table>
<h2>Sources and further reading</h2><ul class="refs">{page.REFERENCES}</ul></section>'''

    hero = f'''<header class="hero" id="top"><div class="wrap">
 <div class="hero-top"><a href="{S.SITE}" target="_blank" rel="noopener"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha" class="hero-logo"></a>
 <div><div class="kicker">{S.PROGRAMME}</div>
 <h1>{meta["label"]}: {html.escape(meta["title"])}</h1></div>{PARTNER_LOGOS}</div>
 <p class="lead">{meta["lead"]}</p>
 <div class="person">{S.AUTHOR}<small>{S.ROLE}, {S.FIRM} · <a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></small></div>
 <div class="cta"><a class="btn" href="#plan">Session plan</a><a class="btn" href="#{page.THEORY_TOC[0][0]}">Theory</a>
 <a class="btn" href="#nb{meta["id"]}-1">Practical</a>{f'<a class="btn ghost" href="#{page.EXTRA_TOC[0][0]}">Interactive</a>' if getattr(page, "EXTRA_TOC", None) else ""}
 <a class="btn ghost" href="#downloads">Notebooks &amp; data</a><a class="btn ghost" href="quiz.html">📝 Quiz</a></div>
</div></header>
<div id="py-bar"><span id="py-status" class="py-status">Python is not started yet. It starts when you press ▶ on any code cell.</span>
<button class="btn ghost start-py" type="button">Start Python now</button></div>'''

    body = f'''{hero}<div class="wrap">
<div class="howto"><strong>How to use this page.</strong> <b>Part A</b> explains the ideas, with interactive flowcharts: click a box to
read about it, or press <b>Next ▶</b> / <b>Play</b> to walk through the steps. <b>Part B</b> is the practical: press ▶ on any code cell
to run it <b>here in your browser</b> (nothing to install; the first start takes up to a minute), edit the code and run it again, or
open the notebook in Google Colab. Boxes marked 🎓 are notes for the trainer.</div>
{ga_figure(*page.GA) if getattr(page, "GA", None) else ""}
{page.glance(keys)}
<section class="part" id="plan"><div class="part-head"><span class="tag">Plan</span><h1>Session plan and learning outcomes</h1></div>{page.PLAN}</section>
<section class="part" id="theory"><div class="part-head"><span class="tag">Part A</span><h1>Theory</h1></div>{theory}</section>
{"".join(nb_html)}
{page.EXTRA if getattr(page, "EXTRA", None) else ""}
{downloads}
</div>'''
    scripts = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.16/codemirror.min.js"></script>\n'
               '<script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.16/mode/python/python.min.js"></script>\n'
               '<script src="assets/plotly.min.js"></script>\n<script src="assets/runner.js"></script>\n'
               '<script src="assets/flowchart.js"></script>\n'
               + "".join(f'<script src="assets/{j}"></script>\n' for j in page.SCRIPTS))
    attrs = (f'data-files="{",".join(page.DATA_FILES)}" data-packages="{",".join(page.PACKAGES)}" '
             f'data-micropip="{",".join(page.MICROPIP)}"')
    out = page_shell(f"{meta['label']} · {meta['title']} · AIMLAR · Avyagraha", meta["lead"], "".join(side), body, attrs, scripts)
    (DOCS / meta["page"]).write_text(out, encoding="utf-8")
    print(f"docs/{meta['page']}: {len(out) / 1e6:.2f} MB, {n_cells} runnable code cells")


def sync_files():
    (DOCS / "data").mkdir(parents=True, exist_ok=True)
    (DOCS / "notebooks").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "data").glob("*"):
        if f.suffix in (".csv", ".xlsx", ".json", ".md", ".py", ".txt", ".npy"):
            shutil.copy(f, DOCS / "data" / f.name)
    for f in (ROOT / "notebooks").glob("*.ipynb"):
        shutil.copy(f, DOCS / "notebooks" / f.name)
    shutil.copy(ROOT / "common" / "site.css", DOCS / "assets" / "site.css")


if __name__ == "__main__":
    sync_files()
    for name in sys.argv[1:]:
        if name == "hub":
            importlib.import_module("hub_page").build()
        elif name == "quiz":
            importlib.import_module("quiz_page").build()
        else:
            mod = importlib.import_module(f"{name}_page")
            if hasattr(mod, "build"):          # stand-alone pages (e.g. the story page) build themselves
                mod.build()
            else:
                build_page(name)
