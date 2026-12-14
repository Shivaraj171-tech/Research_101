"use strict";
if (navigator.userAgent.includes("PhDOS")) document.documentElement.classList.add("phdos");

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nl2br = (s) => esc(s).replace(/\[img:(\/anki\/[\w.\-]+)\]/g, '<img class="card-img" src="$1" alt="">').replace(/\n/g, "<br>");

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
const topicName = (f) => String(f || "").replace(/^\d+-/, "").replace(/-/g, " ");
const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

// ------------------------------------------------------------------ navigation
const VIEWS = { today: "Today", calendar: "Calendar", library: "Library", learn: "Learn", research: "Research", system: "System" };
const loaded = {};
const OS = window.LumenOS || null;   // Android bridge (Lumen app only)
let routeArgs = {};
function show(route) {
  let [view, rest = ""] = String(route || "").split(/\/(.*)/s);
  const qi = view.indexOf("?");
  if (qi >= 0) { rest = view.slice(qi); view = view.slice(0, qi); }
  routeArgs = { sub: rest.split("?")[0], ...Object.fromEntries(new URLSearchParams(rest.split("?")[1] || "")) };
  if (!VIEWS[view]) view = "today";
  $$(".view").forEach((v) => (v.hidden = v.id !== `view-${view}`));
  $$("#tabs a").forEach((a) => a.classList.toggle("on", a.dataset.view === view));
  $("#view-title").textContent = VIEWS[view];
  document.body.dataset.view = view;
  const load = { today: loadToday, calendar: loadCalendar, library: loadLibrary, learn: loadLearn, research: loadResearch, system: loadSystem }[view];
  load().catch((e) => toast(e.message));
  loadOverview(view).catch(() => {});
  loaded[view] = true;
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", () => show(location.hash.slice(1)));

// reader dialog (docs, theorem pages, run output)
const reader = $("#reader");
$("#reader-close").onclick = () => reader.close();
async function openDoc(path, anchor) {
  const r = await fetch(`/repo/${path}`);
  if (!r.ok) return toast("Could not open " + path);
  reader.dataset.path = path;
  $("#reader-title").textContent = path.split("/").pop();
  $("#reader-body").innerHTML = md.render(await r.text(), path);
  reader.showModal();
  $("#reader-body").scrollTop = 0;
  if (anchor) {
    const h = $$("#reader-body h1, #reader-body h2, #reader-body h3").find((x) => x.textContent.trim() === anchor);
    if (h) h.scrollIntoView();
  }
}
$("#reader-body").addEventListener("click", (e) => {
  const a = e.target.closest("a[data-md='1']");
  if (!a) return;
  e.preventDefault();
  const [p, hash] = a.getAttribute("href").replace(/^\/repo\//, "").split("#");
  openDoc(p, hash && decodeURIComponent(hash));
});
$("#reader-slides").onclick = () => { const p = reader.dataset.path; if (p) { reader.close(); openDeckDoc(p); } };
function openText(title, html) {
  delete reader.dataset.path;
  $("#reader-title").textContent = title;
  $("#reader-body").innerHTML = html;
  reader.showModal();
}

// ================================================================== TODAY
async function loadToday() {
  const d = await api("/api/dashboard");
  const r = d.reading || {};
  const total = (r["to-read"] || 0) + (r.reading || 0) + (r.done || 0);
  const next = d.deadlines.find((x) => !x.done && daysUntil(x.due) >= 0);
  const L = d.learn;
  const hr = new Date().getHours();
  $("#home-date").textContent = new Date().toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
  $("#greet").innerHTML = `<b>${hr < 5 ? "Working late" : hr < 12 ? "Good morning" : hr < 17 ? "Good afternoon" : "Good evening"}</b>
    <span class="muted">${[next ? `${daysUntil(next.due)} days to ${esc(next.title)}` : "", L.due + L.new ? `${L.due + L.new} cards to review` : ""].filter(Boolean).join(" · ") || "Nothing urgent today"}</span>`;
  $("#week-sum").textContent = `${(d.week_minutes / 60).toFixed(1)} h · ${d.streak} day streak`;
  // the one next step: continue the last paper, else start the suggested one
  const c0 = (d.continue || [])[0];
  const np = d.next_paper;
  const heroDoc = c0 ? { doc: c0.doc, id: c0.paper_id, title: c0.title || c0.doc.split("/").pop().replace(/\.pdf$/i, "").replace(/^\d{4}_/, "").replace(/_/g, " "),
    sub: `Page ${c0.page}${c0.pages ? ` of ${c0.pages}` : ""}`, pct: c0.pages ? Math.round((100 * c0.page) / c0.pages) : 0, verb: "Continue reading" }
    : np && np.pdf ? { doc: np.pdf, id: np.id, title: np.title, sub: np.why || "Suggested next paper", pct: 0, verb: "Start reading" } : null;
  $("#hero").innerHTML = heroDoc ? `<div class="k">Your next step</div><b>${esc(heroDoc.title)}</b>
      <div class="m">${esc(heroDoc.sub)}</div><div class="bar"><i style="width:${heroDoc.pct}%"></i></div>
      <div class="row"><a class="btn" href="${readerUrl(heroDoc.doc, heroDoc.id)}">${heroDoc.verb}</a>
      <button class="ghost" id="hero-focus">Start ${focus.mins} min focus</button></div>`
    : `<div class="k">Your next step</div><b>Add a paper to start</b><div class="row"><a class="btn" href="#library/add">Add a paper</a></div>`;
  buildPlan(d, heroDoc).catch(() => {});
  loadDash(L).catch(() => {});
  loadAlerts().catch(() => {});
  $("#hero-focus")?.addEventListener("click", () => { $("#focus").scrollIntoView({ behavior: "smooth" }); $("#focus-go").click(); });
  $("#tiles").innerHTML = [
    ["ask", "✦", "Ask your papers", `${total} papers, offline`, "c-ask"],
    ["focus", "◷", "Focus", `${Math.round((d.daily?.at(-1)?.minutes) || 0)} min today`, "c-focus"],
    ["cards", "❏", "Review cards", L.due + L.new ? `${L.due + L.new} to study` : "All done today", "c-cards"],
    ["discover", "＋", "New on arXiv", "Papers on your topics", "c-new"],
  ].map(([k, ic, t, sub, c]) => `<button class="tile ${c}" data-tile="${k}"><span class="ic">${ic}</span><span><b>${t}</b><span class="muted">${sub}</span></span></button>`).join("");
  $("#stats").innerHTML = [
    [`${d.streak}`, "day streak"],
    [`${(d.week_minutes / 60).toFixed(1)} h`, "logged, last 7 days"],
    [`${L.due + L.new}`, "cards to study now"],
    [`${r.done || 0} / ${total}`, `papers read (${r.reading || 0} in progress)`],
    next ? [`${daysUntil(next.due)} d`, esc(next.title)] : ["–", "no upcoming deadline"],
  ].map(([b, s]) => `<div class="stat"><b>${b}</b><span>${s}</span></div>`).join("");

  const p = d.next_paper;
  const cont = (d.continue || []).map((c) => {
    const name = c.title || c.doc.split("/").pop().replace(/\.pdf$/i, "").replace(/^\d{4}_/, "").replace(/_/g, " ");
    const pct = c.pages ? Math.round((100 * c.page) / c.pages) : 0;
    return `<a class="card continue" href="${readerUrl(c.doc, c.paper_id)}">
      <b>${esc(name)}</b><span class="muted">Page ${c.page}${c.pages ? ` of ${c.pages}` : ""}${c.notes ? ` · ${c.notes} highlights` : ""}</span>
      <div class="bar"><i style="width:${pct}%"></i></div></a>`;
  }).join("");
  $("#continue").innerHTML = cont ? `<h2>Continue reading</h2><div class="continue-row">${cont}</div>` : "";
  $("#plan-old").innerHTML = `
    <ol class="plan-list">
      <li><a href="#learn">Review ${L.due + L.new ? `<b>${L.due + L.new}</b> cards` : "cards"}</a>
        <span class="muted">${L.due} due, ${L.new} new · ${L.reviewed_today} done today</span></li>
      ${p ? `<li>${p.status === "reading" ? "Keep reading" : "Start"}: <b>${esc(p.title)}</b>
        <span class="muted">${esc(p.why || "")}</span>
        <div class="row">${p.pdf ? `<a href="${readerUrl(p.pdf, p.id)}" class="small-link">Read it now</a>` : `<a href="#library" class="small-link">Open in library</a>`}</div></li>` : ""}
      <li>Explain one idea in your own words <a href="#learn" data-sub="explain" class="small-link">Explain it</a></li>
      <li>Write what you did in the log below</li>
    </ol>`;
  $$("#plan-old a[data-sub]").forEach((a) => a.addEventListener("click", () => { pendingSub = a.dataset.sub; }));

  renderChart(d.daily || []);
  renderMilestones(d.github);
  renderDeadlines(d.deadlines);
  loadLog();
}

function renderMilestones(gh) {
  const list = $("#milestone-list");
  if (!gh) {
    $("#sync-info").textContent = "Not synced yet. Press Sync GitHub.";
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
      <div class="row nowrap"><span class="days ${cls}">${label}</span>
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
    loadToday();
  };
}

async function loadLog() {
  const items = await api("/api/log?limit=100");
  let html = "", lastDay = "";
  for (const e of items) {
    if (e.day !== lastDay) { html += `<div class="day-head">${fmtDate(e.day)}</div>`; lastDay = e.day; }
    html += `<div class="card entry" data-id="${e.id}"><div class="meta">
      ${e.tag ? `<span class="pill">${esc(e.tag)}</span>` : ""}
      ${e.minutes ? `<span>${e.minutes} min</span>` : ""}
      <button class="del" aria-label="Delete entry">✕</button></div><p>${esc(e.text)}</p></div>`;
  }
  $("#log-list").innerHTML = html || `<p class="muted">No entries yet.</p>`;
}
$("#log-list").onclick = async (ev) => {
  const b = ev.target.closest(".del"); if (!b) return;
  if (!confirm("Delete this entry?")) return;
  await api("/api/log/delete", { id: +b.closest("[data-id]").dataset.id });
  loadToday();
};
$("#log-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/log", { text: f.text.value, day: f.day.value, minutes: f.minutes.value, tag: f.tag.value });
  f.text.value = ""; f.minutes.value = ""; f.tag.value = "";
  toast("Logged");
  loadToday();
};
$("#deadline-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/deadlines", { title: f.title.value, due: f.due.value });
  f.reset();
  loadToday();
};
$("#sync").onclick = async () => {
  $("#sync").disabled = true;
  try { await api("/api/github/sync", {}); toast("Synced"); loadToday(); }
  catch (err) { toast(err.message); }
  finally { $("#sync").disabled = false; }
};

// ================================================================== LIBRARY
let lib = null;
async function loadLibrary() {
  lib = await api("/api/library");
  const folders = [...new Set(lib.papers.map((p) => p.folder))];
  const sel = $("#lib-folder");
  if (sel.options.length === 1) sel.insertAdjacentHTML("beforeend",
    folders.map((f) => `<option value="${esc(f)}">${esc(topicName(f))}</option>`).join(""));
  $("#lib-explainers").innerHTML = lib.explainers ? `
    <a class="card banner" href="/repo/explainers/index.html" target="_blank" rel="noopener">
      <b>Paper explainers</b><span class="muted">Story, quiz, try-it labs and the thesis map for the must-read papers</span></a>` : "";
  renderLibrary();
  routeLibrary();
}

function renderLibrary() {
  if (!lib) return;
  const q = $("#lib-search").value.toLowerCase().trim();
  const kind = $("#lib-kind").value, st = $("#lib-status").value, fo = $("#lib-folder").value;
  const onDev = $("#lib-pdf").checked;
  const match = (s) => !q || s.toLowerCase().includes(q);
  let items = [];
  if (!kind || kind === "paper") items.push(...lib.papers
    .filter((p) => (!st || p.status === st) && (!fo || p.folder === fo) && (!onDev || p.pdf) &&
      match(`${p.title} ${p.authors} ${p.why} ${p.notes} ${p.venue}`))
    .map((p) => ({ kind: "paper", ...p })));
  if ((!kind || kind === "book") && !st && !fo) items.push(...lib.textbooks
    .filter((b) => (!onDev || b.pdf) && match(`${b.title} ${b.authors} ${b.area} ${b.why_it_matters}`))
    .map((b) => ({ kind: "book", ...b })));
  if ((!kind || kind === "doc") && !st && !fo && !onDev) items.push(...lib.docs
    .filter((d) => match(`${d.title} ${d.path}`)).map((d) => ({ kind: "doc", ...d })));

  $("#lib-count").textContent = `${items.length} shown · ${lib.pdf_count} PDFs on this device`;
  $("#lib-list").innerHTML = items.slice(0, 400).map(libItem).join("") || `<p class="muted">Nothing matches.</p>`;
  searchDocs(q, kind);
}

function readerUrl(pdf, id) {
  return `/reader.html?doc=${encodeURIComponent(pdf)}${id ? `&paper=${id}` : ""}`;
}

function libItem(x) {
  const pdf = x.pdf ? `<a class="btn small" href="${readerUrl(x.pdf, x.kind === "book" ? null : x.id)}">Read</a>` : "";
  if (x.kind === "doc") return `<div class="card lib doc"><span class="kind">doc</span>
      <a href="#" data-doc="${esc(x.path)}"><b>${esc(x.title)}</b></a> <span class="muted">${esc(x.path)}</span></div>`;
  if (x.kind === "book") return `<div class="card lib book"><span class="kind">book</span>
      <div class="top"><h3>${esc(x.title)}</h3><div class="row nowrap">${pdf}
        ${x.url ? `<a class="btn small ghost" href="${esc(x.url)}" target="_blank" rel="noopener">Web</a>` : ""}</div></div>
      <div class="sub">${esc(x.authors)} · ${esc(x.area)} · ${esc(x.access)}</div>
      <p class="why">${esc(x.why_it_matters)}</p></div>`;
  return `<div class="card lib paper ${x.status}" data-id="${x.id}"><span class="kind">${esc(topicName(x.folder))}</span>
      <div class="top"><h3>${esc(x.title)}</h3>
        <div class="row nowrap">${pdf}
          ${x.url ? `<a class="btn small ghost" href="${esc(x.url)}" target="_blank" rel="noopener">Web</a>` : ""}
          ${x.pdf ? "" : `<button class="small ghost" data-attach="${x.id}" title="Attach a PDF you have">+ PDF</button>`}
          <select aria-label="Status">${["to-read", "reading", "done"].map((s) => `<option ${s === x.status ? "selected" : ""}>${s}</option>`).join("")}</select></div></div>
      <div class="sub">${esc(x.priority)} · ${esc(x.authors || "")} ${esc(x.year)} · ${esc(x.venue)}</div>
      <p class="why">${esc(x.why)}</p>
      <textarea rows="${x.notes ? 3 : 1}" placeholder="Your notes">${esc(x.notes)}</textarea>
      <div class="row">${x.pdf ? `<button class="small ghost" data-slides="${esc(x.pdf)}">Slides</button>` : ""}${window.videoForPaper && videoForPaper(x.id) ? `<button class="small ghost" data-video="${esc(videoForPaper(x.id).slug)}">▶ Video</button>` : ""}<button class="small ghost" data-explain="${x.id}">Explain it</button></div></div>`;
}

const searchDocs = debounce(async (q, kind) => {
  const box = $("#lib-doc-hits");
  if (q.length < 3 || (kind && kind !== "doc")) { box.innerHTML = ""; return; }
  const r = await api(`/api/search?q=${encodeURIComponent(q)}`);
  box.innerHTML = r.docs.length ? `<h2>In the docs</h2>` + r.docs.map((h) => `
    <div class="card hit"><a href="#" data-doc="${esc(h.path)}" data-anchor="${esc(h.section)}"><b>${esc(h.section || h.path)}</b></a>
      <span class="muted">${esc(h.path)}</span><p>…${esc(h.snippet)}…</p></div>`).join("") : "";
}, 350);

