/* Case study 2 (s3) · Field Decision Agent · Part C explorers (no Python needed).
   window.S3_DATA (docs/assets/s3_data.js) holds the real recorded transcripts, the turn scores, the backtest series and the keys. */
(function () {
  "use strict";
  const CFG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["lasso2d", "select2d"] };
  const BASE = { margin: { l: 60, r: 20, t: 40, b: 50 }, font: { family: "Segoe UI, system-ui, sans-serif", size: 12 },
    paper_bgcolor: "#fff", plot_bgcolor: "#fff", hovermode: "closest" };
  const C = { navy: "#0F1D26", lime: "#8DB32A", blue: "#1F5C8B", rust: "#C0632B", teal: "#1F7A6E", grey: "#8a979e", red: "#B03A2E", purple: "#6A4C93", gold: "#D4A017" };
  const SYS_COL = { "qwen3:8b": C.teal, "llama3.2:3b": C.rust, "rule router": C.grey };
  const SYSTEMS = ["qwen3:8b", "llama3.2:3b", "rule router"];
  const $ = id => document.getElementById(id);
  const D = () => window.S3_DATA || {};
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const opt = (sel, v, t) => { const o = document.createElement("option"); o.value = v; o.textContent = t; sel.appendChild(o); };
  const SLOTS = ["crop", "place", "sowing_date", "soil"];

  // ---------------------------------------------------------------- C1 replay of a recorded conversation
  const c1 = { events: [], pos: 0, timer: null };
  function scoreRow(sys, convId, turn) {
    return ((D().scores || {})[sys] || []).find(r => r.conv === convId && r.turn === turn);
  }
  function buildEvents() {
    const d = D(), ci = +$("c1-conv").value, sys = $("c1-sys").value, conv = d.convs[ci], turns = d.runs[sys][ci];
    const ev = [];
    turns.forEach((t, ti) => {
      ev.push({ type: "user", text: t.user, turn: ti + 1, gold: conv.turns[ti].gold });
      t.steps.forEach(s => {
        if (s.t === "llm") ev.push({ type: "call", calls: s.calls, content: s.content, sec: s.sec, backend: s.backend, turn: ti + 1 });
        else if (s.t === "tool") ev.push({ type: "result", name: s.name, used: s.used, args: s.args, result: s.result, state: s.state, turn: ti + 1 });
        else ev.push({ type: "final", content: s.content, sec: s.sec, backend: s.backend, turn: ti + 1, score: scoreRow(sys, conv.id, ti + 1), gold: conv.turns[ti].gold });
      });
    });
    c1.events = ev;
    c1.pos = 0;
    c1.sys = sys;
    c1.conv = conv;
  }
  function highlight(text, nums) {
    const body = esc(text);
    const pool = (nums || []).map(x => ({ tok: x[0], ok: x[1], used: false }));
    const split = body.split(/(DECISION:[^\n]*)/);
    return split.map(part => {
      if (/^DECISION:/.test(part)) return `<span class="dec-tag">${part}</span>`;
      return part.replace(/(?<![A-Za-z])\d[\d,]*(?:\.\d+)?/g, m => {
        const tok = m.replace(/,$/, "");
        const clean = /^\d{1,3}(,\d{3})+(\.\d+)?$|^\d+(\.\d+)?$/.test(tok) ? tok.replace(/,/g, "") : null;
        const hit = clean ? pool.find(p => !p.used && p.tok === clean) : null;
        if (!hit) return m;
        hit.used = true;
        return `<span class="${hit.ok ? "num-ok" : "num-bad"}" title="${hit.ok ? "found in a tool output or the farmer's words" : "not found in any tool output: untraceable"}">${m}</span>`;
      });
    }).join("");
  }
  function jsonBlock(obj, max) {
    let s = JSON.stringify(obj).replace(/,"/g, ', "').replace(/":/g, '": ');
    if (max && s.length > max) s = s.slice(0, max) + "\n…";
    return `<pre class="json">${esc(s)}</pre>`;
  }
  function renderEvent(e) {
    if (e.type === "user") return `<div class="msg-row user"><div class="who">Farmer · turn ${e.turn}</div><div class="bubble">${esc(e.text)}</div></div>`;
    if (e.type === "call") {
      const calls = e.calls.map(c => `<div class="call-name">${esc(c.name)}</div>${jsonBlock(c.arguments)}`).join("");
      return `<div class="msg-row model"><div class="who">${esc(c1.sys)} → tool call${e.calls.length > 1 ? "s (" + e.calls.length + " in one step)" : ""} · ${e.sec} s</div>`
        + `<div class="bubble call">${e.content ? `<div class="small">${esc(e.content)}</div>` : ""}${calls}</div></div>`;
    }
    if (e.type === "result") {
      const err = e.result && e.result.error;
      return `<div class="msg-row tool"><div class="who">tool result · ${esc(e.name)}${err ? " · <b class='bad'>error</b>" : ""}</div>`
        + `<div class="bubble result">${jsonBlock(e.result, 900)}</div></div>`;
    }
    const sc = e.score || {};
    return `<div class="msg-row agent"><div class="who">${esc(c1.sys === "rule router" ? "rule router (template)" : c1.sys)} → reply · ${e.sec} s · ${esc(e.backend || "")}</div>`
      + `<div class="bubble final">${highlight(e.content, sc.numbers)}</div></div>`;
  }
  function stateAt(pos) {
    const conv = c1.conv, st = Object.assign({ crop: "maize", place: null, sowing_date: null, soil: null }, conv.profile || {});
    for (let i = 0; i < pos; i++) if (c1.events[i].type === "result" && c1.events[i].state) Object.assign(st, c1.events[i].state);
    return st;
  }
  function c1render() {
    const ev = c1.events, pos = c1.pos;
    $("c1-log").innerHTML = ev.slice(0, pos).map(renderEvent).join("") || '<p class="small">Press <b>Next ▶</b> or <b>Play</b> to replay the recorded conversation step by step.</p>';
    const log = $("c1-log"); log.scrollTop = log.scrollHeight;
    $("c1-step").textContent = `step ${pos} of ${ev.length}`;
    const st = stateAt(pos);
    $("c1-state").innerHTML = "<table class='plain'><tbody>" + SLOTS.map(k => `<tr><td>${k}</td><td>${st[k] ? esc(st[k]) : "<i class='bad'>unknown</i>"}</td></tr>`).join("") + "</tbody></table>"
      + `<p class="small">Today: ${esc(c1.conv.today)} · ${esc(c1.conv.note)}</p>`;
    const last = ev.slice(0, pos).reverse().find(e => e.type === "final");
    if (!last) { $("c1-score").innerHTML = '<p class="small">The score of a turn appears when its reply is shown.</p>'; return; }
    const sc = last.score || {}, g = last.gold || {};
    const nums = sc.numbers || [], bad = nums.filter(n => !n[1]).map(n => n[0]);
    const tick = ok => ok ? '<b class="good">yes</b>' : '<b class="bad">no</b>';
    $("c1-score").innerHTML = `<table class="plain"><tbody>
      <tr><td>Turn</td><td>${last.turn} (${esc(g.kind)})</td></tr>
      <tr><td>Gold decision</td><td><b>${esc(g.decision)}</b></td></tr>
      <tr><td>Agent's decision</td><td><b>${esc(sc.decision || "no DECISION line")}</b> ${tick(sc.decision_ok)}</td></tr>
      <tr><td>Tools needed</td><td>${esc((g.required || []).join(", ") || "none (ask or answer)")}</td></tr>
      <tr><td>Tools called</td><td>${esc((sc.tools || []).join(", ") || "none")} ${tick(sc.tool_ok)}</td></tr>
      <tr><td>Arguments right</td><td>${sc.args && sc.args.length ? sc.args.filter(Boolean).length + " of " + sc.args.length + " calls" : "not scored"}</td></tr>
      <tr><td>Numbers traceable</td><td>${nums.length ? (nums.length - bad.length) + " of " + nums.length : "no numbers"}${bad.length ? ' · <b class="bad">untraceable: ' + esc(bad.join(", ")) + "</b>" : ""}</td></tr>
      <tr><td>Tool call written as text</td><td>${sc.text_tool_call ? '<b class="bad">yes</b>' : "no"}</td></tr>
      <tr><td>Model seconds</td><td>${sc.seconds}</td></tr></tbody></table>`;
  }
  function c1stop() { if (c1.timer) { clearInterval(c1.timer); c1.timer = null; $("c1-play").textContent = "Play"; } }
  function c1load() { c1stop(); buildEvents(); c1render(); }
  function c1init() {
    const d = D(); if (!d.convs || !$("c1-conv")) return;
    d.convs.forEach((c, i) => opt($("c1-conv"), i, `${c.id} · ${c.note} (${c.turns.length} turn${c.turns.length > 1 ? "s" : ""})`));
    SYSTEMS.forEach(s => opt($("c1-sys"), s, s));
    $("c1-conv").addEventListener("change", c1load); $("c1-sys").addEventListener("change", c1load);
    $("c1-next").addEventListener("click", () => { c1stop(); c1.pos = Math.min(c1.events.length, c1.pos + 1); c1render(); });
    $("c1-prev").addEventListener("click", () => { c1stop(); c1.pos = Math.max(0, c1.pos - 1); c1render(); });
    $("c1-all").addEventListener("click", () => { c1stop(); c1.pos = c1.events.length; c1render(); });
    $("c1-reset").addEventListener("click", () => { c1stop(); c1.pos = 0; c1render(); });
    $("c1-play").addEventListener("click", () => {
      if (c1.timer) { c1stop(); return; }
      if (c1.pos >= c1.events.length) c1.pos = 0;
      $("c1-play").textContent = "Pause";
      c1.timer = setInterval(() => { if (c1.pos >= c1.events.length) { c1stop(); return; } c1.pos++; c1render(); }, 1500);
    });
    c1load();
  }
  window.s3ShowConversation = function (convId, sys) {
    const d = D(), i = d.convs.findIndex(c => c.id === convId);
    if (i < 0) return;
    $("c1-conv").value = i; $("c1-sys").value = sys; c1load(); c1.pos = c1.events.length; c1render();
    $("c-replay").scrollIntoView({ behavior: "smooth" });
  };

  // ---------------------------------------------------------------- C2 scoreboard and failures
  function c2init() {
    const d = D(); if (!d.board || !$("c2a")) return;
    const metrics = ["tool selection %", "arguments %", "decision %", "number fidelity %", "escalation recall %", "said escalated %"];
    Plotly.newPlot("c2a", SYSTEMS.map(s => {
      const row = d.board.find(r => r.system === s);
      return { x: metrics.map(m => m.replace(" %", "")), y: metrics.map(m => row[m]), type: "bar", name: s, marker: { color: SYS_COL[s] },
        text: metrics.map(m => row[m] == null ? "" : Math.round(row[m])), textposition: "outside", hovertemplate: s + "<br>%{x}: %{y:.1f} %<extra></extra>" };
    }), Object.assign({}, BASE, { barmode: "group", height: 380, title: { text: `Six measures on ${d.k.n_turns} farmer turns (${d.k.n_convs} synthetic conversations)`, font: { size: 13 } },
      yaxis: { range: [0, 112], title: "%" }, legend: { orientation: "h", y: -0.18 }, margin: { l: 55, r: 20, t: 40, b: 80 } }), CFG);
    const kinds = d.bykind.map(r => r.kind);
    Plotly.newPlot("c2b", SYSTEMS.map(s => ({ x: kinds, y: d.bykind.map(r => r[s]), type: "bar", name: s, marker: { color: SYS_COL[s] },
      hovertemplate: s + "<br>%{x}: %{y:.0f} % decisions right<extra></extra>" })),
      Object.assign({}, BASE, { barmode: "group", height: 330, title: { text: "Decision agreement by kind of request", font: { size: 13 } },
        yaxis: { range: [0, 105], title: "% right" }, legend: { orientation: "h", y: -0.22 }, margin: { l: 55, r: 20, t: 40, b: 80 } }), CFG);
    const head = ["system", "tool selection %", "arguments %", "decision %", "no DECISION line %", "number fidelity %", "escalation recall %", "said escalated %", "false escalation %", "seconds per turn"];
    $("c2-board").innerHTML = `<table class="plain wide"><thead><tr>${head.map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>`
      + d.board.map(r => `<tr>${head.map(h => `<td>${typeof r[h] === "number" ? (h === "seconds per turn" ? r[h].toFixed(2) : r[h].toFixed(0)) : esc(r[h])}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
    SYSTEMS.forEach(s => opt($("c2-sys"), s, s));
    $("c2-sys").addEventListener("change", c2table);
    c2table();
  }
  function c2table() {
    const d = D(), s = $("c2-sys").value, rows = d.fails.filter(r => r.system === s);
    $("c2-count").textContent = `${rows.length} of ${d.k.n_turns} turns with a problem`;
    $("c2-fails").innerHTML = `<table class="plain wide fails"><thead><tr><th>Turn</th><th>Kind</th><th>Gold</th><th>What went wrong</th><th></th></tr></thead><tbody>`
      + rows.map(r => `<tr><td class="nowrap">${r.conv} · ${r.turn}</td><td>${esc(r.kind)}</td><td class="nowrap">${esc(r.gold)}</td><td>${esc(r.problem)}</td>`
        + `<td><button type="button" class="btn ghost mini" data-conv="${r.conv}">replay</button></td></tr>`).join("") + "</tbody></table>";
    $("c2-fails").querySelectorAll("button[data-conv]").forEach(b => b.addEventListener("click", () => window.s3ShowConversation(b.dataset.conv, s)));
  }

  // ---------------------------------------------------------------- C3 season backtest
  const POL = [["agent+forecast", C.teal], ["agent (no forecast)", C.purple], ["calendar", C.rust], ["rainfed", C.grey]];
  function c3init() {
    const d = D(); if (!d.daily || !$("c3a")) return;
    Object.keys(d.spray.p).forEach(p => opt($("c3-place"), p, p));
    ["late, sown 20 Aug", "main kharif, sown 20 Jun"].forEach(s => opt($("c3-sow"), s, s));
    ["c3-place", "c3-sow"].forEach(id => $(id).addEventListener("change", c3));
    c3();
  }
  function c3() {
    const d = D(), place = $("c3-place").value, sow = $("c3-sow").value;
    const tr = [];
    const first = d.daily[`${sow} | ${place} | rainfed`];
    tr.push({ x: first.date, y: first.rain, type: "bar", name: "rain (mm)", marker: { color: C.blue, opacity: 0.35 }, yaxis: "y2", hovertemplate: "%{x}: %{y} mm rain<extra></extra>" });
    POL.forEach(([p, col]) => {
      const s = d.daily[`${sow} | ${place} | ${p}`];
      tr.push({ x: s.date, y: s.Dr, mode: "lines", name: "depletion: " + p, line: { color: col, width: p === "agent (no forecast)" ? 1.2 : 2, dash: p === "agent (no forecast)" ? "dot" : "solid" },
        hovertemplate: p + "<br>%{x}: depletion %{y} mm<extra></extra>" });
      const ix = s.irr.map((v, i) => v > 0 ? i : -1).filter(i => i >= 0);
      if (ix.length && p !== "agent (no forecast)") tr.push({ x: ix.map(i => s.date[i]), y: ix.map(() => -6), mode: "markers", name: "irrigation: " + p, marker: { symbol: "triangle-up", size: 10, color: col },
        text: ix.map(i => s.irr[i] + " mm"), hovertemplate: p + " irrigates %{text} on %{x}<extra></extra>" });
    });
    tr.push({ x: first.date, y: first.RAW, mode: "lines", name: "stress threshold RAW", line: { color: C.red, dash: "dash", width: 1.3 } });
    Plotly.react("c3a", tr, Object.assign({}, BASE, { height: 420, title: { text: `${place}, ${sow}, red sandy loam: root-zone depletion (higher = drier)`, font: { size: 13 } },
      yaxis: { title: "depletion (mm)", rangemode: "tozero" }, yaxis2: { title: "rain (mm/day)", overlaying: "y", side: "right", showgrid: false, rangemode: "tozero" },
      legend: { orientation: "h", y: -0.2, font: { size: 10 } }, margin: { l: 60, r: 60, t: 40, b: 110 } }), CFG);
    const rows = d.irr.filter(r => r.place === place && r.sowing === sow);
    $("c3-irr").innerHTML = `<table class="plain wide"><thead><tr><th>Policy</th><th>Irrigations</th><th>Water applied (mm)</th><th>Stress days</th><th>Drainage (mm)</th><th>Rain (mm)</th></tr></thead><tbody>`
      + rows.map(r => `<tr><td>${esc(r.policy)}</td><td>${r.irrigations}</td><td>${r.water_mm}</td><td>${r.stress_days}</td><td>${r.drainage_mm}</td><td>${r.rain_mm}</td></tr>`).join("") + "</tbody></table>";
    const sp = d.spray, ps = sp.p[place], pols = sp.policies[place], names = Object.keys(pols), cols = [C.teal, C.rust, C.grey, C.navy];
    const t2 = [{ x: sp.days, y: ps, mode: "lines+markers", name: "weekly P(blight), weather only", line: { color: C.navy, width: 2 }, hovertemplate: "day %{x}: p = %{y:.3f}<extra></extra>" },
      { x: [sp.days[0], sp.days[sp.days.length - 1]], y: [sp.C / sp.L, sp.C / sp.L], mode: "lines", name: "C/L = " + (sp.C / sp.L).toFixed(2), line: { color: C.red, dash: "dash", width: 1.2 } }];
    names.forEach((n, j) => {
      const ix = pols[n].schedule.map((v, i) => v ? i : -1).filter(i => i >= 0);
      t2.push({ x: ix.map(i => sp.days[i]), y: ix.map(() => 1.08 + 0.07 * j), mode: "markers", name: `${n}: ${pols[n].sprays} sprays, ₹${pols[n].expected_cost_rs.toLocaleString("en-IN")}`,
        marker: { symbol: "diamond", size: 10, color: cols[j] }, hovertemplate: n + " sprays on day %{x}<extra></extra>" });
    });
    $("c3-spray").innerHTML = `<table class="plain wide"><thead><tr><th>Spray policy at ${esc(place)}</th><th>Sprays</th><th>Spray days (after sowing)</th><th>Expected cost per acre</th></tr></thead><tbody>`
      + names.map(n => `<tr><td>${esc(n)}</td><td>${pols[n].sprays}</td><td>${pols[n].schedule.map((v, i) => v ? sp.days[i] : null).filter(x => x !== null).join(", ") || "none"}</td>`
        + `<td>₹${pols[n].expected_cost_rs.toLocaleString("en-IN")}</td></tr>`).join("") + "</tbody></table>";
    Plotly.react("c3b", t2, Object.assign({}, BASE, { height: 400, title: { text: `${place}: weekly spray decisions (days after sowing 20 Jun) and expected cost per acre`, font: { size: 13 } },
      xaxis: { title: "days after sowing" }, yaxis: { title: "P(blight)", range: [-0.02, 1.4] }, legend: { orientation: "h", y: -0.22, font: { size: 10 } }, margin: { l: 60, r: 20, t: 40, b: 110 } }), CFG);
  }

  // ---------------------------------------------------------------- C4 value of information
  function voi(p, Cc, L, sens, spec) {
    const now = Math.min(Cc, p * L), pyes = sens * p + (1 - spec) * (1 - p);
    const py = sens * p / pyes, pn = (1 - sens) * p / (1 - pyes);
    const after = pyes * Math.min(Cc, py * L) + (1 - pyes) * Math.min(Cc, pn * L);
    return { now, after, evsi: now - after, evpi: now - p * Math.min(Cc, L), py, pn, pyes };
  }
  function c4() {
    const p = +$("c4-p").value, Cc = +$("c4-C").value, L = +$("c4-L").value, sens = +$("c4-sens").value, spec = +$("c4-spec").value;
    ["p", "C", "L", "sens", "spec"].forEach(k => { $("c4-" + k + "-v").textContent = (k === "C" || k === "L") ? "₹" + (+$("c4-" + k).value).toLocaleString("en-IN") : (+$("c4-" + k).value).toFixed(2); });
    const v = voi(p, Cc, L, sens, spec);
    const grid = Array.from({ length: 199 }, (_, i) => (i + 1) / 200);
    Plotly.react("c4a", [
      { x: grid, y: grid.map(q => voi(q, Cc, L, sens, spec).evsi), mode: "lines", name: "EVSI: ask the question", line: { color: C.teal, width: 2.5 } },
      { x: grid, y: grid.map(q => voi(q, Cc, L, sens, spec).evpi), mode: "lines", name: "EVPI: perfect information", line: { color: C.grey, dash: "dash" } },
      { x: [p], y: [v.evsi], mode: "markers", name: "your p", marker: { color: C.navy, size: 11 } }],
      Object.assign({}, BASE, { height: 340, title: { text: "Value of asking before deciding (₹ per acre)", font: { size: 13 } }, xaxis: { title: "probability of blight before asking" },
        yaxis: { title: "₹ per acre", rangemode: "tozero" }, legend: { orientation: "h", y: -0.25 }, margin: { l: 60, r: 20, t: 40, b: 90 },
        shapes: [{ type: "line", x0: Cc / L, x1: Cc / L, yref: "paper", y0: 0, y1: 1, line: { color: C.red, dash: "dot", width: 1 } }] }), CFG);
    const dec = q => q * L > Cc ? "SPRAY" : "DO NOT SPRAY";
    $("c4-out").innerHTML = `Now: p = ${p.toFixed(2)} → <b>${dec(p)}</b>, expected cost ₹${Math.round(v.now).toLocaleString("en-IN")}. `
      + `The farmer says "yes" with probability ${v.pyes.toFixed(2)} (then p = ${v.py.toFixed(2)} → ${dec(v.py)}) or "no" (p = ${v.pn.toFixed(2)} → ${dec(v.pn)}). `
      + `Expected cost after asking ₹${Math.round(v.after).toLocaleString("en-IN")}: the question is worth <b>₹${Math.round(v.evsi).toLocaleString("en-IN")}</b> `
      + `(perfect information: ₹${Math.round(v.evpi).toLocaleString("en-IN")}). ${dec(v.py) === dec(v.pn) ? "Both answers lead to the same decision, so asking cannot help." : "The answer changes the decision: worth asking."}`;
  }
  function c4init() {
    if (!$("c4a")) return;
    ["c4-p", "c4-C", "c4-L", "c4-sens", "c4-spec"].forEach(id => $(id).addEventListener("input", c4));
    c4();
  }

  window.PAGE_SELFTEST = function () {
    const f = [], d = D();
    if (!d.runs || !d.runs["qwen3:8b"]) f.push("no recorded runs in S3_DATA");
    if (!d.convs || d.convs.length !== 36) f.push("conversations missing");
    if (!c1.events.length) f.push("replay explorer has no events");
    else { const p0 = c1.pos; $("c1-next").click(); if (c1.pos !== p0 + 1) f.push("Next does not step"); $("c1-reset").click(); }
    if ($("c2-fails") && !$("c2-fails").querySelector("tr")) f.push("failure table empty");
    return f;
  };

  function init() { c1init(); c2init(); c3init(); c4init(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
