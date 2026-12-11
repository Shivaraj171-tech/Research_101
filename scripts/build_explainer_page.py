#!/usr/bin/env python3
"""Build explainers/index.html: one offline page with story, simulation and quiz for each paper (pilot: 8 competitors)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_quiz as Q  # noqa: E402
import paper_results as PR  # noqa: E402
import paper_reviews as P  # noqa: E402
import paper_detail as PD  # noqa: E402
import paper_math as PM  # noqa: E402
import concepts as CO  # noqa: E402
import base64, re, subprocess  # noqa: E402
from make_whiteboards import ICONS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
papers = []
for p in P.FIRST8:
    s = p["slug"]
    papers.append(dict(slug=s, title=p["title"], cite=p["cite"], url=p["url"], goal=PR.GOAL[s], scenes=p["scenes"], flaw=p["flaw"], fix=p["fix"],
                       results=PR.RESULTS.get(s), nonum=PR.NO_NUMBERS.get(s, ""), claim=PR.CLAIM8[s], paperfix=PR.PAPERFIX8[s],
                       us=p["fix"][1], group="Closest competitors", auditdoc="docs/15-paper-post-mortems.md"))
for p in P.REST:
    s, a = p["slug"], p["audit"]
    papers.append(dict(slug=s, title=p["title"], cite=p["cite"], url=p["url"], goal=PR.GOAL[s], scenes=p["scenes"], flaw=p["flaw"], fix=p["fix"],
                       results=PR.RESULTS.get(s), nonum=PR.NO_NUMBERS.get(s, ""), claim=" · ".join(a["claims"]), paperfix="; ".join(a["fixes"]),
                       us=a["us"], audit=dict(a, why=PD.WHY[s]), group="Must-read papers", auditdoc="docs/16-post-mortems-must-read.md"))
# ---- the papers' own result figures, if scripts/extract_figures.py has been run on the PDFs
fidx = os.path.join(ROOT, "assets", "figures", "index.json")
FIG = json.load(open(fidx)) if os.path.exists(fidx) else {}
vpath = os.path.join(ROOT, "assets", "figures", "vision.json")
VIS = json.load(open(vpath)) if os.path.exists(vpath) else {}
for p in papers:
    vis = VIS.get(p["slug"], {})
    p["figs"] = [dict(src="../" + f["file"], kind=f["kind"], num=f["num"], page=f["page"], caption=f["caption"], w=f.get("w"), h=f.get("h"), note=vis.get(f["id"], {}).get("note", ""))
                 for f in FIG.get(p["slug"], {}).get("figures", []) if f.get("use") and os.path.exists(os.path.join(ROOT, f["file"]))]
print(sum(1 for p in papers if p["figs"]), "papers with their own figures")
# ---- math: render TeX with KaTeX (offline) and attach HTML
tex = [t for s_ in PM.MATH.values() for m in s_ for t in m["tex"] + m.get("ex", [])] + [t for c in CO.CONCEPTS for part in c["parts"] for t in (part[2] if len(part) > 2 else [])]
html = json.loads(subprocess.run(["node", os.path.join(ROOT, "scripts", "render_math.js")], input=json.dumps(tex), capture_output=True, text=True, check=True).stdout)
H = dict(zip(tex, html))
for p in papers:
    p["math"] = [dict(m, texh=[H[t] for t in m["tex"]], exh=[H[t] for t in m.get("ex", [])]) for m in PM.MATH.get(p["slug"], [])]
concepts = [dict(c, parts=[dict(h=pt[0], text=pt[1], texh=[H[t] for t in (pt[2] if len(pt) > 2 else [])]) for pt in c["parts"]]) for c in CO.CONCEPTS]
def bibtex(p):
    import re as _re
    cite, url = p["cite"], p["url"]
    m = _re.search(r"arXiv (\d{4}\.\d{4,5})", cite)
    yr = _re.search(r"\((\d{4})\)", cite)
    authors = cite.split(", arXiv")[0] if m else cite.split(", ")[0]
    if not m:  # journal items are listed by hand
        J = {"rayleigh-deviations": ("Tuthill and Sperry and Parker", "Ultrasonic Imaging", "10", "81--89", "1988"),
             "auto-russ-thyroid": ("Lin and others", "Frontiers in Robotics and AI", "12", "", "2025")}
        a, j, v, pg, y = J[p["slug"]]
        body = f"  author = {{{a}}},\n  journal = {{{j}}},\n  volume = {{{v}}},\n" + (f"  pages = {{{pg}}},\n" if pg else "") + f"  year = {{{y}}},\n  url = {{{url}}},"
        kind = "article"
    else:
        au = " and ".join(x.strip() for x in authors.replace(" et al.", ", others").split(",") if x.strip())
        y = yr.group(1) if yr else "20" + m.group(1)[:2]
        body = f"  author = {{{au}}},\n  year = {{{y}}},\n  eprint = {{{m.group(1)}}},\n  archivePrefix = {{arXiv}},\n  url = {{{url}}},"
        kind = "misc"
    key = _re.sub(r"[^a-z]", "", authors.split(",")[0].split(" ")[0].lower()) + y + p["slug"].split("-")[0]
    return (f"% Auto-generated from our review notes. The title below is our short description and the author list may be\n"
            f"% abbreviated: copy the exact title and full authors from the paper before submitting.\n"
            f"@{kind}{{{key},\n  title = {{{p['title']}}},\n{body}\n}}")
for p in papers:
    p["thesis"] = CO.THESIS.get(p["slug"], [])
    p["bib"] = bibtex(p)
kdir = os.environ.get("KATEX_DIR", os.path.join(ROOT, "..", "tools", "node_modules", "katex"))
css = open(os.path.join(kdir, "dist", "katex.min.css")).read()
def _font(m):
    fn = m.group(1)
    b64 = base64.b64encode(open(os.path.join(kdir, "dist", "fonts", fn + ".woff2"), "rb").read()).decode()
    return f'src:url(data:font/woff2;base64,{b64}) format("woff2")'
css = re.sub(r'src:url\(fonts/([A-Za-z0-9_-]+)\.woff2\) format\("woff2"\)[^;}]*', _font, css)
data = dict(concepts=concepts, flash=CO.FLASH, papers=papers, quiz={**Q.QUIZ, **PD.QUIZ25}, glossary=Q.GLOSSARY, icons=ICONS)
tpl = open(os.path.join(ROOT, "explainers", "template.html")).read()
tpl = tpl.replace("/*__KATEX_CSS__*/", css)
out = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
open(os.path.join(ROOT, "explainers", "index.html"), "w").write(out)
print("explainers/index.html", len(out) // 1024, "KB,", len(papers), "papers")
