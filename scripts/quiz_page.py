"""Quiz page docs/quiz.html (built by: python common/sitebuild.py quiz).

Reads results/<set>_quiz.json for every set in SETS (written by the session builders' sN_quiz.py),
validates them and writes docs/assets/quiz_data.js.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
import shared as S  # noqa: E402
from sitebuild import DOCS, PARTNER_LOGOS, page_shell  # noqa: E402

SETS = [("s1", "Notes · How agents and decision support work", "foundations.html"),
        ("s2", "Case study 1 · Evidence Scout", "research-agent.html"),
        ("s3", "Case study 2 · Field Decision Agent", "decision-agent.html")]

CSS = """<style>
.qz-tabs{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 10px}
.qz-tab{border:1px solid var(--navy);background:#fff;color:var(--navy);padding:9px 14px;border-radius:6px;font:600 14px/1 "Segoe UI",system-ui,sans-serif;cursor:pointer}
.qz-tab.on{background:var(--navy);color:#fff}
.qz-tools{display:flex;gap:16px;align-items:center;flex-wrap:wrap;font-size:14px;margin-bottom:8px}
.qz-tools input[type=text]{padding:7px 9px;border:1px solid #bbb;border-radius:5px;font-size:14px;width:230px}
#qz-sticky{position:sticky;top:0;z-index:4;background:rgba(255,255,255,.97);border-bottom:1px solid var(--line);padding:9px 0;margin:0 0 6px;display:flex;gap:16px;align-items:center;font-size:14px}
#qz-bar{flex:1;height:8px;background:#e8ece2;border-radius:4px;overflow:hidden;max-width:360px}#qz-bar-fill{height:100%;background:var(--teal);width:0}
#qz-score{font-weight:700;color:var(--navy)}
.qz-set{margin-top:34px;border-bottom:3px solid var(--lime);padding-bottom:4px}
.qz-card{border:1px solid var(--line);border-left:5px solid #cfd8dc;border-radius:8px;padding:14px 18px;margin:14px 0;background:#fff}
.qz-card.ok{border-left-color:#3d8b2f}.qz-card.bad{border-left-color:var(--red)}
.qz-head{display:flex;gap:10px;align-items:center;margin-bottom:4px}.qz-no{font-weight:800;color:var(--navy)}
.qz-lvl{font-size:11.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--blue);background:#eaf1f8;border-radius:4px;padding:2px 7px}
.qz-lvl.prac{color:var(--rust);background:#fbefe6}
.qz-q{font-size:16.5px;font-weight:600;margin:4px 0 10px}
.qz-opts{display:grid;gap:7px}
.qz-opt{display:flex;gap:10px;align-items:flex-start;text-align:left;width:100%;border:1px solid #cfd6c8;background:#fafbf7;border-radius:6px;padding:9px 12px;font:15px/1.45 "Segoe UI",system-ui,sans-serif;color:var(--ink);cursor:pointer}
.qz-opt:hover:not(:disabled){background:#f1f6e3;border-color:var(--teal)}
.qz-opt:disabled{cursor:default}
.qz-letter{font-weight:800;color:var(--navy);min-width:18px}
.qz-opt.right,.qz-opt.key{background:#e6f4dc;border-color:#3d8b2f}.qz-opt.wrong{background:#f8e1dc;border-color:var(--red)}
.qz-exp{margin-top:10px;background:var(--cream);border-radius:6px;padding:9px 12px;font-size:14.5px}
#qz-result{border:2px solid var(--lime);border-radius:10px;padding:16px 22px;margin:26px 0;background:#F7FBEA}
.qz-big{font-size:38px;font-weight:800;color:var(--navy)}.qz-big small{font-size:20px;color:var(--grey);margin-left:8px}
.qz-who{font-size:18px;font-weight:700;margin:2px 0 6px}
@media print{nav#side,#menu,#qz-sticky,.qz-tabs,.qz-tools,header.hero .cta,footer{display:none!important}main{margin:0}.qz-card{break-inside:avoid}}
</style>"""


def load(sid):
    f = ROOT / "results" / f"{sid}_quiz.json"
    qs = json.loads(f.read_text()) if f.exists() else []
    for i, q in enumerate(qs):
        assert set(q) >= {"q", "options", "answer", "explain"}, (sid, i, "fields")
        assert len(q["options"]) == 4 and 0 <= q["answer"] < 4, (sid, i, "options/answer")
        assert len(set(q["options"])) == 4, (sid, i, "duplicate options")
        q.setdefault("level", "concept")
    return qs


def build():
    data = {"sets": {}}
    for sid, title, page in SETS:
        data["sets"][sid] = {"title": title, "page": page, "questions": load(sid)}
    n = {sid: len(v["questions"]) for sid, v in data["sets"].items()}
    (DOCS / "assets" / "quiz_data.js").write_text("window.QUIZ = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    total = sum(n.values())
    side = (f'<nav id="side"><a class="brand" href="index.html"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha">'
            f'<b>Quiz<br><span>Agents &amp; Decision Support</span></b></a>'
            '<a class="nbh" href="#top">Overview</a><a href="#quiz">Questions</a>'
            '<div class="grp">Pages</div><a href="index.html">Course home</a>'
            + "".join(f'<a href="{page}">{title}</a>' for _, title, page in SETS)
            + f'<div class="grp">More</div><a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></nav>')
    tabs = "".join(f'<button class="qz-tab" data-mode="{sid}" type="button">{title} ({n[sid]})</button>' for sid, title, _ in SETS)
    parts = ", ".join(f"{n[sid]} on {title.split(' · ')[0].replace('Notes', 'the notes').replace('Case', 'case')}" for sid, title, _ in SETS)
    body = f'''<header class="hero" id="top"><div class="wrap">
 <div class="hero-top"><a href="{S.SITE}" target="_blank" rel="noopener"><img src="assets/avyagraha_logo_white.png" alt="Avyagraha" class="hero-logo"></a>
 <div><div class="kicker">{S.PROGRAMME}</div><h1>Quiz: AI Conversational Agents and Decision Support</h1></div>{PARTNER_LOGOS}</div>
 <p class="lead">{total} simple-to-medium questions ({parts}): ideas from the notes, and the real results of the two case
 studies. Choose an answer to see at once whether it is right and why. Your answers stay in this browser only.</p>
 <div class="person">{S.AUTHOR}<small>{S.ROLE}, {S.FIRM} · <a href="{S.SITE}" target="_blank" rel="noopener">www.aviqlabs.com</a></small></div>
</div></header>
<div class="wrap" id="quiz">{CSS}
<div class="qz-tabs">{tabs}<button class="qz-tab" data-mode="all" type="button">Full quiz ({total})</button></div>
<div class="qz-tools"><label>Your name (optional, for the printout): <input type="text" id="qz-name" maxlength="60"></label>
<label><input type="checkbox" id="qz-shuffle"> Shuffle questions and options</label>
<button class="btn ghost" type="button" id="qz-reset">Start again</button>
<button class="btn ghost" type="button" id="qz-key">Trainer: show answer key</button></div>
<div id="qz-sticky"><span id="qz-progress"></span><div id="qz-bar"><div id="qz-bar-fill"></div></div><span id="qz-score"></span></div>
<div id="qz-list"></div>
<div id="qz-result" hidden></div>
</div>'''
    out = page_shell("Quiz · AI Conversational Agents and Decision Support · AIMLAR · Avyagraha",
                     "Multiple-choice quiz with instant feedback on AI conversational agents and intelligent decision support for agricultural research.",
                     side, body, scripts='<script src="assets/quiz_data.js"></script>\n<script src="assets/quiz.js"></script>\n')
    (DOCS / "quiz.html").write_text(out, encoding="utf-8")
    print(f"docs/quiz.html written ({n})")
