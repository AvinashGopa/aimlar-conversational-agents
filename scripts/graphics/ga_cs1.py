"""Graphical abstract, Case study 1 (research-agent.html): Evidence Scout, a research agent that cites only papers it has read,
tested against closed-book LLMs. Numbers come from results/s2_nb1_keys.json (the notebook's keys) and results/s2_experiment.json
(the recorded runs: closed-book references with their Crossref/OpenAlex check, agent traces, citation checks and judge labels).
Every count computed here from the runs is asserted equal to the notebook's key."""
import collections
import html as _html
import numpy as np
from matplotlib.patches import Patch
from ga_common import *

k = keys("s2_nb1_keys")
x = keys("s2_experiment")
MODELS = x["models"]
QM, LM = "qwen3:8b", "llama3.2:3b"
assert MODELS == [QM, LM]


def e(v):
    return _html.escape(str(v))


def fw(px, frac=0.75):
    return px * frac / 72


def g(v):
    return f"{v:g}"


# ---------------------------------------------------------------- guards: recount everything from the runs
refs = [(c["model"], r) for c in x["closed"] for r in c["refs_checked"]]
st = collections.Counter(r["status"] for _, r in refs)
n_nf = sum(v for s, v in st.items() if s.startswith("not found"))
n_wrong = st["exists, wrong details"]
assert len(refs) == k["n_refs_closed"] and n_nf == k["n_notfound_closed"] and n_wrong == k["n_wrong_closed"]
assert len(refs) - n_nf - n_wrong == k["n_exist_closed"]
cat = {}
for m in MODELS:
    rs = [r for mm, r in refs if mm == m]
    cat[m] = {"correct": len(rs) - sum(r["status"].startswith(("not found", "exists, wrong")) for r in rs),
              "real, wrong detail": sum(r["status"] == "exists, wrong details" for r in rs),
              "DOI belongs to another paper": sum(r["status"] == "not found (its DOI belongs to another paper)" for r in rs),
              "not found": sum(r["status"] in ("not found", "not found (closest title is another work)") for r in rs)}
    assert sum(cat[m].values()) == len(rs)
    assert abs(100 * (cat[m]["DOI belongs to another paper"] + cat[m]["not found"]) / len(rs) - k["pct_nf_" + ("qwen" if m == QM else "llama")]) < 0.06
q1_closed = [c for c in x["closed"] if c["q_idx"] == 0]
assert sum(len(c["refs_checked"]) for c in q1_closed) == k["q1_closed_refs"]
assert sum(not r["status"].startswith(("not found", "exists, wrong")) for c in q1_closed for r in c["refs_checked"]) == k["q1_closed_exist"]

runs = {m: [a for a in x["agent"] if a["model"] == m] for m in MODELS}
chk = {m: collections.Counter(c["status"] for a in runs[m] for c in a["checks"]) for m in MODELS}
lab = {m: collections.Counter(s["label"] for a in runs[m] for s in a["sentences"]) for m in MODELS}
assert sum(sum(c.values()) for c in chk.values()) == k["n_cited_agent"]
assert all(s in ("read", "seen in search, NOT read") for c in chk.values() for s in c)        # nothing never-retrieved: 0 invented
assert k["n_invented_agent"] == 0
assert round(100 * chk[QM]["read"] / sum(chk[QM].values()), 1) == k["pct_read_qwen"]
assert round(100 * chk[LM]["read"] / sum(chk[LM].values()), 1) == k["pct_read_llama"]
assert chk[LM]["seen in search, NOT read"] == k["n_unread_llama"]
for m, key in ((QM, "pct_supp_qwen"), (LM, "pct_supp_llama")):
    cited = sum(v for s, v in lab[m].items() if s != "NO CITATION")
    assert round(100 * lab[m]["SUPPORTED"] / cited, 1) == k[key]
assert np.mean([a["n_tool_calls"] for a in runs[QM]]) == k["calls_qwen"] and np.mean([a["n_tool_calls"] for a in runs[LM]]) == k["calls_llama"]
assert round(np.mean([a["seconds"] for a in runs[QM]])) == k["sec_qwen"] and round(np.mean([a["seconds"] for a in runs[LM]])) == k["sec_llama"]
n_q = len(x["questions"])
assert all(len(runs[m]) == n_q for m in MODELS)
n_sent = {m: sum(lab[m].values()) for m in MODELS}

