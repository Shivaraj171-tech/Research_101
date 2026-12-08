"use strict";

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, body) {
  const opts = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || r.statusText);
  return data;
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove("show"), 2200);
}

const todayISO = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
const daysUntil = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(todayISO() + "T00:00:00")) / 86400000);
const fmtDate = (iso) => new Date(iso + "T00:00:00").toLocaleDateString(undefined,
  { weekday: "short", day: "numeric", month: "short", year: "numeric" });
const debounce = (fn, ms = 600) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

// ------------------------------------------------------------------ dashboard
async function loadDashboard() {
  const d = await api("/api/dashboard");
  const r = d.reading || {};
  const total = (r["to-read"] || 0) + (r.reading || 0) + (r.done || 0);
  const next = d.deadlines.find((x) => !x.done && daysUntil(x.due) >= 0);
  $("#stats").innerHTML = [
    [`${d.streak}`, "day log streak"],
    [`${(d.week_minutes / 60).toFixed(1)} h`, "logged in last 7 days"],
    [`${r.done || 0} / ${total}`, `papers read (${r.reading || 0} in progress)`],
    next ? [`${daysUntil(next.due)} d`, esc(next.title)] : ["–", "no upcoming deadline"],
  ].map(([b, s]) => `<div class="stat"><b>${b}</b><span>${s}</span></div>`).join("");

  renderMilestones(d.github);
  renderDeadlines(d.deadlines);
  renderTheorems(d.theorems);
}

