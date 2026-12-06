"use strict";
// Before the exam (people slices) and the results scan. Loaded after app.js.
(() => {
  const $ = (id) => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";
  const SUBJ = { phy: "Physics", chem: "Chemistry", math: "Maths" };
  const ROLE = { S: "Setters", T: "Translators", B: "Back-translators" };
  let slices = null;
  let scanData = null;

  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(SVG, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  };
  const txt = (parent, x, y, s, cls) => { const t = el("text", { x, y, class: cls }, parent); t.textContent = s; return t; };
  const clear = (svg) => [...svg.querySelectorAll("g, text, rect, line, circle, path")].forEach((n) => n.remove());

  // ---------- the 27 people ----------
  function drawPeople(r) {
    const svg = $("people");
    clear(svg);
    const hits = {};
    const named = new Set(r ? r.named : []);
    const cand = new Set();
    if (r) for (const v of Object.values(r.subjects)) {
      Object.assign(hits, v.hits);
      if (v.verdict === "AMBIGUOUS" || v.verdict === "WATCH") v.people.forEach((p) => cand.add(p));
    }
    const subjects = ["phy", "chem", "math"];
    subjects.forEach((s, si) => {
      const x0 = 20 + si * 210;
      txt(svg, x0 + 95, 22, SUBJ[s], "ptitle");
      ["S", "T", "B"].forEach((role, ri) => {
        const y = 40 + ri * 82;
        txt(svg, x0, y + 12, ROLE[role], "prole");
        for (let k = 1; k <= 3; k++) {
          const id = `${s}-${role}${k}`;
          const x = x0 + (k - 1) * 64;
          const h = hits[id] || 0;
          const cls = "person" + (named.has(id) ? " lit" : cand.has(id) ? " cand" : h ? " some" : "");
          const g = el("g", { class: cls }, svg);
          el("rect", { x, y: y + 20, width: 58, height: 44, rx: 3 }, g);
          txt(g, x + 29, y + 38, `${role}${k}`, "pid");
          txt(g, x + 29, y + 56, r ? String(h) : "", "phits");
        }
      });
    });
  }

  function verdictLines(r) {
    const per = Object.entries(r.subjects);
    switch (r.verdict) {
      case "NAMED": {
        const names = r.named_labels;
        const main = names.length === 1 ? `The leak came from ${names[0]}.` : `The leak came from ${names.slice(0, -1).join(", ")} and ${names.at(-1)}.`;
        const sub = per.map(([s, v]) => {
          const others = Object.entries(v.hits).filter(([p]) => !v.people.includes(p)).map(([, h]) => h);
          return `${SUBJ[s]}: ${v.matched} questions found, all in ${v.people.length > 1 ? "their" : "this person's"} slice; no one else holds more than ${Math.max(0, ...others)}.`;
        }).join(" ");
        return [main, sub, true];
      }
      case "AMBIGUOUS":
        return ["Too close to call between a few people.", per.map(([s, v]) => `${SUBJ[s]}: ${v.labels.join(", ")}.`).join(" ") + " All their slices are struck; more of the leak will tell them apart.", true];
      case "WATCH":
        return ["Too few questions to name anyone.", "One or two matches could be chance. They are struck from the draw, and the people who saw them are watched.", false];
      case "WIDER":
        return ["More than two insiders, or someone who saw a whole subject.", "No one or two slices explain this text. That subject's pool is struck and re-set.", true];
      default:
        return ["No pool question in this text.", "Nothing is struck. Reply to whoever sent it exactly as for a real leak, so sellers cannot use the report line to test their paper.", false];
    }
  }

  function render(r, truth) {
    const [main, sub, hot] = verdictLines(r);
    const vl = $("b-verdict-line");
    vl.className = "verdict-line" + (hot ? " named" : "");
    vl.querySelector(".verdict-main").textContent = main;
    vl.querySelector(".verdict-sub").textContent = sub;
    const tr = $("b-truth");
    if (truth && truth.people) {
      const want = truth.people[0] === "nobody" ? [] : truth.people;
      const ok = want.length === 0 ? (r.verdict === "NOT FOUND" || r.verdict === "WATCH")
        : [...want].sort().join() === [...r.named_labels].sort().join();
      tr.hidden = false;
      tr.textContent = `Simulated answer key: this text was built from ${want.length ? want.join(", ") : "nobody's slice (no leak)"}. Bulkhead's verdict ${ok ? "matches" : "does not match"}.`;
    } else tr.hidden = true;
    drawPeople(r);
    $("b-burned").textContent = String(r.burned);
    const leaked = Object.values(r.paper).reduce((a, p) => a + p.leaked_in_paper + p.seen_by_named_in_paper, 0);
    $("b-clean").textContent = r.short ? `${r.short} short` : String(leaked);
    $("b-steps").replaceChildren(...r.actions.map((a) => { const li = document.createElement("li"); li.textContent = a; return li; }));
    const body = $("b-ev-body");
    if (!r.matches.length) {
      const row = document.createElement("tr"), td = document.createElement("td");
      td.colSpan = 4; td.className = "empty"; td.textContent = "No question in this text matches the pool.";
      row.appendChild(td); body.replaceChildren(row);
    } else {
      const lab = Object.fromEntries((slices ? slices.people_list : []).map((p) => [p.id, p.id.split("-")[1]]));
      body.replaceChildren(...r.matches.map((m) => {
        const row = document.createElement("tr");
        const cell = (t, cls) => { const td = document.createElement("td"); td.textContent = t; if (cls) td.className = cls; row.appendChild(td); return td; };
        cell("Q" + m.line);
        const q = cell(`${m.bank_id}, ${SUBJ[m.subject] || m.subject}`);
        const ex = document.createElement("span"); ex.className = "excerpt"; ex.textContent = m.excerpt; q.appendChild(ex);
        cell(m.held_by.map((p) => lab[p] || p).join(" · "), m.held_by.some((p) => r.named.includes(p)) ? "held-own" : "");
        cell(m.score.toFixed(2));
        return row;
      }));
    }
    $("b-ev-note").textContent = `${r.matched} of ${r.questions_read} questions in the text match a pool question (similarity ${r.rule.tau.toFixed(2)} or more).`;
    $("b-commit").textContent = `Slice assignment fingerprint (SHA-256), published before anyone sees a question: ${r.commitment.slice(0, 16)}…${r.commitment.slice(-8)}`;
  }

  function clearTruth() { $("b-truth").hidden = true; }

  function setDesign(d) {
    slices = d.slices;
    if (!slices) return;
    const ov = Math.max(...Object.values(slices.max_pair_overlap));
    $("overlap").textContent = ov;
    $("pool").textContent = slices.pool_per_subject.chem;
    $("design-line").textContent =
      `Demo: a pool of ${d.bank} real JEE Advanced questions. ${slices.people} people (per subject 3 setters, 3 translators, ` +
      `3 back-translators) each see ${slices.slice_size.chem} of their subject's ${slices.pool_per_subject.chem}; ` +
      `the paper draws ${slices.paper_per_subject} per subject on the exam morning. After the exam: ${d.compartments} print lines at ${Object.keys(d.presses).length} presses.`;
    drawPeople(null);
  }

  // ---------- results scan ----------
  function drawHeat(demo) {
    const svg = $("heat");
    clear(svg);
    const ids = scanData.ids, n = scanData.cities;
    const x0 = 120, y0 = 30, cw = 25, ch = 17;
    for (let c = 0; c < n; c++) txt(svg, x0 + c * cw + cw / 2, y0 - 8, String(c + 1), "hcity");
    txt(svg, x0 - 6, y0 - 8, "City", "hlab");
    const named = {};
    (demo ? demo.named : []).forEach((m) => { named[m.slice] = m; });
    ids.forEach((id, i) => {
      const y = y0 + i * ch + Math.floor(i / 9) * 8;
      txt(svg, x0 - 8, y + ch * 0.7, scanData.people[i].replace("back-translator", "back-tr."), "hrow" + (named[id] ? " hot" : ""));
      for (let c = 0; c < n; c++) {
        const k = demo ? demo.grid[id][c] : 0;
        const size = demo ? demo.city_sizes[c] : 500;
        const level = Math.min(1, k / Math.max(1, size * 0.02));
        const r = el("rect", { x: x0 + c * cw + 1, y: y + 1, width: cw - 2, height: ch - 2, class: "cell" }, svg);
        r.style.setProperty("--a", (0.06 + 0.94 * level).toFixed(3));
        const ring = named[id] && (named[id].cities.includes(c + 1) || named[id].national);
        if (ring) r.classList.add("ring");
        if (k) { const t = txt(svg, x0 + c * cw + cw / 2, y + ch * 0.72, String(k), "hk" + (level > 0.5 ? " inv" : "")); t.setAttribute("pointer-events", "none"); }
      }
    });
  }

  function showDemo(demo, btn) {
    document.querySelectorAll("#samples-scan button").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    drawHeat(demo);
    const vl = $("s-verdict-line");
    if (demo.named.length) {
      const m = demo.named;
      vl.className = "verdict-line named";
      vl.querySelector(".verdict-main").textContent = `The results name ${m.map((x) => x.label).join(" and ")}.`;
      vl.querySelector(".verdict-sub").textContent = "In a computer-based exam held over several shifts, these questions are struck before the next shift's paper is drawn. " + m.map((x) =>
        `${x.label}: ${x.flagged} candidates flagged ${x.national ? "across the country" : "in City " + x.cities.join(", City ")}` +
        ` (chance alone would flag about ${x.expected_by_chance}); error rate below 1 in ${Math.round(1 / Math.max(x.p, 1e-300)).toLocaleString("en-IN").length > 12 ? "a billion" : Math.round(1 / x.p).toLocaleString("en-IN")}.`).join(" ");
    } else {
      vl.className = "verdict-line";
      vl.querySelector(".verdict-main").textContent = "No slice stands out. Nobody is named.";
      vl.querySelector(".verdict-sub").textContent = "Every cell is within what chance gives. The results stand.";
    }
    const t = demo.truth, tr = $("s-truth");
    tr.hidden = false;
    tr.textContent = t.insiders[0] === "nobody"
      ? "Simulated answer key: nobody leaked."
      : `Simulated answer key: ${t.insiders.join(" and ")} fed ${t.fed} candidates${t.cities.length ? " in City " + t.cities.join(" and City ") : " across the country"}. ` +
        `${demo.named.reduce((a, x) => a + x.fed_and_flagged, 0)} of them are on the flagged list.`;
  }

  async function showScan() {
    if (!scanData) {
      try { scanData = await (await fetch("/samples/scan-demo.json")).json(); }
      catch { $("s-verdict-line").querySelector(".verdict-main").textContent = "Could not load the simulated results."; return; }
      const box = $("samples-scan");
      box.replaceChildren(...scanData.demos.map((d) => {
        const b = document.createElement("button"); b.type = "button"; b.textContent = d.title;
        b.addEventListener("click", () => showDemo(d, b)); return b;
      }));
    }
    drawHeat(null);
    showDemo(scanData.demos[0], $("samples-scan").querySelector("button"));
  }

  window.BH_before = { render, clearTruth, setDesign, showScan };
})();