$("#view-library").addEventListener("click", (e) => {
  const d = e.target.closest("[data-doc]");
  if (d) { e.preventDefault(); d.dataset.anchor ? openDoc(d.dataset.doc, d.dataset.anchor) : openDeckDoc(d.dataset.doc); return; }
  const vb = e.target.closest("[data-video]");
  if (vb) { openVideo(vb.dataset.video).catch((er) => toast(er.message)); return; }
  const sl = e.target.closest("[data-slides]");
  if (sl) { const c = sl.closest("[data-id]"); openDeckPaper(sl.dataset.slides, +c.dataset.id, c.querySelector("h3").textContent).catch((er) => toast(er.message)); return; }
  const x = e.target.closest("[data-explain]");
  if (x) { startExplain(+x.dataset.explain); }
});
$("#lib-list").addEventListener("change", async (e) => {
  if (e.target.tagName !== "SELECT") return;
  const id = +e.target.closest("[data-id]").dataset.id;
  await api("/api/papers/update", { id, status: e.target.value });
  lib.papers.find((p) => p.id === id).status = e.target.value;
  if (e.target.value === "done" && window.askTakeaway) window.askTakeaway(id, lib.papers.find((p) => p.id === id).title);
  e.target.closest(".paper").className = `card lib paper ${e.target.value}`;
  toast("Saved");
});
const saveNote = debounce(async (el) => {
  const id = +el.closest("[data-id]").dataset.id;
  await api("/api/papers/update", { id, notes: el.value });
  lib.papers.find((p) => p.id === id).notes = el.value;
  toast("Note saved");
});
$("#lib-list").addEventListener("input", (e) => { if (e.target.tagName === "TEXTAREA") saveNote(e.target); });
["#lib-search", "#lib-kind", "#lib-status", "#lib-folder", "#lib-pdf"].forEach((s) => $(s).addEventListener("input", renderLibrary));

// Links from other apps (Share to Lumen): #library/add?ref=..., #library/add?file=Inbox/x.pdf, #library/discover
async function routeLibrary() {
  const a = routeArgs;
  routeArgs = {};
  if (a.sub === "discover" || a.sub === "add") showLibSub("add");
  if (a.sub === "highlights") showLibSub("highlights");
  if (a.sub === "medicine") showLibSub("medicine");
  if (a.ref) {
    $("#add-form").ref.value = a.ref;
    $("#add-form").requestSubmit();
  }
  if (a.file) {
    if (a.dir === "appfiles") return toast("Lumen couldn't save to shared storage. Allow storage for Lumen in Android settings and share again.");
    $("#add-result").innerHTML = `<p class="muted">Adding the PDF you shared…</p>`;
    try {
      const r = await api("/api/papers/import", { file: a.file });
      $("#add-result").innerHTML = `<p>Added <b>${esc(r.title)}</b> to Inbox. <a class="btn small" href="${readerUrl(r.pdf, r.id)}">Read it</a></p>`;
      lib = null;
    } catch (err) { $("#add-result").innerHTML = `<p class="bad">${esc(err.message)}</p>`; }
  }
  if (a.sub) history.replaceState(null, "", "#library");
}

// --- Medicine: offline Wikipedia Medicine (kiwix) + the anatomy textbook
let medReady = false, medBook = "";
api("/api/med/status").then((m) => { medReady = m.ready; }).catch(() => {});
const MED_TOPICS = [
  ["Anatomy", ["Human body", "Skeletal system", "Muscular system", "Heart", "Lung", "Abdomen", "Pelvis", "Blood vessel", "Peritoneum"]],
  ["Radiology", ["Medical ultrasound", "Focused assessment with sonography for trauma", "Computed tomography", "Radiography", "Magnetic resonance imaging", "Doppler ultrasonography"]],
  ["Trauma & emergency", ["Hemorrhage", "Hypovolemic shock", "Advanced trauma life support", "Massive transfusion protocol", "Hemothorax", "Pneumothorax", "Cardiac tamponade"]],
  ["Vascular access", ["Central venous catheter", "Internal jugular vein", "Femoral vein", "Seldinger technique", "Peripheral venous catheter"]],
];
async function loadMedicine() {
  const m = await api("/api/med/status");
  medReady = m.ready;
  medBook = (m.files.find((f) => /medicine/.test(f.name)) || m.files[0] || {}).name || "";
  const book = (lib?.papers || []).find((p) => /OpenStax Anatomy/i.test(p.title));
  $("#med-state").innerHTML = m.ready
    ? `Offline: ${m.files.map((f) => `${esc(f.label)} (${f.gb} GB)`).join(", ")}`
    : m.downloading.length ? `Downloading the medical library: ${m.downloading[0].gb} GB so far…` : "The offline medical library isn't installed yet.";
  $("#med-book").innerHTML = book && book.pdf
    ? `<a class="btn small" href="${readerUrl(book.pdf, book.id)}">Open the anatomy textbook</a><span class="muted">OpenStax Anatomy &amp; Physiology 2e, 1,347 pages</span>` : "";
  $("#med-topics").innerHTML = MED_TOPICS.map(([h, ts]) => `<div class="med-group"><h3>${h}</h3><div class="chips">${
    ts.map((t) => `<button class="chip" data-medq="${esc(t)}">${esc(t)}</button>`).join("")}</div></div>`).join("");
}
async function medSearch(q) {
  const box = $("#med-results");
  if (!q.trim()) { box.innerHTML = ""; return; }
  box.innerHTML = `<p class="muted">Searching…</p>`;
  const r = await api(`/api/med/search?q=${encodeURIComponent(q)}`);
  box.innerHTML = r.results.map((x) => `<a class="card med-hit" href="${esc(x.url)}"><b>${esc(x.title)}</b><span class="tag">${esc(x.book || "")}</span><span class="muted">${esc(x.snippet.slice(0, 220))}</span></a>`).join("")
    || `<p class="muted">Nothing found${medReady ? "" : " (the medical library isn't installed yet)"}.</p>`;
}
$("#med-form").onsubmit = (e) => { e.preventDefault(); medSearch(e.target.q.value); };
$("#med-ask").onclick = () => {
  const q = $("#med-form").q.value.trim();
  if (!q) return toast("Type a question first");
  $("#ask-fab").click();
  askQ(q, "med");
};
$("#med-topics").addEventListener("click", (e) => {
  const b = e.target.closest("[data-medq]");
  if (!b) return;
  if (medBook) location.href = `/wiki/content/${medBook}/${encodeURIComponent(b.dataset.medq.replace(/ /g, "_"))}`;
  else { $("#med-form").q.value = b.dataset.medq; medSearch(b.dataset.medq); }
});

