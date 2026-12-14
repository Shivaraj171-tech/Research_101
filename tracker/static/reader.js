// Paper reader: pdf.js rendering, highlights, notes, flashcards, reading position.
// Opened as /reader.html?doc=<path under the PDF folder>&paper=<paper id>
import * as pdfjsLib from "/vendor/pdfjs/pdf.min.mjs";

pdfjsLib.GlobalWorkerOptions.workerSrc = "/vendor/pdfjs/pdf.worker.min.mjs";

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const DOC = params.get("doc") || "";
const PAPER = params.get("paper") ? Number(params.get("paper")) : null;
const COLORS = ["yellow", "green", "blue", "pink"];

if (navigator.userAgent.includes("PhDOS")) document.documentElement.classList.add("phdos");
const viewer = $("#viewer");
const pagesEl = document.createElement("div");
pagesEl.id = "pages";
viewer.appendChild(pagesEl);
viewer.classList.add("pdfViewer");

let pdf = null;
let baseSize = [];          // [{w, h}] page size at scale 1
let scale = 1;
let fitMode = true;
let pages = [];             // [{el, n, rendered, task, textLayer}]
let anns = [];              // annotations from the server
let paper = null;
let lastColor = localStorage.getItem("reader.color") || "yellow";

// ---------- helpers ----------
async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.t);
  toast.t = setTimeout(() => t.classList.remove("show"), 1800);
}
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const SD = params.get("sd") || "";               // a PDF on the SD card
const pdfUrl = SD ? "/sd/" + SD.split("/").map(encodeURIComponent).join("/") : "/pdf/" + DOC.split("/").map(encodeURIComponent).join("/");
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