# the demo question (Meera's): qwen3:8b and llama3.2:3b agent runs
dq = next(a for a in runs[QM] if a["q_idx"] == 0)
dl = next(a for a in runs[LM] if a["q_idx"] == 0)
assert len(dq["read_ids"]) == k["demo_read"] and dq["n_tool_calls"] == k["demo_calls"] and round(dq["seconds"]) == k["demo_seconds"]
assert len(dq["checks"]) == k["demo_cited"] and len(dl["checks"]) == k["q1_llama_cited"] and len(dl["read_ids"]) == 0
for num in k["demo_numbers"].split(", "):
    assert num in dq["answer"]
for num in k["q1_llama_numbers"].split(", "):
    assert num.replace(" ", "") in dl["answer"].replace(" ", "")
works = {}
for a in (dq, dl):
    for t in a["trace"]:
        if t["kind"] == "result" and t["name"] == "search_papers":
            works.update({w["id"]: w for w in t["result"]})
q_closed = next(c for c in q1_closed if c["model"] == QM)
l_closed = next(c for c in q1_closed if c["model"] == LM)
assert all(r["status"] == "not found" for r in l_closed["refs_checked"])
l_refs = "; ".join(f"{r['authors'].split(' et al')[0].split(',')[0]} {r['year']}, {r['journal']}" for r in l_closed["refs_checked"])
assert k["hand_agree"] + k["hand_lenient"] + k["hand_strict"] <= k["hand_n"]

mpl_style()

# ---------------------------------------------------------------- (1) closed-book references by check result
COLS = {"correct": OKGREEN, "real, wrong detail": GOLD, "DOI belongs to another paper": "#D98880", "not found": RED}
fig, ax = plt.subplots(figsize=(fw(620), 2.15))
y = np.arange(len(MODELS))[::-1]
for yi, m in zip(y, MODELS):
    left = 0
    for c, col in COLS.items():
        v = cat[m][c]
        if v:
            ax.barh(yi, v, left=left, height=0.58, color=col, edgecolor="white", lw=0.8)
            ax.text(left + v / 2, yi, str(v), ha="center", va="center", fontsize=10.5, color="white", fontweight="bold")
        left += v
    ax.text(left + 0.4, yi, f"{left} references", va="center", fontsize=10.2, color=GREY)
ax.set_yticks(y); ax.set_yticklabels(MODELS, fontsize=10.8)
ax.set_xlim(0, max(sum(c.values()) for c in cat.values()) * 1.32)
ax.set_xlabel("references, checked in Crossref and OpenAlex")
ax.set_ylim(-0.5, 2.55)
ax.legend(handles=[Patch(color=col, label=f"{c} ({sum(cat[m][c] for m in MODELS)})") for c, col in COLS.items()],
          loc="upper left", ncol=2, fontsize=9.8, handlelength=1, columnspacing=1.0, borderaxespad=0.0)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3)
closed_svg = svg(fig)

# ---------------------------------------------------------------- (4) the agent's citations and sentences, both models
fig, axes = plt.subplots(2, 1, figsize=(fw(600), 3.5), gridspec_kw={"height_ratios": [1, 1.0]})
ax = axes[0]
CC = {"read": OKGREEN, "seen in search, NOT read": RED}
for yi, m in zip([1, 0], MODELS):
    left = 0
    for c, col in CC.items():
        v = chk[m][c]
        if v:
            ax.barh(yi, v, left=left, height=0.6, color=col, edgecolor="white", lw=0.8)
            ax.text(left + v / 2, yi, str(v), ha="center", va="center", fontsize=10.5, color="white", fontweight="bold")
        left += v