// --- library sub-tabs: papers / add & discover / highlights
let libSub = "papers";
function showLibSub(sub) {
  libSub = sub;
  $$("#lib-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.lsub === sub));
  $$("#view-library .lsub").forEach((d) => (d.hidden = d.id !== `lsub-${sub}`));
  if (sub === "add") loadDiscover().catch((e) => { $("#disc-info").textContent = e.message; });
  if (sub === "highlights") loadHighlights().catch((e) => toast(e.message));
  if (sub === "medicine") loadMedicine().catch((e) => toast(e.message));
  if (sub === "map") window.loadCiteMap().catch((e) => toast(e.message));
}
$("#lib-tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) showLibSub(b.dataset.lsub); };

function fillAddFolders() {
  const sel = $("#add-folder");
  if (sel.options.length > 1 || !lib) return;
  const folders = [...new Set(lib.papers.map((p) => p.folder).filter(Boolean))].filter((f) => f !== "99-inbox");
  sel.insertAdjacentHTML("beforeend", folders.map((f) => `<option value="${esc(f)}">${esc(topicName(f))}</option>`).join(""));
}

function addedMsg(r) {
  const read = r.pdf ? ` <a class="btn small" href="${readerUrl(r.pdf, r.id)}">Read now</a>` : "";
  return `<div class="card ok-msg">${r.existed ? "Already in your library" : "Added"}: <b>${esc(r.title)}</b>${read}
    ${r.note ? `<div class="muted">${esc(r.note)} You can attach a PDF to it from the Papers list.</div>` : ""}</div>`;
}

$("#add-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target, btn = f.querySelector("button");
  btn.disabled = true;
  $("#add-result").innerHTML = `<p class="muted">Looking it up and downloading…</p>`;
  try {
    const r = await api("/api/papers/add", { ref: f.ref.value, folder: f.folder.value });
    $("#add-result").innerHTML = addedMsg(r);
    f.ref.value = "";
    lib = null;
  } catch (err) {
    $("#add-result").innerHTML = `<p class="bad">${esc(err.message)}</p>`;
  } finally { btn.disabled = false; }
};

let disc = null;
async function loadDiscover(q) {
  if (!lib) lib = await api("/api/library");
  fillAddFolders();
  if (disc && !q) return;
  $("#disc-info").textContent = "Checking arXiv…";
  disc = await api(`/api/discover${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  $("#disc-form").q.value = disc.query;
  $("#disc-info").textContent = `Newest papers matching: ${disc.query}`;
  $("#disc-list").innerHTML = disc.papers.map((p, i) => `
    <div class="disc">
      <div class="top"><b>${esc(p.title)}</b>
        <div class="row nowrap">${p.in_library ? `<span class="muted">in library</span>`
          : `<button class="small" data-add="${i}">Add</button>`}
          <a class="btn small ghost" href="${esc(p.url)}" target="_blank" rel="noopener">arXiv</a></div></div>
      <div class="sub">${esc(p.authors.split(", ").slice(0, 4).join(", "))}${p.authors.split(", ").length > 4 ? " et al." : ""} · ${esc(p.published)}</div>
      <details><summary class="muted">Abstract</summary><p>${esc(p.abstract)}</p></details>
    </div>`).join("") || `<p class="muted">Nothing new.</p>`;
}
$("#disc-edit").onclick = () => { $("#disc-form").hidden = !$("#disc-form").hidden; };
$("#disc-form").onsubmit = async (e) => {
  e.preventDefault();
  await api("/api/discover/settings", { query: e.target.q.value });
  $("#disc-form").hidden = true;
  loadDiscover(e.target.q.value).catch((err) => toast(err.message));
};
$("#disc-list").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-add]");
  if (!b) return;
  const p = disc.papers[+b.dataset.add];
  b.disabled = true;
  b.textContent = "Adding…";
  try {
    const r = await api("/api/papers/add", { meta: p, folder: $("#add-folder").value });
    p.in_library = true;
    b.outerHTML = r.pdf ? `<a class="btn small" href="${readerUrl(r.pdf, r.id)}">Read</a>` : `<span class="muted">added</span>`;
    lib = null;
    toast("Added to your library");
  } catch (err) { b.disabled = false; b.textContent = "Add"; toast(err.message); }
});

let hls = [];
async function loadHighlights() {
  hls = await api("/api/annotations?limit=1000");
  renderHighlights();
}
function renderHighlights() {
  const q = $("#hl-search").value.trim().toLowerCase();
  const items = hls.filter((a) => !q || `${a.text} ${a.note} ${a.paper_title || a.doc}`.toLowerCase().includes(q));
  const byDoc = new Map();
  for (const a of items) {
    if (!byDoc.has(a.doc)) byDoc.set(a.doc, []);
    byDoc.get(a.doc).push(a);
  }
  $("#hl-list").innerHTML = [...byDoc].map(([doc, list]) => {
    const title = list[0].paper_title || doc.split("/").pop().replace(/\.pdf$/i, "").replace(/_/g, " ");
    return `<div class="card hl-group"><h3><a href="${readerUrl(doc, list[0].paper_id)}">${esc(title)}</a></h3>
      ${list.sort((x, y) => x.page - y.page).map((a) => `
        <div class="hl-item ${esc(a.color)}">
          ${a.text ? `<q>${esc(a.text)}</q>` : ""}
          ${a.note ? `<p>${nl2br(a.note)}</p>` : ""}
          <a class="muted" href="${readerUrl(doc, a.paper_id)}#p${a.page}">p. ${a.page}</a></div>`).join("")}</div>`;
  }).join("") || `<p class="muted">${hls.length ? "Nothing matches." : "No highlights yet. Open a paper with Read and select some text."}</p>`;
}
$("#hl-search").addEventListener("input", debounce(renderHighlights, 200));

// attach a PDF to a paper that has none (e.g. from a publisher you downloaded it from)
$("#lib-list").addEventListener("click", (e) => {
  const b = e.target.closest("[data-attach]");
  if (!b) return;
  const inp = document.createElement("input");
  inp.type = "file";
  inp.accept = "application/pdf,.pdf";
  inp.onchange = async () => {
    const file = inp.files[0];
    if (!file) return;
    toast("Uploading…");
    const r = await fetch(`/api/papers/pdf?id=${b.dataset.attach}`, { method: "POST", body: file,
      headers: { "Content-Type": "application/pdf" } });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) return toast(d.error || "Upload failed");
    toast("PDF attached");
    lib = await api("/api/library");
    renderLibrary();
  };
  inp.click();
});

// ================================================================== FOCUS TIMER
const focus = { mins: +(localStorage.getItem("focus.mins") || 25), end: +(localStorage.getItem("focus.end") || 0), timer: null };
function fmtClock(s) { s = Math.max(0, Math.round(s)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }
function focusTick() {
  const left = (focus.end - Date.now()) / 1000;
  $("#focus-time").textContent = fmtClock(focus.end ? left : focus.mins * 60);
  const frac = focus.end ? Math.max(0, Math.min(1, left / (focus.mins * 60))) : 1;
  $("#focus-prog").style.strokeDashoffset = String(326.7 * (1 - frac));
  if (focus.end && left <= 0) focusFinish(focus.mins);
}
function focusUI() {
  const on = !!focus.end;
  $("#focus-go").hidden = on;
  $("#focus-stop").hidden = !on;
  $("#focus").classList.toggle("running", on);
  $$("#focus-presets button").forEach((b) => b.classList.toggle("on", +b.dataset.min === focus.mins));
  clearInterval(focus.timer);
  if (on) focus.timer = setInterval(focusTick, 1000);
  focusTick();
}
async function focusFinish(minutes) {
  OS?.focusEnd();
  const tag = $("#focus-tag").value;
  focus.end = 0;
  localStorage.removeItem("focus.end");
  focusUI();
  if (minutes >= 5) {
    await api("/api/log", { text: `Focus session (${tag})`, day: todayISO(), minutes, tag }).catch(() => {});
    if (loaded.today) loadLog();
  }
  toast(minutes >= 5 ? `Nice: ${minutes} min of ${tag} logged` : "Stopped");
  try { navigator.vibrate?.([300, 150, 300]); } catch { /* not supported */ }
}
$("#focus-presets").onclick = (e) => {
  const b = e.target.closest("[data-min]");
  if (!b || focus.end) return;
  focus.mins = +b.dataset.min;
  localStorage.setItem("focus.mins", focus.mins);
  focusUI();
};
$("#focus-go").onclick = () => {
  if (OS) {
    if (OS.dndAccess()) OS.focusStart(focus.mins);
    else if (!localStorage.getItem("dnd.asked")) {
      localStorage.setItem("dnd.asked", "1");
      if (confirm("Let focus sessions turn on Do Not Disturb? Android will open a settings page: turn on Lumen there, then come back.")) OS.requestDnd();
    }
  }
  focus.end = Date.now() + focus.mins * 60000;
  localStorage.setItem("focus.end", focus.end);
  localStorage.setItem("focus.tag", $("#focus-tag").value);
  focusUI();
};
$("#focus-stop").onclick = () => {
  const done = Math.round((focus.mins * 60000 - (focus.end - Date.now())) / 60000);
  focusFinish(done);
};
$("#focus-tag").value = localStorage.getItem("focus.tag") || "reading";
focusUI();

// ================================================================== CHART (Today)
// One series, so no legend; hover/tap a bar for the exact value; a hidden table carries the data for screen readers.
function renderChart(days) {
  const box = $("#chart");
  if (!days.length) return;
  const W = 700, H = 170, padL = 34, padB = 22, padT = 8;
  const max = Math.max(60, ...days.map((d) => d.minutes));
  const step = max <= 120 ? 30 : max <= 300 ? 60 : 120;
  const top = Math.ceil(max / step) * step;
  const y = (v) => padT + (H - padT - padB) * (1 - v / top);
  const bw = (W - padL) / days.length;
  const barW = Math.max(6, bw - 2 * Math.max(2, bw * 0.18));
  let g = "";
  for (let v = 0; v <= top; v += step) {
    g += `<line class="grid${v ? "" : " base"}" x1="${padL}" x2="${W}" y1="${y(v)}" y2="${y(v)}"/>
          <text class="axis" x="${padL - 6}" y="${y(v) + 4}" text-anchor="end">${v >= 60 ? `${v / 60}h` : v}</text>`;
  }
  days.forEach((d, i) => {
    const x = padL + i * bw + (bw - barW) / 2;
    const h = y(0) - y(d.minutes);
    const date = new Date(d.day + "T00:00:00");
    if (d.minutes > 0) {
      const r = Math.min(4, h, barW / 2);   // 4px rounded data-end, square on the baseline
      g += `<path class="bar-mark" d="M${x},${y(0)} V${y(d.minutes) + r} Q${x},${y(d.minutes)} ${x + r},${y(d.minutes)}
              H${x + barW - r} Q${x + barW},${y(d.minutes)} ${x + barW},${y(d.minutes) + r} V${y(0)} Z"/>`;
    }
    if (i % 2 === days.length % 2 || i === days.length - 1) {
      g += `<text class="axis" x="${x + barW / 2}" y="${H - 6}" text-anchor="middle">${
        i === days.length - 1 ? "today" : date.toLocaleDateString(undefined, { day: "numeric", month: "short" })}</text>`;
    }
    g += `<rect class="hit" x="${padL + i * bw}" y="0" width="${bw}" height="${H - padB}" data-i="${i}"/>`;
  });
  const total = days.reduce((a, d) => a + d.minutes, 0);
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${g}</svg>` + (total ? ""
    : `<div class="chart-empty"><b>No study time yet</b><span>Start the focus timer below, or log a session. Your days will fill in here.</span></div>`);
  box.setAttribute("aria-label", `Minutes studied per day over the last 14 days, ${total} minutes in total`);
  $("#chart-total").textContent = `${(total / 60).toFixed(1)} h in total`;
  $("#chart-table").innerHTML = `<tr><th>Day</th><th>Minutes</th></tr>` +
    days.map((d) => `<tr><td>${d.day}</td><td>${d.minutes}</td></tr>`).join("");
  const tip = $("#chart-tip");
  const showTip = (e) => {
    const t = e.target.closest(".hit");
    if (!t) { tip.hidden = true; return; }
    const d = days[+t.dataset.i];
    $$("#chart .hit").forEach((h) => h.classList.toggle("on", h === t));
    tip.innerHTML = `<b>${d.minutes} min</b><span>${fmtDate(d.day)}</span>`;
    tip.hidden = false;
    const card = $("#chart-card").getBoundingClientRect(), r = t.getBoundingClientRect();
    tip.style.left = `${Math.min(card.width - tip.offsetWidth - 8, Math.max(8, r.left - card.left + r.width / 2 - tip.offsetWidth / 2))}px`;
    tip.style.top = `${r.top - card.top + 4}px`;
  };
  box.onpointermove = showTip;
  box.onpointerdown = showTip;
  box.onpointerleave = () => { tip.hidden = true; $$("#chart .hit").forEach((h) => h.classList.remove("on")); };
}

// ================================================================== SYSTEM
const PW_TOGGLES = [
  ["saver", "Battery saver", "Master switch for everything below"],
  ["idle_sleep", "Let the tablet sleep when idle", "Drops the always-awake lock after 30 min with the screen off, on battery"],
  ["ai_screen_off", "Stop the AI model when the screen turns off", "Frees about 1 GB of memory"],
  ["sync_hourly", "Sync with GitHub hourly on battery", "Every 30 min while charging"],
  ["night", "Night mode, 11 PM to 7 AM", "No syncing, no notifications, the tablet sleeps"],
  ["unplug_reminder", "Remind me to unplug at 85%", "Keeps the battery healthy for longer"],
  ["ssh", "Remote access for the PC (SSH)", "Turn off when you don't need the PC to connect"],
];
async function loadPower() {
  if (OS) { try { await api("/api/power/state", { screen: true, battery: JSON.parse(OS.battery()) }); } catch { /* ignore */ } }
  const p = await api("/api/power");
  const b = p.battery;
  $("#pw-pct").textContent = b ? `${b.pct}%` : "–";
  $("#pw-ring").style.setProperty("--p", b ? b.pct : 0);
  $("#pw-ring").classList.toggle("low", !!b && b.pct <= 20);
  $("#pw-state").textContent = p.settings.saver ? "Battery saver is on" : "Battery saver is off";
  $("#pw-info").innerHTML = [
    ["State", b ? (b.charging ? `Charging (${b.plugged})` : "On battery") : "open Lumen on the tablet to read it"],
    ["Temperature", b ? `${b.tempC.toFixed(0)} °C${b.tempC >= 40 ? ", warm" : ", normal"}` : "–"],
    ["Screen-off drain", p.drain_off != null ? `${p.drain_off} %/h` : "measuring (needs a few hours of data)"],
    ["Standby estimate", p.standby_hours ? `about ${p.standby_hours >= 48 ? Math.round(p.standby_hours / 24) + " days" : p.standby_hours + " h"}` : "measuring"],
    ["Right now", `${p.night_now ? "night mode · " : ""}${p.wakelock === false ? "sleeping allowed" : "kept awake"}`],
  ].map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  $("#pw-toggles").innerHTML = PW_TOGGLES.map(([k, t, sub]) => `<label class="tog${k !== "saver" && !p.settings.saver && k !== "ssh" ? " dim" : ""}">
      <span>${t}<small>${sub}</small></span><input type="checkbox" class="sw" data-pw="${k}" ${p.settings[k] ? "checked" : ""}></label>`).join("");
  $$("[data-theme-set]").forEach((x) => x.classList.toggle("on", x.dataset.themeSet === (localStorage.getItem("theme") || "auto")));
}
$("#pw-toggles").addEventListener("change", async (e) => {
  const k = e.target.dataset.pw;
  if (!k) return;
  if (k === "ssh" && !e.target.checked && !confirm("Turn off SSH? The PC won't be able to connect to the tablet until you turn it back on here.")) {
    e.target.checked = true; return;
  }
  await api("/api/power/settings", { [k]: e.target.checked });
  loadPower();
});
$("#sys-power").addEventListener("click", (e) => {
  const t = e.target.closest("[data-theme-set]");
  if (!t) return;
  localStorage.setItem("theme", t.dataset.themeSet);
  applyTheme();
  loadPower();
});
let sysPoll = null;
// --- Transfer: files and a shared clipboard between devices
// bookmarklet: opens Lumen's add-paper flow for the page you're on
$("#bm-link").href = `javascript:(()=>{window.open('${location.origin}/#library/add?ref='+encodeURIComponent(location.href),'lumen')})()`;
$("#bm-link").onclick = (e) => { e.preventDefault(); toast("Drag this button to your bookmarks bar (on the computer)"); };
async function loadTransfer() {
  const t = await api("/api/transfer");
  $("#xf-files").innerHTML = t.files.map((f) => `<div class="xf-row" data-name="${esc(f.name)}">
    <div><b>${esc(f.name)}</b><span class="muted">${f.mb} MB · ${f.when.replace("T", " ")}</span></div>
    <span class="row"><a class="btn small ghost" href="/transfer/${encodeURIComponent(f.name)}" download>Download</a>
    ${bridgeOn ? `<button class="small" data-act="tolap">Send to laptop</button>` : ""}
    ${f.pdf ? `<button class="small ghost" data-act="lib">Add to library</button>` : ""}
    <button class="small ghost" data-act="del" title="Delete">Delete</button></span></div>`).join("")
    || `<p class="muted">No files yet.</p>`;
  $("#xf-clips").innerHTML = t.clips.map((c, i) => `<div class="xf-row clip" data-i="${i}"><div><span class="clip-t">${esc(c.text)}</span>
    <span class="muted">from the ${esc(c.from)} · ${c.when.replace("T", " ")}</span></div>
    <span class="row"><button class="small ghost" data-act="copy">Copy</button><button class="small ghost" data-act="cdel">Remove</button></span></div>`).join("");
}
function sendFiles(list) {
  const queue = [...list];
  const bar = $("#xf-bar");
  const next = () => {
    const f = queue.shift();
    if (!f) { bar.hidden = true; loadTransfer(); return; }
    bar.hidden = false;
    const x = new XMLHttpRequest();
    x.open("POST", "/api/transfer/upload");
    x.setRequestHeader("Content-Type", "application/octet-stream");
    x.setRequestHeader("X-File-Name", encodeURIComponent(f.name));
    x.upload.onprogress = (e) => { if (e.lengthComputable) $("i", bar).style.width = `${(100 * e.loaded) / e.total}%`; };
    x.onload = () => { if (x.status !== 200) toast(JSON.parse(x.responseText || "{}").error || "Upload failed"); else toast(`Sent ${f.name}`); next(); };
    x.onerror = () => { toast("Upload failed"); next(); };
    x.send(f);
  };
  next();
}
$("#xf-file").onchange = (e) => { sendFiles(e.target.files); e.target.value = ""; };
["dragover", "dragenter"].forEach((t) => $("#xf-drop").addEventListener(t, (e) => { e.preventDefault(); $("#xf-drop").classList.add("over"); }));
["dragleave", "drop"].forEach((t) => $("#xf-drop").addEventListener(t, () => $("#xf-drop").classList.remove("over")));
$("#xf-drop").addEventListener("drop", (e) => { e.preventDefault(); sendFiles(e.dataTransfer.files); });
$("#xf-text").onsubmit = async (e) => {
  e.preventDefault();
  const text = e.target.text.value;
  await api("/api/transfer/text", { text });
  if (bridgeOn) { await api("/api/bridge/text", { text }).then((r) => toast(`Sent to ${r.to}`)).catch((err) => toast(err.message)); }
  e.target.text.value = "";
  loadTransfer();
};
$("#xfer").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-act]");
  if (!b) return;
  const row = b.closest(".xf-row"), act = b.dataset.act;
  if (act === "tolap") {
    b.disabled = true; b.textContent = "Sending…";
    try { const r = await api("/api/bridge/send", { name: row.dataset.name }); toast(`Sent ${r.sent} to ${r.to}`); }
    catch (err) { toast(err.message); }
    b.disabled = false; b.textContent = "Send to laptop";
    return;
  }
  if (act === "lib") {
    const r = await api("/api/transfer/tolibrary", { name: row.dataset.name });
    toast(`Added "${r.title}" to your library`);
  }
  if (act === "del" && confirm(`Delete ${row.dataset.name} from the tablet?`)) await api("/api/transfer/delete", { name: row.dataset.name });
  if (act === "copy") {
    const t = $(".clip-t", row).textContent;
    try { await navigator.clipboard.writeText(t); toast("Copied"); }
    catch { const r = document.createRange(); r.selectNodeContents($(".clip-t", row)); getSelection().removeAllRanges(); getSelection().addRange(r); toast("Selected: press copy"); }
    return;
  }
  if (act === "cdel") await api("/api/transfer/clipdel", { i: +row.dataset.i });
  loadTransfer();
});

// --- Anki import (Learn -> Decks)
$("#anki-file").onchange = async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  const st = $("#anki-state");
  st.textContent = `Uploading ${f.name}…`;
  try {
    const up = await fetch("/api/transfer/upload", { method: "POST", body: f,
      headers: { "Content-Type": "application/octet-stream", "X-File-Name": encodeURIComponent(f.name) } }).then((r) => r.json());
    if (up.error) throw new Error(up.error);
    st.textContent = "Importing cards… (big decks take a minute)";
    const r = await api("/api/learn/anki", { name: up.name });
    st.textContent = `Added ${r.added} cards to "${r.deck}"${r.images ? ` with ${r.images} images` : ""}${r.skipped ? ` (${r.skipped} skipped: empty or already there)` : ""}.`;
    loadDecks().catch(() => {});
  } catch (err) { st.textContent = err.message; }
};

// --- storage: tablet memory and the SD card
let sdPath = "";
const bar = (s) => `<div class="st-bar"><i style="width:${Math.round(100 * s.used_gb / s.total_gb)}%"></i></div>
  <p class="muted">${s.free_gb} GB free of ${s.total_gb} GB</p>`;
async function loadStorage() {
  const s = await api("/api/storage");
  $("#st-state").textContent = s.sd ? "Tablet + SD card" : "Tablet only";
  $("#st-body").innerHTML = `
    <div class="st-grid">
      <div><h3>Tablet</h3>${s.internal ? bar(s.internal) : ""}
        <ul class="st-list">${s.internal_folders.map((f) => `<li>${esc(f.name)}<span>${f.gb} GB</span></li>`).join("")}</ul></div>
      <div><h3>SD card</h3>${s.sd ? bar(s.sd) + `<ul class="st-list">${(s.sd_folders || []).map((f) => `<li>${esc(f.name)}<span>${f.gb} GB</span></li>`).join("") || "<li class='muted'>Empty</li>"}</ul>`
        : `<p class="muted">No SD card found. Put one in, then reopen this page.</p>`}</div>
    </div>
    ${s.sd ? `
      <div class="row st-actions">
        ${s.books_internal_gb ? `<button class="ghost" id="st-books-sd">Move reference books to the SD card (${s.books_internal_gb} GB)</button>` : ""}
        ${s.books_on_sd ? `<button class="ghost" id="st-books-in">Move reference books back to the tablet</button>` : ""}
        <button class="ghost" id="st-browse">Browse the SD card</button>
      </div>
      ${s.job.running ? `<p><span class="spin"></span> ${esc(s.job.msg)}</p>` : s.job.error ? `<p class="err">${esc(s.job.error)}</p>` : s.job.msg ? `<p class="muted">${esc(s.job.msg)}</p>` : ""}
      <p class="muted small-note">Each weekly backup is also copied to the SD card. Lumen keeps its files on the card in Android/data/com.termux/files/Lumen; Android deletes that folder if Termux is uninstalled.</p>
      <div id="st-files" hidden></div>` : ""}`;
  const mv = (toSd) => async () => {
    if (!confirm(toSd ? "Move the reference books to the SD card? They work the same from there." : "Move the reference books back to the tablet?")) return;
    try { await api("/api/storage/books", { to_sd: toSd }); toast("Moving… you can keep using Lumen"); } catch (e) { toast(e.message); }
    loadStorage();
  };
  $("#st-books-sd")?.addEventListener("click", mv(true));
  $("#st-books-in")?.addEventListener("click", mv(false));
  $("#st-browse")?.addEventListener("click", () => { $("#st-files").hidden = !$("#st-files").hidden; if (!$("#st-files").hidden) sdOpen(sdPath); });
  if (s.job.running) setTimeout(() => { if (!$("#view-system").hidden) loadStorage(); }, 4000);
}
async function sdOpen(path) {
  sdPath = path;
  const r = await api(`/api/storage/sd?path=${encodeURIComponent(path)}`);
  const up = path ? path.split("/").slice(0, -1).join("/") : null;
  $("#st-files").innerHTML = `<div class="section-head"><h3>SD card / ${esc(r.path || "Lumen")}</h3>
      <button class="small ghost" id="sd-new">New folder</button></div>
    <ul class="st-files">${up !== null ? `<li><a href="#" data-sd-dir="${esc(up)}">⬑ Up</a></li>` : ""}
    ${r.items.map((i) => {
      const p = (r.path ? r.path + "/" : "") + i.name;
      return i.dir ? `<li><a href="#" data-sd-dir="${esc(p)}">📁 ${esc(i.name)}</a></li>`
        : `<li><a href="${/\.pdf$/i.test(i.name) ? `/reader.html?sd=${encodeURIComponent(p)}` : `/sd/${p.split("/").map(encodeURIComponent).join("/")}`}" target="_blank">📄 ${esc(i.name)}</a><span class="muted">${i.mb} MB · ${esc(i.when)}</span></li>`;
    }).join("") || "<li class='muted'>Nothing here yet.</li>"}</ul>`;
  $$("#st-files [data-sd-dir]").forEach((a) => a.onclick = (e) => { e.preventDefault(); sdOpen(a.dataset.sdDir); });
  $("#sd-new").onclick = async () => {
    const n = prompt("Folder name");
    if (!n) return;
    await api("/api/storage/mkdir", { path: (r.path ? r.path + "/" : "") + n.replace(/[\/]/g, "-") });
    sdOpen(r.path);
  };
}

// --- laptop copy: laptops that may copy the tablet over SSH (approved here with one tap)
async function loadLaptops() {
  const r = await api("/api/laptops");
  if (r.pending.length) { const c = $("#sys-laptops"); c.parentNode.prepend(c); }   // a laptop is waiting: show it first
  $("#lk-state").textContent = r.ai ? `Linked · AI: ${r.ai}` : r.laptops.length ? `${r.laptops.length} laptop${r.laptops.length > 1 ? "s" : ""} allowed` : "No laptop yet";
  $("#lk-body").innerHTML = `
    ${r.pending.map((p) => `<div class="lk-ask"><p><b>${p.valid ? "A laptop asks to keep a copy of Lumen" : "A key file Lumen can't use"}</b>
       <span class="muted">${esc(p.label)}</span></p>
       ${p.valid ? `<p class="muted">Allow only if you just ran setup on your own laptop with this tablet plugged in. It will be able to copy your database, papers and notes.</p>` : ""}
       <div class="row">${p.valid ? `<button data-lk-ok="${esc(p.name)}">Allow</button>` : ""}<button class="ghost" data-lk-no="${esc(p.name)}">${p.valid ? "Don't allow" : "Dismiss"}</button></div></div>`).join("")}
    ${r.laptops.map((l) => `<div class="row lk-row"><span>💻 ${esc(l.replace(/^lumen-laptop-/, ""))}</span><button class="ghost small" data-lk-off="${esc(l)}">Stop access</button></div>`).join("")}
    ${!r.pending.length && !r.laptops.length ? `<p class="muted">Keep a full copy of Lumen on your Linux laptop: see <b>tracker/laptop/README.md</b> in the repo. Setup asks for one tap here.</p>` : ""}`;
  document.querySelectorAll("#lk-body [data-lk-ok]").forEach((b) => b.onclick = async () => {
    if (!confirm("Allow this laptop to copy your Lumen data over Wi-Fi or USB?")) return;
    const x = await api("/api/laptops/approve", { name: b.dataset.lkOk }); toast(`Allowed ${x.label}`); loadLaptops(); });
  document.querySelectorAll("#lk-body [data-lk-no]").forEach((b) => b.onclick = async () => { await api("/api/laptops/reject", { name: b.dataset.lkNo }); loadLaptops(); });
  document.querySelectorAll("#lk-body [data-lk-off]").forEach((b) => b.onclick = async () => {
    if (!confirm("Stop this laptop's access? Its copy stays on the laptop but stops updating.")) return;
    await api("/api/laptops/revoke", { label: b.dataset.lkOff }); loadLaptops();
  });
}

// --- laptop access (sign-in for other devices)
async function loadLan() {
  const a = await api("/api/auth");
  const url = a.ip ? `http://${a.ip}:${a.port}` : "";
  $("#lan-state").textContent = a.lan ? "On (home Wi-Fi, sign-in required)" : "Off: only this tablet can open Lumen";
  $("#lan-body").innerHTML = `
    ${a.lan && url ? `<p>On the laptop, open <b>${url}</b> and sign in. ${a.signed_in ? `${a.signed_in} device(s) signed in.` : ""}</p>` : ""}
    ${!a.lan ? `<p class="muted">When it's on, your laptop opens Lumen in its browser over home Wi-Fi after signing in with the password below.</p>` : ""}
    ${a.here ? `<form id="lan-pw" class="row"><input name="password" type="password" minlength="8" autocomplete="new-password"
        placeholder="${a.password ? "New password (signs every device out)" : "Set a password (8+ characters)"}" required>
        <button type="submit">${a.password ? "Change" : "Set password"}</button>
        ${a.signed_in ? `<button type="button" class="ghost" id="lan-out">Sign out all devices</button>` : ""}</form>` : ""}`;
  $("#lan-pw")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    await api("/api/auth/set", { password: e.target.password.value });
    toast("Password saved");
    loadLan();
  });
  $("#lan-out")?.addEventListener("click", async () => { await api("/api/auth/logout-all", {}); loadLan(); });
}

async function loadSystem() {
  loadTransfer().catch((e) => toast(e.message));
  loadLan().catch(() => {});
  loadLaptops().catch(() => {});
  loadStorage().catch(() => {});
  loadPower().catch((e) => { $("#pw-info").innerHTML = `<dt>Error</dt><dd>${esc(e.message)}</dd>`; });
  const s = await api("/api/system");
  const app = OS ? OS.version() : (navigator.userAgent.match(/PhDOS\/([\d.]+)/) || [])[1];
  const [sha, ...rest] = (s.commit || "").split(" ");
  $("#sys-info").innerHTML = [
    ["Platform version", `${esc(sha || "?")} <span class="muted">${esc(rest.slice(0, 2).join(" "))}</span>`],
    ["Latest change", esc(rest.slice(2).join(" "))],
    ["Updates waiting", s.behind === "0" ? "none, up to date" : esc(s.behind)],
    ["GitHub", s.github ? "signed in, syncing every 30 min" : "not signed in"],
    ["Lumen app", app ? `version ${esc(app)}` : "not running inside the Lumen app"],
    ["Assistant", `<span id="ai-line" class="muted">checking…</span>`],
  ].map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  api("/api/ai/status").then((a) => {
    $("#ai-line").outerHTML = !a.model ? "model not installed"
      : `${esc(a.model.replace(/\.gguf$/, ""))}, on this tablet, offline · ${a.building ? "reading your papers…" : `${a.documents} papers and docs indexed`}
         <button class="small ghost" id="ai-reindex">Re-read papers</button>`;
    const b = $("#ai-reindex");
    if (b) b.onclick = async () => { await api("/api/ai/reindex", {}); toast("Re-reading your papers in the background"); };
  }).catch(() => {});
  const sec = [
    [s.host_only, "The platform only answers on this tablet, not on the Wi-Fi"],
    [true, "Websites can't send commands to it (cross-site protection)"],
    [true, "Strict browser security rules on every page"],
    [true, "Remote access only over SSH with your PC's key (no passwords)"],
    [s.github, "GitHub sign-in is stored inside Termux's private storage"],
    [null, "Set a screen lock PIN: ⊞ → Settings → Security → Screen lock"],
  ];
  $("#sys-security").innerHTML = sec.map(([ok, t]) =>
    `<li class="${ok === null ? "todo" : ok ? "ok" : "warn"}"><span class="mark">${ok === null ? "!" : ok ? "✓" : "✕"}</span>${t}</li>`).join("");
  const m = s.maint;
  $("#sys-tasks").innerHTML = Object.entries(s.tasks).map(([k, t]) => `
    <div class="maint-row"><div><b>${{ update: "Update the platform", backup: "Back up now", upgrade: "Upgrade all software", "build-os": "Rebuild the Lumen app" }[k]}</b>
      <span class="muted">${esc(t.label)}${k === "build-os" ? ". Then tap Install it, and Install on Android's screen." : ""}</span></div>
      <button data-task="${k}" ${!t.available || m.running ? "disabled" : ""}>${m.running === k ? "Running…" : "Run"}</button></div>`).join("");
  $("#sys-status").textContent = m.running ? `${m.running} running since ${m.started.slice(11, 16)}`
    : m.rc === null ? "" : m.rc === 0 ? "Last task finished OK" : `Last task ended with errors (code ${m.rc})`;
  if (!m.running && m.rc === 0 && /PhD-OS\.apk/.test(s.maint_log || "") && app) {
    $("#sys-status").innerHTML = `New Lumen app ready <a class="btn" href="phdos://install">Install it</a>`;
  }
  const log = s.maint_log || s.sync_log;
  $("#sys-log").hidden = !log;
  $("#sys-log").textContent = log;
  $("#sys-log").scrollTop = 1e9;
  clearTimeout(sysPoll);
  if (m.running && !$("#view-system").hidden) sysPoll = setTimeout(() => loadSystem().catch(() => {
    sysPoll = setTimeout(loadSystem, 4000);   // the server restarts after an update; try again
  }), 3000);
}
$("#sys-tasks").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-task]");
  if (!b) return;
  if (b.dataset.task === "upgrade" && !confirm("Upgrade all Termux and Debian software now? It can take 10 to 30 minutes on Wi-Fi.")) return;
  b.disabled = true;
  try { await api("/api/system/run", { task: b.dataset.task }); toast("Started"); }
  catch (err) { toast(err.message); }
  loadSystem().catch(() => {});
});

// ================================================================== ASSISTANT
// Streams newline-delimited JSON from /api/ai/ask: {sources}, then {t: text} pieces, then {done}.
async function askStream(body, onSources, onText) {
  const r = await fetch("/api/ai/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  const reader = r.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, i); buf = buf.slice(i + 1);
      if (!line.trim()) continue;
      const m = JSON.parse(line);
      if (m.sources) onSources(m.sources);
      if (m.via) document.querySelectorAll(".ai-via").forEach((e) => { e.textContent = m.via.where === "laptop" ? `Answered by ${m.via.model} on your laptop` : "Answered on this tablet (link your laptop for a bigger model)"; e.classList.toggle("lap", m.via.where === "laptop"); });
      if (m.t) onText(m.t);
      if (m.error) throw new Error(m.error);
    }
  }
}
function sourceLink(s, i) {
  const label = `[${i + 1}] ${esc(s.title || s.doc)}${s.page ? `, p. ${s.page}` : ""}`;
  if (s.doc.startsWith("repo:")) return `<a href="#" class="src" data-doc="${esc(s.doc.slice(5))}" title="${esc(s.text)}">${label}</a>`;
  if (s.kind === "medicine") return `<a class="src med" href="${esc(s.doc)}" title="${esc(s.text)}">${label}</a>`;
  if (s.kind === "arxiv") return `<a class="src web" href="${esc(s.doc)}" target="_blank" rel="noopener" title="${esc(s.text)}">${label}</a>`;
  if (s.doc.endsWith(".pdf")) return `<a class="src" href="${readerUrl(s.doc)}#p${s.page}" title="${esc(s.text)}">${label}</a>`;
  return `<span class="src" title="${esc(s.text)}">${label}</span>`;
}
const askDlg = $("#ask-dlg");
$("#ask-fab").onclick = async () => {
  askDlg.showModal();
  $("#ask-form").q.focus();
  try {
    const st = await api("/api/ai/status");
    $("#ask-scope").textContent = !st.model ? "The on-device model isn't installed yet."
      : st.building ? `Reading your papers… (${st.documents} done so far)`
      : st.laptop ? `Answers come only from your ${st.documents} papers and notes, written by ${st.laptop} on your laptop.`
      : `Answers come only from your ${st.documents} papers and notes, on this tablet. ${st.running ? "" : "First answer takes ~20 s while the model wakes up."}`;
  } catch { /* offline */ }
};
$("#ask-close").onclick = () => askDlg.close();
$("#ask-thread").addEventListener("click", (e) => {
  const q = e.target.closest("[data-q]");
  if (q) { e.preventDefault(); $("#ask-form").q.value = q.dataset.q; $("#ask-form").requestSubmit(); }
  const w = e.target.closest("[data-web]");
  if (w) { w.closest(".acts").remove(); askQ(w.dataset.web, "web"); return; }
  const mq = e.target.closest("[data-med]");
  if (mq) { mq.closest(".acts").remove(); askQ(mq.dataset.med, "med"); return; }
  const d = e.target.closest("a.src[data-doc]");
  if (d) { e.preventDefault(); askDlg.close(); openDoc(d.dataset.doc); }
});
$("#ask-form").q.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#ask-form").requestSubmit(); }
});
const NOT_FOUND = /(don't|do not|doesn't|does not) (cover|contain|mention)|can't answer|couldn't find|not (covered|mentioned)/i;
async function askQ(q, mode = "ask") {
  const f = $("#ask-form");
  f.querySelector("button").disabled = true;
  $(".ask-hint")?.remove();
  const th = $("#ask-thread");
  const where = { web: ["(arXiv)", "Searching arXiv…"], med: ["(medical reference)", "Searching the medical library…"] }[mode] || ["", "Searching your papers…"];
  th.insertAdjacentHTML("beforeend", `<div class="msg me">${esc(q)}${where[0] ? ` <span class="muted">${where[0]}</span>` : ""}</div>
    <div class="msg bot"><div class="ans"><span class="typing">${where[1]}</span></div><div class="srcs"></div></div>`);
  const bot = th.lastElementChild, ans = $(".ans", bot);
  let text = "";
  th.scrollTop = th.scrollHeight;
  try {
    await askStream({ question: q, mode },
      (srcs) => {
        $(".srcs", bot).innerHTML = srcs.map(sourceLink).join("");
        if (srcs.length) ans.innerHTML = `<span class="typing">Thinking…</span>`;
      },
      (t) => { text += t; ans.innerHTML = md.render(text); th.scrollTop = th.scrollHeight; });
    if (mode === "ask") {   // always offer to look beyond the library; first when nothing was found
      bot.insertAdjacentHTML("beforeend", `<div class="acts"><button class="small ${NOT_FOUND.test(text) ? "" : "ghost"}" data-web="${esc(q)}">Search arXiv for this</button>
        ${medReady ? `<button class="small ghost" data-med="${esc(q)}">Medical reference</button>` : ""}</div>`);
    } else if (mode === "med") {
      bot.insertAdjacentHTML("beforeend", `<p class="small-note med-note">From your offline reference library. Educational reference, not for patient care.</p>`);
    } else {
      bot.insertAdjacentHTML("beforeend", `<p class="muted small-note">From recent arXiv abstracts, not your library. Add a paper from Library → Add to keep it.</p>`);
    }
    th.scrollTop = th.scrollHeight;
  } catch (err) {
    ans.innerHTML = `<p class="bad">${esc(err.message)}</p>`;
  } finally { f.querySelector("button").disabled = false; }
}
$("#ask-form").onsubmit = (e) => {
  e.preventDefault();
  const q = e.target.q.value.trim();
  if (!q) return;
  e.target.q.value = "";
  askQ(q);
};

// ---- today's study plan: about 45 minutes, mixing kinds of work (retrieval, a lesson, reading, recall)
let pendingLesson = null;
async function buildPlan(d, heroDoc) {
  const key = "plan:" + todayISO();
  const done = new Set(JSON.parse(localStorage.getItem(key) || "[]"));
  const L = d.learn, n = L.due + L.new;
  const courses = (await api("/api/courses").catch(() => ({ courses: [] }))).courses;
  const lesson = courses.flatMap((c) => c.lessons.map((l) => ({ ...l, course: c.title }))).find((l) => !l.done);
  const recall = (d.continue || [])[1] || (d.continue || [])[0];
  const st = (await api("/api/plan/today").catch(() => ({}))).step;
  const items = [
    st && { id: "step:" + st.step_id, min: st.minutes, t: st.step, s: `${st.deadline} · ${st.days_left} days left`, go: () => (location.hash = "#research/plan") },
    n && { id: "cards", min: Math.min(15, Math.max(5, Math.ceil(n / 4))), t: "Review flashcards", s: `${n} cards due or new`, go: () => (location.hash = "#learn") },
    lesson && { id: "lesson:" + lesson.path, min: 10, t: "One lesson, as slides", s: `${lesson.title}`, go: () => { pendingLesson = lesson.path; pendingSub = "courses"; location.hash = "#learn"; } },
    heroDoc && { id: "read:" + heroDoc.doc, min: 15, t: heroDoc.verb, s: heroDoc.title, go: () => (location.href = readerUrl(heroDoc.doc, heroDoc.id)) },
    recall && { id: "recall:" + recall.doc, min: 5, t: "Recall without looking", s: `Write 3 lines on what you remember of ${recall.title || "your last paper"}, then check`, go: () => { location.hash = "#research/notebook"; } },
  ].filter(Boolean);
  if (!items.length) { $("#dayplan").innerHTML = `<h2>Today's plan</h2><p class="muted">Nothing planned yet. Add a deadline or a paper to read.</p>`; return; }
  const rd = items.find((x) => x.id.startsWith("read:"));
  if (rd) rd.min = Math.max(15, 45 - items.filter((x) => x !== rd).reduce((a, x) => a + x.min, 0));
  const total = items.reduce((a, x) => a + x.min, 0), left = items.filter((x) => !done.has(x.id));
  const box = $("#dayplan");
  box.hidden = false;
  box.innerHTML = `<div class="section-head"><h2>Today's plan</h2><span class="muted">${left.length ? `${left.reduce((a, x) => a + x.min, 0)} of ${total} min left` : "All done, well done"}</span></div>
    <ol class="plan-list">${items.map((x, i) => `<li class="${done.has(x.id) ? "done" : ""}" style="--i:${i}">
      <button class="plan-tick" data-tick="${esc(x.id)}" aria-label="Mark done">${done.has(x.id) ? "✓" : ""}</button>
      <button class="plan-go" data-go="${i}"><b>${esc(x.t)}</b><span class="muted">${esc(x.s)}</span></button><span class="pill">${x.min} min</span></li>`).join("")}</ol>`;
  box.onclick = (e) => {
    const tk = e.target.closest("[data-tick]"), go = e.target.closest("[data-go]");
    if (tk) { done.has(tk.dataset.tick) ? done.delete(tk.dataset.tick) : done.add(tk.dataset.tick); localStorage.setItem(key, JSON.stringify([...done])); buildPlan(d, heroDoc); }
    if (go) { const x = items[+go.dataset.go]; done.add(x.id); localStorage.setItem(key, JSON.stringify([...done])); x.go(); }
  };
}

