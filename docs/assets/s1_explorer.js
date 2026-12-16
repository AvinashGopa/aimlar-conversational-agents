/* s1 · Notes: interactive widgets (no Python needed).
   A2 temperature widget (real next-token scores of Qwen2.5-0.5B-Instruct), C1 agent-loop animator (recorded runs: the scripted
   policy and real qwen3:8b / llama3.2:3b calls), C2 cost-loss and value of information, C3 escalation threshold.
   All data: window.S1_DATA (docs/assets/s1_data.js, written by scripts/s1_make_data.py from the executed notebook). */
(function () {
  "use strict";
  const CFG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["lasso2d", "select2d"] };
  const BASE = { margin: { l: 60, r: 20, t: 36, b: 48 }, font: { family: "Segoe UI, system-ui, sans-serif", size: 12 },
    paper_bgcolor: "#fff", plot_bgcolor: "#fff", hovermode: "closest" };
  const C = { navy: "#0F1D26", lime: "#8DB32A", blue: "#1F5C8B", rust: "#C0632B", teal: "#1F7A6E", grey: "#8a979e", red: "#B03A2E", purple: "#6A4C93", gold: "#D4A017" };
  const $ = id => document.getElementById(id);
  const D = () => window.S1_DATA || {};
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const lay = (extra) => Object.assign({}, BASE, extra);
  const fmt = (v, d) => Number(v).toFixed(d);
  const rup = v => "₹" + Math.round(v).toLocaleString("en-IN");

  // ================================================================ A2 temperature
  function ntDraw() {
    if (!$("nt-plot")) return;
    const mode = (document.querySelector('input[name="nt-mode"]:checked') || {}).value || "chat";
    const nt = D().next_token[mode];
    const T = parseFloat($("nt-T").value);
    $("nt-T-val").textContent = T.toFixed(2);
    const z = nt.logits, m = Math.max(...z);
    const e = z.map(v => Math.exp((v - m) / T)), s = e.reduce((a, b) => a + b, 0);
    const p = e.map(v => v / s);
    const lab = nt.tokens.map(t => JSON.stringify(t).slice(1, -1).replace(/ /g, "␣") || "(empty)");
    Plotly.react("nt-plot", [{ type: "bar", x: lab, y: p.map(v => 100 * v), marker: { color: p.map((v, i) => i === 0 ? C.rust : C.blue) },
      hovertemplate: "%{x}: %{y:.1f} %<extra></extra>" }],
      lay({ title: { text: `Next token after the ${mode === "chat" ? "chat prompt" : "plain text"}, temperature ${T.toFixed(2)}`, font: { size: 13 } },
        yaxis: { title: "probability, % (renormalised over these 12)", range: [0, 100] }, xaxis: { tickfont: { family: "Menlo, monospace" } } }), CFG);
    const ent = -p.reduce((a, v) => a + (v > 0 ? v * Math.log2(v) : 0), 0);
    $("nt-stats").innerHTML = `Model: <b>${esc(nt.model)}</b> · prompt of <b>${nt.n_prompt_tokens}</b> tokens · the 12 tokens shown carry
      <b>${fmt(100 * nt.top12_mass, 1)} %</b> of the probability at T = 1 (the other ${(nt.vocab - 12).toLocaleString("en-IN")} tokens share the rest) ·
      top token now <b>${fmt(100 * p[0], 1)} %</b> · spread (entropy) ${fmt(ent, 2)} bits · greedy continuation (T → 0): <code>${esc(nt.greedy.replace(/\n/g, "⏎"))}</code>`;
  }

  // ================================================================ C1 agent-loop animator
  const PH = { user: [70, 95, "User"], think: [215, 30, "Think"], call: [360, 95, "Act"], result: [215, 160, "Observe"], answer: [70, 175, "Answer"] };
  let AG = { conv: null, i: -1, timer: null };
  function loopSvg(active) {
    const node = (k) => { const [x, y, t] = PH[k]; const on = k === active;
      return `<g><rect x="${x - 48}" y="${y - 17}" width="96" height="34" rx="7" fill="${on ? "#C6E84B" : "#fff"}" stroke="${on ? C.navy : C.grey}" stroke-width="${on ? 2.5 : 1.3}"/>
      <text x="${x}" y="${y + 5}" text-anchor="middle" font-size="13" font-weight="${on ? 700 : 400}" fill="${C.navy}">${t}</text></g>`; };
    const ar = (a, b) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${C.grey}" stroke-width="1.4" marker-end="url(#agm)"/>`;
    return `<svg viewBox="0 0 430 200" class="ag-svg" role="img" aria-label="agent loop phase">
      <defs><marker id="agm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="${C.grey}"/></marker></defs>
      ${ar([110, 82], [170, 44])}${ar([262, 44], [318, 80])}${ar([318, 112], [262, 150])}${ar([178, 150], [215, 50])}${ar([168, 166], [118, 172])}
      ${Object.keys(PH).map(node).join("")}</svg>`;
  }
  function stepHtml(t, cur) {
    const cls = "ag-step " + t.type + (cur ? " cur" : "");
    if (t.type === "user") return `<div class="${cls}"><span class="ag-tag">user</span>${esc(t.text)}</div>`;
    if (t.type === "think") return `<div class="${cls}"><span class="ag-tag">think</span><i>${esc(t.text)}</i></div>`;
    if (t.type === "call") return `<div class="${cls}"><span class="ag-tag">act</span><code>${esc(t.name)}(${esc(JSON.stringify(t.arguments))})</code>${t.seconds !== undefined ? ` <span class="ag-sec">model call ${t.seconds} s</span>` : ""}</div>`;
    if (t.type === "result") { const r = t.result || {}; const short = r.notes ? Object.assign({}, r, { notes: r.notes.map(n => n.id) }) : r;
      return `<div class="${cls}"><span class="ag-tag">observe</span><code>${esc(JSON.stringify(short))}</code></div>`; }
    return `<div class="${cls}"><span class="ag-tag">answer</span>${esc(t.text)}${t.seconds !== undefined ? ` <span class="ag-sec">${t.seconds} s</span>` : ""}</div>`;
  }
  function agShow() {
    const c = AG.conv; if (!c) return;
    const steps = c.steps, i = AG.i;
    $("ag-log").innerHTML = steps.slice(0, i + 1).map((t, j) => stepHtml(t, j === i)).join("") ||
      `<p class="small">Press <b>Next ▶</b> or <b>Play</b> to replay this run step by step.</p>`;
    const curEl = $("ag-log").querySelector(".cur"); if (curEl) $("ag-log").scrollTop = curEl.offsetTop - 40;
    const t = steps[i];
    $("ag-loop").innerHTML = loopSvg(t ? t.type : null);
    let js = "";
    if (t && t.type === "call") js = JSON.stringify({ name: t.name, arguments: t.arguments }, null, 1);
    else if (t && t.type === "result") js = JSON.stringify(t.result, null, 1);
    $("ag-json").textContent = js || (t ? "(no JSON at this step)" : "");
    $("ag-json-title").textContent = t && t.type === "call" ? "The tool call (JSON written by the policy / model)" :
      t && t.type === "result" ? "The tool result (JSON returned by our Python function)" : "JSON at this step";
    $("ag-count").textContent = `${Math.max(i + 1, 0)} / ${steps.length}`;
    // state / meta
    let meta = "";
    if (c.kind === "llm") meta = `<b>${esc(c.model)}</b> · ${c.n_model_calls} model calls · ${c.seconds} s of model time · ${esc(c.backend.join(", "))}. A real recorded run: nothing here is edited.`;
    else if (c.states) { const nUser = steps.slice(0, i + 1).filter(s => s.type === "user").length; const st = c.states[Math.max(nUser - 1, 0)] || {};
      meta = "<b>Dialogue state</b> after this turn: " + Object.entries(st).filter(([k]) => k !== "question").map(([k, v]) => `${k} = <code>${esc(v)}</code>`).join(" · "); }
    else meta = "Scripted policy (the notebook's rules), the same tools as the LLM runs.";
    $("ag-meta").innerHTML = meta;
  }
  function agStop() { if (AG.timer) { clearInterval(AG.timer); AG.timer = null; $("ag-play").textContent = "⏵ Play"; } }
  function agInit() {
    if (!$("ag-run")) return;
    const conv = D().conv || [];
    $("ag-run").innerHTML = conv.map((c, i) => `<option value="${i}">${esc(c.label)}</option>`).join("");
    const pick = () => { agStop(); AG.conv = conv[+$("ag-run").value]; AG.i = -1; agShow(); };
    $("ag-run").addEventListener("change", pick);
    $("ag-next").addEventListener("click", () => { agStop(); AG.i = Math.min(AG.i + 1, AG.conv.steps.length - 1); agShow(); });
    $("ag-prev").addEventListener("click", () => { agStop(); AG.i = Math.max(AG.i - 1, -1); agShow(); });
    $("ag-reset").addEventListener("click", () => { agStop(); AG.i = -1; agShow(); });
    $("ag-end").addEventListener("click", () => { agStop(); AG.i = AG.conv.steps.length - 1; agShow(); });
    $("ag-play").addEventListener("click", () => {
      if (AG.timer) { agStop(); return; }
      if (AG.i >= AG.conv.steps.length - 1) AG.i = -1;
      $("ag-play").textContent = "⏸ Pause";
      AG.i++; agShow();
      AG.timer = setInterval(() => { if (AG.i >= AG.conv.steps.length - 1) { agStop(); return; } AG.i++; agShow(); }, 1700);
    });
    pick();
  }

  // ================================================================ C2 cost-loss and value of information
  function costs(p, Cc, L) { return Math.min(Cc, p * L); }
  function voi(p, Cc, L, se, sp) {
    const py = se * p + (1 - sp) * (1 - p);
    const pyes = py > 0 ? se * p / py : 0, pno = py < 1 ? (1 - se) * p / (1 - py) : 0;
    const evsi = costs(p, Cc, L) - (py * costs(pyes, Cc, L) + (1 - py) * costs(pno, Cc, L));
    return { py, pyes, pno, evsi: Math.max(evsi, 0), evpi: costs(p, Cc, L) - p * Cc };
  }
  function cara(a1000, Cc, L) { const a = a1000 / 1000; return a === 0 ? Cc / L : (Math.exp(a * Cc) - 1) / (Math.exp(a * L) - 1); }
  function clState() {
    const aug = D().aug, day = +$("cl-day").value, rec = aug[day - 1];
    const les = $("cl-les").checked, hand = $("cl-hand").checked;
    let p = rec.p_weather;
    if (les) p = p * 3 / (1 - p + p * 3);
    if (hand) p = parseFloat($("cl-p").value);
    return { rec, day, les, hand, p, Cc: +$("cl-C").value, L: +$("cl-L").value, se: +$("cl-sens").value, sp: +$("cl-spec").value, a: +$("cl-a").value };
  }
  function clDraw() {
    if (!$("cl-plot1")) return;
    const s = clState();
    $("cl-p").disabled = !s.hand;
    $("cl-day-val").textContent = s.rec.date.slice(8) + " Aug";
    $("cl-p-val").textContent = fmt(s.p, 3);
    $("cl-C-val").textContent = rup(s.Cc); $("cl-L-val").textContent = rup(s.L);
    $("cl-sens-val").textContent = fmt(s.se, 2); $("cl-spec-val").textContent = fmt(s.sp, 2); $("cl-a-val").textContent = fmt(s.a, 2);
    const ps = Array.from({ length: 201 }, (_, i) => i / 200);
    const thr = s.Cc / s.L, thrA = cara(s.a, s.Cc, s.L);
    Plotly.react("cl-plot1", [
      { x: ps, y: ps.map(() => s.Cc), name: "spray: C", line: { color: C.teal, width: 2.5 } },
      { x: ps, y: ps.map(p => p * s.L), name: "wait: p × L", line: { color: C.rust, width: 2.5 } },
      { x: [s.p], y: [Math.min(s.Cc, s.p * s.L)], mode: "markers", name: "now", marker: { color: C.navy, size: 12 } }],
      lay({ title: { text: "Expected cost of each action", font: { size: 13 } }, xaxis: { title: "probability of blight, p", range: [0, 1] },
        yaxis: { title: "₹ per acre", rangemode: "tozero" }, legend: { orientation: "h", y: -0.25 },
        shapes: [{ type: "line", x0: thr, x1: thr, yref: "paper", y0: 0, y1: 1, line: { color: C.red, dash: "dot" } },
          ...(s.a > 0 ? [{ type: "line", x0: thrA, x1: thrA, yref: "paper", y0: 0, y1: 1, line: { color: C.purple, dash: "dot" } }] : [])],
        annotations: [{ x: thr, y: 1, yref: "paper", text: "C/L", showarrow: false, font: { color: C.red }, yanchor: "bottom" },
          ...(s.a > 0 ? [{ x: thrA, y: 0.92, yref: "paper", text: "risk-averse", showarrow: false, font: { color: C.purple }, xanchor: "right" }] : [])] }), CFG);
    const vv = ps.map(p => voi(p, s.Cc, s.L, s.se, s.sp));
    const cur = voi(s.p, s.Cc, s.L, s.se, s.sp);
    Plotly.react("cl-plot2", [
      { x: ps, y: vv.map(v => v.evpi), name: "EVPI (perfect information)", line: { color: C.grey, width: 2 } },
      { x: ps, y: vv.map(v => v.evsi), name: "EVSI (the farmer's yes / no)", line: { color: C.teal, width: 2.5 }, fill: "tozeroy", fillcolor: "rgba(31,122,110,0.25)" },
      { x: [s.p], y: [cur.evsi], mode: "markers", name: "now", marker: { color: C.navy, size: 12 } }],
      lay({ title: { text: "What one more answer is worth", font: { size: 13 } }, xaxis: { title: "probability before asking, p", range: [0, 1] },
        yaxis: { title: "₹ per acre", rangemode: "tozero" }, legend: { orientation: "h", y: -0.25 } }), CFG);
    const decide = s.p > thrA ? "spray" : "wait";
    const changes = (cur.pyes > thrA) !== (cur.pno > thrA);
    $("cl-stats").innerHTML = `${s.hand ? "p set by hand" : `Dharwad ${s.rec.date.slice(8)} Aug 2025: ${s.rec.favourable ? "a favourable day" : "not a favourable day"}, rain ${fmt(s.rec.PRECTOTCORR, 1)} mm, weather-only p = ${fmt(s.rec.p_weather, 3)}${s.les ? "; with the lesion report" : ""}`}.
      <b>p = ${fmt(s.p, 3)}</b> · threshold ${s.a > 0 ? `${fmt(thrA, 3)} (risk-averse; C/L = ${fmt(thr, 3)})` : `C/L = ${fmt(thr, 3)}`} → <b>${decide}</b> ·
      expected cost: spray ${rup(s.Cc)}, wait ${rup(s.p * s.L)} ·
      if he answers <i>yes</i>: p = ${fmt(cur.pyes, 3)}; <i>no</i>: p = ${fmt(cur.pno, 3)} → the answer ${changes ? "<b>can change</b>" : "<b>cannot change</b>"} the decision ·
      EVSI <b>${rup(cur.evsi)}</b>, EVPI ${rup(cur.evpi)}.`;
    window._S1_CL = { p: s.p, evsi: cur.evsi, evpi: cur.evpi };
  }
  function clInit() {
    if (!$("cl-plot1")) return;
    ["cl-day", "cl-les", "cl-hand", "cl-p", "cl-C", "cl-L", "cl-sens", "cl-spec", "cl-a"].forEach(id => $(id).addEventListener("input", clDraw));
    $("cl-reset").addEventListener("click", () => { $("cl-day").value = 19; $("cl-les").checked = false; $("cl-hand").checked = false;
      $("cl-C").value = 1500; $("cl-L").value = 7500; $("cl-sens").value = 0.75; $("cl-spec").value = 0.75; $("cl-a").value = 0; clDraw(); });
    clDraw();
  }

  // ================================================================ C3 escalation threshold
  function esDraw() {
    if (!$("es-plot1")) return;
    const sc = D().scope, ret = (document.querySelector('input[name="es-ret"]:checked') || {}).value || "bge";
    const col = ret === "bge" ? "best_cos_bge" : "best_cos_tfidf";
    const tau = parseFloat($("es-tau").value), cw = +$("es-cw").value, ch = +$("es-ch").value;
    $("es-tau-val").textContent = tau.toFixed(2); $("es-cw-val").textContent = cw; $("es-ch-val").textContent = ch;
    const ins = sc.filter(r => r.in_scope), outs = sc.filter(r => !r.in_scope);
    const jit = (i) => ((i * 37) % 11 - 5) / 22;
    const tr = (rows, y, name, color, sym) => ({ x: rows.map(r => r[col]), y: rows.map((r, i) => y + jit(i)), mode: "markers", name, text: rows.map(r => r.question),
      marker: { color, size: 10, symbol: sym, line: { color: "#fff", width: 1 } }, hovertemplate: "%{text}<br>cosine %{x:.3f}<extra></extra>" });
    const insOk = ins.filter(r => r.hit1_bge), insBad = ins.filter(r => !r.hit1_bge);
    Plotly.react("es-plot1", [tr(insOk, 1, "in scope (bge top note is a correct one)", C.blue, "circle"),
      tr(insBad, 1, "in scope (bge top note is wrong)", C.gold, "diamond"), tr(outs, 0, "out of scope", C.rust, "x")],
      lay({ title: { text: `Best cosine per question (${ret === "bge" ? "bge" : "TF-IDF"}); left of the line: hand over`, font: { size: 13 } },
        xaxis: { title: "best cosine to the 55 advisory notes", range: [ret === "bge" ? 0.4 : -0.02, ret === "bge" ? 0.9 : 0.75] },
        yaxis: { tickvals: [0, 1], ticktext: ["out of scope (12)", "in scope (30)"], range: [-0.6, 1.6] }, legend: { orientation: "h", y: -0.3 },
        shapes: [{ type: "line", x0: tau, x1: tau, yref: "paper", y0: 0, y1: 1, line: { color: C.navy, width: 2 } },
          { type: "rect", x0: -1, x1: tau, yref: "paper", y0: 0, y1: 1, fillcolor: "rgba(31,122,110,0.08)", line: { width: 0 } }],
        margin: { l: 115, r: 20, t: 36, b: 48 } }), CFG);
    const taus = Array.from({ length: 101 }, (_, i) => i / 100);
    const rate = (rows, t) => rows.filter(r => r[col] < t).length / rows.length;
    const cost = t => cw * outs.filter(r => r[col] >= t).length + ch * ins.filter(r => r[col] < t).length;
    const costs_ = taus.map(cost), best = taus[costs_.indexOf(Math.min(...costs_))];
    Plotly.react("es-plot2", [
      { x: taus, y: taus.map(t => 100 * rate(ins, t)), name: "in-scope handed over (needless)", line: { color: C.rust, width: 2.5 } },
      { x: taus, y: taus.map(t => 100 * rate(outs, t)), name: "out-of-scope handed over (good)", line: { color: C.teal, width: 2.5 } },
      { x: taus, y: costs_, name: "total cost (right axis)", yaxis: "y2", line: { color: C.grey, dash: "dot" } }],
      lay({ title: { text: "Share handed over, and the cost of the errors", font: { size: 13 } }, xaxis: { title: "threshold τ", range: [0, 1] },
        yaxis: { title: "% of questions", range: [0, 105] }, yaxis2: { title: "cost units", overlaying: "y", side: "right", rangemode: "tozero", showgrid: false },
        legend: { orientation: "h", y: -0.3 }, margin: { l: 60, r: 60, t: 36, b: 48 },
        shapes: [{ type: "line", x0: tau, x1: tau, yref: "paper", y0: 0, y1: 1, line: { color: C.navy, width: 2 } }] }), CFG);
    const eIn = ins.filter(r => r[col] < tau).length, eOut = outs.filter(r => r[col] < tau).length;
    const answered = ins.filter(r => r[col] >= tau), acc = answered.length ? answered.filter(r => r.hit1_bge).length / answered.length : NaN;
    $("es-stats").innerHTML = `At τ = <b>${tau.toFixed(2)}</b> (${ret === "bge" ? "bge" : "TF-IDF"}): out-of-scope handed over <b>${eOut} of 12</b>,
      out-of-scope answered anyway <b>${12 - eOut}</b> · in-scope handed over <b>${eIn} of 30</b>
      ${ret === "bge" ? `· in-scope questions answered whose top note is a correct one: ${isNaN(acc) ? "–" : fmt(100 * acc, 0) + " %"}` : ""} ·
      with a wrong answer costing ${cw} and a needless hand-off ${ch}, the cheapest τ here is <b>${best.toFixed(2)}</b> (cost ${Math.min(...costs_)}).`;
    const rows = sc.slice().sort((a, b) => a[col] - b[col]).map(r => `<tr class="${r.in_scope ? "" : "oos"}"><td>${esc(r.question)}</td><td>${r.in_scope ? "in" : "<b>out</b>"}</td>
      <td>${fmt(r[col], 3)}</td><td>${r[col] < tau ? "hand over" : "answer"}</td></tr>`).join("");
    $("es-table").innerHTML = rows;
    window._S1_ES = { ret, tau, eIn, eOut };
  }
  function esInit() {
    if (!$("es-plot1")) return;
    ["es-tau", "es-cw", "es-ch"].forEach(id => $(id).addEventListener("input", esDraw));
    document.querySelectorAll('input[name="es-ret"]').forEach(r => r.addEventListener("change", () => {
      $("es-tau").value = r.value === "bge" ? D().const.tau_bge : D().const.tau_tfidf; esDraw(); }));
    esDraw();
  }

  // ================================================================ LLM check table (theory A9)
  function chkInit() {
    const el = $("llm-check"); if (!el) return;
    const cols = [["model", "model"], ["tools", "tools called"], ["numbers in answer", "numbers in reply"], ["traceable", "traceable to a tool"],
      ["advises spraying today in rain", "advises spraying in today's rain"], ["names a tool to the farmer", "names a tool to the farmer"], ["escalated", "escalated"]];
    el.innerHTML = `<thead><tr><th>run</th>${cols.map(c => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>` +
      D().llmcheck.map(r => `<tr><td>${esc(r.run)}</td>${cols.map(c => `<td>${esc(typeof r[c[0]] === "boolean" ? (r[c[0]] ? "yes" : "no") : r[c[0]])}</td>`).join("")}</tr>`).join("") + "</tbody>";
  }

  document.addEventListener("DOMContentLoaded", () => {
    if ($("nt-plot")) { document.querySelectorAll('input[name="nt-mode"]').forEach(r => r.addEventListener("change", ntDraw)); $("nt-T").addEventListener("input", ntDraw); ntDraw(); }
    agInit(); clInit(); esInit(); chkInit();
  });

  // self-test used by common/test_page.py: the widgets must reproduce the notebook's numbers
  window.PAGE_SELFTEST = function () {
    const f = [], k = D().k || {};
    try {
      $("cl-day").value = 19; $("cl-les").checked = false; $("cl-hand").checked = false; clDraw();
      if (Math.abs(window._S1_CL.p - k.p19_w) > 1e-3) f.push(`C2 weather-only p ${window._S1_CL.p} vs notebook ${k.p19_w}`);
      if (Math.round(window._S1_CL.evsi) !== k.evsi19) f.push(`C2 EVSI ${window._S1_CL.evsi} vs ${k.evsi19}`);
      if (Math.abs(window._S1_CL.evpi - k.evpi19) > 1) f.push(`C2 EVPI ${window._S1_CL.evpi} vs ${k.evpi19}`);
      $("cl-les").checked = true; clDraw();
      if (Math.abs(window._S1_CL.p - k.p19) > 1e-3) f.push(`C2 p with lesions ${window._S1_CL.p} vs ${k.p19}`);
      $("cl-les").checked = false; clDraw();
      if (window._S1_ES.eIn !== k.bge_esc_in || window._S1_ES.eOut !== k.bge_esc_out) f.push(`C3 bge at 0.62: ${window._S1_ES.eIn}/${window._S1_ES.eOut}`);
      if ((D().conv || []).length < 8) f.push("C1: fewer than 8 runs");
      $("ag-end").click(); if (!$("ag-log").querySelector(".ag-step.answer")) f.push("C1: final answer not shown"); $("ag-reset").click();
    } catch (e) { f.push("selftest error: " + e); }
    return f;
  };
})();