// ---------- loading ----------
async function init() {
  if (!DOC) { $("#doc-title").textContent = "No document given"; return; }
  if (document.referrer && new URL(document.referrer).origin === location.origin) {
    $("#back").addEventListener("click", (e) => { e.preventDefault(); history.back(); });
  }
  setPageTone(localStorage.getItem("reader.tone") || (localStorage.getItem("reader.dark") === "1" ? "dark" : "white"));
  const name = DOC.split("/").pop().replace(/\.pdf$/i, "").replace(/^\d{4}_/, "").replace(/_/g, " ");
  $("#doc-title").textContent = name;
  document.title = name;
  pagesEl.innerHTML = `<div class="loading-msg">Opening the paper…</div>`;

  const [, annRows, pos] = await Promise.all([
    PAPER ? api("/api/papers").then((ps) => { paper = ps.find((p) => p.id === PAPER) || null; }).catch(() => {}) : null,
    api(`/api/annotations?doc=${encodeURIComponent(DOC)}`),
    api(`/api/readpos?doc=${encodeURIComponent(DOC)}`),
  ]);
  anns = annRows;
  if (paper) {
    $("#doc-title").textContent = paper.title;
    document.title = paper.title;
    $("#doc-sub").textContent = [paper.authors, paper.year].filter(Boolean).join(" · ");
    $("#paper-notes").value = paper.notes || "";
  } else {
    $("#paper-notes").hidden = true;
  }

  try {
    pdf = await pdfjsLib.getDocument({
      url: pdfUrl,
      cMapUrl: "/vendor/pdfjs/cmaps/",
      cMapPacked: true,
      standardFontDataUrl: "/vendor/pdfjs/standard_fonts/",
      isEvalSupported: false,
      wasmUrl: "/vendor/pdfjs/wasm/",
    }).promise;
  } catch (e) {
    pagesEl.innerHTML = `<div class="loading-msg">Couldn't open this PDF (${esc(e.message)}).<br>
      <a href="${pdfUrl}">Open it in another app</a></div>`;
    return;
  }
  $("#page-count").textContent = pdf.numPages;
  $("#page-in").max = pdf.numPages;
  for (let n = 1; n <= pdf.numPages; n++) {
    const p = await pdf.getPage(n);
    const v = p.getViewport({ scale: 1 });
    baseSize.push({ w: v.width, h: v.height });
  }
  buildPages();
  fitWidth();
  renderPanel();
  const hashPage = Number((location.hash.match(/^#p(\d+)$/) || [])[1] || 0);
  if (hashPage) goTo(hashPage, false);
  else if (pos && pos.page > 1) {
    goTo(pos.page, false);
    toast(`Back where you left off: page ${pos.page}`);
  }
}

function buildPages() {
  pagesEl.innerHTML = "";
  pages = baseSize.map((_, i) => {
    const el = document.createElement("div");
    el.className = "page";
    el.dataset.page = i + 1;
    el.innerHTML = `<div class="hl-layer"></div><span class="pnum">${i + 1}</span>`;
    pagesEl.appendChild(el);
    return { el, n: i + 1, rendered: false, task: null };
  });
  pages.forEach((p) => observer.observe(p.el));
}

function layout() {
  viewer.style.setProperty("--scale-factor", scale);
  pages.forEach((p, i) => {
    p.el.style.width = `${Math.floor(baseSize[i].w * scale)}px`;
    p.el.style.height = `${Math.floor(baseSize[i].h * scale)}px`;
    unrender(p);
  });
  // re-render what is on screen
  requestAnimationFrame(() => pages.forEach((p) => { if (isNear(p.el)) renderPage(p); }));
}

function isNear(el) {
  const r = el.getBoundingClientRect();
  const vh = viewer.clientHeight;
  return r.bottom > -vh && r.top < vh * 2;
}

// ---------- rendering ----------
const observer = new IntersectionObserver((entries) => {
  for (const e of entries) {
    const p = pages[Number(e.target.dataset.page) - 1];
    if (e.isIntersecting) renderPage(p);
  }
  trimRendered();
}, { root: viewer, rootMargin: "150% 0px" });

async function renderPage(p) {
  if (p.rendered || !pdf) return;
  p.rendered = true;
  const page = await pdf.getPage(p.n);
  const viewport = page.getViewport({ scale });
  // sharp but bounded canvas (4 GB tablet): cap at ~12 MP per page
  let out = window.devicePixelRatio || 1;
  const px = viewport.width * viewport.height * out * out;
  if (px > 12e6) out *= Math.sqrt(12e6 / px);
  const canvas = document.createElement("canvas");
  canvas.width = Math.floor(viewport.width * out);
  canvas.height = Math.floor(viewport.height * out);
  const textDiv = document.createElement("div");
  textDiv.className = "textLayer";
  p.el.prepend(canvas);
  p.el.appendChild(textDiv);
  p.canvas = canvas;
  p.textDiv = textDiv;
  try {
    p.task = page.render({
      canvas, canvasContext: canvas.getContext("2d"), viewport,
      transform: out !== 1 ? [out, 0, 0, out, 0, 0] : null,
    });
    await p.task.promise;
    p.textLayer = new pdfjsLib.TextLayer({ textContentSource: page.streamTextContent(), container: textDiv, viewport });
    await p.textLayer.render();
  } catch (e) {
    if (e?.name !== "RenderingCancelledException") console.warn("page", p.n, e);
  }
  drawHighlights(p.n);
}

function unrender(p) {
  if (!p.rendered) return;
  p.task?.cancel();
  p.textLayer?.cancel?.();
  p.canvas?.remove();
  p.textDiv?.remove();
  p.canvas = p.textDiv = p.task = p.textLayer = null;
  p.rendered = false;
}

function trimRendered() {
  // keep memory low: drop pages far from the screen
  const vh = viewer.clientHeight;
  for (const p of pages) {
    if (!p.rendered) continue;
    const r = p.el.getBoundingClientRect();
    if (r.bottom < -vh * 3 || r.top > vh * 4) unrender(p);
  }
}

// ---------- zoom ----------
function fitWidth() {
  fitMode = true;
  const avail = viewer.clientWidth - (viewer.clientWidth > 700 ? 40 : 12);
  setScale(avail / Math.max(...baseSize.map((s) => s.w)), true);
}
function setScale(s, keepFit = false) {
  s = Math.min(5, Math.max(0.3, s));
  if (!keepFit) fitMode = false;
  const frac = viewer.scrollHeight ? viewer.scrollTop / viewer.scrollHeight : 0;
  const fracX = viewer.scrollWidth > viewer.clientWidth ? viewer.scrollLeft / viewer.scrollWidth : 0;
  scale = s;
  layout();
  viewer.scrollTop = frac * viewer.scrollHeight;
  viewer.scrollLeft = fracX * viewer.scrollWidth;
  $("#zoom-fit").classList.toggle("on", fitMode);
}
$("#zoom-in").onclick = () => setScale(scale * 1.2);
$("#zoom-out").onclick = () => setScale(scale / 1.2);
$("#zoom-fit").onclick = () => fitWidth();
window.addEventListener("resize", debounce(() => { if (fitMode && pdf) fitWidth(); }, 250));

// pinch to zoom: preview with a CSS transform, re-render when the fingers lift
let pinch = null;
viewer.addEventListener("touchstart", (e) => {
  if (e.touches.length !== 2) return;
  const [a, b] = e.touches;
  const vr = viewer.getBoundingClientRect();
  pinch = {
    d0: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), r: 1,
    cx: (a.clientX + b.clientX) / 2 - vr.left, cy: (a.clientY + b.clientY) / 2 - vr.top,
  };
  pagesEl.style.transformOrigin = `${viewer.scrollLeft + pinch.cx}px ${viewer.scrollTop + pinch.cy}px`;
}, { passive: true });
viewer.addEventListener("touchmove", (e) => {
  if (!pinch || e.touches.length !== 2) return;
  e.preventDefault();
  const [a, b] = e.touches;
  pinch.r = Math.min(4, Math.max(0.4, Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) / pinch.d0));
  pagesEl.style.transform = `scale(${pinch.r})`;
}, { passive: false });
viewer.addEventListener("touchend", () => {
  if (!pinch) return;
  const { r, cx, cy } = pinch;
  pinch = null;
  pagesEl.style.transform = "";
  if (Math.abs(r - 1) < 0.04) return;
  const docX = (viewer.scrollLeft + cx) / scale, docY = (viewer.scrollTop + cy) / scale;
  fitMode = false;
  scale = Math.min(5, Math.max(0.3, scale * r));
  layout();
  viewer.scrollLeft = docX * scale - cx;
  viewer.scrollTop = docY * scale - cy;
  $("#zoom-fit").classList.remove("on");
});

// ---------- pages & position ----------
function currentPage() {
  const mid = viewer.getBoundingClientRect().top + viewer.clientHeight / 3;
  for (const p of pages) {
    const r = p.el.getBoundingClientRect();
    if (r.bottom >= mid) return p.n;
  }
  return pages.length;
}
function goTo(n, smooth = true) {
  n = Math.min(pages.length, Math.max(1, n));
  const el = pages[n - 1].el;
  viewer.scrollTo({ top: el.offsetTop - 8, behavior: smooth ? "smooth" : "auto" });
}
const savePos = debounce(() => {
  if (!pdf) return;
  api("/api/readpos", { doc: DOC, page: currentPage(), pages: pdf.numPages, paper_id: PAPER }).catch(() => {});
}, 1500);
viewer.addEventListener("scroll", () => {
  if (!pdf) return;
  const n = currentPage();
  if (document.activeElement !== $("#page-in")) $("#page-in").value = n;
  savePos();
  hideSelBar();
}, { passive: true });
$("#page-in").addEventListener("change", (e) => goTo(Number(e.target.value)));
viewer.addEventListener("keydown", (e) => {
  if (e.target.closest("textarea, input")) return;
  if (e.key === "+" || e.key === "=") setScale(scale * 1.2);
  if (e.key === "-") setScale(scale / 1.2);
  if (e.key === "0") fitWidth();
});

// page tone: white -> paper (warm, easier by day) -> dark (night)
function setPageTone(t) {
  document.body.classList.toggle("dark-pages", t === "dark");
  document.body.classList.toggle("paper-pages", t === "paper");
  localStorage.setItem("reader.tone", t);
}
$("#theme").onclick = () => {
  const order = ["white", "paper", "dark"];
  const cur = localStorage.getItem("reader.tone") || "white";
  setPageTone(order[(order.indexOf(cur) + 1) % 3]);
};

// ---------- Listen: the Lumen app reads pages aloud (Android text-to-speech, offline) ----------
const OS = window.LumenOS || null;
let listening = false;
if (OS) $("#listen").hidden = false;
async function pageText(n) {
  const page = await pdf.getPage(n);
  const tc = await page.getTextContent();
  return tc.items.map((i) => i.str + (i.hasEOL ? "\n" : "")).join(" ")
    .replace(/-\n(\w)/g, "$1").replace(/\s+/g, " ").replace(/\[\d+(?:[,–-]\s*\d+)*\]/g, "").trim();
}
async function listenFrom(n) {
  if (!listening || n > pdf.numPages) { stopListening(); return; }
  goTo(n);
  const text = await pageText(n);
  $("#listen").dataset.page = n;
  OS.speak(text || "This page has no text.", parseFloat(localStorage.getItem("reader.rate") || "1.0"));
}
function stopListening() {
  listening = false;
  OS?.stopSpeaking();
  $("#listen").textContent = "▶";
  $("#listen").classList.remove("on");
}
window.onLumenSpeechDone = () => { if (listening) listenFrom(+$("#listen").dataset.page + 1); };
$("#listen").onclick = () => {
  if (listening) return stopListening();
  listening = true;
  $("#listen").textContent = "■";
  $("#listen").classList.add("on");
  toast("Reading aloud from this page. Tap ■ to stop.");
  listenFrom(currentPage());
};

// ---------- selection → highlight ----------
const selBar = $("#sel-bar");
let pendingSel = null;

function hideSelBar() { selBar.hidden = true; }

function readSelection() {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
  const range = sel.getRangeAt(0);
  const startEl = range.startContainer.nodeType === 1 ? range.startContainer : range.startContainer.parentElement;
  const pageEl = startEl?.closest?.(".page");
  if (!pageEl || !startEl.closest(".textLayer")) return null;
  const text = sel.toString().replace(/\s+/g, " ").trim();
  if (!text) return null;
  const pr = pageEl.getBoundingClientRect();
  const raw = [...range.getClientRects()]
    .filter((r) => r.width > 1 && r.height > 1)
    .filter((r) => r.top >= pr.top - 2 && r.bottom <= pr.bottom + 2)   // first page only
    .map((r) => [(r.left - pr.left) / pr.width, (r.top - pr.top) / pr.height, r.width / pr.width, r.height / pr.height]);
  if (!raw.length) return null;
  return { page: Number(pageEl.dataset.page), text, rects: mergeRects(raw), box: range.getBoundingClientRect() };
}

function mergeRects(rects) {
  // join pieces that sit on the same line
  rects.sort((a, b) => a[1] - b[1] || a[0] - b[0]);
  const out = [];
  for (const r of rects) {
    const last = out[out.length - 1];
    if (last && Math.abs(last[1] - r[1]) < Math.min(last[3], r[3]) * 0.5 && r[0] <= last[0] + last[2] + 0.02) {
      const x1 = Math.min(last[0], r[0]), y1 = Math.min(last[1], r[1]);
      const x2 = Math.max(last[0] + last[2], r[0] + r[2]), y2 = Math.max(last[1] + last[3], r[1] + r[3]);
      out[out.length - 1] = [x1, y1, x2 - x1, y2 - y1];
    } else out.push(r.slice());
  }
  return out.map((r) => r.map((v) => Math.round(v * 10000) / 10000));
}

const onSelect = debounce(() => {
  const s = readSelection();
  if (!s) { hideSelBar(); return; }
  pendingSel = s;
  selBar.hidden = false;
  const bw = selBar.offsetWidth, bh = selBar.offsetHeight;
  // below the selection, so Android's own copy menu (above it) stays usable
  let top = s.box.bottom + 56;   // clear of the selection handles
  if (top + bh > window.innerHeight - 10) top = Math.max(10, s.box.top - bh - 60);
  const left = Math.min(window.innerWidth - bw - 8, Math.max(8, s.box.left + s.box.width / 2 - bw / 2));
  selBar.style.top = `${top}px`;
  selBar.style.left = `${left}px`;
  selBar.querySelectorAll(".sw").forEach((b) => (b.style.borderColor = b.dataset.color === lastColor ? "var(--text)" : "transparent"));
}, 250);
document.addEventListener("selectionchange", onSelect);

selBar.addEventListener("pointerdown", (e) => e.preventDefault()); // keep the selection
selBar.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b || !pendingSel) return;
  const s = pendingSel;
  if (b.dataset.color) {
    lastColor = b.dataset.color;
    localStorage.setItem("reader.color", lastColor);
    await addAnnotation({ ...s, color: lastColor, kind: "highlight" });
    clearSel();
  } else if (b.dataset.act === "note") {
    const note = await askNote("Note on highlight", s.text);
    if (note !== null) { await addAnnotation({ ...s, color: lastColor, kind: "highlight", note }); clearSel(); }
  } else if (b.dataset.act === "explain") {
    clearSel();
    runAI({ mode: "explain", selection: s.text, page: s.page }, `Explaining the passage on p. ${s.page}…`, s);
  } else if (b.dataset.act === "card") {
    makeCard("", `${s.text}\n\n(${shortTitle()}, p. ${s.page})`);
  } else if (b.dataset.act === "copy") {
    await navigator.clipboard.writeText(s.text).catch(() => {});
    toast("Copied");
    clearSel();
  }
});
function clearSel() { window.getSelection()?.removeAllRanges(); hideSelBar(); pendingSel = null; }