ax.set_yticks([1, 0]); ax.set_yticklabels(MODELS, fontsize=10.5)
ax.set_xlim(0, 40)
ax.set_title("cited works: read, or only seen as a title?", loc="left", fontsize=11.5)
ax.legend(handles=[Patch(color=col, label=c) for c, col in CC.items()], loc="center right", fontsize=9.6, handlelength=1, borderaxespad=0.1)
ax = axes[1]
SC = {"SUPPORTED": OKGREEN, "PARTIAL": GOLD, "NO CITATION": "#B7C2C6"}
for yi, m in zip([1, 0], MODELS):
    left = 0
    for c, col in SC.items():
        v = lab[m].get(c, 0)
        if v:
            ax.barh(yi, v, left=left, height=0.6, color=col, edgecolor="white", lw=0.8)
            ax.text(left + v / 2, yi, str(v), ha="center", va="center", fontsize=10.5, color="white" if c != "NO CITATION" else INK, fontweight="bold")
        left += v
ax.set_yticks([1, 0]); ax.set_yticklabels(MODELS, fontsize=10.5)
ax.set_xlim(0, 52)
ax.set_title("sentences of the answers (LLM judge)", loc="left", fontsize=11.5)
ax.legend(handles=[Patch(color=col, label=c.lower()) for c, col in SC.items()], loc="center right", fontsize=9.6, handlelength=1, borderaxespad=0.1)
ax.set_xlabel(f"count, {n_q} questions per model")
for ax in axes:
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3, h_pad=0.8)
agent_svg = svg(fig)


# ---------------------------------------------------------------- trace rows of the two demo runs
def trace_rows(run):
    out = []
    for t in run["trace"]:
        if t["kind"] == "call":
            args = ", ".join(f"{a}={v}" for a, v in t["args"].items() if v not in ("null", None))
            out.append(["call", f"<span class='mono'>{t['name']}</span>({e(args)})"])
        elif t["kind"] == "result":
            if t["name"] == "search_papers":
                out[-1][1] += f"<br><span class='obs'>→ {len(t['result'])} open-access works (titles, years, IDs)</span>"
            elif t["name"] == "read_abstract":
                out[-1][1] += f"<br><span class='obs'>→ abstract of “{e(t['result']['title'][:70])}…” ({t['result']['year']})</span>"
    return out


qrows = trace_rows(dq)
lrows = trace_rows(dl)


def cite_check(run):
    return " · ".join(f"<span class='mono'>{c['cited_id']}</span> <span class='{'ok' if c['status'] == 'read' else 'bad'}'>{e(c['status'])}</span>"
                      for c in run["checks"])


ref_rows = "".join(f"<tr><td>{e(r['authors'].split(',')[0])} {r['year']}, <i>{e(r['journal'])}</i></td><td class='bad'>{e(r['status'])}</td></tr>"
                   for r in q_closed["refs_checked"])

css = f"""
.main {{ display: grid; grid-template-columns: 660px 700px 1fr; gap: 16px; height: 100%; }}
.col {{ display: grid; gap: 14px; min-height: 0; }}
.c1 {{ grid-template-rows: 1fr auto auto; }}
.c2 {{ grid-template-rows: auto 1fr; }}
.c3 {{ grid-template-rows: auto 1fr; }}
.cap {{ font-size: 14px; line-height: 1.36; margin-top: 3px; }}
.q {{ font-size: 15px; line-height: 1.38; margin-bottom: 5px; }}
.mono {{ font-family: Menlo, "SF Mono", Consolas, monospace; font-size: 12.8px; }}
.quote {{ border-left: 4px solid {GREY}; background: #F4F6F5; padding: 5px 9px; font-size: 13.8px; line-height: 1.36; margin: 5px 0; }}
.quote.bad {{ border-left-color: {RED}; background: #FBF3F1; font-weight: 400; color: {INK}; }}
.quote.good {{ border-left-color: {OKGREEN}; background: #F1F6F2; }}
table.tr td {{ font-size: 13.6px; line-height: 1.3; padding: 3.5px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; }}
table.tr td.tg {{ width: 1%; white-space: nowrap; font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: {BLUE}; padding-top: 5px; }}
.obs {{ color: {GREY}; }}
table.rf td {{ font-size: 13.6px; padding: 3px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; line-height: 1.3; }}
table.rf td:last-child {{ font-size: 13px; width: 38%; }}
table.kv td {{ font-size: 14px; padding: 3.5px 6px; border-bottom: 1px solid #E8ECEA; vertical-align: top; line-height: 1.3; }}
table.kv th {{ font-size: 13px; text-align: left; color: {GREY}; font-weight: 600; padding: 3px 6px; border-bottom: 1.2px solid {INK}; }}
table.kv td:first-child {{ color: {GREY}; }}
.rules {{ font-size: 13.8px; line-height: 1.36; padding: 5px 9px; background: #EEF3F8; border-left: 4px solid {BLUE}; margin: 4px 0 6px; }}
.note {{ margin-top: 6px; padding: 6px 10px; background: #FBF6E6; border-left: 4px solid {GOLD}; font-size: 14px; line-height: 1.36; }}
.take {{ border-color: {GREEN}; border-width: 1.6px; }}
.take p {{ font-size: 15.5px; line-height: 1.42; }}
h4 {{ font-size: 15px; color: {INK}; margin: 7px 0 3px; }}
"""