function renderMilestones(gh) {
  const list = $("#milestone-list");
  if (!gh) {
    $("#sync-info").textContent = "Not synced yet. Press Sync GitHub (needs GITHUB_TOKEN on the server for a private repo).";
    list.innerHTML = "";
    return;
  }
  $("#sync-info").textContent = `Last synced ${new Date(gh.synced).toLocaleString()}`;
  list.innerHTML = gh.milestones.map((m) => {
    const issues = gh.issues.filter((i) => i.milestone === m.number);
    const total = m.open + m.closed;
    const pct = total ? Math.round((100 * m.closed) / total) : 0;
    return `<details class="card ms"><summary>
        <div class="ms-title"><span>${esc(m.title)}</span><span class="muted">${m.closed}/${total}</span></div>
        <div class="bar"><i style="width:${pct}%"></i></div></summary>
        <ul class="issues">${issues.map((i) =>
          `<li class="${i.state}"><a href="${esc(i.url)}" target="_blank" rel="noopener">#${i.number}</a> ${esc(i.title)}</li>`).join("")}
        </ul></details>`;
  }).join("");
}

function renderDeadlines(items) {
  $("#deadline-list").innerHTML = items.map((x) => {
    const n = daysUntil(x.due);
    const cls = x.done ? "" : n < 0 ? "late" : n <= 30 ? "soon" : "ok";
    const label = x.done ? "done" : n < 0 ? `${-n} d ago` : n === 0 ? "today" : `${n} d`;
    return `<div class="card dl ${x.done ? "done" : ""}" data-id="${x.id}">
      <div><b>${esc(x.title)}</b><div class="muted">${fmtDate(x.due)}${x.note ? " · " + esc(x.note) : ""}</div></div>
      <div class="row"><span class="days ${cls}">${label}</span>
        <button class="small ghost" data-act="toggle">${x.done ? "Undo" : "Done"}</button>
        <button class="small ghost" data-act="del" aria-label="Delete">✕</button></div></div>`;
  }).join("");
  $("#deadline-list").onclick = async (e) => {
    const btn = e.target.closest("button"); if (!btn) return;
    const id = +btn.closest("[data-id]").dataset.id;
    const x = items.find((i) => i.id === id);
    if (btn.dataset.act === "del") {
      if (!confirm(`Delete "${x.title}"?`)) return;
      await api("/api/deadlines/delete", { id });
    } else {
      await api("/api/deadlines", { ...x, done: !x.done });
    }
    loadDashboard();
  };
}

function renderTheorems(items) {
  const statuses = ["open", "sketch", "checked", "proved"];
  $("#theorem-list").innerHTML = items.map((t) => `
    <div class="card thm" data-id="${t.id}">
      <b>${esc(t.name)}</b>
      <select>${statuses.map((s) => `<option ${s === t.status ? "selected" : ""}>${s}</option>`).join("")}</select>
      <textarea rows="2" placeholder="Note">${esc(t.note)}</textarea>
    </div>`).join("");
  document.querySelectorAll(".thm").forEach((el) => {
    const save = async () => {
      await api("/api/theorems", { id: +el.dataset.id, status: $("select", el).value, note: $("textarea", el).value });
      toast("Saved");
    };
    $("select", el).onchange = save;
    $("textarea", el).oninput = debounce(save);
  });
}

// ------------------------------------------------------------------ log
async function loadLog() {
  const items = await api("/api/log?limit=300");
  let html = "", lastDay = "";
  for (const e of items) {
    if (e.day !== lastDay) { html += `<div class="day-head">${fmtDate(e.day)}</div>`; lastDay = e.day; }
    html += `<div class="card entry" data-id="${e.id}"><div class="meta">
      ${e.tag ? `<span class="pill">${esc(e.tag)}</span>` : ""}
      ${e.minutes ? `<span>${e.minutes} min</span>` : ""}
      <button class="del" aria-label="Delete entry">✕</button></div><p>${esc(e.text)}</p></div>`;
  }
  $("#log-list").innerHTML = html || `<p class="muted">No entries yet.</p>`;
  $("#log-list").onclick = async (ev) => {
    const b = ev.target.closest(".del"); if (!b) return;
    if (!confirm("Delete this entry?")) return;
    await api("/api/log/delete", { id: +b.closest("[data-id]").dataset.id });
    loadLog(); loadDashboard();
  };
}

$("#log-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/log", { text: f.text.value, day: f.day.value, minutes: f.minutes.value, tag: f.tag.value });
  f.text.value = ""; f.minutes.value = ""; f.tag.value = "";
  toast("Logged");
  loadLog(); loadDashboard();
};

$("#deadline-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/deadlines", { title: f.title.value, due: f.due.value });
  f.reset();
  loadDashboard();
};

$("#sync").onclick = async () => {
  $("#sync").disabled = true;
  try { await api("/api/github/sync", {}); toast("Synced"); loadDashboard(); }
  catch (err) { toast(err.message); }
  finally { $("#sync").disabled = false; }
};

// ------------------------------------------------------------------ reading
let papers = [];
async function loadPapers() {
  papers = await api("/api/papers");
  const folders = [...new Set(papers.map((p) => p.folder))];
  const sel = $("#paper-folder");
  if (sel.options.length === 1) sel.insertAdjacentHTML("beforeend",
    folders.map((f) => `<option value="${esc(f)}">${esc(f.replace(/^\d+-/, "").replace(/-/g, " "))}</option>`).join(""));
  renderPapers();
}

function renderPapers() {
  const q = $("#paper-search").value.toLowerCase();
  const st = $("#paper-status").value, fo = $("#paper-folder").value;
  const shown = papers.filter((p) => (!st || p.status === st) && (!fo || p.folder === fo) &&
    (!q || `${p.title} ${p.authors} ${p.why} ${p.notes}`.toLowerCase().includes(q)));
  $("#reading-count").textContent = `${shown.length} of ${papers.length}`;
  $("#paper-list").innerHTML = shown.map((p) => `
    <div class="card paper ${p.status}" data-id="${p.id}">
      <div class="top"><h3>${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.title)}</a>` : esc(p.title)}</h3>
        <select>${["to-read", "reading", "done"].map((s) => `<option ${s === p.status ? "selected" : ""}>${s}</option>`).join("")}</select></div>
      <div class="sub">${esc(p.priority)} · ${esc(p.authors || "")} ${esc(p.year)} · ${esc(p.venue)}</div>
      <p class="why">${esc(p.why)}</p>
      <textarea rows="${p.notes ? 3 : 1}" placeholder="Your notes">${esc(p.notes)}</textarea>
    </div>`).join("");
}

$("#paper-list").addEventListener("change", async (e) => {
  if (e.target.tagName !== "SELECT") return;
  const id = +e.target.closest("[data-id]").dataset.id;
  await api("/api/papers/update", { id, status: e.target.value });
  papers.find((p) => p.id === id).status = e.target.value;
  e.target.closest(".paper").className = `card paper ${e.target.value}`;
  toast("Saved"); loadDashboard();
});
const saveNote = debounce(async (el) => {
  const id = +el.closest("[data-id]").dataset.id;
  await api("/api/papers/update", { id, notes: el.value });
  papers.find((p) => p.id === id).notes = el.value;
  toast("Note saved");
});
$("#paper-list").addEventListener("input", (e) => { if (e.target.tagName === "TEXTAREA") saveNote(e.target); });
["#paper-search", "#paper-status", "#paper-folder"].forEach((s) => $(s).addEventListener("input", renderPapers));

// ------------------------------------------------------------------ start
$("#log-form").day.value = todayISO();
Promise.all([loadDashboard(), loadLog(), loadPapers()]).catch((e) => toast(e.message));
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
