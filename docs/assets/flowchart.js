/* Interactive, step-through flowcharts (no library needed).
   Usage in HTML:  <div class="flow-widget" data-flow="random_forest"></div>
   Definitions:    window.AVIQ_FLOWS = { random_forest: {title, w, h, nodes, edges, steps} , ... }
     node: {id, x, y, w?, h?, label, sub?, kind: data|process|model|decision|output|ai|warn, detail: "html"}
     edge: {from, to, label?, dashed?, via?: [[x,y],...]}   (via = intermediate points for routing)
     step: {on: [node ids], text: "html"}                   (edges between two lit nodes light up)
   Click a box to read about it; ◀ ▶ step through; Play runs the walkthrough. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const KIND = {
    data: { fill: "#E8F1F8", stroke: "#1F5C8B" }, process: { fill: "#EEF5E4", stroke: "#5B8C1A" },
    model: { fill: "#0F1D26", stroke: "#0F1D26", text: "#fff" }, decision: { fill: "#FFF4D6", stroke: "#D4A017" },
    output: { fill: "#E7F4F1", stroke: "#1F7A6E" }, ai: { fill: "#F1ECF8", stroke: "#6A4C93" }, warn: { fill: "#FBE9E4", stroke: "#B03A2E" },
  };
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function wrap(text, maxChars) {
    const words = String(text).split(" "), lines = []; let cur = "";
    for (const w of words) { if ((cur + " " + w).trim().length > maxChars && cur) { lines.push(cur); cur = w; } else cur = (cur + " " + w).trim(); }
    if (cur) lines.push(cur); return lines;
  }
  function build(host, spec) {
    host.innerHTML = "";
    const W = spec.w || 900, H = spec.h || 360;
    const head = document.createElement("div"); head.className = "fw-head";
    head.innerHTML = `<span class="fw-title">${spec.title || ""}</span><span class="fw-hint">click a box · step through ▶</span>`;
    host.appendChild(head);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "fw-svg", role: "img", "aria-label": spec.title || "flowchart" });
    host.appendChild(svg);
    const defs = el("defs", {}, svg);
    const mk = (id, color) => { const m = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs); el("path", { d: "M0,0 L10,5 L0,10 z", fill: color }, m); };
    const uid = "fw" + Math.random().toString(36).slice(2, 8);
    mk(uid + "a", "#8a979e"); mk(uid + "b", "#C6E84B");
    const nodes = {}, edgeEls = [], gmap = {};
    spec.nodes.forEach(n0 => { const n = Object.assign({}, n0); n.w = n.w || 150; n.h = n.h || 54; nodes[n.id] = n; });
    const anchor = (n, tx, ty) => {            // point on the box border towards (tx, ty)
      const cx = n.x, cy = n.y, dx = tx - cx, dy = ty - cy, hw = n.w / 2, hh = n.h / 2;
      const s = Math.min(hw / Math.abs(dx || 1e-9), hh / Math.abs(dy || 1e-9));
      return [cx + dx * s, cy + dy * s];
    };
    const gE = el("g", {}, svg), gN = el("g", {}, svg);
    (spec.edges || []).forEach(e => {
      const a = nodes[e.from], b = nodes[e.to]; if (!a || !b) return;
      const pts = [[a.x, a.y], ...(e.via || []), [b.x, b.y]];
      const p0 = anchor(a, pts[1][0], pts[1][1]), pn = anchor(b, pts[pts.length - 2][0], pts[pts.length - 2][1]);
      const path = [p0, ...(e.via || []), pn].map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
      const g = el("g", { class: "fw-edge" }, gE);
      el("path", { d: path, fill: "none", stroke: "#8a979e", "stroke-width": 2, "stroke-dasharray": e.dashed ? "6 5" : "none", "marker-end": `url(#${uid}a)` }, g);
      if (e.label) {
        const mid = e.via && e.via.length ? e.via[Math.floor(e.via.length / 2)] : [(p0[0] + pn[0]) / 2, (p0[1] + pn[1]) / 2];
        const t = el("text", { x: mid[0], y: mid[1] - 6, "text-anchor": "middle", class: "fw-elabel" }, g); t.textContent = e.label;
      }
      edgeEls.push({ e, g });
    });
    Object.values(nodes).forEach(n => {
      const k = KIND[n.kind || "process"];
      const g = el("g", { class: "fw-node", tabindex: 0, "data-id": n.id }, gN);
      if (n.kind === "decision") {
        el("polygon", { points: `${n.x},${n.y - n.h / 2} ${n.x + n.w / 2},${n.y} ${n.x},${n.y + n.h / 2} ${n.x - n.w / 2},${n.y}`, fill: k.fill, stroke: k.stroke, "stroke-width": 2 }, g);
      } else if (n.kind === "data") {
        el("rect", { x: n.x - n.w / 2, y: n.y - n.h / 2, width: n.w, height: n.h, rx: 14, fill: k.fill, stroke: k.stroke, "stroke-width": 2 }, g);
      } else {
        el("rect", { x: n.x - n.w / 2, y: n.y - n.h / 2, width: n.w, height: n.h, rx: 7, fill: k.fill, stroke: k.stroke, "stroke-width": 2 }, g);
      }
      const lines = wrap(n.label, Math.max(10, Math.floor(n.w / 8.2)));
      const sub = n.sub ? wrap(n.sub, Math.max(12, Math.floor(n.w / 6.6))) : [];
      const total = lines.length * 15 + sub.length * 12.5;
      let y = n.y - total / 2 + 11;
      lines.forEach(l => { const t = el("text", { x: n.x, y, "text-anchor": "middle", class: "fw-label", fill: k.text || "#0F1D26" }, g); t.textContent = l; y += 15; });
      sub.forEach(l => { const t = el("text", { x: n.x, y: y - 1, "text-anchor": "middle", class: "fw-sub", fill: k.text ? "#cfd8dc" : "#5D6D75" }, g); t.textContent = l; y += 12.5; });
      g.addEventListener("click", () => select([n.id], `<b>${n.label}</b>${n.sub ? " · " + n.sub : ""}<br>${n.detail || ""}`, true));
      g.addEventListener("keydown", ev => { if (ev.key === "Enter") g.dispatchEvent(new Event("click")); });
      gmap[n.id] = g;
    });
    const panel = document.createElement("div"); panel.className = "fw-panel"; host.appendChild(panel);
    const bar = document.createElement("div"); bar.className = "fw-bar";
    bar.innerHTML = `<button type="button" data-a="prev">◀ Prev</button><button type="button" data-a="next">Next ▶</button>
      <button type="button" data-a="play">⏵ Play</button><button type="button" data-a="reset">Reset</button><span class="fw-count"></span>`;
    host.appendChild(bar);
    const steps = spec.steps || [];
    let cur = -1, timer = null;
    function select(ids, html, manual) {
      const lit = new Set(ids);
      spec.nodes.forEach(n => gmap[n.id].classList.toggle("lit", lit.has(n.id)));
      spec.nodes.forEach(n => gmap[n.id].classList.toggle("dim", lit.size > 0 && !lit.has(n.id)));
      edgeEls.forEach(({ e, g }) => {
        const on = lit.has(e.from) && lit.has(e.to);
        g.classList.toggle("lit", on);
        g.querySelector("path").setAttribute("marker-end", `url(#${uid}${on ? "b" : "a"})`);
      });
      panel.innerHTML = html || "";
      if (manual) { stop(); bar.querySelector(".fw-count").textContent = "box details"; }
    }
    function show(i) {
      if (!steps.length) return;
      cur = Math.max(0, Math.min(steps.length - 1, i));
      select(steps[cur].on, `<span class="fw-step">Step ${cur + 1}</span> ${steps[cur].text}`);
      bar.querySelector(".fw-count").textContent = `${cur + 1} / ${steps.length}`;
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; bar.querySelector('[data-a="play"]').textContent = "⏵ Play"; } }
    bar.addEventListener("click", ev => {
      const a = ev.target.dataset.a; if (!a) return;
      if (a === "next") { stop(); show(cur + 1); }
      else if (a === "prev") { stop(); show(cur - 1); }
      else if (a === "reset") { stop(); cur = -1; select([], spec.intro || "Press <b>Next ▶</b> or <b>Play</b> to walk through the steps, or click any box."); bar.querySelector(".fw-count").textContent = `0 / ${steps.length}`; }
      else if (a === "play") {
        if (timer) { stop(); return; }
        if (cur >= steps.length - 1) cur = -1;
        show(cur + 1); ev.target.textContent = "⏸ Pause";
        timer = setInterval(() => { if (cur >= steps.length - 1) { stop(); return; } show(cur + 1); }, spec.interval || 3200);
      }
    });
    select([], spec.intro || "Press <b>Next ▶</b> or <b>Play</b> to walk through the steps, or click any box.");
    bar.querySelector(".fw-count").textContent = `0 / ${steps.length}`;
  }
  function init() {
    const flows = window.AVIQ_FLOWS || {};
    document.querySelectorAll(".flow-widget").forEach(h => {
      const spec = flows[h.dataset.flow];
      if (spec) build(h, spec); else h.textContent = "flowchart '" + h.dataset.flow + "' not found";
    });
  }
  document.addEventListener("DOMContentLoaded", init);
  window.AviqFlow = { build, init };
})();