async function addAnnotation({ page, text, rects, color, kind, note = "" }) {
  const body = { doc: DOC, paper_id: PAPER, page, text, rects, color, kind, note };
  const { id } = await api("/api/annotations", body);
  anns.push({ ...body, id, created: new Date().toISOString(), updated: new Date().toISOString() });
  drawHighlights(page);
  renderPanel();
  toast(kind === "note" ? "Note added" : "Highlighted");
}

function drawHighlights(n) {
  const p = pages[n - 1];
  if (!p) return;
  const layer = p.el.querySelector(".hl-layer");
  layer.innerHTML = "";
  for (const a of anns.filter((x) => x.page === n)) {
    if (a.kind === "note") {
      const [x, y] = a.rects[0] || [0.04, 0.04];
      layer.insertAdjacentHTML("beforeend",
        `<div class="note-pin" data-id="${a.id}" style="left:${x * 100}%;top:${y * 100}%" title="${esc(a.note)}">✎</div>`);
      continue;
    }
    for (const [x, y, w, h] of a.rects) {
      layer.insertAdjacentHTML("beforeend",
        `<div class="hl ${esc(a.color)}" data-id="${a.id}" title="${esc(a.note)}"
          style="left:${x * 100}%;top:${y * 100}%;width:${w * 100}%;height:${h * 100}%"></div>`);
    }
  }
}
pagesEl.addEventListener("click", (e) => {
  const h = e.target.closest(".hl, .note-pin");
  if (!h) return;
  openPanel();
  const card = document.querySelector(`.ann[data-id="${h.dataset.id}"]`);
  card?.scrollIntoView({ behavior: "smooth", block: "center" });
  card?.querySelector("textarea")?.focus({ preventScroll: true });
});

