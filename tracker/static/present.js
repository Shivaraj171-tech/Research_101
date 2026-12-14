// Big-screen view: follows the slide, pen and pointer from the tablet (long-poll /api/present).
const $ = (s) => document.querySelector(s);
const cv = $("#pv-ink"), cx = cv.getContext("2d");
let v = 0, cur = null;
function size() {
  const r = $("#pv-stage").getBoundingClientRect(), d = devicePixelRatio || 1;
  cv.width = r.width * d; cv.height = r.height * d; cx.setTransform(d, 0, 0, d, 0, 0);
  ink();
}
function ink() {
  const r = cv.getBoundingClientRect();
  cx.clearRect(0, 0, r.width, r.height);
  if (!cur) return;
  cx.lineCap = cx.lineJoin = "round"; cx.strokeStyle = "#e5484d"; cx.lineWidth = 5;
  for (const st of cur.ink || []) { cx.beginPath(); st.forEach(([x, y], k) => (k ? cx.lineTo(x * r.width, y * r.height) : cx.moveTo(x * r.width, y * r.height))); cx.stroke(); }
  if (cur.laser) { cx.fillStyle = "rgba(229,72,77,.9)"; cx.shadowColor = "#e5484d"; cx.shadowBlur = 24; cx.beginPath(); cx.arc(cur.laser[0] * r.width, cur.laser[1] * r.height, 12, 0, 7); cx.fill(); cx.shadowBlur = 0; }
}
function render(s) {
  const turned = !cur || cur.i !== s.i || cur.title !== s.title;
  const dir = cur && s.i < cur.i ? "in-prev" : "in-next";
  cur = s;
  if (turned) {
    const el = $("#pv-slide");
    el.className = "deck-slide pv-slide" + (s.cover ? " cover" : "");
    el.innerHTML = `<h2>${s.h}</h2><div class="md">${s.html}</div>`;
    el.querySelectorAll(".md > ul > li, .md > ol > li, .md > p").forEach((x, k) => x.style.setProperty("--k", Math.min(k, 8)));
    void el.offsetWidth; el.classList.add(dir);
    $("#pv-title").textContent = s.title || "";
    $("#pv-count").textContent = `${s.i + 1} / ${s.n}`;
    $("#pv-bar").style.width = `${(100 * (s.i + 1)) / s.n}%`;
  }
  $("#pv-black").hidden = !s.black;
  ink();
}
async function loop() {
  for (;;) {
    try {
      const r = await fetch(`/api/present?v=${v}`, { cache: "no-store" });
      if (r.status === 410 || r.status === 403) { $("#pv-slide").innerHTML = "<h2>Sharing has ended</h2>"; return; }
      const d = await r.json();
      if (d.v !== v && d.slide) render(d.slide);
      v = d.v;
    } catch { await new Promise((ok) => setTimeout(ok, 1500)); }
  }
}
$("#pv-fs").onclick = () => document.documentElement.requestFullscreen?.();
addEventListener("resize", size);
size();
loop();
