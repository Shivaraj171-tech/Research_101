"use strict";
// Small Markdown renderer for the repo's docs: headings, paragraphs, lists, quotes, code,
// tables, links, images, bold/italic/code. Math is left as written. Input is escaped first.
(function () {
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function inline(s, base) {
    s = esc(s);
    const codes = [];
    s = s.replace(/`([^`]+)`/g, (_, c) => { codes.push(c); return `\u0000${codes.length - 1}\u0000`; });
    s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)[^)]*\)/g, (_, alt, src) => `<img alt="${alt}" src="${link(src, base)}">`);
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)[^)]*\)/g, (_, t, href) => {
      const h = link(href, base);
      const ext = /^https?:/.test(h);
      return `<a href="${h}"${ext ? ' target="_blank" rel="noopener"' : ""} data-md="${/\.md(#|$)/.test(h) ? 1 : 0}">${t}</a>`;
    });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*\w])\*([^*\n]+)\*/g, "$1<i>$2</i>");
    s = s.replace(/(^|\s)(https?:\/\/[^\s<]+)/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
    return s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[+i]}</code>`);
  }

  // Resolve a relative link against the document's folder, served under /repo/.
  function link(href, base) {
    href = href.replace(/&amp;/g, "&");
    if (/^(https?:|mailto:|#|\/)/.test(href)) return esc(href);
    const parts = (base || "").split("/").slice(0, -1);
    for (const p of href.split("/")) {
      if (p === "..") parts.pop(); else if (p !== ".") parts.push(p);
    }
    return esc("/repo/" + parts.join("/"));
  }

  function render(md, base) {
    const lines = md.replace(/\r/g, "").split("\n");
    let html = "", i = 0;
    const isTableSep = (l) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(l);
    const cells = (l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
    while (i < lines.length) {
      const l = lines[i];
      if (/^```/.test(l)) {
        const buf = []; i++;
        while (i < lines.length && !/^```/.test(lines[i])) buf.push(lines[i++]);
        i++; html += `<pre><code>${esc(buf.join("\n"))}</code></pre>`; continue;
      }
      const h = l.match(/^(#{1,6})\s+(.*)/);
      if (h) { html += `<h${h[1].length}>${inline(h[2], base)}</h${h[1].length}>`; i++; continue; }
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)) { html += "<hr>"; i++; continue; }
      if (l.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
        const head = cells(l); i += 2;
        let t = `<div class="table"><table><thead><tr>${head.map((c) => `<th>${inline(c, base)}</th>`).join("")}</tr></thead><tbody>`;
        while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
          t += `<tr>${cells(lines[i]).map((c) => `<td>${inline(c, base)}</td>`).join("")}</tr>`; i++;
        }
        html += t + "</tbody></table></div>"; continue;
      }
      if (/^\s*>/.test(l)) {
        const buf = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) buf.push(lines[i++].replace(/^\s*>\s?/, ""));
        html += `<blockquote>${render(buf.join("\n"), base)}</blockquote>`; continue;
      }
      if (/^\s*([-*+]|\d+[.)])\s+/.test(l)) {
        const ordered = /^\s*\d/.test(l);
        let items = [], cur = null;
        while (i < lines.length && (/^\s*([-*+]|\d+[.)])\s+/.test(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && cur !== null))) {
          const m = lines[i].match(/^\s*([-*+]|\d+[.)])\s+(.*)/);
          if (m && !/^\s{4,}/.test(lines[i])) { cur = [m[2]]; items.push(cur); } else cur.push(lines[i].trim());
          i++;
        }
        const tag = ordered ? "ol" : "ul";
        html += `<${tag}>${items.map((it) => `<li>${inline(it.join(" "), base)}</li>`).join("")}</${tag}>`; continue;
      }
      if (!l.trim()) { i++; continue; }
      const buf = [];
      while (i < lines.length && lines[i].trim() && !/^(#{1,6}\s|```|\s*>|\s*([-*+]|\d+[.)])\s+)/.test(lines[i]) &&
             !(lines[i].includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1]))) buf.push(lines[i++]);
      html += `<p>${inline(buf.join(" "), base)}</p>`;
    }
    return html;
  }
  window.md = { render, inline, esc };
})();
