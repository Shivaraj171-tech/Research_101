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
data = dict(papers=papers, quiz={**Q.QUIZ, **PD.QUIZ25}, glossary=Q.GLOSSARY, icons=ICONS)
tpl = open(os.path.join(ROOT, "explainers", "template.html")).read()
out = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
open(os.path.join(ROOT, "explainers", "index.html"), "w").write(out)
print("explainers/index.html", len(out) // 1024, "KB,", len(papers), "papers")