// ================================================================== HOME: tiles + instant search
$("#tiles").addEventListener("click", (e) => {
  const t = e.target.closest("[data-tile]")?.dataset.tile;
  if (t === "ask") $("#ask-fab").click();
  if (t === "focus") $("#focus").scrollIntoView({ behavior: "smooth" });
  if (t === "cards") location.hash = "#learn";
  if (t === "discover") location.hash = "#library/discover";
});
let qsTimer = null, appsCache = null;
$("#qs").addEventListener("input", () => { clearTimeout(qsTimer); qsTimer = setTimeout(runSearch, 180); });
$("#qs").addEventListener("keydown", (e) => { if (e.key === "Escape") { e.target.value = ""; runSearch(); } });
document.addEventListener("click", (e) => { if (!e.target.closest(".qs-wrap")) $("#qs-results").hidden = true; });
async function runSearch() {
  const q = $("#qs").value.trim(), box = $("#qs-results");
  if (q.length < 2) { box.hidden = true; return; }
  const r = await api(`/api/search?q=${encodeURIComponent(q)}`).catch(() => ({}));
  if (OS && !appsCache) { try { appsCache = JSON.parse(OS.apps() || "[]"); } catch { appsCache = []; } }
  const apps = (appsCache || []).filter((a) => !a.hidden && a.label.toLowerCase().includes(q.toLowerCase())).slice(0, 5);
  const sec = (title, rows) => rows.length ? `<div class="qs-sec"><h4>${title}</h4>${rows.join("")}</div>` : "";
  const hl = (t) => esc(String(t || "").slice(0, 140));
  box.innerHTML = [
    sec("Papers", (r.papers || []).map((p) => `<a class="qs-row" href="${p.pdf ? readerUrl(p.pdf, p.id) : "#library"}"><b>${hl(p.title)}</b><span class="muted">${hl(p.authors)} ${p.year || ""}</span></a>`)),
    sec("Highlights", (r.highlights || []).map((h) => `<a class="qs-row" href="${readerUrl(h.doc, null)}#p${h.page}"><b>“${hl(h.text)}”</b><span class="muted">${hl(h.title || h.doc)}, p. ${h.page}${h.note ? " · " + hl(h.note) : ""}</span></a>`)),
    sec("Cards", (r.cards || []).map((c) => `<a class="qs-row" href="#learn"><b>${hl(c.front)}</b><span class="muted">${hl(c.deck)}</span></a>`)),
    sec("Deadlines", (r.deadlines || []).map((x) => `<a class="qs-row" href="#research"><b>${hl(x.title)}</b><span class="muted">${x.due}</span></a>`)),
    sec("Your explanations", (r.explanations || []).map((x) => `<a class="qs-row" href="#learn"><b>${hl(x.topic)}</b><span class="muted">${hl(x.text)}</span></a>`)),
    sec("Log", (r.log || []).map((x) => `<a class="qs-row" href="#today"><b>${hl(x.text)}</b><span class="muted">${x.day}</span></a>`)),
    sec("Lab notebook", (r.notebook || []).map((x) => `<a class="qs-row" href="#research" data-rsub="notebook"><b>${hl(x.text)}</b><span class="muted">${x.day}${x.project ? " · " + hl(x.project) : ""}</span></a>`)),
    sec("Meetings", (r.meetings || []).map((x) => `<a class="qs-row" href="#research" data-rsub="meetings"><b>${hl(x.notes)}</b><span class="muted">${hl(x.who)}, ${x.day}</span></a>`)),
    sec("Docs", (r.docs || []).map((x) => `<a class="qs-row" href="#" data-doc="${esc(x.path)}"><b>${hl(x.title || x.path)}</b><span class="muted">${hl(x.snippet || x.path)}</span></a>`)),
    sec("Apps", apps.map((a) => `<a class="qs-row" href="#" data-app="${esc(a.pkg)}"><b>${esc(a.label)}</b><span class="muted">App</span></a>`)),
  ].join("") || `<div class="qs-sec muted">Nothing found. <a href="#" id="qs-ask">Ask the assistant instead</a></div>`;
  box.hidden = false;
}
$("#qs-results").addEventListener("click", (e) => {
  const app = e.target.closest("[data-app]"), doc = e.target.closest("[data-doc]");
  if (app) { e.preventDefault(); OS?.launch(app.dataset.app); }
  const rs = e.target.closest("[data-rsub]");
  if (rs) resSub = rs.dataset.rsub;
  if (doc) { e.preventDefault(); openDoc(doc.dataset.doc); }
  if (e.target.id === "qs-ask") { e.preventDefault(); $("#ask-fab").click(); $("#ask-form").q.value = $("#qs").value; }
});

