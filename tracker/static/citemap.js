// Library → Map: how your papers cite each other (OpenAlex), and the papers they keep citing that you don't have.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const NS = "http://www.w3.org/2000/svg";
  const PALETTE = ["#2457d6", "#0e8a6a", "#c2410c", "#7c3aed", "#be185d", "#0369a1", "#a16207", "#4b5563"];
  let G = null, sel = null, poll = null;

  function layout(nodes, links, W, H) {   // small force simulation, run to rest before drawing
    const idx = new Map(nodes.map((n, i) => [n.id, i]));
    nodes.forEach((n, i) => { const a = (i / nodes.length) * Math.PI * 2; n.x = W / 2 + Math.cos(a) * W * 0.35; n.y = H / 2 + Math.sin(a) * H * 0.35; n.vx = n.vy = 0; });
    const L = links.map((l) => [idx.get(l.source), idx.get(l.target)]).filter(([a, b]) => a !== undefined && b !== undefined);
    for (let it = 0; it < 300; it++) {
      const cool = 1 - it / 300;
      for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        let dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + 0.01;
        const f = 900 / d2;
        a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
      }
      for (const [s, t] of L) {
        const a = nodes[s], b = nodes[t], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, f = (d - 90) * 0.02;
        a.vx += (dx / d) * f; a.vy += (dy / d) * f; b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
      }
      for (const n of nodes) {
        n.vx += (W / 2 - n.x) * 0.004; n.vy += (H / 2 - n.y) * 0.004;
        n.x += Math.max(-20, Math.min(20, n.vx)) * cool; n.y += Math.max(-20, Math.min(20, n.vy)) * cool;
        n.vx *= 0.5; n.vy *= 0.5;
        n.x = Math.max(20, Math.min(W - 20, n.x)); n.y = Math.max(20, Math.min(H - 20, n.y));
      }
    }
    return L;
  }

  function draw() {
    const svg = $("#cm-svg"), W = svg.clientWidth || 900, H = 560;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = "";
    const folders = [...new Set(G.nodes.map((n) => n.folder))].sort();
    const color = (f) => PALETTE[folders.indexOf(f) % PALETTE.length];
    const L = layout(G.nodes, G.links, W, H);
    const gL = document.createElementNS(NS, "g"), gN = document.createElementNS(NS, "g");
    svg.append(gL, gN);
    L.forEach(([s, t]) => {
      const a = G.nodes[s], b = G.nodes[t], ln = document.createElementNS(NS, "line");
      Object.entries({ x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "cm-link", "data-s": a.id, "data-t": b.id }).forEach(([k, v]) => ln.setAttribute(k, v));
      gL.append(ln);
    });
    G.nodes.forEach((n, i) => {
      const c = document.createElementNS(NS, "circle");
      const r = 5 + Math.min(14, Math.sqrt(n.in_library_cites) * 4);
      Object.entries({ cx: n.x, cy: n.y, r, fill: color(n.folder), class: "cm-node" + (n.status === "done" ? " done" : ""), "data-id": n.id }).forEach(([k, v]) => c.setAttribute(k, v));
      c.style.animationDelay = `${Math.min(i, 60) * 12}ms`;
      const t = document.createElementNS(NS, "title");
      t.textContent = n.title;
      c.append(t);
      gN.append(c);
    });
    $("#cm-legend").innerHTML = folders.map((f) => `<span><i style="background:${color(f)}"></i>${esc(topicName(f))}</span>`).join("")
      + `<span class="muted">Bigger dot = cited by more of your papers</span>`;
  }

  function pick(id) {
    sel = id;
    const n = G.nodes.find((x) => x.id === id);
    document.querySelectorAll("#cm-svg .cm-node").forEach((c) => c.classList.toggle("on", +c.dataset.id === id));
    document.querySelectorAll("#cm-svg .cm-link").forEach((l) => l.classList.toggle("on", +l.dataset.s === id || +l.dataset.t === id));
    const cites = G.links.filter((l) => l.source === id).map((l) => G.nodes.find((x) => x.id === l.target)?.title);
    const citedBy = G.links.filter((l) => l.target === id).map((l) => G.nodes.find((x) => x.id === l.source)?.title);
    $("#cm-info").innerHTML = `<b>${esc(n.title)}</b><span class="muted">${esc(n.year || "")} · cited ${n.cited_by.toLocaleString()} times worldwide · ${esc(n.status)}</span>
      ${citedBy.length ? `<p><b>Cited by ${citedBy.length} of your papers</b></p><ul>${citedBy.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
      ${cites.length ? `<p><b>Cites ${cites.length} of your papers</b></p><ul>${cites.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
      <p><a href="#library?q=${encodeURIComponent(n.title.slice(0, 40))}" class="btn small ghost" data-find="${esc(n.title)}">Find in library</a></p>`;
  }

  async function load() {
    G = await api("/api/citemap");
    const s = G.state;
    $("#cm-status").textContent = s.running ? `Matching papers with Semantic Scholar… ${s.done} of ${s.total}`
      : s.error ? s.error : G.nodes.length ? `${G.nodes.length} papers matched, ${G.links.length} citations between them${G.unmatched ? ` · ${G.unmatched} not found` : ""}${s.finished ? ` · updated ${s.finished.replace("T", " ")}` : ""}`
      : "Not built yet. Tap Refresh (needs internet, about a minute).";
    clearTimeout(poll);
    if (s.running) poll = setTimeout(load, 3000);
    if (G.nodes.length) draw();
    $("#cm-missing").innerHTML = G.missing.length ? G.missing.map((m) => `<div class="card cm-miss">
        <div><b>${esc(m.title)}</b><span class="muted">${esc(m.authors || "")} ${m.year || ""} · cited by ${m.cited_by_yours} of your papers · ${(m.cited_by || 0).toLocaleString()} citations</span></div>
        <button class="small" data-add="${esc(m.ref || m.title)}">Add</button></div>`).join("")
      : `<p class="muted">Nothing yet.</p>`;
  }

  $("#cm-svg").addEventListener("click", (e) => { const c = e.target.closest(".cm-node"); if (c) pick(+c.dataset.id); });
  $("#cm-refresh").onclick = async () => { await api("/api/citemap/refresh", {}); toast("Updating the map in the background"); load(); };
  $("#cm-missing").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-add]");
    if (!b) return;
    b.disabled = true; b.textContent = "Adding…";
    try {
      const r = await api("/api/papers/add", { ref: b.dataset.add });
      b.outerHTML = `<span class="muted">${r.existed ? "Already in library" : "Added to Inbox"}${r.pdf ? " with PDF" : ""}</span>`;
    } catch (er) { b.disabled = false; b.textContent = "Add"; toast(er.message); }
  });
  $("#cm-info").addEventListener("click", (e) => {
    const f = e.target.closest("[data-find]");
    if (!f) return;
    e.preventDefault();
    showLibSub("papers"); $("#lib-search").value = f.dataset.find.slice(0, 40); $("#lib-search").dispatchEvent(new Event("input"));
  });
  window.loadCiteMap = load;
})();