// ---------- dialogs ----------
function askNote(title, quote) {
  return new Promise((resolve) => {
    const d = $("#note-dlg");
    $("#note-dlg-title").textContent = title;
    $("#note-quote").textContent = quote || "";
    $("#note-quote").hidden = !quote;
    $("#note-text").value = "";
    d.returnValue = "";
    d.onclose = () => resolve(d.returnValue === "ok" ? $("#note-text").value.trim() : null);
    d.showModal();
    $("#note-text").focus();
  });
}
function shortTitle() {
  const t = paper?.title || $("#doc-title").textContent;
  return t.length > 60 ? t.slice(0, 57) + "…" : t;
}
function makeCard(front, back) {
  const d = $("#card-dlg");
  $("#card-front").value = front;
  $("#card-back").value = back;
  d.returnValue = "";
  d.onclose = async () => {
    if (d.returnValue !== "ok" || !$("#card-front").value.trim()) return;
    await api("/api/learn/card", { front: $("#card-front").value, back: $("#card-back").value, deck: shortTitle() });
    toast("Card added to Learn");
    clearSel();
  };
  d.showModal();
  $("#card-front").focus();
}

// ---------- panel ----------
function openPanel() { $("#panel").hidden = false; $("#toggle-panel").classList.add("on"); if (fitMode) setTimeout(fitWidth, 50); }
$("#toggle-panel").onclick = () => {
  if ($("#panel").hidden) openPanel();
  else { $("#panel").hidden = true; $("#toggle-panel").classList.remove("on"); if (fitMode) setTimeout(fitWidth, 50); }
};

