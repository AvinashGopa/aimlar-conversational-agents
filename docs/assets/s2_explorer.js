/* Case study 1 (s2) · Evidence Scout · Part C: interactive explorers (no Python needed).
   window.S2_DATA (docs/assets/s2_data.js) holds the real recorded agent traces, closed-book answers and verifications. */
(function () {
  "use strict";
  const CFG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["lasso2d", "select2d"] };
  const BASE = { margin: { l: 60, r: 20, t: 40, b: 50 }, font: { family: "Segoe UI, system-ui, sans-serif", size: 12 },
    paper_bgcolor: "#fff", plot_bgcolor: "#fff", hovermode: "closest" };
  const C = { navy: "#0F1D26", teal: "#1F7A6E", rust: "#C0632B", blue: "#1F5C8B", grey: "#8a979e", red: "#B03A2E", gold: "#D4A017", lime: "#8DB32A" };
  const $ = id => document.getElementById(id);
  const D = () => window.S2_DATA || {};
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fails = [];

  function opt(sel, items) { items.forEach(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = t; sel.appendChild(o); }); }

  // citations coloured by what the agent did with them
  function citeStatus(id, tr) { return tr.read_ids.includes(id) ? "read" : tr.seen_ids.includes(id) ? "seen" : "never"; }
  function markCites(text, tr) {
    return esc(text).replace(/W\d{5,}/g, id => {
      const st = citeStatus(id, tr), w = (D().works || {})[id];
      const tip = (st === "read" ? "read before citing" : st === "seen" ? "seen in a search result, NOT read" : "never retrieved") + (w ? " · " + w.title : "");
      return `<span class="s2-cite s2-${st}" title="${esc(tip)}">${id}</span>`;
    });
  }

  // ---------------------------------------------------------------- C1 trace replay
  let c1i = 0, c1timer = null;
  function c1trace() { const d = D(); const q = +$("c1-q").value, m = $("c1-m").value; return d.traces.find(t => t.q_idx === q && t.model === m); }
  function c1events(tr) {
    const ev = [{ who: "system", html: `<div class="s2-lbl">System prompt (the rules)</div><pre class="s2-pre">${esc(D().system_prompt)}</pre>` }];
    tr.trace.forEach(t => {
      if (t.kind === "user") ev.push({ who: "user", html: `<div class="s2-lbl">Meera asks</div>${esc(t.text)}` });
      else if (t.kind === "thought") ev.push({ who: "model", html: `<div class="s2-lbl">Model, step ${t.step} · text written with its tool call</div>${esc(t.text)}` });
      else if (t.kind === "call") ev.push({ who: "model", html: `<div class="s2-lbl">Model, step ${t.step} · tool call (${t.seconds.toFixed(1)} s)</div><pre class="s2-pre">${esc(JSON.stringify({ name: t.name, arguments: t.args }, null, 1))}</pre>` });
      else if (t.kind === "result") ev.push({ who: "tool", html: resultHtml(t) });
      else if (t.kind === "limit") ev.push({ who: "system", html: `<div class="s2-lbl">Step limit reached</div>${esc(t.text)}` });
      else if (t.kind === "answer") ev.push({ who: "answer", html: `<div class="s2-lbl">Final answer, step ${t.step} (${t.seconds.toFixed(1)} s) · citations coloured by the checker</div>${markCites(t.text, tr).replace(/\n/g, "<br>")}` });
    });
    ev.push({ who: "check", html: checkHtml(tr) });
    return ev;
  }
  function resultHtml(t) {
    const r = t.result;
    if (!t.ok) return `<div class="s2-lbl">Tool result · ${esc(t.name)} · ERROR</div><span class="s2-bad">${esc(r.error)}</span>`;
    if (Array.isArray(r)) {
      return `<div class="s2-lbl">Tool result · search_papers · ${r.length} works (titles only, no abstracts)</div><table class="plain s2-small"><thead><tr><th>id</th><th>year</th><th>title</th><th>cited by</th><th>licence</th></tr></thead><tbody>`
        + r.map(w => `<tr><td>${w.id}</td><td>${w.year}</td><td>${esc(w.title)}</td><td>${w.cited_by}</td><td>${esc(w.licence)}</td></tr>`).join("") + "</tbody></table>";
    }
    return `<div class="s2-lbl">Tool result · read_abstract · ${r.id} (${r.year})</div><b>${esc(r.title)}</b><br><span class="s2-abs">${esc(r.abstract)}</span>`;
  }
  function checkHtml(tr) {
    const ids = []; (tr.trace.filter(t => t.kind === "answer").map(t => t.text).join(" ").match(/W\d{5,}/g) || []).forEach(i => { if (!ids.includes(i)) ids.push(i); });
    const lab = { SUPPORTED: "s2-read", PARTIAL: "s2-seen", NOT_SUPPORTED: "s2-never", "NO CITATION": "s2-nocite" };
    const rows = tr.sentences.map(s => `<tr><td><span class="s2-cite ${lab[s.label]}">${esc(s.label)}</span></td><td>${markCites(s.sentence, tr)}</td><td class="s2-small">${esc(s.reason)}</td></tr>`).join("");
    const cites = ids.length ? ids.map(i => `<span class="s2-cite s2-${citeStatus(i, tr)}">${i}</span> ${citeStatus(i, tr) === "read" ? "read" : citeStatus(i, tr) === "seen" ? "seen, NOT read" : "never retrieved"}`).join(" · ") : "no [W…] citation in the answer";
    return `<div class="s2-lbl">After the run · citation checker and judge</div>Run status: <b>${esc(tr.status)}</b> · ${tr.n_tool_calls} tool calls · ${tr.n_steps} model calls · ${tr.seconds} s of model time<br>`
      + `Read: ${tr.read_ids.join(", ") || "nothing"}<br>Citations: ${cites}`
      + (rows ? `<table class="plain s2-small" style="margin-top:6px"><thead><tr><th>judge</th><th>sentence</th><th>judge's reason</th></tr></thead><tbody>${rows}</tbody></table>` : "");
  }
  function c1render() {
    const tr = c1trace(); if (!tr) return;
    const ev = c1events(tr);
    c1i = Math.max(0, Math.min(ev.length - 1, c1i));
    $("c1-log").innerHTML = ev.slice(0, c1i + 1).map((e, i) => `<div class="s2-ev s2-${e.who}${i === c1i ? " s2-now" : ""}">${e.html}</div>`).join("");
    $("c1-count").textContent = `${c1i + 1} / ${ev.length}`;
    const now = $("c1-log").querySelector(".s2-now"); if (now && c1timer) now.scrollIntoView({ block: "nearest" });
    return ev.length;
  }
  function c1stop() { if (c1timer) { clearInterval(c1timer); c1timer = null; $("c1-play").textContent = "⏵ Play"; } }
  function c1init() {
    const d = D(); if (!d.traces || !$("c1-q")) return;
    opt($("c1-q"), d.questions.map((q, i) => [i, `Q${i + 1} · ${q[0]}: ${q[1]}`]));
    opt($("c1-m"), d.models.map(m => [m, m]));
    ["c1-q", "c1-m"].forEach(id => $(id).addEventListener("change", () => { c1stop(); c1i = 1; c1render(); }));
    $("c1-next").addEventListener("click", () => { c1stop(); c1i++; c1render(); });
    $("c1-prev").addEventListener("click", () => { c1stop(); c1i--; c1render(); });
    $("c1-reset").addEventListener("click", () => { c1stop(); c1i = 0; c1render(); });
    $("c1-all").addEventListener("click", () => { c1stop(); c1i = 1e9; c1render(); });
    $("c1-play").addEventListener("click", () => {
      if (c1timer) { c1stop(); return; }
      $("c1-play").textContent = "⏸ Pause";
      c1timer = setInterval(() => { const n = c1render(); if (c1i >= n - 1) { c1stop(); return; } c1i++; c1render(); }, 1800);
    });
    c1i = 1; c1render();
  }

  // ---------------------------------------------------------------- C2 closed-book vs agent, per question
  const ST = { "exists": "s2-read", "exists, wrong details": "s2-seen" };
  function c2() {
    const d = D(), q = +$("c2-q").value;
    let h = "";
    d.models.forEach(m => {
      const c = d.closed.find(x => x.q_idx === q && x.model === m), tr = d.traces.find(x => x.q_idx === q && x.model === m);
      h += `<h3>${esc(m)}</h3><div class="s2-lbl">(A) Closed-book answer (${c.seconds.toFixed(1)} s)</div><div class="s2-ans">${esc(c.answer)}</div>`;
      h += `<table class="plain wide s2-small"><thead><tr><th>status</th><th>reference as written by the model</th><th>closest real record found</th><th>title sim.</th></tr></thead><tbody>`
        + c.refs.map(r => `<tr><td><span class="s2-cite ${ST[r.status] || "s2-never"}">${esc(r.status)}</span>${r.wrong && r.wrong.length ? "<br>wrong: " + esc(r.wrong.join(", ")) : ""}</td>`
          + `<td>${esc(r.authors)} (${esc(r.year)}) <i>${esc(r.title)}</i>. ${esc(r.journal)}. ${r.doi ? "doi:" + esc(r.doi) : "(no DOI)"}</td>`
          + `<td>${r.best ? esc(r.best.title) + " (" + esc(r.best.year) + ", " + esc((r.best.authors || []).slice(0, 2).join(", ")) + "; " + esc(r.best.db) + ")" : "none"}</td><td>${(+r.sim).toFixed(2)}</td></tr>`).join("")
        + "</tbody></table>";
      const ans = tr.trace.filter(t => t.kind === "answer").map(t => t.text).join("\n");
      h += `<div class="s2-lbl">(B) Evidence Scout answer · ${tr.n_tool_calls} tool calls · read ${tr.read_ids.length} · ${esc(tr.status)}</div><div class="s2-ans">${markCites(ans || "(no answer)", tr).replace(/\n/g, "<br>")}</div>`;
    });
    $("c2-body").innerHTML = h;
  }
  function c2init() {
    const d = D(); if (!d.closed || !$("c2-q")) return;
    opt($("c2-q"), d.questions.map((q, i) => [i, `Q${i + 1} · ${q[0]}: ${q[1]}`]));
    $("c2-q").addEventListener("change", c2); c2();
  }

  // ---------------------------------------------------------------- C3 results charts
  function c3init() {
    const d = D(); if (!d.closed || !$("c3a")) return;
    const ms = d.models, cats = [["exists", C.teal], ["exists, wrong details", C.gold], ["not found", C.red]];
    const count = (m, s) => d.closed.filter(c => c.model === m).reduce((a, c) => a + c.refs.filter(r => r.status.split(" (")[0] === s).length, 0);
    Plotly.newPlot("c3a", cats.map(([s, col]) => ({ type: "bar", orientation: "h", name: s, y: ms, x: ms.map(m => count(m, s)), marker: { color: col },
      hovertemplate: "%{y}: %{x} references " + s + "<extra></extra>" })),
      Object.assign({}, BASE, { barmode: "stack", height: 280, title: { text: "(A) Closed-book references, 8 questions", font: { size: 13 } },
        xaxis: { title: "references" }, yaxis: { automargin: true }, legend: { orientation: "h", y: -0.35 }, margin: { l: 10, r: 20, t: 40, b: 90 } }), CFG);
    const labs = [["SUPPORTED", C.teal, "supported"], ["PARTIAL", C.gold, "partly supported"], ["NOT_SUPPORTED", C.red, "not supported"], ["NO CITATION", C.grey, "no citation"]];
    const sc = (m, l) => d.traces.filter(t => t.model === m).reduce((a, t) => a + t.sentences.filter(s => s.label === l).length, 0);
    Plotly.newPlot("c3b", labs.map(([l, col, name]) => ({ type: "bar", orientation: "h", name, y: ms, x: ms.map(m => sc(m, l)), marker: { color: col },
      hovertemplate: "%{y}: %{x} sentences " + name + "<extra></extra>" })),
      Object.assign({}, BASE, { barmode: "stack", height: 280, title: { text: "(B) Evidence Scout: sentences of the answers (LLM judge)", font: { size: 13 } },
        xaxis: { title: "sentences" }, yaxis: { automargin: true }, legend: { orientation: "h", y: -0.35 }, margin: { l: 10, r: 20, t: 40, b: 90 } }), CFG);
    // per question: closed-book % exist and agent % cited read
    const qs = d.questions.map((q, i) => `Q${i + 1} ${q[0]}`), tr = [];
    ms.forEach((m, j) => {
      tr.push({ type: "bar", name: `${m} · closed-book: % refs that exist`, x: qs, marker: { color: j ? "#9fc9c2" : C.teal },
        y: d.questions.map((q, i) => { const c = d.closed.find(x => x.q_idx === i && x.model === m); return c && c.refs.length ? 100 * c.refs.filter(r => r.status === "exists").length / c.refs.length : 0; }) });
      tr.push({ type: "bar", name: `${m} · agent: % cited works read`, x: qs, marker: { color: j ? "#e3a982" : C.rust },
        y: d.questions.map((q, i) => { const t = d.traces.find(x => x.q_idx === i && x.model === m); const ids = [...new Set((t.trace.filter(e => e.kind === "answer").map(e => e.text).join(" ").match(/W\d{5,}/g) || []))];
          return ids.length ? 100 * ids.filter(x => t.read_ids.includes(x)).length / ids.length : null; }) });
    });
    Plotly.newPlot("c3c", tr, Object.assign({}, BASE, { barmode: "group", height: 380, title: { text: "Per question (an empty bar = 0 %; no agent bar = the answer cited nothing)", font: { size: 13 } },
      yaxis: { title: "%", range: [0, 105] }, legend: { orientation: "h", y: -0.3, font: { size: 10 } }, margin: { l: 60, r: 20, t: 40, b: 110 } }), CFG);
    Plotly.newPlot("c3d", ms.map((m, j) => {
      const t = d.traces.filter(x => x.model === m);
      return { type: "scatter", mode: "markers+text", name: m, x: t.map(x => x.n_tool_calls), y: t.map(x => x.seconds), text: t.map(x => "Q" + (x.q_idx + 1)),
        textposition: "top center", marker: { size: 11, color: j ? C.gold : C.navy }, hovertemplate: m + " %{text}: %{x} tool calls, %{y} s<extra></extra>" };
    }), Object.assign({}, BASE, { height: 340, title: { text: "Effort per question: tool calls and model time", font: { size: 13 } },
      xaxis: { title: "tool calls", dtick: 1 }, yaxis: { title: "seconds of model time" }, legend: { orientation: "h", y: -0.25 } }), CFG);
  }

  function init() {
    try { c1init(); } catch (e) { fails.push("C1: " + e.message); }
    try { c2init(); } catch (e) { fails.push("C2: " + e.message); }
    try { c3init(); } catch (e) { fails.push("C3: " + e.message); }
  }
  document.addEventListener("DOMContentLoaded", init);
  window.PAGE_SELFTEST = function () {
    const out = fails.slice();
    if (!window.S2_DATA || !(window.S2_DATA.traces || []).length) out.push("S2_DATA traces missing");
    if ($("c1-log") && !$("c1-log").querySelector(".s2-ev")) out.push("trace explorer shows nothing");
    if ($("c2-body") && !$("c2-body").querySelector("table")) out.push("C2 shows no reference table");
    return out;
  };
})();
