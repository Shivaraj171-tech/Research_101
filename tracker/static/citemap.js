// Library → Map: how your papers cite each other (OpenAlex), and the papers they keep citing that you don't have.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const NS = "http://www.w3.org/2000/svg";
  const PALETTE = ["#2457d6", "#0e8a6a", "#c2410c", "#7c3aed", "#be185d", "#0369a1", "#a16207", "#4b5563"];
  let G = null, sel = null, poll = null;

  function layout(nodes, links, W, H) {   // Fruchterman-Reingold for linked papers; unlinked ones in a row below
    const idx = new Map(nodes.map((n, i) => [n.id, i]));
    const L = links.map((l) => [idx.get(l.source), idx.get(l.target)]).filter(([a, b]) => a !== undefined && b !== undefined);
    const linked = new Set(L.flat());
    const lone = nodes.filter((_, i) => !linked.has(i));
    const top = lone.length ? H - 50 : H;                    // area for the linked papers
    lone.forEach((p, i) => { p.x = 30 + ((W - 60) * (i + 0.5)) / lone.length; p.y = H - 22; p.lone = true; });
    const act = [...linked];
    const n = act.length, k = 0.35 * Math.sqrt((W * top) / Math.max(n, 1));
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    act.forEach((i) => { nodes[i].x = W / 2 + (rnd() - 0.5) * W * 0.6; nodes[i].y = top / 2 + (rnd() - 0.5) * top * 0.6; });
    const ITER = 280;
    for (let it = 0; it < ITER; it++) {
      const t = (W / 8) * (1 - it / ITER) + 1;
      const dx = new Map(act.map((i) => [i, 0])), dy = new Map(act.map((i) => [i, 0]));
      for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) {
        const i = act[a], j = act[b];
        const ex = nodes[i].x - nodes[j].x, ey = nodes[i].y - nodes[j].y, d = Math.max(Math.hypot(ex, ey), 0.5), f = (k * k) / d;
        dx.set(i, dx.get(i) + (ex / d) * f); dy.set(i, dy.get(i) + (ey / d) * f);
        dx.set(j, dx.get(j) - (ex / d) * f); dy.set(j, dy.get(j) - (ey / d) * f);
      }
      for (const [a, b] of L) {
        const ex = nodes[a].x - nodes[b].x, ey = nodes[a].y - nodes[b].y, d = Math.max(Math.hypot(ex, ey), 0.5), f = (d * d) / k;
        dx.set(a, dx.get(a) - (ex / d) * f); dy.set(a, dy.get(a) - (ey / d) * f);
        dx.set(b, dx.get(b) + (ex / d) * f); dy.set(b, dy.get(b) + (ey / d) * f);
      }
      for (const i of act) {
        const p = nodes[i];
        const gx = dx.get(i) + (W / 2 - p.x) * 0.1, gy = dy.get(i) + (top / 2 - p.y) * 0.1;   // pull to the centre
        const m = Math.hypot(gx, gy) || 1, step = Math.min(m, t);
        p.x = Math.max(24, Math.min(W - 24, p.x + (gx / m) * step));
        p.y = Math.max(24, Math.min(top - 24, p.y + (gy / m) * step));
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
