"use strict";
// Research → Thesis, Experiments, Claims. Uses app.js globals: $, $$, api, esc, toast.
(function () {
  const STATUS_LABEL = { outline: "Outline", drafting: "Drafting", revising: "Revising", done: "Done",
    planned: "Planned", ready: "Ready", running: "Running", analysing: "Analysing", dropped: "Dropped" };
  const pct = (a, b) => Math.max(0, Math.min(100, Math.round(100 * a / Math.max(1, b))));
  const countWords = (t) => {
    t = (t || "").replace(/```[\s\S]*?```/g, " ").replace(/\$\$[\s\S]*?\$\$|\$[^$\n]*\$/g, " x ");
    return (t.match(/[A-Za-z0-9][\w'’-]*/g) || []).length;
  };

  // ============================================================ THESIS
  let thOpen = null, thTimer = null, thDirty = false;

  async function loadThesis() {
    if (thOpen) return openChapter(thOpen);
    const d = await api("/api/thesis");
    const max = Math.max(d.goal, ...d.days.map((x) => x.words), 1);
    $("#th-box").innerHTML = `
      <div class="th-top">
        <div class="card th-stat"><span class="muted">Thesis</span><b>${d.total.toLocaleString()}</b><span class="muted">of ${d.target.toLocaleString()} words</span>
          <div class="st-bar"><i style="width:${pct(d.total, d.target)}%"></i></div></div>
        <div class="card th-stat"><span class="muted">Today</span><b class="${d.today >= d.goal ? "ok" : ""}">${d.today}</b>
          <span class="muted">of <a href="#" id="th-goal">${d.goal} words</a>${d.today >= d.goal ? " ✓" : ""}</span>
          <div class="st-bar"><i style="width:${pct(d.today, d.goal)}%"></i></div></div>
        <div class="card th-stat"><span class="muted">Last 14 days</span>
          <div class="th-days" title="Words written per day">${d.days.map((x) => `<i style="height:${Math.max(4, pct(x.words, max))}%" title="${esc(x.day)}: ${x.words} words" class="${x.words >= d.goal ? "met" : ""}"></i>`).join("") || `<span class="muted">Nothing yet</span>`}</div></div>
      </div>
      <div class="card">
        <div class="section-head"><h2>Chapters</h2>
          <span class="row"><button class="small ghost" id="th-new">+ Chapter</button>
          <a class="btn ghost-link" href="/api/thesis/export?fmt=md" download>Markdown</a>
          <a class="btn ghost-link" href="/api/thesis/export?fmt=tex" download>LaTeX</a>
          <a class="btn ghost-link" href="/api/thesis/bib" download>refs.bib</a></span></div>
        <ol class="th-list">${d.chapters.map((c, i) => `
          <li data-ch="${c.id}"><span class="th-num">${i + 1}</span>
            <div class="th-main"><b>${esc(c.title)}</b>
              <div class="st-bar thin"><i style="width:${pct(c.words, c.target)}%"></i></div>
              <span class="muted">${c.words.toLocaleString()} / ${c.target.toLocaleString()} words · ${STATUS_LABEL[c.status]}</span></div>
            <span class="th-move"><button class="small ghost" data-mv="-1" aria-label="Move up">↑</button><button class="small ghost" data-mv="1" aria-label="Move down">↓</button></span>
          </li>`).join("")}</ol>
        <p class="muted small-note">Cite a paper with [@key] (the side panel inserts it). LaTeX export turns these into \\cite{key} and comes with refs.bib.</p>
      </div>`;
    $("#th-new").onclick = async () => {
      const t = prompt("Chapter title");
      if (t) { thOpen = (await api("/api/thesis/save", { title: t })).id; loadThesis(); }
    };
    $("#th-goal").onclick = async (e) => {
      e.preventDefault();
      const n = parseInt(prompt("Daily word goal", d.goal), 10);
      if (n > 0) { await api("/api/thesis/goal", { goal: n }); loadThesis(); }
    };
    $$("#th-box [data-ch]").forEach((li) => li.onclick = async (e) => {
      const mv = e.target.closest("[data-mv]");
      if (mv) { await api("/api/thesis/move", { id: +li.dataset.ch, d: +mv.dataset.mv }); return loadThesis(); }
      thOpen = +li.dataset.ch;
      loadThesis();
    });
  }

  async function openChapter(id) {
    const c = await api(`/api/thesis/chapter?id=${id}`);
    $("#th-box").innerHTML = `
      <div class="th-edit">
        <div class="th-pane">
          <div class="row th-bar">
            <button class="small ghost" id="th-back">‹ Chapters</button>
            <input id="th-title" value="${esc(c.title)}" aria-label="Chapter title">
            <select id="th-status">${["outline", "drafting", "revising", "done"].map((s) => `<option value="${s}" ${s === c.status ? "selected" : ""}>${STATUS_LABEL[s]}</option>`).join("")}</select>
            <button class="small ghost" id="th-preview">Preview</button>
          </div>
          <textarea id="th-body" spellcheck="true" placeholder="Write here. # Section, ## Subsection, **bold**, *italic*, $maths$, [@key] to cite.">${esc(c.body)}</textarea>
          <div class="md th-prev" id="th-prev" hidden></div>
          <div class="row th-foot"><span id="th-count">${c.words.toLocaleString()} words</span><span class="muted">target
            <input id="th-target" type="number" min="100" step="500" value="${c.target}"></span><span class="muted" id="th-saved">Saved</span>
            <button class="small ghost danger" id="th-del">Delete chapter</button></div>
        </div>
        <aside class="th-side card">
          <input id="th-q" type="search" placeholder="Find papers, highlights, notes…">
          <div id="th-hits"><p class="muted">Search your library to cite a paper or quote a highlight.</p></div>
          ${(c.takeaways || []).length ? `<h3>Your takeaways for this chapter</h3><ul class="th-claims th-takes">${c.takeaways.map((x) => `<li><b>${esc(x.title)}</b>${x.year ? ` (${x.year})` : ""}<br>${esc(x.text)}</li>`).join("")}</ul>` : ""}
          ${c.claims.length ? `<h3>Claims in this chapter</h3><ul class="th-claims">${c.claims.map((x) => `<li>${esc(x.text)}</li>`).join("")}</ul>` : ""}
          ${c.experiments.length ? `<h3>Experiments</h3><ul class="th-claims">${c.experiments.map((x) => `<li>${esc(x.code)} ${esc(x.title)} · ${STATUS_LABEL[x.status]}</li>`).join("")}</ul>` : ""}
        </aside>
      </div>`;
    const body = $("#th-body");
    const save = async () => {
      if (!thDirty) return;
      thDirty = false;
      $("#th-saved").textContent = "Saving…";
      try {
        await api("/api/thesis/save", { id, title: $("#th-title").value, body: body.value, status: $("#th-status").value, target: +$("#th-target").value || 1000 });
        $("#th-saved").textContent = "Saved";
      } catch (e) { thDirty = true; $("#th-saved").textContent = "Not saved: " + e.message; }
    };
    const dirty = () => {
      thDirty = true;
      $("#th-saved").textContent = "…";
      $("#th-count").textContent = `${countWords(body.value).toLocaleString()} words`;
      clearTimeout(thTimer);
      thTimer = setTimeout(save, 1500);
    };
    ["input", "change"].forEach((ev) => { body.addEventListener(ev, dirty); $("#th-title").addEventListener(ev, dirty); $("#th-status").addEventListener(ev, dirty); $("#th-target").addEventListener(ev, dirty); });
    body.addEventListener("blur", save);
    window.addEventListener("pagehide", save, { once: true });
    $("#th-back").onclick = async () => { await save(); thOpen = null; loadThesis(); };
    $("#th-preview").onclick = () => {
      const p = $("#th-prev"), on = p.hidden;
      p.hidden = !on; body.hidden = on;
      $("#th-preview").textContent = on ? "Write" : "Preview";
      if (on) p.innerHTML = window.md ? window.md.render(body.value) : esc(body.value);
    };
    $("#th-del").onclick = async () => {
      if (!confirm(`Delete the chapter "${c.title}" and its text?`)) return;
      await api("/api/writing/delete", { kind: "chapter", id });
      thOpen = null; loadThesis();
    };
    const insert = (txt) => {
      const s = body.selectionStart ?? body.value.length;
      body.value = body.value.slice(0, s) + txt + body.value.slice(body.selectionEnd ?? s);
      body.focus(); body.selectionStart = body.selectionEnd = s + txt.length;
      dirty();
    };
    let papers = null;
    let qt;
    $("#th-q").oninput = () => {
      clearTimeout(qt);
      qt = setTimeout(async () => {
        const q = $("#th-q").value.trim();
        if (q.length < 2) return;
        papers = papers || (await api("/api/papers/brief")).papers;
        const r = await api(`/api/search?q=${encodeURIComponent(q)}`);
        const key = (pid) => (papers.find((p) => p.id === pid) || {}).key;
        const ps = (r.papers || []).map((p) => `<li><b>${esc(p.title)}</b><span class="muted">${esc((p.authors || "").split(",")[0])} ${esc(p.year || "")}</span>
            <button class="small" data-ins="[@${esc(key(p.id))}]">Cite</button></li>`);
        const hs = (r.highlights || []).map((h) => `<li><q>${esc(h.text.slice(0, 220))}</q><span class="muted">${esc(h.title || "")}, p. ${h.page}</span>
            <button class="small ghost" data-ins="${esc(`> ${h.text.trim()}\n`)}">Quote</button></li>`);
        const ns = (r.notebook || []).map((n) => `<li>${esc(n.text.slice(0, 200))}<span class="muted">Notebook, ${esc(n.day)}</span>
            <button class="small ghost" data-ins="${esc(n.text)}">Insert</button></li>`);
        $("#th-hits").innerHTML = `<ul class="th-hits">${[...ps, ...hs, ...ns].join("") || "<li class='muted'>Nothing found.</li>"}</ul>`;
        $$("#th-hits [data-ins]").forEach((b) => b.onclick = () => insert(b.dataset.ins.startsWith("[@") ? b.dataset.ins : "\n" + b.dataset.ins + "\n"));
      }, 300);
    };
  }

  // ============================================================ EXPERIMENTS
  let exOpen = null;
  async function loadExperiments() {
    const d = await api("/api/experiments");
    const by = (s) => d.experiments.filter((e) => e.status === s);
    const card = (e) => `<button class="ex-card ${exOpen === e.id ? "on" : ""}" data-ex="${e.id}"><span class="ex-code">${esc(e.code || "")}</span>
      <b>${esc(e.title)}</b><span class="muted">${e.runs.length ? `${e.runs.length} run${e.runs.length > 1 ? "s" : ""}` : "no runs yet"}${e.due ? ` · due ${esc(e.due)}` : ""}</span></button>`;
    $("#ex-box").innerHTML = `
      <div class="section-head"><h2>Experiment plan</h2><button class="small" id="ex-new">+ Experiment</button></div>
      <div class="ex-board">${["planned", "ready", "running", "analysing", "done"].map((s) => `
        <div class="ex-col"><h3>${STATUS_LABEL[s]} <span class="muted">${by(s).length}</span></h3>${by(s).map(card).join("")}</div>`).join("")}</div>
      ${by("dropped").length ? `<p class="muted">Dropped: ${by("dropped").map((e) => `<a href="#" data-ex="${e.id}">${esc(e.code || e.title)}</a>`).join(", ")}</p>` : ""}
      <div id="ex-detail"></div>`;
    $("#ex-new").onclick = async () => {
      const t = prompt("What's the experiment called?");
      if (t) { exOpen = (await api("/api/experiments/save", { title: t })).id; loadExperiments(); }
    };
    $$("#ex-box [data-ex]").forEach((b) => b.onclick = (e) => { e.preventDefault(); exOpen = +b.dataset.ex; loadExperiments(); });
    const e = d.experiments.find((x) => x.id === exOpen);
    if (e) showExperiment(e, d);
  }

  function showExperiment(e, d) {
    const f = (k, label, rows = 3, ph = "") => `<label>${label}<textarea name="${k}" rows="${rows}" placeholder="${esc(ph)}">${esc(e[k])}</textarea></label>`;
    $("#ex-detail").innerHTML = `
      <form class="card ex-form" id="ex-form">
        <div class="row"><input name="code" value="${esc(e.code)}" placeholder="Code" class="ex-codein" aria-label="Code">
          <input name="title" value="${esc(e.title)}" required aria-label="Title">
          <select name="status">${d.statuses.map((s) => `<option value="${s}" ${s === e.status ? "selected" : ""}>${STATUS_LABEL[s]}</option>`).join("")}</select></div>
        <div class="grid2">
          ${f("question", "Question", 2, "What do you want to find out?")}
          ${f("hypothesis", "Hypothesis", 2, "What do you expect, and why?")}
          ${f("prediction", "Prediction (with numbers)", 3)}
          ${f("falsified", "It's wrong if…", 3)}
          ${f("design", "Design: conditions, repeats, setup", 5)}
          ${f("metrics", "Measures and analysis", 5)}
          ${f("needs", "Needs: equipment, data, approvals", 2)}
          ${f("result", "Result", 2, "Fill in when done")}
        </div>
        <div class="row"><label>Due <input type="date" name="due" value="${esc(e.due)}"></label>
          <label>Thesis chapter <select name="chapter_id"><option value="">None</option>${d.chapters.map((c) => `<option value="${c.id}" ${c.id === e.chapter_id ? "selected" : ""}>${esc(c.title)}</option>`).join("")}</select></label>
          <button type="submit">Save</button><span class="muted" id="ex-saved"></span>
          <button type="button" class="small ghost danger" id="ex-del">Delete</button></div>
      </form>
      <div class="card">
        <h2>Runs and notes</h2>
        <form class="row" id="ex-run"><input name="note" placeholder="What did you run, what happened? (also goes to the lab notebook)" required>
          <select name="outcome"><option value="">Outcome</option><option value="ok">Worked</option><option value="partial">Partly</option><option value="failed">Failed</option></select>
          <button type="submit">Add</button></form>
        <ul class="ex-runs">${e.runs.map((r) => `<li><span class="muted">${esc(r.day)}</span> ${esc(r.note)} ${r.outcome ? `<span class="chip ${r.outcome}">${{ ok: "worked", partial: "partly", failed: "failed" }[r.outcome]}</span>` : ""}</li>`).join("") || "<li class='muted'>No runs yet.</li>"}</ul>
        ${e.claims.length ? `<h3>Claims this tests</h3><ul>${e.claims.map((c) => `<li>${esc(c.text)}</li>`).join("")}</ul>` : ""}
      </div>`;
    $("#ex-form").onsubmit = async (ev) => {
      ev.preventDefault();
      const b = Object.fromEntries(new FormData(ev.target));
      await api("/api/experiments/save", { ...b, id: e.id });
      toast("Saved");
      loadExperiments();
    };
    $("#ex-run").onsubmit = async (ev) => {
      ev.preventDefault();
      await api("/api/experiments/run", { ...Object.fromEntries(new FormData(ev.target)), exp_id: e.id });
      loadExperiments();
    };
    $("#ex-del").onclick = async () => {
      if (!confirm(`Delete "${e.title}" and its runs?`)) return;
      await api("/api/writing/delete", { kind: "experiment", id: e.id });
      exOpen = null; loadExperiments();
    };
    $("#ex-detail").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ============================================================ CLAIMS
  let clOpen = null;
  async function loadClaims() {
    const d = await api("/api/claims");
    const tag = { ok: ["Backed", "ok"], thin: ["Thin evidence", "warn"], untested: ["No evidence yet", "bad"] };
    $("#cl-box").innerHTML = `
      <div class="section-head"><h2>Claim map</h2><button class="small" id="cl-new">+ Claim</button></div>
      <p class="muted">Each claim your thesis makes, with the papers that back it or push against it, and the experiment that tests it.
        A claim is marked thin until at least two papers support it or its experiment is done.</p>
      <div class="cl-list">${d.claims.map((c) => {
        const by = (s) => c.links.filter((l) => l.stance === s);
        return `<div class="card cl-card" data-cl="${c.id}">
          <div class="section-head"><b class="cl-text">${esc(c.text)}</b><span class="chip ${tag[c.evidence][1]}">${tag[c.evidence][0]}</span></div>
          <p class="muted">${c.exp_code ? `Tested by ${esc(c.exp_code)} (${STATUS_LABEL[c.exp_status] || ""})` : "No experiment linked"}${c.chapter ? ` · ${esc(c.chapter)}` : ""}</p>
          <div class="cl-cols">
            <div><h3>Supports <span class="muted">${by("supports").length}</span></h3>${by("supports").map((l) => link(c, l)).join("") || "<p class='muted'>—</p>"}</div>
            <div><h3>Challenges <span class="muted">${by("challenges").length}</span></h3>${by("challenges").map((l) => link(c, l)).join("") || "<p class='muted'>—</p>"}</div>
          </div>
          ${by("related").length ? `<p class="muted">Related: ${by("related").map((l) => esc(l.title)).join("; ")}</p>` : ""}
          <div class="row"><button class="small ghost" data-sug="${c.id}">Find papers in my library</button>
            <button class="small ghost" data-edit="${c.id}">Edit</button></div>
          <div class="cl-sug" id="cl-sug-${c.id}"></div>
        </div>`;
      }).join("")}</div>`;
    function link(c, l) {
      return `<div class="cl-paper"><span>${esc(l.title)} <span class="muted">${esc((l.authors || "").split(",")[0])} ${esc(l.year || "")}</span></span>
        <button class="small ghost" data-unlink="${c.id}:${l.paper_id}" aria-label="Remove link">✕</button></div>`;
    }
    $("#cl-new").onclick = async () => {
      const t = prompt("The claim, in one sentence");
      if (t) { await api("/api/claims/save", { text: t }); loadClaims(); }
    };
    $$("#cl-box [data-unlink]").forEach((b) => b.onclick = async () => {
      const [cid, pid] = b.dataset.unlink.split(":");
      await api("/api/claims/link", { claim_id: +cid, paper_id: +pid, stance: "none" });
      loadClaims();
    });
    $$("#cl-box [data-sug]").forEach((b) => b.onclick = async () => {
      const id = +b.dataset.sug, box = $(`#cl-sug-${id}`);
      box.innerHTML = `<p class="muted"><span class="spin"></span> Searching your papers…</p>`;
      const r = await api(`/api/claims/suggest?id=${id}`);
      box.innerHTML = r.papers.length ? r.papers.map((p) => `<div class="cl-hit"><b>${esc(p.title)}</b>
          <p class="muted">“${esc(p.text)}…”${p.page ? ` p. ${p.page}` : ""}</p>
          <div class="row"><button class="small" data-st="supports" data-p="${p.paper_id}">Supports</button>
            <button class="small ghost" data-st="challenges" data-p="${p.paper_id}">Challenges</button>
            <button class="small ghost" data-st="related" data-p="${p.paper_id}">Related</button></div></div>`).join("")
        : `<p class="muted">Nothing new found. Try wording the claim with the terms the papers use.</p>`;
      $$(`#cl-sug-${id} [data-st]`).forEach((s) => s.onclick = async () => {
        await api("/api/claims/link", { claim_id: id, paper_id: +s.dataset.p, stance: s.dataset.st });
        s.closest(".cl-hit").remove();
        toast(`Linked as ${s.dataset.st}`);
      });
      box.insertAdjacentHTML("beforeend", `<button class="small ghost" data-done>Done</button>`);
      box.querySelector("[data-done]").onclick = () => loadClaims();
    });
    $$("#cl-box [data-edit]").forEach((b) => b.onclick = () => {
      const c = d.claims.find((x) => x.id === +b.dataset.edit);
      const card = b.closest(".cl-card");
      card.innerHTML = `<form class="cl-editf"><textarea name="text" rows="2" required>${esc(c.text)}</textarea>
        <div class="row"><label>Experiment <select name="exp_id"><option value="">None</option>${d.experiments.map((e) => `<option value="${e.id}" ${e.id === c.exp_id ? "selected" : ""}>${esc(e.code)} ${esc(e.title)}</option>`).join("")}</select></label>
        <label>Chapter <select name="chapter_id"><option value="">None</option>${d.chapters.map((h) => `<option value="${h.id}" ${h.id === c.chapter_id ? "selected" : ""}>${esc(h.title)}</option>`).join("")}</select></label></div>
        <label>Notes<textarea name="note" rows="2">${esc(c.note)}</textarea></label>
        <div class="row"><button type="submit">Save</button><button type="button" class="ghost" data-cancel>Cancel</button>
          <button type="button" class="small ghost danger" data-del>Delete claim</button></div></form>`;
      const f = card.querySelector("form");
      f.onsubmit = async (ev) => { ev.preventDefault(); await api("/api/claims/save", { ...Object.fromEntries(new FormData(f)), id: c.id }); loadClaims(); };
      f.querySelector("[data-cancel]").onclick = () => loadClaims();
      f.querySelector("[data-del]").onclick = async () => {
        if (!confirm("Delete this claim and its paper links?")) return;
        await api("/api/writing/delete", { kind: "claim", id: c.id }); loadClaims();
      };
    });
  }

  window.loadThesis = loadThesis;
  window.loadExperiments = loadExperiments;
  window.loadClaims = loadClaims;
})();