function renderPanel() {
  $("#ann-count").textContent = anns.length ? anns.length : "";
  const list = [...anns].sort((a, b) => a.page - b.page || (a.rects[0]?.[1] ?? 0) - (b.rects[0]?.[1] ?? 0));
  $("#ann-list").innerHTML = list.length ? list.map((a) => `
    <div class="ann ${esc(a.color)}" data-id="${a.id}">
      <div class="meta"><a data-go="${a.page}">p. ${a.page}</a>
        <span class="acts">
          ${a.kind === "highlight" ? COLORS.map((c) => `<button class="sw ${c}" data-recolor="${c}" title="${c}" style="width:16px;height:16px;padding:0;border-radius:50%;border:0"></button>`).join("") : ""}
          <button class="small ghost" data-card="${a.id}" title="Make a flashcard">Card</button>
          <button class="small ghost" data-del="${a.id}" title="Delete">✕</button></span></div>
      ${a.text ? `<q>${esc(a.text)}</q>` : ""}
      <textarea rows="${a.note ? 2 : 1}" placeholder="Add a note…">${esc(a.note)}</textarea>
    </div>`).join("")
    : `<div class="empty-note">Select text in the paper to highlight it, add a note or make a flashcard.
       Everything is saved on the tablet and included in exports and Git sync.</div>`;
}

