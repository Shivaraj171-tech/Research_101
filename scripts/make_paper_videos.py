#!/usr/bin/env python3
"""Data for the step-by-step paper videos played in Lumen (Learn → Videos).

Writes assets/papers/videos.json from the same reviewed facts as the whiteboard animations
(scripts/paper_reviews.py and scripts/paper_results.py), so the two never disagree.
The player (tracker/static/video.js) turns each paper into about ten short scenes with narration.

    python scripts/make_paper_videos.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_results as PR  # noqa: E402
import paper_reviews as P  # noqa: E402
from make_whiteboards import ICONS  # noqa: E402
from video_glossary import ALIASES, GLOSSARY  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "papers", "videos.json")


def arxiv_id(url):
    m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", url or "")
    return m.group(1) if m else ""


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def video(p):
    slug = p["slug"]
    a = p.get("audit") or {}
    flaws = []
    sev = {"🔴": "serious", "🟠": "major", "🟡": "minor"}
    for f in (a.get("flaws") or [])[:3]:                       # (severity marker, text, kind)
        mark, text = (f[0], f[1]) if isinstance(f, (list, tuple)) else ("", f)
        flaws.append([sev.get(mark, ""), clean(text)])
    r = PR.RESULTS.get(slug)
    return {
        "slug": slug, "title": p["title"], "cite": p["cite"], "url": p["url"], "arxiv": arxiv_id(p["url"]),
        "folder": p["folder"],
        "goal": clean(PR.GOAL.get(slug, "")),
        "claim": clean(PR.CLAIM8.get(slug) or ((a.get("claims") or [""])[0])),
        "steps": [{"icon": ic, "cap": clean(cap), "nar": clean(nar)} for ic, cap, nar in p["scenes"]],
        "results": ({"title": r["title"], "unit": r["unit"], "source": r["source"], "takeaway": clean(r["takeaway"]),
                     "bars": [[lab, v, kind] for lab, v, kind in r["bars"]], "ref": r.get("ref")} if r else None),
        "no_numbers": clean(PR.NO_NUMBERS.get(slug, "")),
        "flaw": {"head": clean(p["flaw"][0]), "text": clean(p["flaw"][1])},
        "issues": flaws[:3],
        "fix": {"head": clean(p["fix"][0]), "text": clean(p["fix"][1]),
                "paper": clean(PR.PAPERFIX8.get(slug) or "; ".join(a.get("fixes") or []))},
        "us": clean(" ".join(a["us"]) if isinstance(a.get("us"), list) else a.get("us", "")),
    }


def main():
    papers = P.FIRST8 + P.REST
    vids = [video(p) for p in papers]
    used = sorted({s["icon"] for v in vids for s in v["steps"]} | {"chart", "warn", "bulb", "check", "target"})
    data = {"generated": "from scripts/paper_reviews.py and scripts/paper_results.py",
            "icons": {k: ICONS[k] for k in used if k in ICONS},
            "glossary": {**GLOSSARY, **{a: GLOSSARY[t] for a, t in ALIASES.items()}}, "videos": vids}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"{len(vids)} videos -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
