// Paper videos: each reviewed paper as ~11 short animated scenes with narration (read aloud on the tablet),
// captions, a step-by-step mode, chapters, and a check-yourself game at the end. Data: /api/videos.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const W = { data: null, v: null, scenes: [], i: 0, playing: false, timer: null, voice: true, step: false, speed: 1, present: false };
  const LS = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  W.voice = LS("vid:voice", true); W.step = LS("vid:step", false); W.speed = LS("vid:speed", 1);
  const canSpeak = () => !!(window.LumenOS && LumenOS.speak);
  const WPS = 2.5;                                       // narration words per second at 1x

  async function data() {
    if (!W.data) W.data = await api("/api/videos");
    return W.data;
  }
  window.videoForPaper = (pid) => W.data && W.data.videos.find((v) => v.paper_id === pid);

  // ---------- building blocks
  function icon(name, cls = "") {
    const d = W.data.icons[name] || W.data.icons.bulb || "";
    return `<svg class="vs-ic ${cls}" viewBox="0 0 100 70" aria-hidden="true"><path d="${d}" pathLength="1"/></svg>`;
  }
  function words(text, cls = "vs-say") {   // word-by-word reveal; numbers are highlighted
    let k = 0;
    const html = String(text || "").split(/(\s+)/).map((t) => {
      if (/^\s+$/.test(t) || !t) return t;
      const num = /\d/.test(t) ? " num" : "";
      const bare = t.replace(/^[("'“]+|[)"'”.,;:!?]+$/g, "");
      const g = W.data.glossary || {};
      const term = g[bare] ? bare : g[bare.toLowerCase()] ? bare.toLowerCase() : "";
      if (term) return `<span class="w term${num}" data-term="${esc(term)}" role="button" tabindex="0" style="--w:${k++}">${esc(t)}</span>`;
      return `<span class="w${num}" style="--w:${k++}">${esc(t)}</span>`;
    }).join("");
    return `<p class="${cls}">${html}</p>`;
  }
  const nwords = (s) => String(s || "").split(/\s+/).filter(Boolean).length;
  function pipeline(v, cur) {
    return `<ol class="vs-pipe">${v.steps.map((s, k) => `<li class="${k < cur ? "done" : k === cur ? "on" : ""}">
      ${icon(s.icon, "mini")}<span>${esc(s.cap)}</span></li>`).join("")}</ol>`;
  }
  function chart(r) {
    const max = Math.max(...r.bars.map((b) => b[1]), r.ref ? r.ref[0] : 0) * 1.08 || 1;
    const ref = r.ref ? `<div class="vc-ref" style="--f:${(r.ref[0] / max).toFixed(4)}"><span>${esc(r.ref[1])}</span></div>` : "";
    return `<div class="vchart" role="img" aria-label="${esc(r.title)}"><div class="vc-rows">
      ${r.bars.map(([lab, val, kind], k) => `<div class="vc-row ${kind === "them" ? "them" : "base"}" style="--k:${k}">
        <span class="vc-lab">${esc(lab)}</span>
        <span class="vc-track"><i style="--x:${(100 * val) / max}%"></i><b>${val.toLocaleString()} ${esc(r.unit)}</b></span></div>`).join("")}
      ${ref}</div>
      <div class="vc-key"><span><i class="them"></i>This paper</span><span><i class="base"></i>Comparison</span><span class="muted">Redrawn from ${esc(r.source)}</span></div>
    </div>`;
  }

  // ---------- the scenes of one paper
  function build(v) {
    const S = [];
    const add = (chip, h, html, say, extra = {}) => S.push({ chip, h, html, say, ...extra });
    add("Goal", v.title, `<div class="vs-cite">${esc(v.cite)} · ${esc(topicName(v.folder))}</div>
        ${pipeline(v, -1)}<h3 class="vs-label">The goal</h3>${words(v.goal)}`,
      `${v.title}. The goal: ${v.goal}`, { cover: true });
    add("Claim", "What they claim", `<blockquote class="vs-quote">${icon("target", "big")}${words(v.claim, "vs-say big")}</blockquote>
        <p class="vs-hint">Next: how they did it, in ${v.steps.length} steps.</p>`,
      `They claim: ${v.claim}. Here is how they did it, in ${v.steps.length} steps.`);
    v.steps.forEach((s, k) => add(`Step ${k + 1}`, s.cap, `${pipeline(v, k)}
        <div class="vs-step">${icon(s.icon, "big")}<div><div class="vs-n">Step ${k + 1} of ${v.steps.length}</div>${words(s.nar)}</div></div>`,
      `Step ${k + 1}. ${s.cap}. ${s.nar}`));
    if (v.results) {
      const r = v.results;
      add("Results", r.title, `${chart(r)}${words(r.takeaway, "vs-say take")}`,
        `The results. ${r.title}. ${r.bars.map(([l, x]) => `${l}: ${x} ${r.unit === "%" ? "percent" : r.unit}`).join(". ")}. ${r.takeaway}`);
    } else if (v.no_numbers) {
      add("Results", "Results", `<div class="vs-step">${icon("chart", "big")}${words(v.no_numbers)}</div>`, `The results. ${v.no_numbers}`);
    }
    add("Flaw", "Where it falls short", `<div class="vs-vs">
        <div class="vs-card claim"><span>They claim</span><b>${esc(v.claim)}</b></div>
        <div class="vs-arrow">≠</div>
        <div class="vs-card ev"><span>The evidence</span><b>${esc(v.flaw.head)}</b></div></div>
        ${words(v.flaw.text)}
        ${v.issues.length ? `<ul class="vs-issues">${v.issues.map(([sev, t], k) => `<li style="--k:${k}"><em class="sev ${sev}">${esc(sev || "issue")}</em>${esc(t)}</li>`).join("")}</ul>` : ""}`,
      `The main problem: ${v.flaw.head}. ${v.flaw.text}`);
    add("Fix", v.fix.head, `<div class="vs-two">
        <div class="vs-card fix">${icon("bulb", "mid")}<span>Fix for the paper</span><b>${esc(v.fix.paper || "—")}</b></div>
        <div class="vs-card us">${icon("check", "mid")}<span>What it means for our work</span>${words(v.fix.text, "vs-say small")}
          ${v.us ? `<p class="muted">${esc(v.us)}</p>` : ""}</div></div>`,
      `The fix. ${v.fix.head}. ${v.fix.text}`);
    add("Recap", "The paper in one minute", `<ol class="vs-recap">
        <li style="--k:0"><b>Goal</b> ${esc(v.goal)}</li>
        ${v.steps.map((s, k) => `<li style="--k:${k + 1}">${icon(s.icon, "mini")}<b>Step ${k + 1}</b> ${esc(s.cap)}</li>`).join("")}
        <li class="bad" style="--k:${v.steps.length + 1}"><b>Flaw</b> ${esc(v.flaw.head)}</li>
        <li class="good" style="--k:${v.steps.length + 2}"><b>Fix</b> ${esc(v.fix.head)}</li></ol>`,
      `To recap. ${v.goal} ${v.steps.map((s, k) => `Step ${k + 1}: ${s.cap}.`).join(" ")} The flaw: ${v.flaw.head}. The fix: ${v.fix.head}.`);
    add("Check", "Check yourself", check(v), "Now check yourself. Put the steps in order, then answer the questions.", { quiz: true });
    return S;
  }

  // ---------- check-yourself game
  function shuffle(a) { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [b[i], b[j]] = [b[j], b[i]]; } return b; }
  function check(v) {
    const order = shuffle(v.steps.map((s, k) => [k, s.cap]));
    const others = shuffle(W.data.videos.filter((o) => o.slug !== v.slug).map((o) => o.flaw.head)).slice(0, 2);
    const opts = shuffle([v.flaw.head, ...others]);
    const cards = (v.cards || []).map((c, k) => c.kind === "mcq" && c.options.length
      ? `<div class="vq" data-mcq="${c.answer}"><p><b>${esc(c.front)}</b></p>${c.options.map((o, j) => `<button class="small ghost" data-o="${j}">${esc(o)}</button>`).join("")}</div>`
      : `<details class="vq"><summary><b>${esc(c.front)}</b> <span class="muted">tap to see the answer</span></summary><p>${esc(c.back)}</p></details>`).join("");
    return `<div class="vq" id="vq-order"><p><b>1. Tap the steps in the order the authors did them.</b></p>
        <div class="vq-steps">${order.map(([k, cap]) => `<button class="ghost" data-k="${k}">${esc(cap)}</button>`).join("")}</div>
        <p class="muted" id="vq-order-msg"></p></div>
      <div class="vq" data-mcq="${opts.indexOf(v.flaw.head)}"><p><b>2. Which is this paper's main flaw?</b></p>
        ${opts.map((o, j) => `<button class="small ghost" data-o="${j}">${esc(o)}</button>`).join("")}</div>
      ${cards}`;
  }
  function wireCheck(root) {
    let next = 0;
    root.querySelectorAll("#vq-order [data-k]").forEach((b) => (b.onclick = () => {
      if (b.classList.contains("ok")) return;
      if (+b.dataset.k === next) {
        b.classList.add("ok"); b.dataset.n = ++next;
        if (next === W.v.steps.length) { $("#vq-order-msg").textContent = "All in order. Well done."; done(); }
      } else { b.classList.add("no"); setTimeout(() => b.classList.remove("no"), 500); $("#vq-order-msg").textContent = "Not that one yet. Think about what has to happen first."; }
    }));
    root.querySelectorAll("[data-mcq]").forEach((q) => q.querySelectorAll("[data-o]").forEach((b) => (b.onclick = () => {
      const right = +b.dataset.o === +q.dataset.mcq;
      b.classList.add(right ? "ok" : "no");
      if (right) q.querySelectorAll("[data-o]").forEach((x) => (x.disabled = true));
    })));
  }
  function done() {
    const w = LS("vid:watched", {}); w[W.v.slug] = new Date().toISOString().slice(0, 10);
    localStorage.setItem("vid:watched", JSON.stringify(w));
  }

  // ---------- player
  function ui() {
    if ($("#video")) return;
    document.body.insertAdjacentHTML("beforeend", `<div id="video" class="video" hidden role="dialog" aria-label="Paper video">
      <header class="vid-head"><b id="vid-title"></b><div id="vid-chips" class="vid-chips"></div>
        <button class="small ghost" id="vid-present" title="Show on a TV, projector or laptop">Present</button>
        <button class="small ghost" id="vid-close">Close</button></header>
      <div class="vid-stage" id="vid-stage"><div id="vid-scene" class="vid-scene"></div></div>
      <div class="vid-cap" id="vid-cap"></div>
      <footer class="vid-foot">
        <button class="ghost" id="vid-prev" aria-label="Previous scene">‹</button>
        <button id="vid-play" class="vid-play" aria-label="Play">▶</button>
        <button class="ghost" id="vid-next" aria-label="Next scene">›</button>
        <div class="vid-bar" id="vid-bar"></div>
        <label class="vid-opt"><input type="checkbox" id="vid-voice"> Read aloud</label>
        <label class="vid-opt"><input type="checkbox" id="vid-step"> Pause after each scene</label>
        <select id="vid-speed" aria-label="Speed"><option value="0.8">Slower</option><option value="1">Normal</option><option value="1.25">Faster</option></select>
      </footer></div>`);
    $("#vid-close").onclick = close;
    $("#vid-prev").onclick = () => go(W.i - 1, true);
    $("#vid-next").onclick = () => go(W.i + 1, true);
    $("#vid-play").onclick = () => (W.playing ? pause() : play());
    $("#vid-voice").onchange = (e) => { W.voice = e.target.checked; localStorage.setItem("vid:voice", W.voice); if (W.playing) go(W.i); };
    $("#vid-step").onchange = (e) => { W.step = e.target.checked; localStorage.setItem("vid:step", W.step); };
    $("#vid-speed").onchange = (e) => { W.speed = +e.target.value; localStorage.setItem("vid:speed", W.speed); go(W.i); };
    $("#vid-chips").onclick = (e) => { const b = e.target.closest("[data-i]"); if (b) go(+b.dataset.i, true); };
    $("#vid-bar").onclick = (e) => { const b = e.target.closest("[data-i]"); if (b) go(+b.dataset.i, true); };
    $("#vid-present").onclick = presentToggle;
    $("#vid-stage").addEventListener("click", (e) => {      // tap a jargon word: a plain one-line explanation
      const w = e.target.closest(".term");
      $("#vid-term")?.remove();
      if (!w) return;
      e.stopPropagation();
      const was = W.playing;
      if (was) pause();
      const r = w.getBoundingClientRect(), box = $("#vid-stage").getBoundingClientRect();
      $("#vid-stage").insertAdjacentHTML("beforeend", `<div class="vid-term" id="vid-term" style="left:${Math.max(10, Math.min(r.left - box.left, box.width - 440))}px;top:${r.bottom - box.top + $("#vid-stage").scrollTop + 8}px">
        <b>${esc(w.textContent.replace(/[.,;:]$/, ""))}</b><p>${esc(W.data.glossary[w.dataset.term])}</p>
        <button class="small" id="vid-term-ok">${was ? "Got it, continue" : "Got it"}</button></div>`);
      if (window.LumenOS && LumenOS.speak && W.voice) LumenOS.speak(W.data.glossary[w.dataset.term], 0.95);
      $("#vid-term-ok").onclick = (ev) => { ev.stopPropagation(); $("#vid-term").remove(); if (was) play(); };
    });
    let x0 = null;
    $("#vid-stage").addEventListener("pointerdown", (e) => { x0 = e.clientX; });
    $("#vid-stage").addEventListener("pointerup", (e) => {
      if (x0 === null) return;
      const dx = e.clientX - x0; x0 = null;
      if (Math.abs(dx) > 70 && !e.target.closest(".vid-term")) go(W.i + (dx < 0 ? 1 : -1), true);
    });
    document.addEventListener("keydown", (e) => {
      if ($("#video").hidden || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
      if (e.key === " " || e.key === "k") { e.preventDefault(); W.playing ? pause() : play(); }
      else if (e.key === "ArrowRight") go(W.i + 1, true);
      else if (e.key === "ArrowLeft") go(W.i - 1, true);
      else if (e.key === "Escape") close();
    });
  }

  function render() {
    const s = W.scenes[W.i], stage = $("#vid-scene");
    const wd = 1 / (WPS * W.speed);
    stage.style.setProperty("--wd", `${wd}s`);
    stage.className = "vid-scene vs" + (s.cover ? " cover" : "") + (s.quiz ? " quiz" : "");
    stage.innerHTML = `<h2 class="vs-h">${esc(s.h)}</h2>${s.html}`;
    void stage.offsetWidth;
    stage.classList.add("in");
    if (s.quiz) wireCheck(stage);
    $("#vid-chips").innerHTML = W.scenes.map((x, k) => `<button class="chip ${k === W.i ? "on" : k < W.i ? "seen" : ""}" data-i="${k}">${esc(x.chip)}</button>`).join("");
    $("#vid-chips .on")?.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" });
    $("#vid-bar").innerHTML = W.scenes.map((x, k) => `<i data-i="${k}" class="${k < W.i ? "done" : k === W.i ? "on" : ""}"></i>`).join("");
    $("#vid-cap").textContent = s.say;
    $("#vid-prev").disabled = W.i === 0;
    $("#vid-next").disabled = W.i === W.scenes.length - 1;
    if (W.present) sync();
  }

  function sceneTime(s) { return Math.max(4.5, nwords(s.say) / (WPS * W.speed) + 1.6) * 1000; }

  function go(i, user) {
    if (i < 0 || i >= W.scenes.length) return;
    clearTimeout(W.timer);
    if (canSpeak()) LumenOS.stopSpeaking();
    W.i = i;
    render();
    $("#video").classList.toggle("paused", !W.playing);
    if (user && !W.playing && !W.scenes[i].quiz) play();     // tapping a chapter plays it
    else if (W.playing) narrate();
  }
  function narrate() {
    const s = W.scenes[W.i];
    clearTimeout(W.timer);
    if (s.quiz) { pause(); done(); return; }
    if (W.voice && canSpeak()) {
      window.onLumenSpeechDone = () => { if (W.playing) W.timer = setTimeout(advance, 700); };
      LumenOS.speak(s.say, 0.95 * W.speed);
      W.timer = setTimeout(advance, sceneTime(s) * 2.5);      // safety net if the engine never answers
    } else {
      W.timer = setTimeout(advance, sceneTime(s));
    }
  }
  function advance() {
    if (!W.playing) return;
    if (W.step) { pause(); $("#vid-cap").textContent = "Paused. Tap ▶ or › for the next scene."; return; }
    go(W.i + 1);
  }
  function play() {
    W.playing = true;
    $("#video").classList.remove("paused");
    $("#vid-play").textContent = "❚❚";
    if (W.scenes[W.i].quiz) W.i = 0;
    render(); narrate();
  }
  function pause() {
    W.playing = false;
    clearTimeout(W.timer);
    if (canSpeak()) LumenOS.stopSpeaking();
    $("#video").classList.add("paused");
    $("#vid-play").textContent = "▶";
  }

  // ---------- big screen: reuses the slide follower (/api/present) and the laptop share link
  function sync() {
    const s = W.scenes[W.i];
    api("/api/present", { title: W.v.title, h: s.h, html: `<div class="vid-scene vs in" style="--wd:${1 / (WPS * W.speed)}s">${s.html}</div>`,
      cover: !!s.cover, i: W.i, n: W.scenes.length, ink: [], laser: null, black: false }).catch(() => {});
  }
  async function presentToggle() {
    W.present = !W.present;
    $("#vid-present").classList.toggle("on", W.present);
    if (!W.present) { $("#vid-share")?.remove(); api("/api/present/share", { on: false }).catch(() => {}); return toast("Stopped presenting"); }
    sync();
    if (window.LumenOS && LumenOS.bigScreen && LumenOS.bigScreen()) return toast("Showing on the big screen");
    const pick = await new Promise((ok) => {
      const d = document.createElement("div");
      d.className = "vid-pick";
      d.innerHTML = `<p><b>Show this video on a larger screen</b></p>
        <button data-p="cast">📺 TV or projector (wireless display)</button>
        <button data-p="link">💻 Laptop browser on the same Wi-Fi</button>
        <button class="ghost" data-p="">Cancel</button>`;
      d.onclick = (e) => { const b = e.target.closest("button"); if (b) { d.outerHTML = ""; ok(b.dataset.p); } };
      $("#video").append(d);
    });
    if (pick === "cast" && window.LumenOS && LumenOS.openCast) LumenOS.openCast();
    else if (pick === "link") {
      const r = await api("/api/present/share", { on: true }).catch((e) => ({ error: e.message }));
      if (r.error) toast(r.error);
      else {
        $("#vid-present").insertAdjacentHTML("beforebegin", `<span class="vid-share" id="vid-share" title="Open this on the laptop">Laptop: ${esc(r.url.replace(/^https?:\/\//, ""))}</span>`);
        toast("Open the address shown at the top on the laptop");
      }
    } else if (!pick) { W.present = false; $("#vid-present").classList.remove("on"); }
  }

  async function open(slug, at = 0) {
    await data();
    ui();
    W.v = W.data.videos.find((v) => v.slug === slug);
    if (!W.v) return toast("No video for that paper yet");
    W.scenes = build(W.v);
    W.i = at;
    $("#vid-title").textContent = W.v.title;
    $("#vid-voice").checked = W.voice; $("#vid-voice").disabled = !canSpeak();
    $("#vid-voice").parentElement.title = canSpeak() ? "" : "Read aloud works in the Lumen app";
    $("#vid-step").checked = W.step;
    $("#vid-speed").value = String(W.speed);
    $("#video").hidden = false;
    document.body.classList.add("deck-open");
    if (window.LumenOS && LumenOS.immersive) LumenOS.immersive(true);
    play();
  }
  function close() {
    pause();
    if (W.present) presentToggle();
    $("#video").hidden = true;
    document.body.classList.remove("deck-open");
    if (window.LumenOS && LumenOS.immersive) LumenOS.immersive(false);
    if (typeof loadVideos === "function" && !$("#sub-videos")?.hidden) loadVideos();
  }
  window.openVideo = open;

  // ---------- Learn → Videos list
  window.loadVideos = async () => {
    const d = await data(), w = LS("vid:watched", {});
    const groups = {};
    d.videos.forEach((v) => (groups[v.folder] = groups[v.folder] || []).push(v));
    const seen = d.videos.filter((v) => w[v.slug]).length;
    $("#videos-box").innerHTML = `<div class="card"><div class="section-head"><h2>Paper videos</h2>
        <span class="muted">${seen} of ${d.videos.length} watched</span></div>
        <p class="muted">Each paper in about two minutes: the goal, what they did step by step, the results, the flaw and the fix, then a quick check. Read aloud by the tablet. Tap an underlined word for a plain explanation, or turn on “Pause after each scene” to go at your own pace.</p></div>
      ${Object.keys(groups).sort().map((f) => `<h3 class="vid-group">${esc(topicName(f))}</h3><div class="vid-grid">
        ${groups[f].map((v, k) => `<button class="vid-tile ${w[v.slug] ? "seen" : ""}" data-v="${esc(v.slug)}" style="--k:${k}">
          <span class="vid-icons">${v.steps.map((s) => icon(s.icon, "mini")).join("")}</span>
          <b>${esc(v.title)}</b><span class="muted">${esc(v.cite)}</span>
          <span class="vid-meta">${w[v.slug] ? "✓ Watched" : "▶ Play"} · ${v.steps.length} steps${v.results ? " · results chart" : ""}</span></button>`).join("")}</div>`).join("")}`;
    $("#videos-box").onclick = (e) => { const b = e.target.closest("[data-v]"); if (b) open(b.dataset.v).catch((er) => toast(er.message)); };
  };
  data().catch(() => {});
})();
