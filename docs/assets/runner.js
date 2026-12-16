/* In-browser Python for the hands-on page (Pyodide 0.29.3 + CodeMirror 5).
   Each notebook has its own namespace, like a Jupyter kernel. Pressing ▶ on a cell first runs every earlier
   code cell of the same notebook that has not run yet, so cells can be run in any order. */
(function () {
  "use strict";
  const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
  const cfg = () => document.body.dataset;
  const list = s => (s || "").split(",").map(x => x.trim()).filter(Boolean);
  const BOOT_PY = `
import sys, io, ast, json, base64, traceback, warnings
import urllib.request as _ur
if not hasattr(_ur, "HTTPSHandler"):            # Pyodide has no SSL; some libraries only import this name
    class HTTPSHandler(_ur.BaseHandler):
        pass
    _ur.HTTPSHandler = HTTPSHandler
import http.client as _hc
if not hasattr(_hc, "HTTPSConnection"):
    class HTTPSConnection(_hc.HTTPConnection):
        pass
    _hc.HTTPSConnection = HTTPSConnection
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
_NS = {}
IN_BROWSER = True

def _web_download(path, items_ref=[None]):
    """Offer a file written by the notebook as a download link in the page."""
    import os
    with open(path, "rb") as fh:
        b = base64.b64encode(fh.read()).decode()
    if items_ref[0] is not None:
        items_ref[0].append(["file", os.path.basename(path), b])

class _Cap(io.TextIOBase):
    def __init__(self, items, kind):
        self.items, self.kind = items, kind
    def write(self, s):
        if not s:
            return 0
        if self.items and self.items[-1][0] == self.kind:
            self.items[-1][1] += s
        else:
            self.items.append([self.kind, s])
        return len(s)
    def flush(self):
        pass

def _figs(items):
    for num in plt.get_fignums():
        buf = io.BytesIO()
        plt.figure(num).savefig(buf, format="png", bbox_inches="tight", dpi=100)
        items.append(["png", base64.b64encode(buf.getvalue()).decode()])
    plt.close("all")

def _is_mpl(v):
    if type(v).__module__.startswith("matplotlib"):
        return True
    if isinstance(v, (list, tuple)) and v and all(type(x).__module__.startswith("matplotlib") for x in v):
        return True
    return False

def _rich(obj):
    h = getattr(obj, "_repr_html_", None)
    if h is not None:
        try:
            out = h()
            if out:
                return ["html", out]
        except Exception:
            pass
    return ["text", repr(obj)]

def _run(code, nb):
    ns = _NS.setdefault(nb, {"__name__": "__main__"})
    items, error = [], None
    def _display(*objs, **kw):
        for o in objs:
            items.append(_rich(o))
    ns["display"] = _display
    ns["_web_download"] = _web_download
    ns["IN_BROWSER"] = True
    _web_download.__defaults__[0][0] = items
    old_show, old_out, old_err = plt.show, sys.stdout, sys.stderr
    plt.show = lambda *a, **k: _figs(items)
    sys.stdout, sys.stderr = _Cap(items, "text"), _Cap(items, "stderr")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(code, mode="exec")
            last = None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last = ast.Expression(tree.body.pop().value)
            exec(compile(tree, "<cell>", "exec"), ns)
            if last is not None:
                val = eval(compile(last, "<cell>", "eval"), ns)
                if val is not None and not _is_mpl(val):
                    items.append(_rich(val))
    except BaseException:
        et, ev, tb = sys.exc_info()
        lines = traceback.format_exception(et, ev, tb)
        keep = [ln for ln in lines if '"<cell>"' in ln or not ln.startswith("  File")]
        error = "".join(lines[-1:]) if len(keep) > 12 else "".join(keep)
    finally:
        sys.stdout, sys.stderr, plt.show = old_out, old_err, old_show
    _figs(items)
    return json.dumps({"items": items, "error": error})

def _reset(nb):
    _NS.pop(nb, None)
    plt.close("all")
`;

  let pyodide = null, booting = null;
  let queue = Promise.resolve();
  const state = {};            // nb -> Set of cell indices already run in this session
  const editors = new Map();   // cell element -> CodeMirror instance
  const statusEl = () => document.getElementById("py-status");

  function setStatus(msg, kind) {
    const el = statusEl();
    if (!el) return;
    el.textContent = msg;
    el.className = "py-status " + (kind || "");
  }

  async function boot() {
    if (pyodide) return pyodide;
    if (booting) return booting;
    booting = (async () => {
      setStatus("Starting Python in your browser (first time: about 20–60 s)…", "busy");
      if (!window.loadPyodide) {
        await new Promise((res, rej) => {
          const s = document.createElement("script");
          s.src = PYODIDE_URL + "pyodide.js"; s.onload = res; s.onerror = () => rej(new Error("could not load Pyodide"));
          document.head.appendChild(s);
        });
      }
      const py = await window.loadPyodide({ indexURL: PYODIDE_URL });
      const pk = list(cfg().packages || "numpy,pandas,scipy,statsmodels,matplotlib,scikit-learn");
      setStatus("Loading " + pk.join(", ") + "…", "busy");
      await py.loadPackage([...pk, "micropip"]);
      const mp = list(cfg().micropip || "");     // empty data-micropip: install nothing extra
      if (mp.length) {
        setStatus("Installing " + mp.join(", ") + "…", "busy");
        const micropip = py.pyimport("micropip");
        await micropip.install(mp);
      }
      setStatus("Copying the data files into the Python session…", "busy");
      for (const f of list(cfg().files)) {
        const r = await fetch("data/" + f);
        if (!r.ok) throw new Error("missing data file " + f);
        py.FS.writeFile(f, new Uint8Array(await r.arrayBuffer()));
      }
      py.runPython(BOOT_PY);
      pyodide = py;
      setStatus("Python is ready: press ▶ on any cell (Shift+Enter inside a cell).", "ok");
      return py;
    })();
    try { return await booting; }
    catch (e) { booting = null; setStatus("Python could not start: " + e.message + ". Check your internet connection, or use Colab.", "err"); throw e; }
  }

  function cellsOf(nb) {
    return Array.from(document.querySelectorAll(`.cell[data-nb="${nb}"]`));
  }

  function codeOf(cell) {
    const ed = editors.get(cell);
    return ed ? ed.getValue() : cell.querySelector("textarea.src").value;
  }

  function esc(s) {
    return s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  }

  function render(cell, res, ms) {
    const box = cell.querySelector(".live-out") || (() => {
      const d = document.createElement("div"); d.className = "output live-out"; cell.appendChild(d); return d;
    })();
    const saved = cell.querySelector(".saved-out");
    if (saved) saved.hidden = true;
    let html = `<div class="out-label live">Output · ran in your browser in ${(ms / 1000).toFixed(1)} s</div>`;
    for (const [kind, val] of res.items) {
      if (kind === "file") continue;
      if (kind === "text") html += `<pre class="out-text">${esc(val.replace(/\s+$/, ""))}</pre>`;
      else if (kind === "stderr") { if (val.trim()) html += `<pre class="out-text warn">${esc(val.trim())}</pre>`; }
      else if (kind === "html") html += `<div class="table-wrap">${val.replace(/<style scoped>[\s\S]*?<\/style>/g, "").replace(/ border="1"/g, "")}</div>`;
      else if (kind === "png") html += `<figure><img alt="figure" src="data:image/png;base64,${val}"></figure>`;
    }
    for (const it of res.items) if (it[0] === "file")
      html += `<a class="dl-file" download="${it[1]}" href="data:application/octet-stream;base64,${it[2]}">⬇ Download ${esc(it[1])}</a>`;
    if (res.error) html += `<pre class="out-text error">${esc(res.error)}</pre>`;
    if (!res.items.length && !res.error) html += `<pre class="out-text muted">(no output)</pre>`;
    box.innerHTML = html;
    box.hidden = false;
  }

  function runOne(cell) {
    const nb = cell.dataset.nb, idx = +cell.dataset.idx;
    const job = async () => {
      let py;
      try { py = await boot(); }
      catch (e) {
        render(cell, { items: [], error: "Python could not start in this browser: " + e.message }, 0);
        cell.classList.add("has-error");
        return false;
      }
      const btn = cell.querySelector(".run");
      cell.classList.add("running"); if (btn) btn.disabled = true;
      setStatus(`Running notebook ${nb}, cell ${idx}…`, "busy");
      await new Promise(r => setTimeout(r, 20));          // let the browser paint the "running" state
      const t0 = performance.now();
      let res;
      try {
        res = JSON.parse(py.globals.get("_run")(codeOf(cell), "nb" + nb));
      } catch (e) {
        res = { items: [], error: String(e) };
      }
      render(cell, res, performance.now() - t0);
      cell.classList.remove("running"); if (btn) btn.disabled = false;
      cell.classList.toggle("has-error", !!res.error);
      (state[nb] = state[nb] || new Set()).add(idx);
      setStatus(res.error ? `Cell ${idx} of notebook ${nb} raised an error (see red text).` : "Python is ready.", res.error ? "err" : "ok");
      return !res.error;
    };
    const p = queue.then(job, job);
    queue = p.catch(() => {});
    return p;
  }

  async function runWithPrerequisites(cell) {
    const nb = cell.dataset.nb, idx = +cell.dataset.idx;
    const done = state[nb] || new Set();
    const before = cellsOf(nb).filter(c => +c.dataset.idx < idx && !c.classList.contains("exercise") && !done.has(+c.dataset.idx));
    for (const c of before) {
      const ok = await runOne(c);
      if (!ok) return;
    }
    await runOne(cell);
  }

  async function runAll(nb) {
    for (const c of cellsOf(nb)) {
      const ok = await runOne(c);
      if (!ok) break;
    }
  }

  async function restart(nb) {
    if (pyodide) pyodide.globals.get("_reset")("nb" + nb);
    state[nb] = new Set();
    for (const c of cellsOf(nb)) {
      const live = c.querySelector(".live-out"); if (live) live.hidden = true;
      const saved = c.querySelector(".saved-out"); if (saved) saved.hidden = false;
      c.classList.remove("has-error");
    }
    setStatus(`Notebook ${nb} restarted: its variables were cleared.`, "ok");
  }

  function setupEditors() {
    for (const cell of document.querySelectorAll(".cell")) {
      const ta = cell.querySelector("textarea.src");
      if (!ta || !window.CodeMirror) continue;
      const ed = window.CodeMirror.fromTextArea(ta, {
        mode: "python", lineNumbers: false, indentUnit: 4, viewportMargin: Infinity, lineWrapping: true,
        extraKeys: { "Shift-Enter": () => runWithPrerequisites(cell), "Tab": cm => cm.replaceSelection("    ") },
      });
      ed.setSize(null, "auto");
      editors.set(cell, ed);
      cell.dataset.original = ta.value;
    }
  }

  document.addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    const cell = b.closest(".cell");
    if (b.classList.contains("run")) runWithPrerequisites(cell);
    else if (b.classList.contains("reset-code")) { const ed = editors.get(cell); if (ed) ed.setValue(cell.dataset.original); }
    else if (b.classList.contains("copy")) {
      navigator.clipboard.writeText(codeOf(cell)).then(() => { b.textContent = "Copied"; setTimeout(() => b.textContent = "Copy", 1200); });
    }
    else if (b.classList.contains("run-all")) runAll(b.dataset.nb);
    else if (b.classList.contains("restart")) restart(b.dataset.nb);
    else if (b.classList.contains("start-py")) boot();
    else if (b.classList.contains("copy-prompt")) {
      const txt = b.parentElement.querySelector("pre").innerText;
      navigator.clipboard.writeText(txt).then(() => { b.textContent = "Copied"; setTimeout(() => b.textContent = "Copy prompt", 1200); });
    }
  });

  async function execCode(code, nb) {        // for page widgets (e.g. the Hands-on 4 chat): run Python, get {items, error}
    const py = await boot();
    const job = async () => JSON.parse(py.globals.get("_run")(code, nb));
    const p = queue.then(job, job); queue = p.catch(() => {}); return p;
  }
  window.AVIQ_RUNNER = window.HO1 = { boot, runAll, restart, runWithPrerequisites, execCode, state, render };
  document.addEventListener("DOMContentLoaded", setupEditors);
})();
