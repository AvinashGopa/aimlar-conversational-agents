"""Screenshots of the real n8n editor: each workflow canvas fitted to view, and one execution with its tool calls.

    python scripts/build_n8n_shots.py        -> docs/assets/n8n_*.png

Logs in to the local n8n with the dummy owner account (admin@example.com) through Playwright + Chrome.
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
N8N = os.environ.get("N8N_URL", "http://localhost:5678")
EMAIL = os.environ.get("N8N_OWNER_EMAIL", "admin@example.com")
PASSWORD = os.environ.get("N8N_OWNER_PASSWORD", "Aimlar-n8n-2026")
CANVASES = [("aimlarCs1Agent01", "n8n_cs1_agent.png"), ("aimlarCs1Tools01", "n8n_cs1_tools.png"),
            ("aimlarCs2Agent01", "n8n_cs2_agent.png"), ("aimlarCs2Tools01", "n8n_cs2_tools.png")]


def fit(pg):
    pg.mouse.click(5, 300)            # focus the canvas, not a text box
    pg.keyboard.press("1")             # n8n shortcut: zoom to fit
    pg.wait_for_timeout(900)


def dismiss(pg):
    for sel in ["button:has-text('Got it')", "button:has-text('Dismiss')", "[data-test-id='close-button']",
                "button[aria-label='Close']"]:
        try:
            for b in pg.locator(sel).all():
                if b.is_visible():
                    b.click(timeout=800)
        except Exception:
            pass


def open_logs(pg):
    """Open the Logs panel under the canvas: it lists the agent's model calls and tool calls of this execution."""
    frame = pg.frame_locator("iframe").first if pg.locator("iframe").count() else pg
    for target in (pg, frame):
        try:
            t = target.get_by_text("Logs", exact=True).last
            t.click(timeout=3000)
            pg.wait_for_timeout(1500)
            return
        except Exception:
            continue


def pick_log_entry(pg, tool):
    """Select the first run of one tool in the Logs tree, so its input and output show on the right."""
    heads = [h for h in pg.get_by_text("Logs", exact=True).all() if h.is_visible()]
    if not heads:
        return False
    top = max(h.bounding_box()["y"] for h in heads)             # the Logs panel header, under the canvas
    for c in pg.get_by_text(tool, exact=True).all():
        box = c.bounding_box() if c.is_visible() else None
        if box and box["y"] > top + 20:
            try:
                c.click(timeout=3000)
                pg.wait_for_timeout(1500)
                return True
            except Exception:
                continue
    return False


def main(only=None):
    runs = json.loads((ROOT / "results" / "n8n_runs.json").read_text())
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="chrome", headless=True)
        ctx = br.new_context(viewport={"width": 1680, "height": 1000}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(f"{N8N}/signin")
        pg.fill("input[type=email], input[name=emailOrLdapLoginId], input[name=email]", EMAIL)
        pg.fill("input[type=password]", PASSWORD)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2500)
        for wf, fname in CANVASES:
            if only and only not in fname:
                continue
            pg.goto(f"{N8N}/workflow/{wf}")
            pg.wait_for_selector(".vue-flow__node", timeout=30000)
            pg.wait_for_timeout(1500)
            dismiss(pg)
            fit(pg)
            pg.screenshot(path=str(OUT / fname))
            print("wrote", fname)
        # one execution with its tool calls: the Basavaraj spray turn of Case study 2
        if not only or "exec" in only:
            pg.set_viewport_size({"width": 1680, "height": 1150})
            for key, fname, tool in (("cs2_spray", "n8n_cs2_execution.png", "leaf_blight_risk"),
                                     ("cs1_biochar", "n8n_cs1_execution.png", "search_papers")):
                run = next(r for r in runs["runs"] if r["key"] == key)
                pg.goto(f"{N8N}/workflow/{run['workflow_id']}/executions/{run['execution']['execution_id']}")
                pg.wait_for_timeout(4000)
                dismiss(pg)
                if not pick_log_entry(pg, tool):      # the panel stays open between pages: open it only if closed
                    open_logs(pg)
                    pick_log_entry(pg, tool)
                pg.screenshot(path=str(OUT / fname))
                print("wrote", fname)
        br.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
