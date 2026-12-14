// Lumen handwriting pad: pen / highlighter / eraser, pressure, palm rejection, undo, ruled or grid paper.
// Strokes are stored as vectors (page units: 1000 wide), so they redraw sharply at any size.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const W = 1000;
  const pad = { id: null, strokes: [], redo: [], tool: "pen", color: "#1f2328", size: 2.2, bg: "lines", h: 1400, penSeen: false, dirty: false };
  const cv = $("#sk-canvas"), ctx = cv.getContext("2d");
  let scale = 1, cur = null;

  function fit() {
    const box = cv.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    scale = box.width / W;
    cv.style.width = box.width + "px";
    cv.style.height = pad.h * scale + "px";
    cv.width = Math.round(box.width * dpr);
    cv.height = Math.round(pad.h * scale * dpr);
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
    draw();
  }
  function paper(c) {
    c.fillStyle = "#fffdf8";
    c.fillRect(0, 0, W, pad.h);
    if (pad.bg === "blank") return;
    c.strokeStyle = pad.bg === "grid" ? "#e6e9ef" : "#dfe6f2";
    c.lineWidth = 1;
    c.beginPath();
    const step = pad.bg === "grid" ? 25 : 34;
    for (let y = 60; y < pad.h; y += step) { c.moveTo(0, y); c.lineTo(W, y); }
    if (pad.bg === "grid") for (let x = 0; x < W; x += step) { c.moveTo(x, 0); c.lineTo(x, pad.h); }
    c.stroke();
  }
  function stroke(c, s) {
    const p = s.p;
    if (!p.length) return;
    c.save();
    c.lineCap = "round"; c.lineJoin = "round";
    c.strokeStyle = s.c;
    if (s.t === "hl") { c.globalAlpha = 0.3; c.globalCompositeOperation = "multiply"; }
    if (p.length === 1) { c.fillStyle = s.c; c.beginPath(); c.arc(p[0][0], p[0][1], s.w / 2, 0, 7); c.fill(); }
    for (let i = 1; i < p.length; i++) {
      const pr = s.t === "hl" ? 1 : 0.45 + 0.9 * ((p[i][2] + p[i - 1][2]) / 2);
      c.lineWidth = s.w * pr;
      c.beginPath(); c.moveTo(p[i - 1][0], p[i - 1][1]); c.lineTo(p[i][0], p[i][1]); c.stroke();
    }
    c.restore();
  }
  function draw() {
    paper(ctx);
    pad.strokes.forEach((s) => stroke(ctx, s));
    if (cur) stroke(ctx, cur);
  }
  const pt = (e) => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / scale, (e.clientY - r.top) / scale, e.pressure || 0.5]; };
  function eraseAt(x, y) {
    const n = pad.strokes.length;
    pad.strokes = pad.strokes.filter((s) => !s.p.some(([a, b]) => Math.hypot(a - x, b - y) < 12));
    if (pad.strokes.length !== n) { pad.dirty = true; draw(); }
  }
  cv.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "pen") pad.penSeen = true;
    if (pad.penSeen && e.pointerType === "touch") return;   // palm rejection once a stylus is used
    if (e.button > 0) return;
    cv.setPointerCapture(e.pointerId);
    const [x, y, pr] = pt(e);
    if (pad.tool === "eraser") { cur = { erase: true }; eraseAt(x, y); return; }
    cur = { t: pad.tool === "hl" ? "hl" : "pen", c: pad.tool === "hl" ? "#ffd400" : pad.color, w: pad.tool === "hl" ? 16 : pad.size, p: [[x, y, pr]] };
    pad.redo = [];
    e.preventDefault();
  });
  cv.addEventListener("pointermove", (e) => {
    if (!cur) return;
    const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : [e];
    for (const ev of evs) {
      const [x, y, pr] = pt(ev);
      if (cur.erase) eraseAt(x, y);
      else {
        const last = cur.p[cur.p.length - 1];
        if (Math.hypot(x - last[0], y - last[1]) > 0.6) cur.p.push([Math.round(x * 10) / 10, Math.round(y * 10) / 10, Math.round(pr * 100) / 100]);
      }
    }
    if (!cur.erase) { stroke(ctx, { ...cur, p: cur.p.slice(-3) }); }
    e.preventDefault();
  });
  const end = () => {
    if (cur && !cur.erase && cur.p.length) { pad.strokes.push(cur); pad.dirty = true; }
    cur = null;
    if (pad.strokes.length && pad.strokes.at(-1).p.at(-1)[1] > pad.h - 200) { pad.h += 700; fit(); }  // grow the page
    else draw();
  };
  cv.addEventListener("pointerup", end);
  cv.addEventListener("pointercancel", end);
  cv.addEventListener("touchmove", (e) => { if (pad.tool !== "scroll" && (!pad.penSeen || e.touches.length === 1 && cur)) e.preventDefault(); }, { passive: false });

  $("#sk-tools").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.tool) { pad.tool = b.dataset.tool; }
    if (b.dataset.color) { pad.color = b.dataset.color; if (pad.tool !== "pen") pad.tool = "pen"; }
    if (b.dataset.size) pad.size = +b.dataset.size;
    if (b.dataset.bg) { pad.bg = b.dataset.bg; pad.dirty = true; }
    if (b.id === "sk-undo" && pad.strokes.length) { pad.redo.push(pad.strokes.pop()); pad.dirty = true; }
    if (b.id === "sk-redo" && pad.redo.length) { pad.strokes.push(pad.redo.pop()); pad.dirty = true; }
    if (b.id === "sk-clear" && pad.strokes.length && confirm("Clear the whole page?")) { pad.redo = pad.strokes; pad.strokes = []; pad.dirty = true; }
    ui();
    draw();
  });
  function ui() {
    document.querySelectorAll("#sk-tools [data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === pad.tool));
    document.querySelectorAll("#sk-tools [data-color]").forEach((b) => b.classList.toggle("on", b.dataset.color === pad.color && pad.tool === "pen"));
    document.querySelectorAll("#sk-tools [data-size]").forEach((b) => b.classList.toggle("on", +b.dataset.size === pad.size));
    document.querySelectorAll("#sk-tools [data-bg]").forEach((b) => b.classList.toggle("on", b.dataset.bg === pad.bg));
  }

  function png() {
    const bottom = Math.max(400, ...pad.strokes.flatMap((s) => s.p.map((q) => q[1]))) + 40;
    const h = Math.min(pad.h, Math.ceil(bottom)), k = 1.6;
    const c = document.createElement("canvas");
    c.width = W * k; c.height = h * k;
    const x = c.getContext("2d");
    x.scale(k, k);
    const saved = pad.h; pad.h = h; paper(x); pad.h = saved;
    pad.strokes.forEach((s) => stroke(x, s));
    return c.toDataURL("image/png");
  }
  async function save(toNotebook) {
    if (!pad.strokes.length) return toast("Nothing drawn yet");
    const title = $("#sk-name").value.trim() || `Sketch ${new Date().toLocaleDateString()}`;
    const r = await api("/api/sketches", { id: pad.id, title, project: $("#sk-project").value, png: png(), strokes: pad.strokes, bg: pad.bg, h: pad.h });
    pad.id = r.id; pad.dirty = false;
    $("#sk-name").value = title;
    if (toNotebook) {
      await api("/api/notebook", { text: `**${title}**\n\n![${title}](/sketch/${r.id}.png?v=${Date.now()})`, project: $("#sk-project").value, kind: "note" });
      toast("Saved and added to the lab notebook");
    } else toast("Saved");
    list();
  }
  $("#sk-save").onclick = () => save(false);
  $("#sk-nb").onclick = () => save(true);
  $("#sk-new").onclick = () => {
    if (pad.dirty && !confirm("Start a new page? Unsaved strokes will be lost.")) return;
    Object.assign(pad, { id: null, strokes: [], redo: [], h: 1400, dirty: false });
    $("#sk-name").value = ""; $("#sk-project").value = "";
    fit();
  };
  async function list() {
    const d = await api("/api/sketches");
    $("#sk-list").innerHTML = d.sketches.map((s) => `<button class="sk-thumb" data-id="${s.id}"><img src="/sketch/${s.id}.png?v=${encodeURIComponent(s.updated)}" alt="">
      <b>${esc(s.title)}</b><span class="muted">${s.updated.slice(0, 10)}${s.project ? " · " + esc(s.project) : ""}</span></button>`).join("")
      || `<p class="muted">Saved sketches appear here.</p>`;
  }
  $("#sk-list").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-id]");
    if (!b) return;
    if (pad.dirty && !confirm("Open another sketch? Unsaved strokes will be lost.")) return;
    const s = (await api("/api/sketches")).sketches.find((x) => x.id === +b.dataset.id);
    const d = await api(`/api/sketches?id=${b.dataset.id}`);
    Object.assign(pad, { id: s.id, strokes: d.strokes || [], redo: [], bg: d.bg || "lines", h: d.h || 1400, dirty: false });
    $("#sk-name").value = s.title; $("#sk-project").value = s.project;
    ui(); fit();
    window.scrollTo({ top: $("#sk-pad").offsetTop - 70, behavior: "smooth" });
  });
  $("#sk-del").onclick = async () => {
    if (!pad.id || !confirm("Delete this sketch?")) return;
    await api("/api/sketches/delete", { id: pad.id });
    $("#sk-new").click();
    list();
  };
  window.addEventListener("resize", () => { if (!$("#rsub-sketch").hidden) fit(); });
  window.loadSketch = async () => { ui(); requestAnimationFrame(fit); await list(); };
})();