$("#ann-list").addEventListener("click", async (e) => {
  const t = e.target;
  const id = Number(t.closest(".ann")?.dataset.id);
  const a = anns.find((x) => x.id === id);
  if (t.dataset.go) {
    goTo(Number(t.dataset.go));
    if (window.innerWidth < 760) { $("#panel").hidden = true; $("#toggle-panel").classList.remove("on"); }
    setTimeout(() => document.querySelectorAll(`.hl[data-id="${id}"]`).forEach((h) => {
      h.classList.add("flash"); setTimeout(() => h.classList.remove("flash"), 1500);
    }), 600);
  } else if (t.dataset.del) {
    if (!confirm("Delete this highlight?")) return;
    await api("/api/annotations/delete", { id });
    anns = anns.filter((x) => x.id !== id);
    drawHighlights(a.page);
    renderPanel();
  } else if (t.dataset.recolor) {
    a.color = t.dataset.recolor;
    await api("/api/annotations", { id, color: a.color });
    drawHighlights(a.page);
    renderPanel();
  } else if (t.dataset.card) {
    makeCard(a.note || "", `${a.text}\n\n(${shortTitle()}, p. ${a.page})`);
  }
});
$("#ann-list").addEventListener("change", async (e) => {
  if (e.target.tagName !== "TEXTAREA") return;
  const id = Number(e.target.closest(".ann").dataset.id);
  const a = anns.find((x) => x.id === id);
  a.note = e.target.value;
  await api("/api/annotations", { id, note: a.note, color: a.color });
  drawHighlights(a.page);
  toast("Note saved");
});

$("#add-page-note").onclick = async () => {
  const page = currentPage();
  const note = await askNote(`Note on page ${page}`, "");
  if (!note) return;
  const n = anns.filter((x) => x.page === page && x.kind === "note").length;
  await addAnnotation({ page, text: "", rects: [[0.94, 0.04 + n * 0.05, 0, 0]], color: "yellow", kind: "note", note });
};

$("#paper-notes").addEventListener("change", async (e) => {
  if (!PAPER) return;
  await api("/api/papers/update", { id: PAPER, notes: e.target.value });
  toast("Paper notes saved");
});

$("#export-md").onclick = async () => {
  const lines = [`# ${paper?.title || $("#doc-title").textContent}`, ""];
  if (paper?.notes) lines.push(paper.notes, "");
  for (const a of [...anns].sort((x, y) => x.page - y.page)) {
    if (a.text) lines.push(`> ${a.text} (p. ${a.page})`);
    else lines.push(`**p. ${a.page}**`);
    if (a.note) lines.push("", a.note);
    lines.push("");
  }
  await navigator.clipboard.writeText(lines.join("\n")).catch(() => {});
  toast("All highlights copied as Markdown");
};