// ================================================================== THEME (auto: light by day, dark at night)
function applyTheme() {
  const pref = localStorage.getItem("theme") || "auto";
  const h = new Date().getHours() + new Date().getMinutes() / 60;
  const t = pref === "auto" ? (h >= 7 && h < 18.5 ? "light" : "dark") : pref;
  document.documentElement.dataset.theme = t;
}
applyTheme();
setInterval(applyTheme, 5 * 60000);
// the app knows the battery (Termux can't read it): report it on open and every 10 min while visible
function reportBattery() {
  if (!OS || document.hidden) return;
  try { api("/api/power/state", { screen: true, battery: JSON.parse(OS.battery()) }).catch(() => {}); } catch { /* old app */ }
}
reportBattery();
setInterval(reportBattery, 10 * 60000);
document.addEventListener("visibilitychange", reportBattery);

// ================================================================== CALENDAR
const CAL_KIND = {
  deadline: ["Deadline", "k-dead"], meeting: ["Meeting", "k-meet"], event: ["Event", "k-ev"], class: ["Class", "k-class"],
  lab: ["Lab", "k-lab"], conference: ["Conference", "k-conf"], plan: ["Study plan", "k-plan"], personal: ["Personal", "k-pers"],
  studied: ["Studied", "k-stud"], cards: ["Cards due", "k-cards"], review: ["Weekly review", "k-rev"],
};
const cal = { mode: localStorage.getItem("cal.mode") || "month", anchor: todayISO(), sel: todayISO(), items: [] };
const isoOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const dOf = (iso) => new Date(iso + "T12:00");
const addDays = (iso, n) => { const d = dOf(iso); d.setDate(d.getDate() + n); return isoOf(d); };
const monday = (iso) => { const d = dOf(iso); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return isoOf(d); };
function calRange() {
  if (cal.mode === "week") { const s = monday(cal.anchor); return [s, addDays(s, 6)]; }
  if (cal.mode === "agenda") return [cal.anchor, addDays(cal.anchor, 41)];
  const first = cal.anchor.slice(0, 8) + "01";
  const s = monday(first);
  return [s, addDays(s, 41)];
}
async function loadCalendar() {
  const [s, e] = calRange();
  cal.items = (await api(`/api/calendar?start=${s}&end=${e}`)).items;
  $$("#cal-mode button").forEach((b) => b.classList.toggle("on", b.dataset.cm === cal.mode));
  const a = dOf(cal.anchor);
  $("#cal-title").textContent = cal.mode === "month" ? a.toLocaleDateString(undefined, { month: "long", year: "numeric" })
    : cal.mode === "week" ? `Week of ${dOf(s).toLocaleDateString(undefined, { day: "numeric", month: "short" })}` : "Next 6 weeks";
  $("#cal-legend").innerHTML = ["deadline", "meeting", "event", "class", "lab", "plan", "studied", "cards"]
    .map((k) => `<span class="lg ${CAL_KIND[k][1]}"><i></i>${CAL_KIND[k][0]}</span>`).join("");
  const byDay = {};
  cal.items.forEach((x) => (byDay[x.day] = byDay[x.day] || []).push(x));
  const pill = (x) => `<div class="cev ${CAL_KIND[x.kind]?.[1] || "k-ev"}${x.done ? " done" : ""}" data-src="${x.src}" data-id="${x.id}" data-day="${x.day}">${x.start ? `<b>${x.start}</b> ` : ""}${esc(x.title)}</div>`;
  if (cal.mode === "agenda") {
    $("#cal-grid").innerHTML = Object.keys(byDay).sort().map((d) => `<div class="ag-day${d === todayISO() ? " today" : ""}"><h3>${dOf(d).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</h3>${byDay[d].map(pill).join("")}</div>`).join("")
      || `<p class="muted">Nothing in the next 6 weeks.</p>`;
  } else {
    const n = cal.mode === "week" ? 7 : 42, m = a.getMonth();
    const heads = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((x) => `<div class="cal-dow">${x}</div>`).join("");
    let cells = "";
    for (let i = 0; i < n; i++) {
      const d = addDays(s, i), list = byDay[d] || [], max = cal.mode === "week" ? 12 : 3;
      cells += `<div class="cal-cell${dOf(d).getMonth() !== m && cal.mode === "month" ? " other" : ""}${d === todayISO() ? " today" : ""}${d === cal.sel ? " sel" : ""}" data-d="${d}">
        <span class="dn">${dOf(d).getDate()}</span>${list.slice(0, max).map(pill).join("")}${list.length > max ? `<div class="more">+${list.length - max} more</div>` : ""}</div>`;
    }
    $("#cal-grid").innerHTML = `<div class="cal ${cal.mode}">${heads}${cells}</div>`;
  }
  renderCalDay();
}
function renderCalDay() {
  const list = cal.items.filter((x) => x.day === cal.sel);
  $("#cal-day").innerHTML = `<div class="section-head"><h2>${dOf(cal.sel).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</h2>
    <button class="small" data-newon="${cal.sel}">+ Add</button></div>` + (list.map((x) => `<div class="cal-li ${CAL_KIND[x.kind]?.[1] || ""}" data-src="${x.src}" data-id="${x.id}" data-day="${x.day}">
      <i></i><div><b>${x.start ? `${x.start}${x.end ? "–" + x.end : ""} · ` : ""}${esc(x.title)}</b><span class="muted">${CAL_KIND[x.kind]?.[0] || x.kind}${x.repeat ? ` · every ${x.repeat === "weekly" ? "week" : "day"}` : ""}${x.note ? " · " + esc(x.note.slice(0, 120)) : ""}</span></div></div>`).join("")
    || `<p class="muted">Nothing on this day.</p>`);
}
function openEvent(x = {}) {
  const f = $("#ev-form");
  f.reset();
  f.id.value = x.id || ""; f.title.value = x.title || ""; f.day.value = x.day || cal.sel;
  f.start.value = x.start || ""; f.end.value = x.end || ""; f.kind.value = x.kind || "event";
  f.repeat.value = x.repeat || ""; f.until.value = x.until || ""; f.note.value = x.note || "";
  $("#ev-title").textContent = x.id ? "Edit event" : "New event";
  $("#ev-del").hidden = !x.id;
  $("#ev-phone").hidden = !(OS && OS.addToCalendar);
  $("#ev-dlg").showModal();
}
function calClick(e) {
  const ev = e.target.closest("[data-src]");
  if (ev) {
    e.stopPropagation();
    const x = cal.items.find((i) => i.src === ev.dataset.src && String(i.id) === ev.dataset.id && i.day === ev.dataset.day);
    if (!x) return;
    if (x.src === "event") return openEvent(x);
    if (x.src === "step") { location.hash = "#research/plan"; return; }
    location.hash = { deadline: "#today", meeting: "#research", log: "#research", cards: "#learn", review: "#research" }[x.src] || "#today";
    if (x.src === "meeting" || x.src === "log" || x.src === "review") resSub = x.src === "meeting" ? "meetings" : "week";
    return;
  }
  const cell = e.target.closest("[data-d]");
  if (cell) {
    if (cal.sel === cell.dataset.d && e.detail >= 2) return openEvent({ day: cell.dataset.d });
    cal.sel = cell.dataset.d;
    $$(".cal-cell").forEach((c) => c.classList.toggle("sel", c.dataset.d === cal.sel));
    renderCalDay();
  }
  const nw = e.target.closest("[data-newon]");
  if (nw) openEvent({ day: nw.dataset.newon });
}
$("#cal-grid").addEventListener("click", calClick);
$("#cal-day").addEventListener("click", calClick);
$("#cal-mode").onclick = (e) => { const b = e.target.closest("[data-cm]"); if (!b) return; cal.mode = b.dataset.cm; localStorage.setItem("cal.mode", cal.mode); loadCalendar(); };
const calStep = (dir) => {
  if (cal.mode === "month") { const d = dOf(cal.anchor.slice(0, 8) + "01"); d.setMonth(d.getMonth() + dir); cal.anchor = isoOf(d); }
  else cal.anchor = addDays(cal.anchor, dir * (cal.mode === "week" ? 7 : 42));
  loadCalendar();
};
$("#cal-prev").onclick = () => calStep(-1);
$("#cal-next").onclick = () => calStep(1);
$("#cal-today").onclick = () => { cal.anchor = cal.sel = todayISO(); loadCalendar(); };
$("#cal-add").onclick = () => openEvent({ day: cal.sel });
$("#ev-cancel").onclick = () => $("#ev-dlg").close();
$("#ev-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/calendar", { id: f.id.value ? +f.id.value : null, title: f.title.value, day: f.day.value, start: f.start.value,
    end: f.end.value, kind: f.kind.value, repeat: f.repeat.value, until: f.until.value, note: f.note.value });
  $("#ev-dlg").close();
  cal.sel = f.day.value;
  toast("Saved");
  loadCalendar();
};
$("#ev-del").onclick = async () => {
  const f = $("#ev-form");
  if (!confirm("Delete this event" + (f.repeat.value ? " and all its repeats" : "") + "?")) return;
  await api("/api/calendar/delete", { id: +f.id.value });
  $("#ev-dlg").close();
  loadCalendar();
};
$("#ev-phone").onclick = () => {
  const f = $("#ev-form");
  const t0 = new Date(`${f.day.value}T${f.start.value || "09:00"}`), t1 = new Date(`${f.day.value}T${f.end.value || f.start.value || "10:00"}`);
  OS.addToCalendar(f.title.value, t0.getTime(), Math.max(t1.getTime(), t0.getTime() + 1800000), !f.start.value, f.note.value);
};

