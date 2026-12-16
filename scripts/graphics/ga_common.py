"""Shared helpers for the Avyagraha graphical abstracts of the AI conversational agents and decision support course
(HTML/CSS + inline matplotlib SVG -> 16:9 PNG via Playwright). Numbers come only from results/*_keys.json."""
import io, json, re, pathlib
import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "assets" / "ga"
BUILD = pathlib.Path(__file__).resolve().parent / "build"
BUILD.mkdir(exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
def keys(name):
    """A keys json written by the notebooks / precompute scripts (results/<name>.json)."""
    return json.load(open(ROOT / "results" / f"{name}.json"))


# Avyagraha site palette (common/site.css): navy, teal, gold, blue, red
GREEN, GOLD, BLUE, RED = "#1B2D38", "#C99A12", "#1F5C8B", "#B03A2E"
TEAL = "#1F7A6E"
GREY, LGREY, INK = "#5D6D75", "#D3DBD6", "#1D2A31"
OKGREEN = "#2E7D4F"
GOLDTXT = "#7A5E0A"
FONT = '"Helvetica Neue", Helvetica, Arial, sans-serif'

FOOTER = ("AI Conversational Agents and Intelligent Decision Support Systems for Agricultural Research · ICAR AIMLAR Winter School, "
          "UAS Bangalore · Graphic: Avyagraha Research and Analytics LLP, www.aviqlabs.com")


def p(v):
    """p-value in the course style."""
    return "&lt; 0.001" if v < 0.001 else f"{v:.3f}"


def J(d, key):
    """A JSON-encoded table stored as a string inside a keys file."""
    v = d[key]
    return json.loads(v) if isinstance(v, str) else v


def mpl_style():
    plt.rcdefaults()
    plt.rcParams.update({
        "svg.fonttype": "none", "font.family": "Helvetica Neue", "font.size": 12.5,
        "axes.edgecolor": "#4A524E", "axes.linewidth": 0.9, "axes.labelcolor": INK, "axes.labelsize": 13,
        "xtick.color": "#3A423E", "ytick.color": "#3A423E", "xtick.labelsize": 11.5, "ytick.labelsize": 11.5,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 11.5,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": INK,
    })


def svg(fig):
    buf = io.StringIO()
    fig.savefig(buf, format="svg", transparent=True)
    plt.close(fig)
    s = buf.getvalue()
    s = s[s.index("<svg"):]
    s = re.sub(r'<svg ([^>]*?)width="[^"]+" height="[^"]+"', r'<svg \1', s, count=1)
    return s.replace("<svg ", '<svg style="width:100%;height:auto;display:block" ', 1)


BASE_CSS = f"""
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: #fff; }}
body {{ font-family: {FONT}; color: {INK}; -webkit-font-smoothing: antialiased; }}
#page {{ background: #fff; position: relative; padding: 30px 40px 22px 40px; }}
.head {{ display: flex; align-items: flex-start; justify-content: space-between; border-bottom: 2px solid {GREEN}; padding-bottom: 11px; margin-bottom: 14px; }}
.over {{ font-size: 15px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: {GOLD}; margin-bottom: 6px; }}
h1 {{ font-size: 33px; line-height: 1.12; font-weight: 700; color: {GREEN}; }}
.sub {{ font-size: 17px; color: {GREY}; margin-top: 6px; }}
.logo {{ height: 92px; margin-left: 24px; }}
.panel {{ border: 1.2px solid {LGREY}; border-radius: 4px; padding: 14px 16px 14px 16px; background: #fff; }}
.ph {{ display: flex; align-items: baseline; gap: 10px; margin-bottom: 8px; }}
.num {{ font-size: 26px; font-weight: 700; color: {GOLD}; line-height: 1; }}
.pt {{ font-size: 19px; font-weight: 700; color: {GREEN}; }}
p, li {{ font-size: 15px; line-height: 1.38; }}
.small {{ font-size: 13.5px; color: {GREY}; }}
b {{ font-weight: 700; }}
.ok {{ color: {OKGREEN}; font-weight: 700; }}
.bad {{ color: {RED}; font-weight: 700; }}
.na {{ color: {GREY}; font-weight: 600; }}
.blue {{ color: {BLUE}; }}
.foot {{ margin-top: 10px; padding-top: 8px; border-top: 1px solid {LGREY}; font-size: 13px; color: {GREY}; line-height: 1.45; }}
table {{ border-collapse: collapse; width: 100%; }}
.arrow {{ display: flex; align-items: center; justify-content: center; }}
"""

ARROW_R = (f'<svg width="30" height="40" viewBox="0 0 30 40"><path d="M2 20 H22" stroke="{GOLD}" stroke-width="4" fill="none"/>'
           f'<path d="M17 9 L29 20 L17 31 Z" fill="{GOLD}"/></svg>')
ARROW_D = (f'<svg width="40" height="26" viewBox="0 0 40 26"><path d="M20 1 V16" stroke="{GOLD}" stroke-width="4" fill="none"/>'
           f'<path d="M9 12 L20 25 L31 12 Z" fill="{GOLD}"/></svg>')


def page(title_over, title, sub, body, width, css="", logo="avyagraha_logo_blue.png"):
    """Fixed 16:9 canvas: width x width*9/16 CSS px; the body fills the space between header and footer."""
    height = round(width * 9 / 16)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title>
<style>{BASE_CSS}
#page {{ width: {width}px; height: {height}px; display: flex; flex-direction: column; overflow: hidden; }}
#content {{ flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; }}
.foot {{ flex: 0 0 auto; }}
{css}</style></head><body><div id="page">
<div class="head"><div><div class="over">{title_over}</div><h1>{title}</h1><div class="sub">{sub}</div></div>
<img class="logo" src="{(ROOT / "docs" / "assets" / logo).as_uri()}" alt="Avyagraha"></div>
<div id="content">
{body}
</div>
<div class="foot">{FOOTER}</div>
</div></body></html>"""


def render(html, name, out_width=4800):
    """Render #page to a 16:9 PNG out_width px wide; fail loudly if the content overflows the canvas."""
    from playwright.sync_api import sync_playwright
    src = BUILD / (name + ".html")
    src.write_text(html, encoding="utf-8")
    out = OUT / (name + ".png")
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="chrome", headless=True)
        probe = br.new_page(viewport={"width": 2700, "height": 1700})
        probe.goto(src.as_uri()); probe.wait_for_load_state("networkidle"); probe.evaluate("document.fonts.ready")
        w = probe.evaluate("document.getElementById('page').offsetWidth")
        probe.close()
        pg = br.new_page(viewport={"width": 2700, "height": 1700}, device_scale_factor=out_width / w)
        pg.goto(src.as_uri())
        pg.wait_for_load_state("networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        m = pg.evaluate("""() => { const c = document.getElementById('content');
            const kids = [...c.children]; const used = kids.reduce((a, k) => a + k.getBoundingClientRect().height, 0);
            const over = [...document.querySelectorAll('.panel, .ac, .mc, .box')].filter(p => p.scrollHeight > p.clientHeight + 1).length;
            return {client: c.clientHeight, scroll: c.scrollHeight, used: used, over: over}; }""")
        el = pg.query_selector("#page")
        bb = el.bounding_box()
        el.screenshot(path=str(out))
        br.close()
    slack = m["client"] - m["used"]
    print(f"{out.name}: CSS {bb['width']:.0f}x{bb['height']:.0f}  content {m['client']}px, children use {m['used']:.0f}px, slack {slack:.0f}px")
    if m["scroll"] > m["client"] + 1 or slack < -1 or m["over"]:
        print(f"  !! OVERFLOW by {max(m['scroll'] - m['client'], -slack):.0f}px; {m['over']} boxes overflow inside")
    return out