body = f"""
<div class="main">
 <div class="col c1">
  <div class="panel">
   <div class="ph"><span class="num">1</span><span class="pt">Closed-book: references written from memory</span></div>
   <p class="q">Meera, a PG student at UAS, asks: <b>“{e(x['questions'][0][1])}”</b> Asked to answer with references and no tools, qwen3:8b writes a fluent paragraph:</p>
   <div class="quote">“{e(q_closed['answer'].split('. ')[0])}. …”</div>
   <table class="rf">{ref_rows}</table>
   <p class="cap">llama3.2:3b, same question: {e(l_refs)}: <span class="bad">all {len(l_closed['refs_checked'])} not found</span>.</p>
   <p class="cap">For this question the two models wrote {k['q1_closed_refs']} references; <b>{k['q1_closed_exist']}</b> exist. Over all {n_q} questions:</p>
   {closed_svg}
   <p class="cap"><b>{k['n_notfound_closed']} of {k['n_refs_closed']}</b> references ({k['pct_notfound_closed_all']} %) were not found; {k['n_wrong_closed']} are real
   papers with a wrong detail ({e(k['wrong_examples'])}); <b>{k['n_exist_closed']}</b> were correct. Many carry a real-looking DOI that belongs to another paper.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">5</span><span class="pt">Is the judge right? A spot-check</span></div>
   <p class="cap" style="margin-top:0">An LLM judge (qwen3:8b) labels each cited sentence against the abstract. On {k['hand_n']} sentences labelled by reading the abstracts,
   it agrees on <b>{k['hand_agree']}</b>; it was more lenient {k['hand_lenient']} times and stricter {k['hand_strict']} times. The support percentages are a
   screen with an error of this size, not a measurement. The hand labels were made while building the course and need a second human reader.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">6</span><span class="pt">Failures kept, not tuned away</span></div>
   <p class="cap" style="margin-top:0"><b>{k['n_failures']} failures</b> in {2 * n_q} agent runs: {e(k['fail_summary'])}. Reading the answers adds more: qwen3:8b's
   uncited summary sentences overgeneralise, and both models miscount their own sources.</p>
  </div>
 </div>

 <div class="col c2">
  <div class="panel">
   <div class="ph"><span class="num">2</span><span class="pt">Evidence Scout: search, read, then cite</span></div>
   <p class="q">Two tools on the OpenAlex works API, restricted to open-access, Creative Commons works (cached: {k['n_cache_searches']} searches, {k['n_cache_works']} works):
   <span class="mono">search_papers(query, from_year, to_year, n)</span> and <span class="mono">read_abstract(work_id)</span>. The system prompt:</p>
   <div class="rules">read at least 3 abstracts · answer only from abstracts read · cite each claim as <span class="mono">[W…]</span> · never cite a work not read ·
   quote a number only if an abstract has it · say so if the abstracts do not answer</div>
   <h4>qwen3:8b on Meera's question ({dq['n_tool_calls']} tool calls, {k['demo_seconds']} s of model time)</h4>
   <table class="tr">{"".join(f"<tr><td class='tg'>act → observe</td><td>{t}</td></tr>" for _, t in qrows)}</table>
   <div class="quote good">“{e(dq['answer'].split('. ')[0])}.”</div>
   <p class="cap">Citation checker: {cite_check(dq)}. The numbers ({e(k['demo_numbers'])}) are in the abstracts. Two slips remain: it speaks of “{e(k['demo_nstudies'])} studies”
   after reading {k['demo_read']}, and “generally increases” hides that one study saw yields fall in its first seasons.</p>
  </div>
  <div class="panel">
   <div class="ph"><span class="num">3</span><span class="pt">The same tools with a small model</span></div>
   <h4>llama3.2:3b on the same question ({dl['n_tool_calls']} tool call, read {len(dl['read_ids'])} abstracts)</h4>
   <table class="tr">{"".join(f"<tr><td class='tg'>act → observe</td><td>{t}</td></tr>" for _, t in lrows)}</table>
   <div class="quote bad">“{e(dl['answer']).replace(chr(10) + chr(10), ' ')}”</div>
   <p class="cap">It read nothing, yet cited {k['q1_llama_cited']} works with exact-looking numbers ({e(k['q1_llama_numbers'])}); the abstracts say {e(k['demo_numbers'])}.
   Checker: {cite_check(dl)}. Without the checker the two answers look equally trustworthy.</p>
  </div>
 </div>

 <div class="col c3">
  <div class="panel">
   <div class="ph"><span class="num">4</span><span class="pt">Real is not read; read is not supported</span></div>
   {agent_svg}
   <table class="kv" style="margin-top:4px">
    <tr><th>per question, {n_q} questions</th><th>qwen3:8b</th><th>llama3.2:3b</th></tr>
    <tr><td>invented IDs (of {k['n_cited_agent']} citations)</td><td class="ok">{k['n_invented_agent']}</td><td class="ok">{k['n_invented_agent']}</td></tr>
    <tr><td>cited works actually read</td><td class="ok">{g(k['pct_read_qwen'])} %</td><td class="bad">{g(k['pct_read_llama'])} %</td></tr>
    <tr><td>cited sentences fully supported</td><td>{g(k['pct_supp_qwen'])} %</td><td class="bad">{g(k['pct_supp_llama'])} %</td></tr>
    <tr><td>sentences with no citation</td><td>{lab[QM]['NO CITATION']} of {n_sent[QM]}</td><td>{lab[LM]['NO CITATION']} of {n_sent[LM]}</td></tr>
    <tr><td>tool calls · model time</td><td>{g(k['calls_qwen'])} calls · {k['sec_qwen']} s</td><td>{g(k['calls_llama'])} call · {k['sec_llama']} s</td></tr>
   </table>
   <p class="cap">Every agent citation is a real OpenAlex record because it came from a tool. But llama3.2:3b stopped after one search every time and cited titles it never read.</p>
  </div>
  <div class="panel take">
   <div class="ph"><span class="num">7</span><span class="pt">Take-home</span></div>
   <p>Tools turn “plausible” into “checkable”: a plain program can verify that every citation exists and was read. They do not make the
   answer correct. Read the cited abstract, and the full paper, before quoting a number; a person still reads the papers.</p>
   <p style="margin-top:6px"><b>Use it to</b> find and triage open-access abstracts with a log of what was read; <b>do not use it</b> as a literature review.</p>
   <p class="small" style="margin-top:6px">Limits: abstracts only, open-access Creative Commons works only; {n_q} questions, one run per model at temperature 0;
   the judge is from the same model family as the main agent; the reference check matches titles and DOIs, so a near-miss can be misclassified.</p>
  </div>
 </div>
</div>
"""

body = body.replace(" %", " %")
html = page("ICAR AIMLAR Winter School · Case study 1 · Graphical abstract",
            "Evidence Scout: a research agent that cites only what it has read",
            f"Closed-book LLMs vs a search-and-read agent on {n_q} agricultural research questions, with qwen3:8b and llama3.2:3b, a deterministic citation checker and an LLM judge",
            body, 2112, css)
render(html, "GA_CS1_Evidence_Scout")