// ---------- on-device assistant ----------
async function askStream(body, onSources, onText) {
  const r = await fetch("/api/ai/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  const rd = r.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await rd.read();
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
let aiBusy = false;
async function runAI(body, waiting, sel) {
  if (aiBusy) return toast("The assistant is still answering");
  aiBusy = true;
  openPanel();
  const out = $("#ai-out");
  out.hidden = false;
  out.innerHTML = `<div class="ans"><span class="typing">${esc(waiting)} The first answer takes ~20 s while the model wakes up.</span></div><div class="srcs"></div><div class="acts"></div>`;
  $("#panel").scrollTop = 0;
  let text = "";
  try {
    await askStream({ ...body, doc: DOC, title: paper?.title || $("#doc-title").textContent },
      (srcs) => {
        $(".srcs", out).innerHTML = srcs.map((x, i) => `<span class="src" data-doc="${esc(x.doc)}" data-page="${x.page}" title="${esc(x.text)}">[${i + 1}] ${esc(x.title)}${x.page ? `, p. ${x.page}` : ""}</span>`).join("");
      },
      (t) => { text += t; $(".ans", out).innerHTML = window.md.render(text); });
    const acts = $(".acts", out);
    if (body.mode === "explain" && sel) {
      acts.innerHTML = `<button class="small" data-ai="note">Save as note</button><button class="small ghost" data-ai="cards">Make 3 flashcards</button>`;
      acts.onclick = async (e) => {
        const k = e.target.dataset.ai;
        if (k === "note") { await addAnnotation({ ...sel, color: lastColor, kind: "highlight", note: text.trim() }); acts.innerHTML = "Saved as a note on the highlight."; }
        if (k === "cards") { aiBusy = false; runAI({ mode: "cards", selection: sel.text, page: sel.page }, "Writing flashcards…", null); }
      };
    }
    if (body.mode === "cards") {
      const cards = [...text.matchAll(/Q:\s*(.+?)\s*\n\s*A:\s*([\s\S]+?)(?=\n\s*Q:|$)/g)].map((m) => ({ front: m[1].trim(), back: m[2].trim() }));
      acts.innerHTML = cards.length ? `<button class="small">Add ${cards.length} cards to Learn</button>` : "";
      acts.onclick = async () => {
        for (const c of cards) await api("/api/learn/card", { ...c, back: `${c.back}\n\n(${shortTitle()}, p. ${body.page})`, deck: shortTitle() });
        acts.innerHTML = `${cards.length} cards added to Learn.`;
      };
    }
  } catch (e) {
    $(".ans", out).innerHTML = `<span class="bad">${esc(e.message)}</span>`;
  } finally { aiBusy = false; }
}
$("#ai-out").addEventListener("click", (e) => {
  const s = e.target.closest(".src");
  if (!s) return;
  if (s.dataset.doc === DOC && +s.dataset.page) goTo(+s.dataset.page);
  else if (s.dataset.doc.endsWith(".pdf")) location.href = `/reader.html?doc=${encodeURIComponent(s.dataset.doc)}#p${s.dataset.page}`;
});
$("#ai-summary").onclick = () => runAI({ mode: "summary" }, "Reading the paper…");
$("#ai-ask").onsubmit = (e) => {
  e.preventDefault();
  const q = e.target.q.value.trim();
  if (q) runAI({ mode: "ask", question: q }, "Searching this paper…");
};

init().catch((e) => { pagesEl.innerHTML = `<div class="loading-msg">Error: ${esc(e.message)}</div>`; });


// Lumen Bridge: send this PDF to the laptop (shown only while the laptop is connected)
(async () => {
  const b = document.getElementById("to-laptop");
  const doc = DOC;
  if (!b || !doc) return;
  const st = await fetch("/api/bridge").then((x) => x.json()).catch(() => null);
  if (!st || !st.laptop) return;
  b.hidden = false;
  b.title = `Send this PDF to ${st.laptop.name}`;
  b.onclick = async () => {
    b.disabled = true;
    const r = await fetch("/api/bridge/send", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pdf: doc }) })
      .then((x) => x.json()).catch((e) => ({ error: e.message }));
    b.disabled = false;
    toast(r.error || `Sent to ${r.to}`);
  };
})();
