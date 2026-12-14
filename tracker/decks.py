"""Turn a paper's PDF into a short slide deck, using only the paper's own sentences (no model, so nothing is made up).

One slide per section (abstract, introduction, method, results, ...), each with a few key sentences picked by
position and cue words ("we propose", "results show", numbers), plus the figure captions. Every slide keeps its page
number so the reader can open the paper right there.
"""
from __future__ import annotations

import re
import unicodedata

STOP = re.compile(r"^(references|bibliography|acknowledge?ments?|appendix|supplementary)\b", re.I)
KNOWN = ("abstract", "introduction", "background", "related work", "preliminaries", "problem formulation",
         "problem statement", "method", "methods", "methodology", "approach", "proposed method", "system overview",
         "model", "theory", "analysis", "experiments", "experimental setup", "experimental results", "evaluation",
         "results", "simulation", "simulations", "discussion", "limitations", "conclusion", "conclusions",
         "conclusion and future work", "future work", "materials and methods", "case study")
NUM_HEAD = re.compile(r"^\s*(?:\d{1,2}|[IVX]{1,5})\.?\s+([A-Z][A-Za-z][A-Za-z ,:&/\-]{1,58})$")
FIG = re.compile(r"^\s*(Fig\.?|Figure|FIGURE|TABLE|Table)\s*(\d+)\s*[.:|]\s*(.+)")
CUES = re.compile(r"\b(we (propose|present|introduce|show|demonstrate|develop|find|prove|achieve)|our (method|approach|"
                  r"results|contribution|system)|this (paper|work|letter|article)|outperform|improv|reduc|"
                  r"achiev|guarantee|limitation|in contrast|novel|first)\w*", re.I)


def _heading(line: str) -> str | None:
    s = line.strip().rstrip(".:")
    if not s or len(s) > 60:
        return None
    m = NUM_HEAD.match(s)
    if m and not re.search(r"\d", m.group(1)) and len(m.group(1).split()) <= 7:
        return m.group(1).strip().title() if m.group(1).isupper() else m.group(1).strip()
    low = re.sub(r"^\s*(?:\d{1,2}|[IVX]{1,5})\.?\s+", "", s).lower()
    if low in KNOWN or STOP.match(low) and len(low.split()) <= 2:
        return low.title()
    return None


def _sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()
    text = re.sub(r"\[\d+(?:[,–-]\s*\d+)*\]", "", text)            # [12], [3-5]
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text)
    return [p.strip() for p in parts if 40 <= len(p) <= 420 and sum(c.isalpha() for c in p) > 0.6 * len(p)]


def _pick(sents: list[str], n: int) -> list[str]:
    scored = []
    for i, s in enumerate(sents):
        score = (3 if i == 0 else 1.5 if i == 1 else 0) + 2 * len(CUES.findall(s)) + (1 if re.search(r"\d+(\.\d+)?\s*%|\d+\s*(x|times)\b", s) else 0)
        scored.append((score, i, s))
    best = sorted(sorted(scored, reverse=True)[:n], key=lambda t: t[1])
    return [s for _, _, s in best]


def paper_deck(pages: list[str], title: str = "") -> dict:
    sections: list[dict] = []          # {h, page, text}
    figures: list[dict] = []
    cur = {"h": "Opening", "page": 1, "text": ""}
    stopped = False
    for pno, page in enumerate(pages, 1):
        lines = page.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            m = FIG.match(line)
            if m and not stopped:
                cap = " ".join([m.group(3)] + [ln.strip() for ln in lines[i + 1:i + 4] if ln.strip()])
                cap = (_sentences(cap) or [cap[:300]])[0]
                if len(cap) > 30 and not any(f["n"] == f"{m.group(1)[:3].title()} {m.group(2)}" for f in figures):
                    figures.append({"n": f"{m.group(1)[:3].title()} {m.group(2)}", "text": cap, "page": pno})
            h = _heading(line)
            if h:
                if STOP.match(h):
                    stopped = True
                    break
                sections.append(cur)
                cur = {"h": h, "page": pno, "text": ""}
            elif re.match(r"^\s*abstract\b", line, re.I) and not sections and cur["h"] == "Opening":
                sections.append(cur)
                cur = {"h": "Abstract", "page": pno, "text": re.sub(r"^\s*abstract\W*", "", line, flags=re.I)}
            else:
                cur["text"] += " " + line
            i += 1
        if stopped:
            break
    sections.append(cur)
    sections = [s for s in sections if len(s["text"].split()) > 40]
    if sections and sections[0]["h"] == "Opening" and any(s["h"] == "Abstract" for s in sections):
        sections = sections[1:]                       # the title block, authors and affiliations
    slides = []
    if len(sections) < 3:                             # no headings found: one slide per page's lead sentences
        sections = [{"h": f"Page {i}", "page": i, "text": p} for i, p in enumerate(pages[:12], 1) if len(p.split()) > 60]
    for s in sections[:14]:
        sents = _sentences(s["text"])
        if not sents:
            continue
        n = 5 if s["h"] in ("Abstract", "Conclusion", "Conclusions") else 4
        pick = _pick(sents, n)
        slides.append({"h": s["h"], "page": s["page"], "points": pick})
        more = [x for x in _pick(sents[len(sents) // 2:], 3) if x not in pick]
        if len(sents) > 25 and len(more) >= 2 and s["h"] != "Abstract":                  # a long section gets a second slide from its second half
            slides.append({"h": f"{s['h']} (continued)", "page": s["page"], "points": more})
    figures.sort(key=lambda f: (f["n"][:3] != "Fig", int(re.sub(r"\D", "", f["n"]) or 0)))
    for f in figures[:10]:
        slides.append({"h": f["n"], "page": f["page"], "points": [f["text"]], "figure": True})
    return {"title": title, "slides": slides, "pages": len(pages)}
