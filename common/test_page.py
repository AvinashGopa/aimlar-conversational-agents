"""End-to-end test of one page in headless Chrome.

    python common/test_page.py ho2.html [--url https://.../] [--shots]

Checks: no JavaScript errors; every interactive flowchart renders and steps (Next ▶ lights boxes);
every Plotly chart renders; "Run all cells here" in every notebook gives a live output in every cell,
with no Python error. Optional page hook: window.PAGE_SELFTEST() may return a list of failure strings.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--url")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--skip-cells", action="store_true")
    ap.add_argument("--port", default="8790")
    a = ap.parse_args()
    server = None
    base = a.url
    if not base:
        server = subprocess.Popen([sys.executable, "-m", "http.server", a.port, "-d", str(ROOT / "docs")],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        base = f"http://localhost:{a.port}/"
    shots = ROOT / "results" / "screenshots" / a.page.replace(".html", "")
    errors, fails = [], []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(base + a.page, wait_until="networkidle", timeout=180000)
            page.wait_for_timeout(2500)
            n_flow = page.locator(".flow-widget").count()
            bad_flow = page.evaluate("[...document.querySelectorAll('.flow-widget')].filter(f=>!f.querySelector('svg .fw-node')).map(f=>f.dataset.flow)")
            if bad_flow:
                fails.append(f"flowcharts not rendered: {bad_flow}")
            # step every flowchart once
            lit = page.evaluate("""() => [...document.querySelectorAll('.flow-widget')].map(f => {
                const b = f.querySelector('.fw-bar [data-a="next"]'); if (!b) return [f.dataset.flow, 0];
                b.click(); return [f.dataset.flow, f.querySelectorAll('.fw-node.lit').length]; })""")
            no_step = [n for n, k in lit if k == 0]
            if no_step:
                fails.append(f"flowcharts whose first step lights nothing: {no_step}")
            n_plot = page.locator(".plot.js-plotly-plot").count()
            n_plot_div = page.locator(".plot").count()
            if n_plot < n_plot_div:
                fails.append(f"only {n_plot} of {n_plot_div} charts rendered")
            print(f"flowcharts: {n_flow} (all render and step: {not bad_flow and not no_step}) | charts: {n_plot}/{n_plot_div}")
            st = page.evaluate("window.PAGE_SELFTEST ? window.PAGE_SELFTEST() : []")
            if st:
                fails += [f"selftest: {x}" for x in st]
            if a.shots:
                shots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(shots / "00_top.png"))
                for i, fw in enumerate(page.locator(".flow-block").all()[:4]):
                    fw.scroll_into_view_if_needed()
                    page.screenshot(path=str(shots / f"flow_{i}.png"))
            if not a.skip_cells:
                nbs = page.evaluate("[...new Set([...document.querySelectorAll('.cell[data-nb]')].map(c=>c.dataset.nb))]")
                for nb in nbs:
                    t0 = time.time()
                    page.click(f'button.run-all[data-nb="{nb}"]')
                    page.wait_for_function(
                        f"""() => {{ const c=[...document.querySelectorAll('.cell[data-nb="{nb}"]')];
                           const done=c.filter(x=>{{const l=x.querySelector('.live-out'); return l && !l.hidden;}}).length;
                           return done===c.length || c.some(x=>x.classList.contains('has-error')); }}""",
                        timeout=1800000, polling=1000)
                    res = page.evaluate(f"""() => [...document.querySelectorAll('.cell[data-nb="{nb}"]')].map(x=>({{
                        idx:x.dataset.idx, err:x.classList.contains('has-error'),
                        live:!!(x.querySelector('.live-out') && !x.querySelector('.live-out').hidden),
                        msg:(x.querySelector('.out-text.error')||{{}}).innerText||'',
                        imgs:x.querySelectorAll('.live-out img').length, files:x.querySelectorAll('.live-out a.dl-file').length }}))""")
                    bad = [r for r in res if r["err"] or not r["live"]]
                    print(f"notebook {nb}: {len(res)} cells, {len(res) - len(bad)} OK, {sum(r['imgs'] for r in res)} live figures, "
                          f"{sum(r['files'] for r in res)} downloads, {time.time() - t0:.0f} s")
                    for r in bad:
                        fails.append(f"notebook {nb} cell {r['idx']}: {r['msg'][:300]}")
                    if a.shots:
                        img = page.locator(f'.cell[data-nb="{nb}"] .live-out img').first
                        if img.count():
                            img.scroll_into_view_if_needed()
                            page.screenshot(path=str(shots / f"nb_{nb}.png"))
            browser.close()
    finally:
        if server:
            server.terminate()
    errors = [e for e in errors if "favicon" not in e]
    if errors:
        fails += [f"JS error: {e[:300]}" for e in errors]
    for f in fails:
        print("FAIL", f)
    if fails:
        sys.exit(1)
    print("PAGE OK:", a.page)


if __name__ == "__main__":
    main()
