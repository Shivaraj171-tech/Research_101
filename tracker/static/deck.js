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

  function show() {
    const s = D.slides[D.i];
    $("#deck-title").textContent = D.title;
    $("#deck-count").textContent = `${D.i + 1} / ${D.slides.length}`;
    $("#deck-bar").style.width = `${(100 * (D.i + 1)) / D.slides.length}%`;
    const slide = $("#deck-slide");
    slide.className = "deck-slide" + (s.cover ? " cover" : "") + (s.end ? " end" : "");
    slide.innerHTML = `<h2>${s.h}</h2><div class="md">${s.html}</div>`;
    slide.scrollTop = 0;
    $("#deck-prev").disabled = D.i === 0;
    $("#deck-next").textContent = D.i === D.slides.length - 1 ? "Close" : "Next";
    $("#deck-page").hidden = !D.page;
    try { localStorage.setItem("deck:" + D.key, D.i); } catch {}
  }
  const go = (d) => {
    const i = D.i + d;
    if (i >= D.slides.length) return close();
    if (i < 0) return;
    D.i = i; show();
  };
  function close() { box.hidden = true; document.body.classList.remove("deck-open"); D = null; }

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

  // ---- controls
  $("#deck-prev").onclick = () => go(-1);
  $("#deck-next").onclick = () => go(1);
  $("#deck-close").onclick = close;
  $("#deck-page").onclick = () => { const p = D.page; close(); p(); };
  document.addEventListener("keydown", (e) => {
    if (box.hidden || /input|textarea/i.test(e.target.tagName)) return;
    if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") { e.preventDefault(); go(1); }
    if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); go(-1); }
    if (e.key === "Escape") close();
  });
  let sx = null, sy = 0;
  $("#deck-slide").addEventListener("pointerdown", (e) => { sx = e.clientX; sy = e.clientY; });
  $("#deck-slide").addEventListener("pointerup", (e) => {
    if (sx === null) return;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    sx = null;
    if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) go(dx < 0 ? 1 : -1);
  });
  $("#deck-slide").addEventListener("click", (e) => {
    const b = e.target.closest(".deck-opt");
    if (b) {
      const q = D.slides[D.i].quiz;
      $("#deck-slide").querySelectorAll(".deck-opt").forEach((x) => { x.disabled = true; x.classList.toggle("right", +x.dataset.j === q.answer); });
      if (+b.dataset.j !== q.answer) b.classList.add("wrong");
      $("#deck-slide .deck-explain").hidden = false;
      return;
    }
    if (D.onClick) D.onClick(e, close);
  });
})();
