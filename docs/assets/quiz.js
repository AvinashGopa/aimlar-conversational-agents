/* Quiz engine for the AIMLAR conversational agents and decision support course (Avyagraha).
   Data: window.QUIZ = {sets: {s1: {title, questions:[{q, options[4], answer, explain, level}]}, s2: {...}}}
   Modes: one per set id, or all. Instant feedback, score bar, results summary, print, answer key, local progress. */
(function () {
  "use strict";
  const LETTERS = ["A", "B", "C", "D", "E"];
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem("aimlar-agents-quiz-" + k)) ?? d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem("aimlar-agents-quiz-" + k, JSON.stringify(v)); } catch (e) { /* private mode */ } },
  };
  let mode = "s1", order = [], answers = {}, shuffled = false, keyShown = false;

  function rng(seed) {                       // small deterministic PRNG so a shuffled order survives a reload
    let s = seed >>> 0;
    return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function shuffle(arr, r) { const a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }

  function questionsFor(m) {
    const sets = window.QUIZ.sets, out = [];
    const ids = m === "all" ? Object.keys(sets) : [m];
    ids.forEach(sid => sets[sid].questions.forEach((q, i) => out.push(Object.assign({ id: `${sid}-${i}`, set: sid, setTitle: sets[sid].title }, q))));
    return out;
  }

  function build() {
    const all = questionsFor(mode);
    const st = store.get("state-" + mode, null);
    shuffled = st ? st.shuffled : false;
    answers = st ? st.answers : {};
    const seed = st ? st.seed : Math.floor(Math.random() * 1e9);
    const r = rng(seed);
    order = shuffled ? shuffle(all, r) : all;
    order = order.map(q => {
      const idx = q.options.map((_, i) => i);
      const perm = shuffled ? shuffle(idx, r) : idx;
      return Object.assign({}, q, { perm });
    });
    store.set("state-" + mode, { shuffled, answers, seed });
    document.getElementById("qz-shuffle").checked = shuffled;
    render();
  }

  function save() { const st = store.get("state-" + mode, {}); st.answers = answers; st.shuffled = shuffled; store.set("state-" + mode, st); }

  function render() {
    const list = document.getElementById("qz-list");
    list.innerHTML = "";
    let lastSet = null;
    order.forEach((q, n) => {
      if (mode === "all" && q.set !== lastSet) {
        const h = document.createElement("h2"); h.className = "qz-set"; h.textContent = q.setTitle; list.appendChild(h); lastSet = q.set;
      }
      const card = document.createElement("div");
      card.className = "qz-card"; card.id = "q-" + q.id;
      const lvl = q.level === "practical" ? '<span class="qz-lvl prac">From the practical</span>' : '<span class="qz-lvl">Concept</span>';
      card.innerHTML = `<div class="qz-head"><span class="qz-no">Q${n + 1}</span>${lvl}</div><div class="qz-q">${q.q}</div><div class="qz-opts"></div><div class="qz-exp" hidden></div>`;
      const box = card.querySelector(".qz-opts");
      q.perm.forEach((oi, pos) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "qz-opt"; b.dataset.oi = oi;
        b.innerHTML = `<span class="qz-letter">${LETTERS[pos]}</span><span>${q.options[oi]}</span>`;
        b.addEventListener("click", () => choose(q, oi, card));
        box.appendChild(b);
      });
      list.appendChild(card);
      if (answers[q.id] !== undefined) mark(q, answers[q.id], card);
      else if (keyShown) showKey(q, card);
    });
    score();
  }

  function choose(q, oi, card) {
    if (answers[q.id] !== undefined) return;
    answers[q.id] = oi; save(); mark(q, oi, card); score();
  }

  function mark(q, oi, card) {
    card.querySelectorAll(".qz-opt").forEach(b => {
      b.disabled = true;
      const k = +b.dataset.oi;
      if (k === q.answer) b.classList.add("right");
      else if (k === oi) b.classList.add("wrong");
    });
    const ok = oi === q.answer;
    card.classList.add(ok ? "ok" : "bad");
    const e = card.querySelector(".qz-exp");
    e.hidden = false;
    e.innerHTML = `<b>${ok ? "✔ Correct." : "✘ Not quite."}</b> ${q.explain}`;
  }

  function showKey(q, card) {
    card.querySelectorAll(".qz-opt").forEach(b => { if (+b.dataset.oi === q.answer) b.classList.add("key"); });
    const e = card.querySelector(".qz-exp"); e.hidden = false; e.innerHTML = `<b>Answer key.</b> ${q.explain}`;
  }

  function score() {
    const n = order.length, done = order.filter(q => answers[q.id] !== undefined), right = done.filter(q => answers[q.id] === q.answer).length;
    document.getElementById("qz-progress").textContent = `${done.length} / ${n} answered`;
    document.getElementById("qz-score").textContent = `${right} correct` + (done.length ? ` (${Math.round(100 * right / done.length)} %)` : "");
    document.getElementById("qz-bar-fill").style.width = `${(100 * done.length / n).toFixed(1)}%`;
    if (done.length === n) results();
    else document.getElementById("qz-result").hidden = true;
  }

  function results() {
    const n = order.length, right = order.filter(q => answers[q.id] === q.answer).length, pct = Math.round(100 * right / n);
    const by = lvl => { const qs = order.filter(q => (q.level === "practical") === (lvl === "practical")); const r = qs.filter(q => answers[q.id] === q.answer).length; return qs.length ? `${r} / ${qs.length}` : "–"; };
    const sets = mode === "all" ? Object.keys(window.QUIZ.sets).map(sid => {
      const qs = order.filter(q => q.set === sid); const r = qs.filter(q => answers[q.id] === q.answer).length;
      return `<tr><td>${window.QUIZ.sets[sid].title}</td><td>${r} / ${qs.length}</td></tr>`; }).join("") : "";
    const msg = pct >= 85 ? "Excellent: you can explain these methods to others." : pct >= 65 ? "Good: revisit the questions you missed and the linked theory." : "Worth another look: go through the theory sections and flowcharts again, then retry.";
    const wrong = order.map((q, i) => [q, i]).filter(([q]) => answers[q.id] !== q.answer)
      .map(([q, i]) => `<a href="#q-${q.id}">Q${i + 1}</a>`).join(" · ");
    const name = (document.getElementById("qz-name").value || "").trim();
    const el = document.getElementById("qz-result");
    el.hidden = false;
    el.innerHTML = `<div class="qz-big">${right} / ${n} <small>${pct} %</small></div>
      ${name ? `<div class="qz-who">${name.replace(/[<>&]/g, "")}</div>` : ""}
      <p>${msg}</p>
      <table class="plain"><tbody><tr><td>Concept questions</td><td>${by("concept")}</td></tr><tr><td>Questions on the practical results</td><td>${by("practical")}</td></tr>${sets}</tbody></table>
      ${wrong ? `<p><b>Review:</b> ${wrong}</p>` : "<p><b>All correct.</b></p>"}
      <p class="qz-actions"><button class="btn" type="button" id="qz-print">Print / save as PDF</button>
      <button class="btn ghost" type="button" id="qz-retry">Try again</button></p>`;
    document.getElementById("qz-print").onclick = () => window.print();
    document.getElementById("qz-retry").onclick = reset;
  }

  function reset() { store.set("state-" + mode, null); keyShown = false; build(); window.scrollTo({ top: document.getElementById("quiz").offsetTop - 10, behavior: "smooth" }); }

  function setMode(m) {
    mode = m; keyShown = false;
    document.querySelectorAll(".qz-tab").forEach(t => t.classList.toggle("on", t.dataset.mode === m));
    store.set("mode", m);
    build();
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!window.QUIZ) return;
    const urlMode = new URLSearchParams(location.search).get("set");
    document.querySelectorAll(".qz-tab").forEach(t => t.addEventListener("click", () => setMode(t.dataset.mode)));
    document.getElementById("qz-shuffle").addEventListener("change", e => {
      const st = store.get("state-" + mode, {}) || {};
      store.set("state-" + mode, { shuffled: e.target.checked, answers: {}, seed: Math.floor(Math.random() * 1e9) }); build();
    });
    document.getElementById("qz-reset").addEventListener("click", reset);
    document.getElementById("qz-key").addEventListener("click", () => {
      keyShown = !keyShown; document.getElementById("qz-key").textContent = keyShown ? "Hide answer key" : "Trainer: show answer key"; render();
    });
    document.getElementById("qz-name").value = store.get("name", "");
    document.getElementById("qz-name").addEventListener("input", e => { store.set("name", e.target.value); if (!document.getElementById("qz-result").hidden) results(); });
    const okModes = Object.keys(window.QUIZ.sets).concat(["all"]); const saved = store.get("mode", "s1");
    setMode(okModes.includes(urlMode) ? urlMode : (okModes.includes(saved) ? saved : okModes[0]));
    window.QUIZ_SELFTEST = () => {                       // used by the page test
      const f = [];
      Object.entries(window.QUIZ.sets).forEach(([sid, s]) => s.questions.forEach((q, i) => {
        if (!Array.isArray(q.options) || q.options.length < 3) f.push(`${sid} Q${i + 1}: options`);
        if (!(q.answer >= 0 && q.answer < q.options.length)) f.push(`${sid} Q${i + 1}: answer index`);
        if (!q.explain) f.push(`${sid} Q${i + 1}: no explanation`);
      }));
      return f;
    };
  });
})();
