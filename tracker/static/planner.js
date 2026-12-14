// Deadline plan (Research → Deadline plan), meeting summary (Research → Meetings), paper takeaways.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (iso) => new Date(iso + "T12:00").toLocaleDateString(undefined, { day: "numeric", month: "short" });

  // ---------------------------------------------------------------- deadline plan
  window.loadPlan = async function loadPlan() {
    const d = await api("/api/plan");
    const box = $("#pl-box");
    if (!d.plans.length) {
      box.innerHTML = `<div class="card"><h2>No open deadlines</h2><p class="muted">Add one on Today (Deadlines) and Lumen will split it into steps and spread them over the weeks left.</p></div>`;
      return;
    }
    box.innerHTML = `<p class="muted pl-intro">Each deadline is split into steps, spread over the weeks left so you finish ${3} days early.
      Tick a step when it's done; change the hours if a step is bigger or smaller. This week's step also shows in Today's plan.</p>` +
      d.plans.map((p) => {
        const weeks = [...new Set(p.steps.filter((s) => !s.done).map((s) => s.week))];
        const done = p.steps.filter((s) => s.done);
        return `<section class="card pl" data-dl="${p.id}">
          <div class="section-head"><h2>${esc(p.title)}</h2><span class="chip ${p.days_left < 14 ? "warn" : ""}">${p.days_left} days · ${fmt(p.due)}</span></div>
          <div class="pl-meta"><div class="bar"><i style="width:${p.pct}%"></i></div>
            <span>${p.pct}% done · ${p.hours_left} h left · about <b>${p.hours_per_week} h a week</b>${p.tight ? ` <span class="chip bad">tight: consider cutting scope</span>` : ""}</span></div>
          ${weeks.map((w) => `<div class="pl-week ${w === d.week ? "now" : ""}"><div class="pl-wk">${w === d.week ? "This week" : `Week of ${fmt(w)}`}</div>
            ${p.steps.filter((s) => !s.done && s.week === w).map(stepRow).join("")}</div>`).join("")}
          ${done.length ? `<details class="pl-done"><summary>${done.length} done</summary>${done.map(stepRow).join("")}</details>` : ""}
          <form class="row pl-add"><input name="title" placeholder="Add a step" required><input name="hours" type="number" min="0.5" step="0.5" value="4" aria-label="Hours"><button class="small" type="submit">Add</button></form>
        </section>`;
      }).join("");
    box.onchange = async (e) => {
      const row = e.target.closest("[data-step]");
      if (!row) return;
      const id = +row.dataset.step;
      if (e.target.type === "checkbox") await api("/api/plan/step", { id, done: e.target.checked });
      else if (e.target.name === "hours") await api("/api/plan/step", { id, hours: +e.target.value || 1 });
      else if (e.target.name === "title") await api("/api/plan/step", { id, title: e.target.value });
      loadPlan();
    };
    box.onclick = async (e) => {
      const del = e.target.closest("[data-del]");
      if (del && confirm("Remove this step?")) { await api("/api/plan/step", { id: +del.dataset.del, delete: true }); loadPlan(); }
    };
    box.onsubmit = async (e) => {
      e.preventDefault();
      const f = e.target, dl = +f.closest("[data-dl]").dataset.dl;
      await api("/api/plan/step", { deadline_id: dl, title: f.title.value, hours: +f.hours.value || 4 });
      loadPlan();
    };
  };
  function stepRow(s) {
    return `<div class="pl-step ${s.done ? "done" : ""}" data-step="${s.id}">
      <input type="checkbox" ${s.done ? "checked" : ""} aria-label="Done">
      <input name="title" value="${esc(s.title)}" aria-label="Step">
      <input name="hours" type="number" min="0.5" step="0.5" value="${s.hours}" aria-label="Hours"><span class="muted">h</span>
      <button class="small ghost" data-del="${s.id}" aria-label="Remove step">✕</button></div>`;
  }

  // ---------------------------------------------------------------- meeting summary
  document.addEventListener("click", async (e) => {
    if (e.target.id !== "mt-sum-go") return;
    const out = $("#mt-sum-out");
    e.target.disabled = true;
    try {
      const r = await api("/api/meeting/summary");
      out.hidden = false;
      out.innerHTML = `<div class="md mt-sum-prev">${window.md ? window.md.render(r.markdown) : `<pre>${esc(r.markdown)}</pre>`}</div>
        <div class="row"><button class="small" id="mt-sum-agenda">Use as the agenda of a new meeting</button>
          <button class="small ghost" id="mt-sum-copy">Copy text</button>
          <a class="btn ghost small ghost-link" download="progress-${r.since}.md" href="data:text/markdown;charset=utf-8,${encodeURIComponent(r.markdown)}">Download .md</a></div>`;
      $("#mt-sum-copy").onclick = async () => { try { await navigator.clipboard.writeText(r.markdown); toast("Copied"); } catch { toast("Copy isn't allowed here; use Download"); } };
      $("#mt-sum-agenda").onclick = () => {
        $("#mt-new").click();
        setTimeout(() => { const f = $("#mt-form"); if (f && f.agenda) { f.agenda.value = r.markdown; f.scrollIntoView({ behavior: "smooth" }); } }, 150);
      };
    } catch (er) { toast(er.message); }
    e.target.disabled = false;
  });

  // ---------------------------------------------------------------- takeaways
  window.askTakeaway = async function askTakeaway(paperId, title) {
    const [th, cl] = await Promise.all([api("/api/thesis").catch(() => ({ chapters: [] })), api("/api/claims").catch(() => ({ claims: [] }))]);
    const dlg = document.createElement("dialog");
    dlg.className = "sheet tk";
    dlg.innerHTML = `<form method="dialog" class="tk-form">
      <h2>Finished: ${esc(title)}</h2>
      <p class="muted">In 3 lines, in your own words: what did it show, and what does it mean for your thesis?</p>
      <textarea name="text" rows="4" required placeholder="1. It shows…&#10;2. The key idea is…&#10;3. For my thesis…"></textarea>
      <label>Goes with chapter <select name="chapter"><option value="">None</option>${(th.chapters || []).map((c) => `<option value="${c.id}">${esc(c.title)}</option>`).join("")}</select></label>
      ${(cl.claims || []).length ? `<p class="muted">Does it bear on a claim?</p><div class="tk-claims">${cl.claims.map((c) => `<label class="tk-claim"><span>${esc(c.text)}</span>
        <select data-claim="${c.id}"><option value="">No</option><option value="supports">Supports</option><option value="challenges">Challenges</option><option value="related">Related</option></select></label>`).join("")}</div>` : ""}
      <div class="row"><button type="submit" value="save">Save takeaway</button><button class="ghost" value="skip" formnovalidate>Skip</button></div></form>`;
    document.body.appendChild(dlg);
    dlg.showModal();
    dlg.addEventListener("close", async () => {
      if (dlg.returnValue === "save") {
        const f = $("form", dlg);
        const claims = [...dlg.querySelectorAll("[data-claim]")].filter((s) => s.value).map((s) => ({ id: +s.dataset.claim, stance: s.value }));
        try {
          await api("/api/takeaways", { paper_id: paperId, text: f.text.value, chapter_id: f.chapter.value || null, claims });
          toast("Takeaway saved" + (f.chapter.value ? " · shows beside that chapter" : ""));
        } catch (er) { toast(er.message); }
      }
      dlg.remove();
    });
  };
  // this file loads after app.js: if the plan tab is already open, fill it now
  const pb = document.getElementById("rsub-plan");
  if (pb && !pb.hidden) window.loadPlan().catch((e) => toast(e.message));
})();
