// Lumen decks: any long page (course lesson, research doc) or paper shown as swipeable slides, one idea per slide.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const box = $("#deck");
  let D = null;   // {key, title, slides:[{h, html}], i, onDone}

  const words = (s) => (s.replace(/<[^>]+>|[#*_`>|-]/g, " ").match(/\S+/g) || []).length;
  const BUDGET = 130;   // words per slide before it continues on the next one

  // split markdown into blocks (paragraphs, lists, tables, code) that must stay whole
  function blocks(text) {
    const out = [];
    let cur = [], fence = false;
    const push = () => { if (cur.join("").trim()) out.push(cur.join("\n")); cur = []; };
    for (const ln of text.split("\n")) {
      if (/^```/.test(ln)) { fence = !fence; cur.push(ln); if (!fence) push(); continue; }
      if (fence) { cur.push(ln); continue; }
      if (!ln.trim()) { push(); continue; }
      if (/^#{3,6}\s/.test(ln)) { push(); out.push(ln); continue; }
      cur.push(ln);
    }
    push();
    return out;
  }

  function mdSlides(text, path) {
    text = text.replace(/\r/g, "");
    const parts = text.split(/\n(?=##\s)/);          // each ## section (the first part holds the # title)
    const slides = [];
    let title = (text.match(/^#\s+(.+)$/m) || [])[1] || path.split("/").pop().replace(/\.md$/, "").replace(/[-_]/g, " ");
    parts.forEach((part, pi) => {
      let h = pi === 0 ? title : (part.match(/^##\s+(.+)/) || [])[1] || "";
      let body = pi === 0 ? part.replace(/^#\s+.+$/m, "") : part.replace(/^##\s+.+\n?/, "");
      const bl = blocks(body);
      if (!bl.length) { if (pi === 0) slides.push({ h, html: "", cover: true }); return; }
      let cur = [], n = 0, k = 0;
      const flush = () => {
        if (!cur.length) return;
        slides.push({ h: k ? `${h} <span class="deck-cont">continued</span>` : h, html: md.render(cur.join("\n\n"), path), cover: pi === 0 && !k });
        cur = []; n = 0; k++;
      };
      for (const b of bl) {
        const w = words(b), sub = /^#{3,6}\s/.test(b);
        const small = w < 35 && n + w < BUDGET * 1.3 && !sub;   // a short tail stays on its slide
        if (cur.length && !small && (n + w > BUDGET || (sub && n > 45))) flush();
        cur.push(b); n += w;
        if (/^\*?(Figure|Fig\.)/.test(b.trim()) && n > BUDGET * 0.7) flush();   // a figure caption closes a slide
      }
      flush();
    });
    return { title, slides };
  }

  function quizSlide(q, n) {
    return { h: `Check yourself ${n}`, quiz: q,
      html: `<p class="deck-q">${md.inline(q.q)}</p><div class="deck-opts">${(q.options || []).map((o, j) =>
        `<button class="deck-opt" data-j="${j}">${md.inline(o)}</button>`).join("")}</div><div class="deck-explain" hidden>${md.render(q.explain || "")}</div>` };
  }

  // ---- showing a slide (with a short slide-in, list items building in one by one)
  function show(dir = 0) {
    const s = D.slides[D.i];
    $("#deck-title").textContent = D.title;
    $("#deck-count").textContent = `${D.i + 1} / ${D.slides.length}`;
    $("#deck-bar").style.width = `${(100 * (D.i + 1)) / D.slides.length}%`;
    const slide = $("#deck-slide");
    slide.className = "deck-slide" + (s.cover ? " cover" : "") + (s.end ? " end" : "");
    slide.style.transform = "";
    slide.innerHTML = `<h2>${s.h}</h2><div class="md">${s.html}</div>`;
    slide.querySelectorAll(".md > ul > li, .md > ol > li, .md > p, .deck-opt").forEach((el, k) => el.style.setProperty("--k", Math.min(k, 8)));
    void slide.offsetWidth;
    slide.classList.add(dir > 0 ? "in-next" : dir < 0 ? "in-prev" : "in-fade");
    slide.scrollTop = 0;
    $("#deck-prev").disabled = D.i === 0;
    $("#deck-next").textContent = D.i === D.slides.length - 1 ? "Close" : "Next";
    $("#deck-page").hidden = !D.page;
    clearInk();
    try { localStorage.setItem("deck:" + D.key, D.i); } catch {}
    sync();
  }
  const go = (d) => {
    if (!D) return;
    const i = D.i + d;
    if (i >= D.slides.length) return close();
    if (i < 0) return bounce();
    D.i = i; show(d);
  };
  const jump = (i) => { const d = i - D.i; D.i = i; show(d); };
  function bounce() { const s = $("#deck-slide"); s.classList.remove("bounce"); void s.offsetWidth; s.classList.add("bounce"); }
  function close() {
    if (P.on) togglePresent(false);
    box.hidden = true; document.body.classList.remove("deck-open"); $("#deck-grid").hidden = true; D = null;
  }

  function open(deck) {
    D = deck;
    const saved = +(localStorage.getItem("deck:" + D.key) || 0);
    D.i = saved > 0 && saved < D.slides.length - 1 ? saved : 0;
    box.hidden = false;
    document.body.classList.add("deck-open");
    show();
    if (saved && D.i) window.toast?.(`Picked up at slide ${D.i + 1}`);
  }

  // ---- public entry points
  window.openDeckDoc = async (path, extra = {}) => {
    const r = await fetch(`/repo/${path}`);
    if (!r.ok) return toast("Could not open " + path);
    const { title, slides } = mdSlides(await r.text(), path);
    (extra.quiz || []).forEach((q, n) => slides.push(quizSlide(q, n + 1)));
    if (extra.end) slides.push({ h: extra.end.h, html: extra.end.html, end: true });
    open({ key: path, title: extra.title || title, slides, page: () => openDoc(path), onClick: extra.onClick });
  };

  window.openDeckPaper = async (pdf, id, title) => {
    toast("Making slides from the paper…");
    const d = await api(`/api/deck/paper?pdf=${encodeURIComponent(pdf)}&title=${encodeURIComponent(title || "")}`);
    const at = (p) => `${readerUrl(pdf, id)}#p${p}`;
    const slides = [{ h: esc(title || "Paper"), cover: true,
      html: `<p>${d.pages} pages · ${d.slides.filter((s) => !s.figure).length} sections · ${d.slides.filter((s) => s.figure).length} figures and tables</p>
        <p class="muted">Every line on these slides is a sentence from the paper itself, picked automatically. Tap a page link to read it in full.</p>` }];
    for (const s of d.slides)
      slides.push({ h: esc(s.h), html: `${s.figure ? `<p class="deck-fig">${esc(s.points[0])}</p>` : `<ul>${s.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>`}
        <p><a class="btn small ghost" href="${at(s.page)}">Open page ${s.page}</a></p>` });
    slides.push({ h: "Your turn", end: true, html: `<p>In one or two sentences: what is the paper's main claim, and does it matter for your PhD?</p>
      <p><a class="btn" href="${readerUrl(pdf, id)}">Read the paper</a></p>` });
    open({ key: "paper:" + pdf, title: title || "Paper", slides });
  };

  window.openDeckSlides = (deck) => open({ key: deck.key, title: deck.title, slides: deck.slides });

  // ---- overview grid: every slide as a card, tap to jump
  function grid(showIt = $("#deck-grid").hidden) {
    const g = $("#deck-grid");
    g.hidden = !showIt;
    if (!showIt) return;
    g.innerHTML = D.slides.map((s, i) => `<button class="deck-thumb${i === D.i ? " on" : ""}" data-i="${i}" style="--k:${Math.min(i, 20)}">
      <span class="n">${i + 1}</span><b>${s.h}</b><span class="muted">${(s.html.replace(/<[^>]+>/g, " ").match(/\S+/g) || []).slice(0, 14).join(" ")}…</span></button>`).join("");
    g.querySelector(".on")?.scrollIntoView({ block: "center" });
  }
  $("#deck-grid").addEventListener("click", (e) => { const b = e.target.closest("[data-i]"); if (b) { grid(false); jump(+b.dataset.i); } });

  // ---- presenting: pointer, pen, black screen, timer, big screen
  const P = { on: false, tool: "none", ink: [], t0: 0, timer: null, black: false };
  const cv = $("#deck-ink"), cx = cv.getContext("2d");
  function sizeInk() {
    const r = $("#deck-stage").getBoundingClientRect(), dpr = devicePixelRatio || 1;
    cv.width = r.width * dpr; cv.height = r.height * dpr; cv.style.width = r.width + "px"; cv.style.height = r.height + "px";
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); drawInk();
  }
  function drawInk(laser) {
    const r = cv.getBoundingClientRect();
    cx.clearRect(0, 0, r.width, r.height);
    cx.lineCap = cx.lineJoin = "round"; cx.strokeStyle = "#e5484d"; cx.lineWidth = 4;
    for (const st of P.ink) { cx.beginPath(); st.forEach(([x, y], k) => (k ? cx.lineTo(x * r.width, y * r.height) : cx.moveTo(x * r.width, y * r.height))); cx.stroke(); }
    if (laser) { cx.fillStyle = "rgba(229,72,77,.85)"; cx.shadowColor = "#e5484d"; cx.shadowBlur = 18; cx.beginPath(); cx.arc(laser[0] * r.width, laser[1] * r.height, 9, 0, 7); cx.fill(); cx.shadowBlur = 0; }
  }
  function clearInk() { P.ink = []; drawInk(); }
  let drawing = null;
  cv.addEventListener("pointerdown", (e) => {
    if (P.tool === "none") return;
    const r = cv.getBoundingClientRect(), p = [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
    cv.setPointerCapture(e.pointerId);
    if (P.tool === "pen") { drawing = [p]; P.ink.push(drawing); }
    else { P.laser = p; drawInk(p); sync(true); }
  });
  cv.addEventListener("pointermove", (e) => {
    if (P.tool === "none") return;
    const r = cv.getBoundingClientRect(), p = [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
    if (P.tool === "pen" && drawing) { drawing.push(p); drawInk(); sync(true); }
    if (P.tool === "laser" && e.buttons) { P.laser = p; drawInk(p); sync(true); }
  });
  cv.addEventListener("pointerup", () => { drawing = null; if (P.tool === "laser") { P.laser = null; drawInk(); } sync(); });
  function setTool(t) {
    P.tool = P.tool === t ? "none" : t;
    cv.classList.toggle("active", P.tool !== "none");
    document.querySelectorAll("#deck-tools [data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === P.tool));
  }
  function togglePresent(on = !P.on) {
    P.on = on;
    box.classList.toggle("presenting", on);
    $("#deck-tools").hidden = !on;
    window.LumenOS?.immersive?.(on);
    clearInterval(P.timer);
    if (on) {
      P.t0 = Date.now();
      P.timer = setInterval(() => { const s = Math.floor((Date.now() - P.t0) / 1000); $("#deck-timer").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }, 1000);
      requestAnimationFrame(sizeInk);
    } else {
      if (P.tool !== "none") setTool(P.tool);
      P.black = false; box.classList.remove("black");
      if (!$("#deck-share").hidden) { api("/api/present/share", { on: false }).catch(() => {}); $("#deck-share").hidden = true; }
    }
    sync();
  }
  let syncT = 0, syncQ = null;
  function sync(fast) {          // the big screen (projector / TV / laptop browser) follows this state
    if (!D || !P.on) return;
    const s = D.slides[D.i];
    const body = { title: D.title, h: s.h, html: s.html, cover: !!s.cover, i: D.i, n: D.slides.length,
                   ink: P.ink, laser: P.laser || null, black: P.black };
    clearTimeout(syncQ);
    const send = () => { syncT = Date.now(); api("/api/present", body).catch(() => {}); };
    if (!fast || Date.now() - syncT > 60) send(); else syncQ = setTimeout(send, 60);
  }

  // ---- controls
  $("#deck-prev").onclick = () => go(-1);
  $("#deck-next").onclick = () => go(1);
  $("#deck-close").onclick = close;
  $("#deck-page").onclick = () => { const p = D.page; close(); p(); };
  $("#deck-gridbtn").onclick = () => grid();
  $("#deck-present").onclick = () => togglePresent();
  $("#deck-tools").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.tool) setTool(b.dataset.tool);
    if (b.id === "deck-clear") { clearInk(); sync(); }
    if (b.id === "deck-black") { P.black = !P.black; box.classList.toggle("black", P.black); sync(); }
    if (b.id === "deck-cast") {
      if (window.LumenOS?.openCast) { window.LumenOS.openCast(); toast("Pick your TV or projector. Lumen shows the slides full size there."); }
      else toast("Open this on the tablet to cast to a TV or projector");
    }
    if (b.id === "deck-link") shareLink();
  });
  async function shareLink() {
    const r = await api("/api/present/share", { on: true }).catch((e) => ({ error: e.message }));
    if (r.error) return toast(r.error);
    $("#deck-share").hidden = false;
    $("#deck-share").innerHTML = `<b>On the laptop or PC (same Wi-Fi), open</b><code>${esc(r.url)}</code>
      <span class="muted">Code ${esc(r.code)}. Only these slides are shown, read-only. It stops when you stop presenting.</span>
      <button class="small ghost" id="deck-share-off">Stop sharing</button>`;
    $("#deck-share-off").onclick = async () => { await api("/api/present/share", { on: false }); $("#deck-share").hidden = true; };
  }
  document.addEventListener("keydown", (e) => {
    if (box.hidden || /input|textarea/i.test(e.target.tagName)) return;
    const k = e.key;
    if (k === "ArrowRight" || k === "PageDown" || k === " " || k === "ArrowDown") { e.preventDefault(); go(1); }
    else if (k === "ArrowLeft" || k === "PageUp" || k === "ArrowUp") { e.preventDefault(); go(-1); }
    else if (k === "Escape") { $("#deck-grid").hidden ? (P.on ? togglePresent(false) : close()) : grid(false); }
    else if (k === "g" || k === "o") grid();
    else if (k === "b" || k === ".") { P.black = !P.black; box.classList.toggle("black", P.black); sync(); }
    else if (k === "p") setTool("pen");
    else if (k === "l") setTool("laser");
    else if (k === "Home") jump(0);
    else if (k === "End") jump(D.slides.length - 1);
  });
  // drag to turn the page: the slide follows the finger, then slides away or springs back
  const slideEl = $("#deck-slide");
  let sx = null, sy = 0, dragging = false;
  slideEl.addEventListener("pointerdown", (e) => { if (e.button > 0 || e.target.closest("a,button,input")) return; sx = e.clientX; sy = e.clientY; dragging = false; });
  slideEl.addEventListener("pointermove", (e) => {
    if (sx === null) return;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    if (!dragging && Math.abs(dx) > 12 && Math.abs(dx) > 1.5 * Math.abs(dy)) { dragging = true; slideEl.classList.add("dragging"); }
    if (dragging) slideEl.style.transform = `translateX(${dx * ((dx > 0 && D.i === 0) || (dx < 0 && D.i === D.slides.length - 1) ? 0.3 : 1)}px)`;
  });
  const release = (e) => {
    if (sx === null) return;
    const dx = e.clientX - sx, w = slideEl.clientWidth;
    sx = null;
    slideEl.classList.remove("dragging");
    if (!dragging) {        // a tap near the left or right edge turns the page
      const r = slideEl.getBoundingClientRect(), x = (e.clientX - r.left) / r.width;
      if (!e.target.closest("a,button,input,.deck-opt") && (x < 0.12 || x > 0.88)) go(x < 0.5 ? -1 : 1);
      return;
    }
    dragging = false;
    if (Math.abs(dx) > Math.min(140, w * 0.18)) go(dx < 0 ? 1 : -1);
    else { slideEl.classList.add("spring"); slideEl.style.transform = ""; setTimeout(() => slideEl.classList.remove("spring"), 250); }
  };
  slideEl.addEventListener("pointerup", release);
  slideEl.addEventListener("pointercancel", (e) => { if (sx !== null) { sx = null; dragging = false; slideEl.classList.remove("dragging"); slideEl.style.transform = ""; } });
  slideEl.addEventListener("click", (e) => {
    const b = e.target.closest(".deck-opt");
    if (b) {
      const q = D.slides[D.i].quiz;
      slideEl.querySelectorAll(".deck-opt").forEach((x) => { x.disabled = true; x.classList.toggle("right", +x.dataset.j === q.answer); });
      if (+b.dataset.j !== q.answer) b.classList.add("wrong");
      slideEl.querySelector(".deck-explain").hidden = false;
      return;
    }
    if (D.onClick) D.onClick(e, close);
  });
  window.addEventListener("resize", () => { if (!box.hidden && P.on) sizeInk(); });
})();