// ================================================================== LEARN
let pendingSub = null;
async function loadLearn() {
  const s = await api("/api/learn/stats");
  $("#learn-stats").innerHTML = [
    [s.due, "due now"], [s.new, "new today"], [s.reviewed_today, "reviewed today"],
    [`${s.learned} / ${s.total}`, "cards learned"],
  ].map(([b, t]) => `<div class="stat"><b>${b}</b><span>${t}</span></div>`).join("");
  showSub(pendingSub || currentSub || "review");
  pendingSub = null;
}
let currentSub = null;
function showSub(sub) {
  currentSub = sub;
  $$("#learn-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.sub === sub));
  $$("#view-learn .sub").forEach((d) => (d.hidden = d.id !== `sub-${sub}`));
  ({ review: startReview, quiz: setupQuiz, explain: loadExplain, gaps: loadGaps, decks: loadDecks, courses: loadCourses, videos: () => window.loadVideos() })[sub]()
    .catch((e) => toast(e.message));
}
$("#learn-tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) showSub(b.dataset.sub); };

// --- courses: lessons you read in order, a self-check quiz, and flashcards from it
let courseList = [];
async function loadCourses() {
  courseList = (await api("/api/courses")).courses;
  $("#courses-box").innerHTML = courseList.map((c) => {
    const done = c.lessons.filter((l) => l.done).length;
    const pct = c.lessons.length ? Math.round((100 * done) / c.lessons.length) : 0;
    return `<div class="card course" data-slug="${esc(c.slug)}">
      <div class="section-head"><h2>${esc(c.title)}</h2><span class="muted">${done} of ${c.lessons.length} lessons</span></div>
      ${c.subtitle ? `<p class="muted">${esc(c.subtitle)}</p>` : ""}
      <div class="bar"><i style="width:${pct}%"></i></div>
      <ol class="lessons">${c.lessons.map((l) => `<li class="${l.done ? "done" : ""}">
        <input type="checkbox" class="sw-sm" data-file="${esc(l.file)}" ${l.done ? "checked" : ""} aria-label="Done">
        <a href="#" data-path="${esc(l.path)}">${esc(l.title)}</a></li>`).join("")}</ol>
      <div class="row">
        ${c.quiz.length ? `<button class="small" data-act="quiz">Self-check quiz (${c.quiz.length})</button>` : ""}
        ${c.quiz.length ? `<button class="small ghost" data-act="cards">${c.cards ? `${c.cards} flashcards made · add new ones` : "Turn the quiz into flashcards"}</button>` : ""}
        <button class="small ghost" data-act="ask">Ask about this course</button>
      </div>
      <div class="course-quiz"></div>
      <p class="small-note">Educational material, not for patient care.</p></div>`;
  }).join("") || `<p class="muted">No courses yet.</p>`;
  if (pendingLesson) { const p = pendingLesson; pendingLesson = null; $(`#courses-box a[data-path="${CSS.escape(p)}"]`)?.click(); }
}
$("#courses-box").addEventListener("click", async (e) => {
  const card = e.target.closest(".course");
  if (!card) return;
  const c = courseList.find((x) => x.slug === card.dataset.slug);
  const lesson = e.target.closest("a[data-path]");
  if (lesson) {
    e.preventDefault();
    const li = c.lessons.findIndex((l) => l.path === lesson.dataset.path), L = c.lessons[li], next = c.lessons[li + 1];
    return openDeckDoc(L.path, {
      quiz: c.quiz.filter((q) => q.lesson === L.file),
      end: { h: "End of lesson", html: `<p>${esc(L.title)}</p><p class="row"><button class="btn" data-deck-done>Mark done${next ? " and start the next lesson" : ""}</button></p>
        <p class="small-note">Educational material, not for patient care.</p>` },
      onClick: async (ev, close) => {
        if (!ev.target.closest("[data-deck-done]")) return;
        const done = c.lessons.filter((l) => l.done).map((l) => l.file);
        if (!done.includes(L.file)) await api("/api/courses/done", { slug: c.slug, file: L.file, done: true });
        close();
        await loadCourses();
        if (next) $(`#courses-box [data-path="${CSS.escape(next.path)}"]`)?.click();
      } });
  }
  const act = e.target.closest("[data-act]")?.dataset.act;
  if (act === "cards") {
    const r = await api("/api/courses/cards", { slug: c.slug });
    toast(r.added ? `${r.added} flashcards added to "${c.deck}"` : "All quiz questions are already flashcards");
    loadCourses();
  }
  if (act === "ask") { $("#ask-fab").click(); $("#ask-form").q.value = ""; $("#ask-form").q.placeholder = `Ask about ${c.title}`; }
  if (act === "quiz") runCourseQuiz(card.querySelector(".course-quiz"), c, 0, 0);
  const opt = e.target.closest("[data-opt]");
  if (opt) {
    const box = card.querySelector(".course-quiz"), i = +box.dataset.i, q = c.quiz[i];
    const right = +opt.dataset.opt === q.answer;
    box.querySelectorAll("[data-opt]").forEach((b) => { b.disabled = true; b.classList.toggle("right", +b.dataset.opt === q.answer); });
    if (!right) opt.classList.add("wrong");
    box.insertAdjacentHTML("beforeend", `<div class="explain">${right ? "Correct. " : ""}${md.render(q.explain || "")}</div>
      <button class="small" data-next>${i + 1 < c.quiz.length ? "Next question" : "Finish"}</button>`);
    box.dataset.score = +box.dataset.score + (right ? 1 : 0);
  }
  if (e.target.closest("[data-next]")) {
    const box = card.querySelector(".course-quiz");
    runCourseQuiz(box, c, +box.dataset.i + 1, +box.dataset.score);
  }
  if (e.target.closest("[data-reveal]")) e.target.closest(".course-quiz").querySelector(".explain").hidden = false;
});
$("#courses-box").addEventListener("change", async (e) => {
  const f = e.target.dataset.file;
  if (!f) return;
  await api("/api/courses/done", { slug: e.target.closest(".course").dataset.slug, file: f, done: e.target.checked });
  loadCourses();
});
function runCourseQuiz(box, c, i, score) {
  box.dataset.i = i; box.dataset.score = score;
  if (i >= c.quiz.length) { box.innerHTML = `<p><b>${score} of ${c.quiz.filter((q) => q.options?.length).length}</b> right. Turn the quiz into flashcards to keep it fresh.</p>`; return; }
  const q = c.quiz[i];
  box.innerHTML = `<p class="muted">Question ${i + 1} of ${c.quiz.length}</p><p><b>${esc(q.q)}</b></p>` + (q.options?.length
    ? `<div class="opts">${q.options.map((o, k) => `<button class="ghost opt" data-opt="${k}">${esc(o)}</button>`).join("")}</div>`
    : `<button class="small ghost" data-reveal>Show the model answer</button><div class="explain" hidden>${md.render(q.explain || "")}</div>
       <button class="small" data-next>Next question</button>`);
}

// --- review (spaced repetition)
let rq = [];
async function startReview(deck) {
  const q = await api(`/api/learn/queue${deck ? `?deck=${encodeURIComponent(deck)}` : ""}`);
  rq = shuffle([...q.due]).concat(q.new);
  nextCard();
}
function nextCard() {
  const box = $("#review-box");
  if (!rq.length) {
    box.innerHTML = `<div class="card done-card"><h2>All done for now</h2>
      <p class="muted">Cards come back on the day they are due. Try a quiz, explain a paper, or read.</p></div>`;
    return;
  }
  const c = rq[0];
  const isNew = c.due === null;
  if (c.kind === "mcq") {
    const order = shuffle(c.options.map((o, i) => i));
    box.innerHTML = `<div class="card flash"><div class="deck">${esc(c.deck)}${isNew ? " · new" : ""} · ${rq.length} left</div>
      <p class="front">${nl2br(c.front)}</p>
      <div class="options">${order.map((i) => `<button class="opt ghost" data-i="${i}">${esc(c.options[i])}</button>`).join("")}</div>
      <div id="mcq-after"></div></div>`;
    $$(".opt", box).forEach((b) => (b.onclick = () => {
      const ok = +b.dataset.i === c.answer;
      $$(".opt", box).forEach((x) => { x.disabled = true; if (+x.dataset.i === c.answer) x.classList.add("right"); });
      if (!ok) b.classList.add("wrong");
      $("#mcq-after").innerHTML = `<p class="back">${nl2br(c.back)}</p>
        <div class="grades">${ok ? gradeBtns([2, 3, 1]) : gradeBtns([0])}</div>`;
      bindGrades(c);
    }));
  } else {
    box.innerHTML = `<div class="card flash"><div class="deck">${esc(c.deck)}${isNew ? " · new" : ""} · ${rq.length} left</div>
      <p class="front">${nl2br(c.front)}</p>
      <p class="muted">Answer in your head (or out loud) first.</p>
      <button id="reveal">Show answer</button><div id="answer"></div></div>`;
    $("#reveal").onclick = () => {
      $("#reveal").remove();
      $("#answer").innerHTML = `<p class="back">${nl2br(c.back)}</p><div class="grades">${gradeBtns([0, 1, 2, 3])}</div>`;
      bindGrades(c);
    };
  }
}
const GRADE = { 0: ["Again", "bad"], 1: ["Hard", "warn"], 2: ["Good", "good"], 3: ["Easy", "accent"] };
const ivl = (d) => (d === 0 ? "today" : d < 31 ? `${d} d` : d < 365 ? `${Math.round(d / 30)} mo` : `${(d / 365).toFixed(1)} y`);
const gradeBtns = (gs) => gs.map((g) => `<button class="grade ${GRADE[g][1]}" data-g="${g}">${GRADE[g][0]}${
  rq[0]?.next ? `<small class="ivl">${ivl(rq[0].next[g])}</small>` : ""}</button>`).join("");
function bindGrades(c) {
  $$(".grade").forEach((b) => (b.onclick = async () => {
    const g = +b.dataset.g;
    await api("/api/learn/review", { id: c.id, grade: g });
    rq.shift();
    if (g === 0) rq.splice(Math.min(rq.length, 3), 0, { ...c, due: todayISO(), next: undefined }); // see it again soon
    nextCard();
    api("/api/learn/stats").then((s) => {
      const b0 = $$("#learn-stats .stat b");
      if (b0.length) { b0[0].textContent = s.due; b0[1].textContent = s.new; b0[2].textContent = s.reviewed_today; b0[3].textContent = `${s.learned} / ${s.total}`; }
    });
  }));
}
document.addEventListener("keydown", (e) => {
  if ($("#view-learn").hidden || currentSub !== "review" || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  if (e.key === " " && $("#reveal")) { e.preventDefault(); $("#reveal").click(); }
  const g = { 1: 0, 2: 1, 3: 2, 4: 3 }[e.key];
  if (g !== undefined) { const b = $(`.grade[data-g="${g}"]`); if (b) b.click(); }
});

// --- quiz
async function setupQuiz() {
  const decks = await api("/api/learn/decks");
  const sel = $("#quiz-deck");
  sel.innerHTML = `<option value="">All papers</option>` + decks.filter((d) => d.deck.startsWith("Paper: "))
    .map((d) => `<option value="${esc(d.deck)}">${esc(d.deck.slice(7))}</option>`).join("");
}
$("#quiz-start").onclick = async () => {
  const qs = await api(`/api/learn/quiz?n=10${$("#quiz-deck").value ? `&deck=${encodeURIComponent($("#quiz-deck").value)}` : ""}`);
  let i = 0, score = 0;
  const box = $("#quiz-box");
  const ask = () => {
    if (i >= qs.length) {
      box.innerHTML = `<div class="card done-card"><h2>${score} / ${qs.length}</h2>
        <p class="muted">Wrong answers were marked "Again", so those cards come back in your reviews.</p></div>`;
      return;
    }
    const c = qs[i];
    const order = shuffle(c.options.map((o, k) => k));
    box.innerHTML = `<div class="card flash"><div class="deck">${esc(c.deck)} · ${i + 1} of ${qs.length}</div>
      <p class="front">${nl2br(c.front)}</p>
      <div class="options">${order.map((k) => `<button class="opt ghost" data-i="${k}">${esc(c.options[k])}</button>`).join("")}</div>
      <div id="q-after"></div></div>`;
    $$(".opt", box).forEach((b) => (b.onclick = async () => {
      const ok = +b.dataset.i === c.answer;
      if (ok) score++;
      $$(".opt", box).forEach((x) => { x.disabled = true; if (+x.dataset.i === c.answer) x.classList.add("right"); });
      if (!ok) b.classList.add("wrong");
      await api("/api/learn/review", { id: c.id, grade: ok ? 2 : 0 });
      $("#q-after").innerHTML = `<p class="back">${nl2br(c.back)}</p><button id="q-next">Next</button>`;
      $("#q-next").onclick = () => { i++; ask(); };
    }));
  };
  if (!qs.length) { box.innerHTML = `<p class="muted">No quiz questions yet.</p>`; return; }
  ask();
};

// --- explain it (self-explanation)
let explainPapers = [];
async function loadExplain() {
  if (!lib) lib = await api("/api/library");
  explainPapers = lib.papers.filter((p) => p.status !== "to-read");
  const others = lib.papers.filter((p) => p.status === "to-read");
  const sel = $("#explain-paper");
  const keep = sel.value;
  sel.innerHTML = `<option value="">A paper…</option>` +
    (explainPapers.length ? `<optgroup label="Reading or read">${explainPapers.map((p) => `<option value="${p.id}">${esc(p.title)}</option>`).join("")}</optgroup>` : "") +
    `<optgroup label="Not started">${others.map((p) => `<option value="${p.id}">${esc(p.title)}</option>`).join("")}</optgroup>`;
  sel.value = keep;
  const items = await api("/api/learn/explanations");
  $("#explain-list").innerHTML = items.map((x) => `
    <details class="card"><summary><b>${esc(x.topic)}</b> <span class="muted">${new Date(x.created).toLocaleDateString()}</span>
      ${x.rating ? `<span class="pill ${x.rating}">${esc(x.rating)}</span>` : ""}</summary>
      <p class="pre">${esc(x.text)}</p></details>`).join("") || `<p class="muted">None yet.</p>`;
}
function startExplain(paperId) {
  pendingSub = "explain";
  location.hash = "#learn";
  if (!$("#view-learn").hidden) showSub("explain");
  setTimeout(() => { $("#explain-paper").value = String(paperId); $("#explain-text").focus(); }, 300);
}
$("#explain-save").onclick = async () => {
  const pid = $("#explain-paper").value;
  const paper = lib && lib.papers.find((p) => String(p.id) === pid);
  const topic = paper ? paper.title : $("#explain-topic").value.trim();
  const text = $("#explain-text").value.trim();
  if (!topic) return toast("Pick a paper or type a concept");
  if (!text) return toast("Write your explanation first");
  const { id } = await api("/api/learn/explain", { topic, paper_id: paper ? paper.id : null, text });
  const r = await api(`/api/search?q=${encodeURIComponent(paper ? paper.title.slice(0, 40) : topic)}`);
  const ref = paper ? `<p><b>Why it matters (library):</b> ${esc(paper.why)}</p>` : "";
  $("#explain-compare").innerHTML = `<div class="compare"><h3>Compare with the reference</h3>${ref}
    ${r.docs.slice(0, 4).map((h) => `<p><a href="#" data-doc="${esc(h.path)}" data-anchor="${esc(h.section)}">${esc(h.section || h.path)}</a>
      <span class="muted">${esc(h.path)}</span><br>…${esc(h.snippet)}…</p>`).join("") || (ref ? "" : `<p class="muted">No reference found in the docs; check the paper itself.</p>`)}
    <p>How close was your explanation?</p>
    <div class="row">${[["got-it", "Got it"], ["partly", "Partly"], ["missed", "Missed key points"]]
      .map(([v, t]) => `<button class="small ghost" data-rate="${v}">${t}</button>`).join("")}</div></div>`;
  $$("#explain-compare [data-rate]").forEach((b) => (b.onclick = async () => {
    await api("/api/learn/explain/rate", { id, rating: b.dataset.rate });
    toast(b.dataset.rate === "got-it" ? "Nice" : "Saved: it will show up in Gaps");
    $("#explain-text").value = ""; $("#explain-compare").innerHTML = "";
    loadExplain();
  }));
  $$("#explain-compare [data-doc]").forEach((a) => (a.onclick = (e) => { e.preventDefault(); openDoc(a.dataset.doc, a.dataset.anchor); }));
};

// --- gaps
async function loadGaps() {
  const g = await api("/api/learn/gaps");
  const pct = (x) => (x == null ? "–" : `${Math.round(100 * x)}%`);
  $("#gaps-box").innerHTML = `
    <div class="card"><h2>Weakest decks (last 30 days)</h2>
      ${g.weak_decks.length ? g.weak_decks.map((d) => `<div class="gap-row"><span>${esc(d.deck)}</span>
        <span class="muted">${pct(d.recall)} recall · ${d.lapses} lapses</span>
        <button class="small ghost" data-deck="${esc(d.deck)}">Review this deck</button></div>`).join("")
        : `<p class="muted">Review some cards first.</p>`}</div>
    <div class="card"><h2>Cards you keep forgetting</h2>
      ${g.leeches.length ? g.leeches.map((c) => `<details><summary>${esc(c.front.split("\n").pop())} <span class="muted">${c.lapses}×</span></summary>
        <p class="back">${nl2br(c.back)}</p></details>`).join("") : `<p class="muted">None so far.</p>`}</div>
    <div class="card"><h2>Papers you've read but not explained</h2>
      ${g.unexplained.length ? g.unexplained.map((p) => `<div class="gap-row"><span>${esc(p.title)}</span>
        <button class="small ghost" data-explain="${p.id}">Explain it</button></div>`).join("")
        : `<p class="muted">Mark papers as reading or done in the Library first.</p>`}</div>
    <div class="card"><h2>Explanations you rated partly or missed</h2>
      ${g.missed.length ? g.missed.map((m) => `<div class="gap-row"><span>${esc(m.topic)}</span>
        <span class="muted">${new Date(m.created).toLocaleDateString()}</span></div>`).join("") : `<p class="muted">None.</p>`}</div>`;
}
$("#gaps-box").addEventListener("click", (e) => {
  const d = e.target.closest("[data-deck]");
  if (d) { showSub("review"); startReview(d.dataset.deck); return; }
  const x = e.target.closest("[data-explain]");
  if (x) startExplain(+x.dataset.explain);
});

// --- decks and your own cards
async function loadDecks() {
  const decks = await api("/api/learn/decks");
  const pct = (x) => (x == null ? "–" : `${Math.round(100 * x)}%`);
  $("#decks-box").innerHTML = `<div class="card"><table class="decks"><thead><tr><th>Deck</th><th>Cards</th><th>Unseen</th><th>Due</th><th>Recall</th><th></th></tr></thead><tbody>
    ${decks.map((d) => `<tr><td>${esc(d.deck)}</td><td>${d.cards}</td><td>${d.unseen}</td><td>${d.due}</td><td>${pct(d.recall)}</td>
      <td><button class="small ghost" data-deck="${esc(d.deck)}">Study</button></td></tr>`).join("")}</tbody></table></div>`;
  $("#deck-names").innerHTML = decks.map((d) => `<option value="${esc(d.deck)}">`).join("");
  $("#new-per-day").value = (await api("/api/learn/stats")).new_per_day;
}
$("#decks-box").addEventListener("click", (e) => {
  const d = e.target.closest("[data-deck]");
  if (d) { showSub("review"); startReview(d.dataset.deck); }
});
$("#card-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/learn/card", { deck: f.deck.value, front: f.front.value, back: f.back.value });
  f.front.value = ""; f.back.value = "";
  toast("Card added");
  loadDecks();
};
$("#new-per-day").onchange = async (e) => {
  await api("/api/learn/settings", { new_per_day: +e.target.value });
  toast("Saved");
};

// ================================================================== RESEARCH
let research = null, pollTimer = null;
// ================================================================== WEEK / NOTEBOOK / MEETINGS
let resSub = "week", wkOffset = 0, wkData = null;
function showResSub(sub) {
  resSub = sub;
  $$("#res-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.rsub === sub));
  $$("#view-research .rsub").forEach((d) => (d.hidden = d.id !== `rsub-${sub}`));
  ({ thesis: () => window.loadThesis(), experiments: () => window.loadExperiments(), claims: () => window.loadClaims(),
     plan: async () => window.loadPlan && window.loadPlan(), week: loadWeek, notebook: loadNotebook, meetings: loadMeetings, sketch: () => window.loadSketch(), work: async () => {} })[sub]().catch((e) => toast(e.message));
}
$("#res-tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) showResSub(b.dataset.rsub); };
const fmtH = (m) => `${(m / 60).toFixed(1)} h`;
const fmtDay = (d, o = { day: "numeric", month: "short" }) => new Date(d + "T12:00").toLocaleDateString(undefined, o);

async function loadWeek() {
  const w = wkData = await api(`/api/week?offset=${wkOffset}`);
  $("#wk-title").textContent = wkOffset === 0 ? "This week" : `Week of ${fmtDay(w.start)}`;
  const tr = w.trend || [];
  const spark = (key, label, unit) => {
    const max = Math.max(1, ...tr.map((x) => x[key]));
    const last = tr.length ? tr[tr.length - 1][key] : 0;
    return `<div class="wk-sp"><div class="wk-sp-head"><span>${label}</span><b>${last}${unit}</b></div>
      <div class="wk-bars">${tr.map((x, i) => `<i class="${i === tr.length - 1 ? "now" : ""}" style="height:${Math.max(3, Math.round(100 * x[key] / max))}%"
        title="Week of ${fmtDay(x.week)}: ${x[key]}${unit}"></i>`).join("")}</div></div>`;
  };
  $("#wk-trend").innerHTML = spark("hours", "Study hours", " h") + spark("cards", "Cards reviewed", "") +
    spark("words", "Thesis words", "") + spark("runs", "Experiment runs", "");
  $("#wk-next").disabled = wkOffset >= 0;
  const diff = w.minutes - w.prev_minutes;
  $("#wk-stats").innerHTML = [
    [fmtH(w.minutes), `studied${w.prev_minutes ? ` (${diff >= 0 ? "+" : "-"}${fmtH(Math.abs(diff))} vs the week before)` : ""}`],
    [`${w.days_logged} / 7`, "days with a log entry"],
    [`${w.papers_opened.length}`, "papers read"],
    [`${w.cards_reviewed}`, "cards reviewed"],
    [`${w.highlights + w.notebook}`, "highlights and notebook entries"],
  ].map(([b, t]) => `<div class="stat"><b>${b}</b><span>${t}</span></div>`).join("");
  const max = Math.max(1, ...Object.values(w.by_tag));
  $("#wk-tags").innerHTML = Object.entries(w.by_tag).map(([t, m]) => `<div class="hbar"><span>${esc(t)}</span>
    <div><i style="width:${(100 * m) / max}%"></i></div><b>${fmtH(m)}</b></div>`).join("")
    || `<p class="muted">Nothing logged yet. Focus sessions are logged by themselves.</p>`;
  $("#wk-up").innerHTML = [
    ...w.upcoming.map((d) => `<div class="li"><b>${esc(d.title)}</b><span class="muted">${fmtDay(d.due)} · ${daysUntil(d.due)} days</span></div>`),
    ...w.open_actions.map((a) => `<div class="li"><b>${esc(a.text)}</b><span class="muted">action from the meeting on ${fmtDay(a.meeting)}</span></div>`),
  ].join("") || `<p class="muted">Nothing due.</p>`;
  $("#wk-papers").innerHTML = w.papers_opened.map((p) => `<a class="li" href="${readerUrl(p.doc, null)}"><b>${esc(p.title || p.doc.split("/").pop())}</b>
    <span class="muted">page ${p.page}${p.pages ? ` of ${p.pages}` : ""}</span></a>`).join("") || `<p class="muted">None this week.</p>`;
  const f = $("#wk-form");
  ["well", "stuck", "next"].forEach((k) => (f[k].value = w.reflection[k] || ""));
  $("#wk-saved").textContent = "";
}
$("#wk-prev").onclick = () => { wkOffset--; loadWeek(); };
$("#wk-next").onclick = () => { if (wkOffset < 0) { wkOffset++; loadWeek(); } };
$("#wk-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/week/reflect", { key: wkData.key, well: f.well.value, stuck: f.stuck.value, next: f.next.value });
  $("#wk-saved").textContent = "Saved";
};

let nbTimer = null;
async function loadNotebook() {
  const d = await api(`/api/notebook?q=${encodeURIComponent($("#nb-q").value)}`);
  if (!$("#nb-form").day.value) $("#nb-form").day.value = todayISO();
  $("#nb-projects").innerHTML = d.projects.map((p) => `<option value="${esc(p)}">`).join("");
  let last = "";
  $("#nb-list").innerHTML = d.entries.map((x) => {
    const head = x.day !== last ? `<h3 class="nb-day">${fmtDay(x.day, { weekday: "short", day: "numeric", month: "short", year: "numeric" })}</h3>` : "";
    last = x.day;
    return `${head}<div class="card nb ${x.kind}" data-id="${x.id}"><div class="nb-meta"><span class="tag">${x.kind}</span>${x.project ? `<span class="muted">${esc(x.project)}</span>` : ""}
      <button class="small ghost nb-del" title="Delete">Delete</button></div><div class="md">${md.render(x.text)}</div></div>`;
  }).join("") || `<p class="muted">Your lab notebook is empty. Write down every experiment, result and idea with the date: you will need it for the thesis.</p>`;
}
$("#nb-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  await api("/api/notebook", { text: f.text.value, day: f.day.value, project: f.project.value, kind: f.kind.value });
  f.text.value = "";
  loadNotebook();
};
$("#nb-q").addEventListener("input", () => { clearTimeout(nbTimer); nbTimer = setTimeout(loadNotebook, 200); });
$("#nb-list").addEventListener("click", async (e) => {
  const b = e.target.closest(".nb-del");
  if (!b || !confirm("Delete this notebook entry?")) return;
  await api("/api/notebook/delete", { id: +b.closest(".nb").dataset.id });
  loadNotebook();
});

let mtList = [];
function actRow(a = {}) {
  return `<div class="row act"><input type="checkbox" ${a.done ? "checked" : ""} aria-label="Done">
    <input class="grow" placeholder="Action" value="${esc(a.text || "")}"><input type="date" value="${esc(a.due || "")}" aria-label="Due"></div>`;
}
async function loadMeetings() {
  mtList = (await api("/api/meetings")).meetings;
  $("#mt-list").innerHTML = mtList.map((m) => `<div class="card mt" data-id="${m.id}">
    <div class="section-head"><h2>${esc(m.who)} · ${fmtDay(m.day, { day: "numeric", month: "short", year: "numeric" })}</h2>
      <span class="row"><button class="small ghost" data-edit>Edit</button><button class="small ghost" data-del>Delete</button></span></div>
    ${m.agenda ? `<h3>Agenda</h3><div class="md">${md.render(m.agenda)}</div>` : ""}
    ${m.notes ? `<h3>Notes</h3><div class="md">${md.render(m.notes)}</div>` : ""}
    ${m.actions.length ? `<h3>Actions</h3><ul class="checks">${m.actions.map((a, i) => `<li><label><input type="checkbox" data-act="${i}" ${a.done ? "checked" : ""}>
      ${esc(a.text)}${a.due ? ` <span class="muted">by ${a.due}</span>` : ""}</label></li>`).join("")}</ul>` : ""}</div>`).join("")
    || `<p class="muted">No meetings yet. Before each meeting, write the agenda here; after it, the notes and the actions.</p>`;
}
function editMeeting(m = {}) {
  const f = $("#mt-form");
  f.hidden = false;
  f.id.value = m.id || ""; f.day.value = m.day || todayISO(); f.who.value = m.who || "Supervisor";
  f.agenda.value = m.agenda || ""; f.notes.value = m.notes || "";
  $("#mt-actions").innerHTML = (m.actions && m.actions.length ? m.actions : [{}]).map(actRow).join("");
  f.scrollIntoView({ behavior: "smooth" });
}
$("#mt-new").onclick = () => editMeeting();
$("#mt-cancel").onclick = () => { $("#mt-form").hidden = true; };
$("#mt-add-act").onclick = () => $("#mt-actions").insertAdjacentHTML("beforeend", actRow());
$("#mt-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  const actions = $$("#mt-actions .act").map((row) => {
    const [d, t, due] = row.querySelectorAll("input");
    return { done: d.checked, text: t.value, due: due.value };
  });
  await api("/api/meetings", { id: f.id.value ? +f.id.value : null, day: f.day.value, who: f.who.value,
    agenda: f.agenda.value, notes: f.notes.value, actions });
  f.hidden = true;
  toast("Meeting saved");
  loadMeetings();
};
$("#mt-list").addEventListener("click", async (e) => {
  const card = e.target.closest(".mt");
  if (!card) return;
  const m = mtList.find((x) => x.id === +card.dataset.id);
  if (e.target.closest("[data-edit]")) editMeeting(m);
  if (e.target.closest("[data-del]") && confirm("Delete this meeting?")) {
    await api("/api/meetings/delete", { id: m.id });
    loadMeetings();
  }
});
$("#mt-list").addEventListener("change", async (e) => {
  const i = e.target.dataset.act;
  if (i === undefined) return;
  const m = mtList.find((x) => x.id === +e.target.closest(".mt").dataset.id);
  m.actions[+i].done = e.target.checked;
  await api("/api/meetings", m);
});

async function loadResearch() {
  if (routeArgs.sub && $(`#res-tabs [data-rsub="${routeArgs.sub}"]`)) resSub = routeArgs.sub;
  showResSub(resSub);
  research = await api("/api/research");
  const statuses = ["open", "sketch", "checked", "proved"];
  $("#theorem-list").innerHTML = research.theorems.map((t) => `
    <div class="card thm" data-id="${t.id}">
      <b>${esc(t.name)}</b>
      <select>${statuses.map((s) => `<option ${s === t.status ? "selected" : ""}>${s}</option>`).join("")}</select>
      <textarea rows="2" placeholder="One-line status">${esc(t.note)}</textarea>
      <details class="thm-page"><summary>Page: statement, proof notes, open steps</summary>
        <textarea class="body" rows="10" placeholder="Markdown. Statement, assumptions, proof sketch, what is still open, links to sim results…">${esc(t.body || "")}</textarea>
        <button class="small ghost" data-preview>Preview</button></details>
    </div>`).join("");
  $$(".thm").forEach((el) => {
    const t = research.theorems.find((x) => x.id === +el.dataset.id);
    const save = async () => {
      await api("/api/theorems", { id: t.id, status: $("select", el).value, note: $("textarea", el).value, body: $(".body", el).value });
      toast("Saved");
    };
    $("select", el).onchange = save;
    $$("textarea", el).forEach((ta) => (ta.oninput = debounce(save, 900)));
    $("[data-preview]", el).onclick = () => openText(t.name, md.render($(".body", el).value || "*Empty*", "docs/x.md"));
  });

  $("#runner-info").textContent = `Scripts run with: ${research.runner}`;
  $("#script-list").innerHTML = research.scripts.map((s) => `
    <div class="card script" data-script="${esc(s.script)}">
      <div><b>${esc(s.script)}</b><div class="muted">${esc(s.doc)}</div></div>
      <div class="row nowrap">${s.script.endsWith("analysis.py") ? `<input class="args" placeholder="arguments, e.g. force hold.csv">` : ""}
        <button class="small" data-run>Run</button></div></div>`).join("");
  renderRuns();
  $("#image-list").innerHTML = research.images.map((p) => `
    <a href="/repo/${esc(p)}" target="_blank" rel="noopener"><img loading="lazy" src="/repo/${esc(p)}" alt="${esc(p)}"><span>${esc(p.split("/").pop())}</span></a>`).join("")
    || `<p class="muted">No figures yet.</p>`;
}
function renderRuns() {
  $("#run-list").innerHTML = research.runs.map((r) => {
    const st = r.finished == null ? `<span class="pill">running…</span>` :
      `<span class="pill ${r.rc === 0 ? "got-it" : "missed"}">${r.rc === 0 ? "ok" : "exit " + r.rc}</span>`;
    return `<div class="card run" data-run-id="${r.id}"><div><b>${esc(r.script)}</b> ${esc(r.args)} ${st}
      <div class="muted">${new Date(r.started).toLocaleString()}</div></div><button class="small ghost" data-out>Output</button></div>`;
  }).join("") || `<p class="muted">No runs yet. stage0/selftest.py is a good first check (it should print ALL PASS).</p>`;
  clearTimeout(pollTimer);
  if (research.runs.some((r) => r.finished == null) && !$("#view-research").hidden) {
    pollTimer = setTimeout(async () => { research = await api("/api/research"); renderRuns(); }, 3000);
  }
}
$("#script-list").addEventListener("click", async (e) => {
  if (!e.target.matches("[data-run]")) return;
  const card = e.target.closest("[data-script]");
  const args = $(".args", card) ? $(".args", card).value : "";
  try {
    await api("/api/run", { script: card.dataset.script, args });
    toast("Started");
    research = await api("/api/research");
    renderRuns();
  } catch (err) { toast(err.message); }
});
$("#run-list").addEventListener("click", async (e) => {
  if (!e.target.matches("[data-out]")) return;
  const id = +e.target.closest("[data-run-id]").dataset.runId;
  const r = await api(`/api/run?id=${id}`);
  openText(`${r.script} ${r.args}`, `<pre><code>${esc(r.output || "(no output yet)")}</code></pre>`);
});
$("#theorem-form").onsubmit = async (e) => {
  e.preventDefault();
  await api("/api/theorems/add", { name: e.target.name.value });
  e.target.reset();
  loadResearch();
};

// ------------------------------------------------------------------ start
$("#log-form").day.value = todayISO();
show(location.hash.slice(1) || "today");
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

// ---- supervisor meeting deck: built from everything logged since the last meeting
$("#mt-deck").onclick = async () => {
  const [w, nb, mt] = await Promise.all([api("/api/week"), api("/api/notebook"), api("/api/meetings")]);
  const today = todayISO();
  const past = mt.meetings.filter((m) => m.day <= today).sort((a, b) => b.day.localeCompare(a.day));
  const nextM = mt.meetings.filter((m) => m.day > today).sort((a, b) => a.day.localeCompare(b.day))[0];
  const last = past[0], since = last ? last.day : "";
  const entries = nb.entries.filter((e) => !since || e.day > since);
  const by = (k) => entries.filter((e) => e.kind === k);
  const li = (xs, f) => `<ul>${xs.map((x) => `<li>${f(x)}</li>`).join("")}</ul>`;
  const entry = (e) => `<span class="muted">${esc(e.day.slice(5))}${e.project ? " · " + esc(e.project) : ""}</span> ${md.render(e.text, "")}`;
  const slides = [];
  const add = (h, html) => html && slides.push({ h: esc(h), html });
  const chunk = (h, xs, f, n = 4) => { for (let i = 0; i < xs.length; i += n) add(h + (i ? " (continued)" : ""), li(xs.slice(i, i + n), f)); };
  add(`Progress update${nextM ? " · " + new Date(nextM.day).toLocaleDateString(undefined, { day: "numeric", month: "short" }) : ""}`,
    `<p>${since ? `Since our meeting on ${esc(since)}` : "This period"}: ${entries.length} notebook entries, ${(w.minutes / 60).toFixed(1)} h focused work this week, ${w.papers_opened.length} papers read.</p>`);
  slides[0] && (slides[0].cover = true);
  if (last) { const acts = Array.isArray(last.actions) ? last.actions : JSON.parse(last.actions || "[]"); acts.length && add("Actions from last time", li(acts, (a) => `${a.done ? "✓" : "○"} ${esc(a.text)}${a.due ? ` <span class="muted">(due ${esc(a.due)})</span>` : ""}`)); }
  chunk("What I did", [...by("experiment"), ...by("note")], entry);
  chunk("Results", by("result"), entry, 2);
  chunk("Where I'm stuck", by("problem"), entry, 3);
  chunk("Ideas to discuss", by("idea"), entry, 3);
  w.papers_opened.length && chunk("Papers I read", w.papers_opened, (p) => esc(p.title || p.doc), 6);
  w.upcoming?.length && add("Coming up", li(w.upcoming.slice(0, 6), (u) => `${esc(u.due || u.day || "")} · ${esc(u.title || u.text || "")}`));
  const qs = (nextM?.agenda || "").split("\n").map((x) => x.replace(/^[-*\d.\s]+/, "").trim()).filter(Boolean);
  add("Questions for you", qs.length ? li(qs, esc) : `<p class="muted">Add your questions to the next meeting's agenda and they appear here.</p>`);
  openDeckSlides({ key: "meeting:" + (nextM?.day || today), title: "Supervisor meeting", slides });
};

// New-paper alerts (Semantic Scholar, weekly)
let alertsAll = false, alertsOpen = false;
async function loadAlerts() {
  const a = await api("/api/alerts");
  const box = $("#alerts");
  const dm = $("#dm-new");
  if (dm) {
    dm.innerHTML = `<span class="dm-k">New papers for you</span>${a.papers.length ? `<span class="dm-t">${esc(a.papers[0].title)}</span>
      <span class="muted">${a.papers.length > 1 ? `+ ${a.papers.length - 1} more this week` : "this week"}</span><span class="dm-go">${alertsOpen ? "Hide list" : "Look through"}</span>`
      : `<span class="dm-v">0</span><span class="muted">Nothing new this week</span>`}`;
    dm.onclick = () => { if (!a.papers.length) return; alertsOpen = !alertsOpen; loadAlerts().then(() => alertsOpen && box.scrollIntoView({ behavior: "smooth", block: "start" })); };
  }
  if (!a.papers.length || !alertsOpen) { box.hidden = true; return; }
  box.hidden = false;
  const list = alertsAll ? a.papers : a.papers.slice(0, 4);
  box.innerHTML = `<div class="section-head"><h2>New papers like yours</h2>
      <span class="muted">${a.papers.length} this week · Semantic Scholar</span></div>
    ${list.map((p, i) => `<div class="alert-paper" style="--k:${i}">
      <div><b>${esc(p.title)}</b>
        <span class="muted">${esc(p.authors)} · ${p.year || ""}${p.venue ? " · " + esc(p.venue) : ""} · like your ${esc(topicName(p.folder))} papers</span>
        ${p.abstract ? `<details><summary>Abstract</summary><p>${esc(p.abstract)}</p></details>` : ""}</div>
      <div class="row"><button class="small" data-aadd="${esc(p.s2_id)}">Add</button>
        <button class="small ghost" data-askip="${esc(p.s2_id)}">Not for me</button></div></div>`).join("")}
    ${a.papers.length > 4 && !alertsAll ? `<button class="small ghost" id="alerts-more">Show all ${a.papers.length}</button>` : ""}`;
  box.onclick = async (e) => {
    if (e.target.id === "alerts-more") { alertsAll = true; return loadAlerts(); }
    const add = e.target.closest("[data-aadd]"), skip = e.target.closest("[data-askip]");
    const id = (add || skip)?.dataset.aadd || (add || skip)?.dataset.askip;
    if (!id) return;
    const p = a.papers.find((x) => x.s2_id === id), row = (add || skip).closest(".alert-paper");
    if (add) {
      add.disabled = true; add.textContent = "Adding…";
      try {
        const r = await api("/api/papers/add", { ref: p.ref || p.title, folder: p.folder });
        toast(r.existed ? "Already in your library" : `Added to ${topicName(p.folder)}${r.pdf ? " with PDF" : ""}`);
      } catch (er) { add.disabled = false; add.textContent = "Add"; return toast(er.message); }
    }
    await api("/api/alerts/mark", { id, state: add ? "added" : "dismissed" });
    row.classList.add("leaving");
    setTimeout(() => loadAlerts().catch(() => {}), 260);
  };
}

// Voice notes: record → whisper.cpp on the tablet → summary and actions into the meeting form
const VN = { rec: null, chunks: [], t0: 0, timer: null, stream: null };
function vnState(html) { $("#vn-state").innerHTML = html; }
function vnLabel(t) { $("#vn-rec .vn-lbl").textContent = " " + t; }
async function vnStart() {
  const ok = await api("/api/voice");
  if (!ok.whisper || !ok.model) return toast("The speech engine is still being installed on the tablet");
  try { VN.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { return toast("Microphone not allowed. Allow it when Android asks, then try again."); }
  VN.chunks = [];
  const type = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "";
  VN.rec = new MediaRecorder(VN.stream, type ? { mimeType: type } : {});
  VN.rec.ondataavailable = (e) => e.data.size && VN.chunks.push(e.data);
  VN.rec.onstop = () => vnUpload().catch((e) => vnState(esc(e.message)));
  VN.rec.start(5000);
  VN.t0 = Date.now();
  $("#vn-rec").classList.add("on");
  vnLabel("Stop and write it down");
  const tick = () => { const s = Math.round((Date.now() - VN.t0) / 1000); vnState(`<b class="vn-live">Recording ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}</b>. Keep Lumen open.`); };
  tick(); VN.timer = setInterval(tick, 1000);
}
async function vnUpload() {
  clearInterval(VN.timer);
  VN.stream.getTracks().forEach((t) => t.stop());
  $("#vn-rec").classList.remove("on");
  vnLabel("Record the meeting");
  const blob = new Blob(VN.chunks, { type: "audio/webm" });
  vnState("Saving the recording…");
  const f = $("#mt-form");
  const r = await fetch(`/api/voice?meeting=${f.id.value || ""}`, { method: "POST", body: blob, headers: { "Content-Type": "audio/webm" } });
  const job = await r.json();
  if (job.error) return vnState(esc(job.error));
  localStorage.setItem("vn:last", job.id);
  vnPoll(job.id);
}
async function vnPoll(id) {
  const j = await api(`/api/voice?id=${id}`);
  if (j.state === "error") { localStorage.removeItem("vn:last"); return vnState(`Couldn't write it down: ${esc(j.error)}. The audio is kept on the tablet.`); }
  if (j.state !== "done") { vnState(`<span class="spin"></span> ${esc(j.step)}… you can leave this page, it keeps going.`); return setTimeout(() => vnPoll(id).catch(() => {}), 4000); }
  localStorage.removeItem("vn:last");
  const f = $("#mt-form");
  if (f.hidden) editMeeting({});
  const add = [];
  if (j.summary.length) add.push(j.summary.map((s) => `- ${s}`).join("\n"));
  add.push(`Transcript (automatic, may have mistakes):\n\n> ${j.transcript}`);
  f.notes.value = [f.notes.value.trim(), ...add].filter(Boolean).join("\n\n");
  $$("#mt-actions .act").forEach((row) => { if (!row.querySelectorAll("input")[1].value.trim()) row.outerHTML = ""; });
  j.actions.forEach((a) => $("#mt-actions").insertAdjacentHTML("beforeend", actRow({ text: a })));
  vnState(`Done: ${j.summary.length} summary points and ${j.actions.length} possible actions added. Check them, then Save meeting.`);
  f.scrollIntoView({ behavior: "smooth" });
}
$("#vn-rec").onclick = () => (VN.rec && VN.rec.state === "recording" ? VN.rec.stop() : vnStart().catch((e) => toast(e.message)));
if (localStorage.getItem("vn:last")) setTimeout(() => vnPoll(localStorage.getItem("vn:last")).catch(() => {}), 1500);



// ================================================================== TODAY DASHBOARD (design A)
async function loadDash(L) {
  const due = L.due + L.new;
  $("#dm-cards").innerHTML = `<span class="dm-k">Flashcards</span><span class="dm-v">${due}</span>
    <span class="muted">${due ? `to study · about ${Math.max(1, Math.round(due * 0.4))} min` : `all done · ${L.reviewed_today} reviewed today`}</span>
    <span class="dm-go">${due ? "Review now" : "Open Learn"}</span>`;
  const [t, lp] = await Promise.all([api("/api/thesis").catch(() => null), api("/api/laptops").catch(() => null)]);
  if (t) {
    const pct = Math.min(100, Math.round((100 * t.today) / Math.max(1, t.goal)));
    $("#dm-thesis").innerHTML = `<span class="dm-k">Thesis today</span><span class="dm-v">${t.today}<small> / ${t.goal}</small></span>
      <span class="muted">${t.total.toLocaleString()} words in total</span><div class="bar"><i style="width:${pct}%"></i></div>`;
  }
  if (lp) {
    const n = lp.laptops.length, p = lp.pending.length;
    $("#dm-laptop").innerHTML = lp.ai && !p ? `<span class="dm-k">Laptop · linked</span><span class="dm-t">AI: ${esc(lp.ai)}</span><span class="muted">Ask and the reader use your laptop's model</span>` : `<span class="dm-k">Laptop</span>${p ? `<span class="dm-t">A laptop is asking to connect</span><span class="dm-go">Check it in System</span>`
      : n ? `<span class="dm-t">${esc(lp.laptops[0].replace(/^lumen-laptop-?/, "") || "Connected")}</span><span class="muted">${n > 1 ? `+ ${n - 1} more · ` : ""}can copy and study from Lumen</span>`
      : `<span class="dm-t">Not connected yet</span><span class="muted">Run lumen_laptop.py setup on your laptop</span><span class="dm-go">How to connect</span>`}`;
  }
}
(function railTheme() {
  const b = $("#rail-theme");
  if (!b) return;
  b.onclick = () => {
    const cur = document.documentElement.dataset.theme;
    const want = cur === "dark" ? "light" : "dark";
    const h = new Date().getHours() + new Date().getMinutes() / 60;
    const auto = h >= 7 && h < 18.5 ? "light" : "dark";
    localStorage.setItem("theme", want === auto ? "auto" : want);   // switching back to the time-of-day look means auto again
    applyTheme();
    toast(want === auto ? "Back to auto (light by day, night look after 18:30)" : want === "dark" ? "Night look" : "Light look");
  };
})();


// ================================================================== SCREEN OVERVIEWS (design A)
// A row of small cards at the top of Library, Research and System: the state of that screen at a glance.
async function loadOverview(view) {
  const sec = $(`#view-${view}`);
  if (!sec || !["library", "research", "system"].includes(view)) return;
  let ov = $(`#ov-${view}`);
  if (!ov) { ov = document.createElement("div"); ov.id = `ov-${view}`; ov.className = "ov"; sec.prepend(ov); }
  const card = (k, v, s, href, sub) => `<a class="card dm ov-c" href="${href}"${sub ? ` data-ovsub="${sub}"` : ""}><span class="dm-k">${k}</span>
    <span class="dm-v">${v}</span><span class="muted">${s}</span></a>`;
  const get = (p) => api(p).catch(() => null);
  if (view === "library") {
    const d = await get("/api/dashboard");
    if (!d) return;
    const r = d.reading || {}, total = (r["to-read"] || 0) + (r.reading || 0) + (r.done || 0), c = (d.continue || [])[0];
    ov.innerHTML = card("Papers", `${r.done || 0}<small> / ${total}</small>`, `read · ${r.reading || 0} in progress`, "#library") +
      card("Reading now", c ? `${c.pages ? Math.round((100 * c.page) / c.pages) : 0}%` : "–", c ? esc(c.title || c.doc.split("/").pop()) : "Nothing open", c ? readerUrl(c.doc, c.paper_id) : "#library") +
      card("Highlights", d.annotations_total || 0, "across your papers", "#library/highlights", "highlights") +
      card("Up next", d.next_paper ? "→" : "–", d.next_paper ? esc(d.next_paper.title) : "Add papers to get a suggestion", "#library");
  }
  if (view === "research") {
    const [st, th, ex, cl] = await Promise.all([get("/api/plan/today"), get("/api/thesis"), get("/api/experiments"), get("/api/claims")]);
    const exps = ex?.experiments || [], cls = cl?.claims || [];
    const running = exps.filter((x) => ["ready", "running", "analysing"].includes(x.status)).length;
    ov.innerHTML = card("This week's step", st?.step ? `${st.step.days_left}<small> days</small>` : "–", st?.step ? `${esc(st.step.step)} · ${esc(st.step.deadline)}` : "No open deadlines", "#research/plan", "plan") +
      card("Thesis", th ? `${th.total.toLocaleString()}<small> words</small>` : "–", th ? `${th.today} of ${th.goal} today` : "", "#research/thesis", "thesis") +
      card("Experiments", `${exps.filter((x) => x.status === "done").length}<small> / ${exps.length} done</small>`, `${running} under way`, "#research/experiments", "experiments") +
      card("Claims", `${cls.filter((x) => x.evidence === "ok").length}<small> / ${cls.length} backed</small>`, `${cls.filter((x) => x.evidence === "untested").length} with no evidence yet`, "#research/claims", "claims");
  }
  if (view === "system") {
    const [s, lp] = await Promise.all([get("/api/storage"), get("/api/laptops")]);
    ov.innerHTML = (s ? card("Tablet storage", `${s.internal.free_gb}<small> GB free</small>`, `of ${s.internal.total_gb} GB`, "#system") : "") +
      (s?.sd ? card("SD card", `${s.sd.free_gb}<small> GB free</small>`, `of ${s.sd.total_gb} GB`, "#system") : "") +
      (lp ? card("Laptop", lp.pending.length ? "!" : lp.laptops.length, lp.pending.length ? "asking to connect" : lp.laptops.length ? "connected" : "not connected yet", "#system") : "");
  }
  ov.onclick = (e) => {
    const a = e.target.closest("[data-ovsub]");
    if (!a) return;
    if (view === "research") { e.preventDefault(); showResSub(a.dataset.ovsub); }
  };
}


// ================================================================== POWER (rest mode)
async function powerState() {
  const p = await api("/api/power").catch(() => null);
  if (!p) return null;
  $("#rail-power")?.classList.toggle("on", !!p.rest);
  document.body.classList.toggle("resting", !!p.rest);
  return p;
}
async function openPower() {
  const p = await powerState();
  if (!p) return toast("Can't reach the power settings");
  const b = p.battery;
  $("#pw-body").innerHTML = `
    <div class="section-head"><h2>Power</h2>${b ? `<span class="chip ${b.pct < 20 ? "bad" : ""}">${b.pct}% ${b.charging ? "· charging" : ""}</span>` : ""}</div>
    ${p.rest
      ? `<p><b>Lumen is resting.</b> No sync, no AI, no reference-book server, and the tablet is free to sleep. Your notes, papers and plan still open normally.</p>
         <button id="pw-wake" class="pw-big">Wake Lumen up</button>`
      : `<p>Rest mode stops everything Lumen runs in the background: the GitHub sync every 30 minutes, the AI model, the reference-book server, and the lock that keeps the processor awake. The screens still open instantly. Tap again to wake it.</p>
         <button id="pw-rest" class="pw-big">Rest now</button>`}
    <h3>Look</h3>
    <div class="pw-look">${["auto", "light", "dark"].map((t) => `<button class="${(localStorage.getItem("theme") || "auto") === t ? "" : "ghost"}" data-look="${t}">${{ auto: "Auto (night look after 18:30)", light: "Light", dark: "Night" }[t]}</button>`).join("")}</div>
    <p class="muted small-note">${p.drain_off != null ? `Measured standby drain: ${p.drain_off}%/h (about ${p.standby_hours} h). ` : ""}To switch the tablet off completely, hold its power button.</p>
    <div class="row"><button class="ghost" id="pw-close">Close</button></div>`;
  const dlg = $("#pw-sheet");
  dlg.showModal();
  $("#pw-close").onclick = () => dlg.close();
  const set = async (on) => {
    await api("/api/power/rest", { on });
    dlg.close();
    await powerState();
    toast(on ? "Resting: background work stopped" : "Awake: everything is running again");
  };
  document.querySelectorAll("#pw-body [data-look]").forEach((b) => b.onclick = () => { localStorage.setItem("theme", b.dataset.look); applyTheme(); openPower(); });
  $("#pw-rest") && ($("#pw-rest").onclick = () => set(true));
  $("#pw-wake") && ($("#pw-wake").onclick = () => set(false));
}
$("#rail-power")?.addEventListener("click", () => openPower().catch((e) => toast(e.message)));
powerState();


// ================================================================== BRIDGE (tablet <-> laptop)
let bridgeOn = false, bridgeSince = Date.now();
async function bridgePoll() {
  if (document.hidden) return;
  const r = await api(`/api/bridge?since=${bridgeSince}`).catch(() => null);
  if (!r) return;
  const was = bridgeOn;
  bridgeOn = !!r.laptop;
  const st = $("#br-state");
  if (st) {
    st.textContent = r.laptop ? `💻 ${r.laptop.name} connected${r.ai ? ` · AI: ${r.ai}` : ""}` : "Laptop not connected";
    st.classList.toggle("on", bridgeOn);
    $("#br-hint").hidden = bridgeOn;
  }
  if (was !== bridgeOn && document.body.dataset.view === "system") loadTransfer().catch(() => {});
  for (const a of r.arrivals.slice().reverse()) {
    bridgeSince = Math.max(bridgeSince, a.id);
    toast(a.kind === "text" ? `From your laptop: ${a.name}` : a.where === "library" ? `From your laptop: ${a.name} is in your Library` : `From your laptop: ${a.name}`);
    if (document.body.dataset.view === "system") loadTransfer().catch(() => {});
  }
}
bridgePoll();
setInterval(bridgePoll, 15000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) bridgePoll(); });
