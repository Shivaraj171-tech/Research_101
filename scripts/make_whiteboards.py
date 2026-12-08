#!/usr/bin/env python3
"""Whiteboard-style animated explainers (SVG), walkthrough scripts and post-mortem docs for the reviewed papers.

Outputs
  assets/papers/<slug>.svg                 one animated storyboard per paper (6 panels drawn on in sequence, loops)
  docs/16-post-mortems-must-read.md        audits for the remaining must-read papers (+ survey/news cards)
  docs/17-walkthrough-scripts.md           step-by-step script of what each paper did (= narration of its animation)

Animation: pure SVG + CSS (stroke-dashoffset draw-on, line-by-line text reveal, a moving marker pen).
No JavaScript, so it plays inside <img> on GitHub. Text and data come from scripts/paper_reviews.py.
"""
import math
import os
import random
import sys
import textwrap
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_results as PR  # noqa: E402
import paper_reviews as P  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "papers")
W, H = 1280, 720
CYCLE = 30.0                      # seconds per loop
STEP = 3.8                        # seconds between panels
INK, BLUE, RED, GREEN, MUTED = "#1f2937", "#1d4ed8", "#c0262d", "#15803d", "#6b7280"
FONT = "'Segoe Print','Bradley Hand','Chalkboard SE','Comic Sans MS','Comic Neue','Patrick Hand',cursive"

# ------------------------------------------------------------------ icons (100 x 70 box, stroke only)
ICONS = {
    "robot": "M10 66 H50 M30 66 V54 M22 54 H38 M30 54 L44 28 M44 28 L70 18 M70 18 L84 30 M84 30 V44 M78 44 H90 M80 44 V54 M88 44 V54",
    "probe": "M40 6 H60 V30 L66 46 H34 L40 30 Z M34 46 H66 M10 60 Q50 50 90 60 M30 62 Q50 56 70 62",
    "press": "M42 4 H58 V28 L62 38 H38 L42 28 Z M50 40 V48 M44 44 L50 50 L56 44 M8 62 Q50 50 92 62 M30 62 A6 4 0 1 0 42 62 M62 60 A8 7 0 1 0 78 60",
    "needle": "M12 58 L70 14 M70 14 L76 10 M14 56 L10 62 M40 66 A10 6 0 1 0 60 66 M8 66 H92",
    "depthcam": "M14 22 H74 V48 H14 Z M30 35 A6 6 0 1 0 42 35 A6 6 0 1 0 30 35 M52 35 A4 4 0 1 0 60 35 A4 4 0 1 0 52 35 M74 30 L90 22 M74 40 L90 48 M44 48 V60 M34 60 H54",
    "spring": "M10 35 H22 L28 20 L36 50 L44 20 L52 50 L60 20 L68 50 L74 35 H86 M86 20 V50",
    "observer": "M10 35 Q50 0 90 35 Q50 70 10 35 Z M38 35 A12 12 0 1 0 62 35 A12 12 0 1 0 38 35 M46 35 A4 4 0 1 0 54 35 A4 4 0 1 0 46 35",
    "shield": "M50 4 L82 14 V34 Q82 56 50 68 Q18 56 18 34 V14 Z M36 36 L46 46 L66 24",
    "swarm": "M14 20 A6 6 0 1 0 26 20 A6 6 0 1 0 14 20 M70 14 A6 6 0 1 0 82 14 A6 6 0 1 0 70 14 M44 54 A6 6 0 1 0 56 54 A6 6 0 1 0 44 54 M26 22 L44 50 M70 18 L56 50 M84 44 A5 5 0 1 0 94 44 M8 50 A5 5 0 1 0 18 50",
    "cp": "M8 50 Q30 50 40 30 Q50 10 60 30 Q70 50 92 50 M8 40 Q30 40 40 18 Q50 0 60 18 Q70 40 92 40 M8 60 Q30 60 40 42 Q50 22 60 42 Q70 60 92 60 M50 4 V66",
    "chart": "M12 6 V62 H94 M12 50 L30 40 L46 44 L62 24 L80 18 M22 62 V54 M40 62 V48 M58 62 V36 M76 62 V28",
    "drone": "M30 34 H70 M40 34 V40 H60 V34 M14 28 H34 M66 28 H86 M24 28 V34 M76 28 V34 M50 40 V50",
    "dataset": "M20 14 Q50 4 80 14 Q50 24 20 14 M20 14 V56 Q50 66 80 56 V14 M20 28 Q50 38 80 28 M20 42 Q50 52 80 42",
    "network": "M16 16 A5 5 0 1 0 26 16 A5 5 0 1 0 16 16 M16 54 A5 5 0 1 0 26 54 A5 5 0 1 0 16 54 M46 10 A5 5 0 1 0 56 10 A5 5 0 1 0 46 10 M46 35 A5 5 0 1 0 56 35 A5 5 0 1 0 46 35 M46 60 A5 5 0 1 0 56 60 A5 5 0 1 0 46 60 M76 35 A5 5 0 1 0 86 35 A5 5 0 1 0 76 35 M26 16 L46 10 M26 16 L46 35 M26 54 L46 35 M26 54 L46 60 M56 10 L76 35 M56 35 L76 35 M56 60 L76 35",
    "clock": "M24 35 A26 26 0 1 0 76 35 A26 26 0 1 0 24 35 M50 35 V17 M50 35 L64 42",
    "formula": "M10 20 H34 M22 20 V44 M44 18 L60 46 M60 18 L44 46 M68 32 H92 M70 24 H90 M72 40 H88 M10 58 Q30 48 50 58 T90 58",
    "loop": "M20 35 A30 22 0 1 1 80 35 M80 35 L72 28 M80 35 L88 28 M80 35 A30 22 0 1 1 20 35 M20 35 L12 42 M20 35 L28 42",
    "target": "M22 35 A28 28 0 1 0 78 35 A28 28 0 1 0 22 35 M36 35 A14 14 0 1 0 64 35 A14 14 0 1 0 36 35 M48 35 A2 2 0 1 0 52 35 M70 10 L52 33 M70 10 L70 4 M70 10 L76 10",
    "logic": "M10 18 H36 Q52 18 52 35 Q52 52 36 52 H10 Z M52 35 H64 M64 18 Q90 35 64 52 Q74 35 64 18 M86 35 H96",
    "car": "M10 46 H90 V36 L76 34 L64 20 H34 L22 34 L10 36 Z M22 50 A7 7 0 1 0 36 50 A7 7 0 1 0 22 50 M64 50 A7 7 0 1 0 78 50 A7 7 0 1 0 64 50",
    "soft": "M14 64 Q20 30 40 34 Q62 38 64 18 Q66 6 80 10 M80 10 Q90 14 84 22 M14 64 H30",
    "map": "M10 14 L36 6 L64 14 L90 6 V56 L64 64 L36 56 L10 64 Z M36 6 V56 M64 14 V64 M18 46 Q34 20 54 34 T82 22",
    "hand": "M30 66 V36 L20 26 M30 36 V12 M40 34 V8 M50 34 V10 M60 36 V16 M60 36 Q70 40 66 66",
    "cluster": "M14 20 A3 3 0 1 0 20 20 A3 3 0 1 0 14 20 M24 26 A3 3 0 1 0 30 26 A3 3 0 1 0 24 26 M18 32 A3 3 0 1 0 24 32 A3 3 0 1 0 18 32 M28 16 A3 3 0 1 0 34 16 A3 3 0 1 0 28 16 M66 44 A3 3 0 1 0 72 44 A3 3 0 1 0 66 44 M76 50 A3 3 0 1 0 82 50 A3 3 0 1 0 76 50 M70 56 A3 3 0 1 0 76 56 A3 3 0 1 0 70 56 M80 40 A3 3 0 1 0 86 40 A3 3 0 1 0 80 40 M10 24 A16 16 0 1 0 42 24 A16 16 0 1 0 10 24 M60 48 A16 14 0 1 0 92 48 A16 14 0 1 0 60 48",
    "battery": "M14 20 H80 V50 H14 Z M80 30 H88 V40 H80 M22 28 H40 V42 H22 Z M44 28 H62 V42 H44 Z",
    "curve": "M10 60 Q30 60 40 34 Q50 6 60 34 Q70 60 90 60 M10 50 Q30 52 40 30 Q50 14 60 30 Q70 52 90 50",
    "gate": "M10 35 H36 M36 20 V50 M36 20 L60 35 L36 50 M60 35 H90 M74 20 L88 50",
    "swap": "M14 24 H74 M64 14 L74 24 L64 34 M86 48 H26 M36 38 L26 48 L36 58",
    "magnifier": "M16 30 A20 20 0 1 0 56 30 A20 20 0 1 0 16 30 M50 44 L80 64",
    "video": "M10 16 H70 V56 H10 Z M70 28 L90 18 V54 L70 44 M30 26 L50 36 L30 46 Z",
    "pulse": "M8 35 H30 Q36 35 38 20 Q42 4 46 35 Q50 66 54 35 Q58 10 62 35 H92",
    "flow": "M14 20 L34 26 M14 36 L36 38 M14 52 L34 48 M30 22 L34 26 L30 30 M32 34 L36 38 L32 42 M30 44 L34 48 L30 52 M52 10 H90 V62 H52 Z",
    "cube": "M24 24 L50 10 L76 24 V50 L50 64 L24 50 Z M24 24 L50 38 L76 24 M50 38 V64",
    "check": "M18 36 L40 58 L84 12",
    "warn": "M50 6 L92 64 H8 Z M50 24 V44 M50 52 V56",
    "bulb": "M36 40 Q24 30 30 16 Q38 2 50 2 Q62 2 70 16 Q76 30 64 40 V50 H36 Z M38 56 H62 M42 62 H58",
}


def wobble_rect(x, y, w, h, rng, amp=2.2):
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    d = []
    for i in range(4):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        mx, my = (x0 + x1) / 2 + rng.uniform(-amp, amp), (y0 + y1) / 2 + rng.uniform(-amp, amp)
        d.append(f"{'M' if i == 0 else 'L'}{x0 + rng.uniform(-amp, amp):.1f} {y0 + rng.uniform(-amp, amp):.1f} Q{mx:.1f} {my:.1f} {x1:.1f} {y1:.1f}")
    return " ".join(d)


def kf_draw(name, start, dur):
    a, b = 100 * start / CYCLE, 100 * (start + dur) / CYCLE
    return (f"@keyframes {name}{{0%,{a:.2f}%{{stroke-dashoffset:1}}{b:.2f}%,95%{{stroke-dashoffset:0}}"
            f"98.5%,100%{{stroke-dashoffset:1}}}}")


def kf_show(name, start, dur=0.5):
    a, b = 100 * start / CYCLE, 100 * (start + dur) / CYCLE
    return (f"@keyframes {name}{{0%,{a:.2f}%{{opacity:0;transform:translateY(6px)}}{b:.2f}%,95%{{opacity:1;transform:none}}"
            f"98.5%,100%{{opacity:0}}}}")


def svg_for(p):
    rng = random.Random(p["slug"])
    css, body, kn = [], [], [0]

    def name():
        kn[0] += 1
        return f"k{kn[0]}"

    def draw(d, color, width, start, dur, extra=""):
        n = name()
        css.append(kf_draw(n, start, dur))
        body.append(f'<path d="{d}" pathLength="1" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
                    f'stroke-linejoin="round" filter="url(#rough)" style="stroke-dasharray:1;animation:{n} {CYCLE}s linear infinite" {extra}/>')

    def text(x, y, s, size, color, start, anchor="middle", weight="normal"):
        n = name()
        css.append(kf_show(n, start))
        body.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}" '
                    f'style="opacity:0;animation:{n} {CYCLE}s ease-out infinite">{escape(s)}</text>')

    # title (always visible)
    body.append(f'<text x="40" y="52" font-size="30" fill="{INK}" font-weight="bold">{escape(p["title"])}</text>')
    body.append(f'<text x="40" y="80" font-size="17" fill="{MUTED}">{escape(p["cite"])}</text>')
    draw("M40 92 Q400 88 760 93", BLUE, 3, 0.2, 1.0)

    panels = [(s[0], s[1], BLUE, f"{i + 1}") for i, s in enumerate(p["scenes"])]
    panels.append(("warn", p["flaw"][0], RED, "FLAW"))
    panels.append(("bulb", p["fix"][0], GREEN, "FIX"))
    pw, ph, gx, gy, x0, y0 = 380, 280, 30, 26, 40, 112
    centers = []
    for i, (icon, cap, col, label) in enumerate(panels):
        r, c = divmod(i, 3)
        x, y = x0 + c * (pw + gx), y0 + r * (ph + gy)
        t0 = 1.0 + STEP * i
        centers.append((x + pw / 2, y + ph / 2, t0))
        draw(wobble_rect(x, y, pw, ph, rng), col if label in ("FLAW", "FIX") else INK, 2.6 if label in ("FLAW", "FIX") else 2, t0, 0.9)
        # badge
        draw(f"M{x + 34:.0f} {y + 30:.0f} m-18 0 a18 18 0 1 0 36 0 a18 18 0 1 0 -36 0" if len(label) < 3 else
             wobble_rect(x + 12, y + 14, 70, 32, rng, 1.2), col, 2, t0 + 0.3, 0.5)
        text(x + (34 if len(label) < 3 else 47), y + 37, label, 20 if len(label) < 3 else 17, col, t0 + 0.6, weight="bold")
        # icon, scaled 1.5x, centred
        sx, sy = x + pw / 2 - 95, y + 34
        draw(ICONS[icon], col, 2.4 / 1.9, t0 + 0.6, 1.6, extra=f'transform="translate({sx:.0f} {sy:.0f}) scale(1.9)"')
        # caption, wrapped
        lines = textwrap.wrap(cap, 29)[:3]
        for j, ln in enumerate(lines):
            text(x + pw / 2, y + 204 + j * 28, ln, 23, INK if label not in ("FLAW", "FIX") else col, t0 + 1.6 + 0.35 * j)
    # arrows between consecutive panels
    for i in range(len(centers) - 1):
        (ax, ay, _), (bx, by, tb) = centers[i], centers[i + 1]
        if abs(ay - by) < 1:      # same row: right arrow in the gap
            gx0 = ax + pw / 2 - 4
            d = f"M{gx0:.0f} {ay:.0f} L{gx0 + gx + 8:.0f} {ay:.0f} M{gx0 + gx:.0f} {ay - 7:.0f} L{gx0 + gx + 8:.0f} {ay:.0f} L{gx0 + gx:.0f} {ay + 7:.0f}"
        else:                     # wrap to next row: curved arrow from the bottom of panel 3 to the top of panel 4
            sx_, sy_ = ax, ay + ph / 2
            ex, ey = bx, by - ph / 2
            d = f"M{sx_:.0f} {sy_ - 2:.0f} C{sx_:.0f} {sy_ + 20:.0f} {ex:.0f} {ey - 20:.0f} {ex:.0f} {ey + 2:.0f} M{ex - 7:.0f} {ey - 8:.0f} L{ex:.0f} {ey + 2:.0f} L{ex + 7:.0f} {ey - 8:.0f}"
        draw(d, MUTED, 2, tb - 0.5, 0.5)
    # marker pen travelling to each panel
    kt = []
    for i, (cx, cy, t0) in enumerate(centers):
        kt.append(f"{100 * t0 / CYCLE:.2f}%{{transform:translate({cx - 20:.0f}px,{cy - 60:.0f}px) rotate(-30deg)}}")
        kt.append(f"{100 * (t0 + 2.6) / CYCLE:.2f}%{{transform:translate({cx + 40:.0f}px,{cy + 90:.0f}px) rotate(-30deg)}}")
    css.append("@keyframes pen{0%{transform:translate(1180px,700px) rotate(-30deg);opacity:0}" +
               f"{100 * 0.9 / CYCLE:.2f}%{{opacity:1}}" + "".join(kt) +
               f"{100 * (centers[-1][2] + 3.2) / CYCLE:.2f}%{{transform:translate(1180px,700px) rotate(-30deg);opacity:1}}"
               "95%{opacity:0}100%{opacity:0;transform:translate(1180px,700px) rotate(-30deg)}}")
    pen = ('<g style="animation:pen %ss ease-in-out infinite;transform-box:fill-box">'
           '<path d="M0 0 L10 -4 L60 -4 L64 0 L60 4 L10 4 Z" fill="#374151"/><path d="M0 0 L10 -4 L10 4 Z" fill="%s"/>'
           '<rect x="44" y="-5" width="18" height="10" rx="2" fill="%s"/></g>') % (CYCLE, BLUE, BLUE)
    style = ("<style>text{font-family:%s}%s</style>" % (FONT, "".join(css)))
    defs = ('<defs><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="3"/>'
            '<feDisplacementMap in="SourceGraphic" scale="2.2"/></filter>'
            '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0 H0 V32" fill="none" stroke="#e5e7eb" stroke-width="1"/></pattern></defs>')
    board = (f'<rect width="{W}" height="{H}" rx="18" fill="#fbfbf8"/><rect width="{W}" height="{H}" rx="18" fill="url(#grid)" opacity=".55"/>'
             f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" rx="16" fill="none" stroke="#9ca3af" stroke-width="6"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="Whiteboard explainer: {escape(p["title"])}">{style}{defs}{board}{"".join(body)}{pen}</svg>')


# ------------------------------------------------------------------ docs
TAG = {"C": "[Checked]", "E": "[Extracted, verify]", "G": "[Gap]"}


def walkthrough_md(papers):
    out = ["# 17. Walkthrough scripts and whiteboard animations",
           "",
           "*8 December 2026.* For each paper, this gives a step-by-step script of what the authors did, then the main flaw and the fix. "
           "Each script is also the narration for that paper's animation. The animation plays one scene at a time: the goal, four steps, a results chart, the flaw (the claim set against the evidence), and the fix (for the paper, and what it means for us). It runs about 50 s and loops, with a progress bar along the bottom. "
           "The results charts are **redrawn from the numbers each paper reports**, with the source table named on screen. The papers' own figure images could not be downloaded here, and redrawing also avoids copying figures under restrictive licences.",
           "",
           "All facts come from reading each paper's full text on 8 December 2026. The full audits are in "
           "[docs/15](15-paper-post-mortems.md) (the 8 closest competitors) and [docs/16](16-post-mortems-must-read.md) (the other must-read papers).",
           "",
           "To regenerate: `python3 scripts/make_whiteboards.py`.",
           "",
           "## Contents", ""]
    for p in papers:
        out.append(f"- [{p['title']}](#{p['slug']})")
    out.append("")
    for p in papers:
        out += ["---", "", f'<a id="{p["slug"]}"></a>', f"## {p['title']}", "",
                f"*{p['cite']}* · [paper]({p['url']}) · library folder `{p['folder']}`", "",
                f'<p align="center"><img src="../assets/papers/{p["slug"]}.svg" alt="Whiteboard animation: {p["title"]}" width="100%"></p>', "",
                f"**Goal.** {PR.GOAL[p['slug']]}", "",
                f"**Headline claim.** {PR.CLAIM8.get(p['slug']) or p['audit']['claims'][0]}", "",
                "| Scene | On screen | Narration |", "| --- | --- | --- |"]
        for i, (_, cap, nar) in enumerate(p["scenes"]):
            out.append(f"| Step {i + 1} | {cap} | {nar} |")
        r = PR.RESULTS.get(p["slug"])
        if r:
            vals = "; ".join(f"{lab}: **{v:g}**" for lab, v, _ in r["bars"])
            ref = f" Reference line: {r['ref'][1]}." if r.get("ref") else ""
            out.append(f"| 📊 Results | {r['title']} ({r['unit']}) | {vals}.{ref} Source: {r['source']}. {r['takeaway']} |")
        else:
            out.append(f"| 📊 Results | No numbers plotted | {PR.NO_NUMBERS.get(p['slug'], '')} |")
        out.append(f"| ⚠️ Flaw | {p['flaw'][0]} | {p['flaw'][1]} |")
        fixp = PR.PAPERFIX8.get(p["slug"]) or "; ".join(p["audit"]["fixes"])
        out.append(f"| 💡 Fix | {p['fix'][0]} | {p['fix'][1]} Fix for the paper itself: {fixp}. |")
        out.append("")
    out.append('<p align="center"><a href="../README.md">← Back to overview</a></p>')
    return "\n".join(out) + "\n"


def audits_md():
    out = ["# 16. Post-mortems of the other must-read papers",
           "",
           "*8 December 2026.* These are the 25 research papers from the must-read list that are not in [docs/15](15-paper-post-mortems.md), plus short cards for 10 surveys and news items. "
           "Each audit uses the same reviewer protocol as docs/15. Each paper has a whiteboard animation and a walkthrough script in [docs/17](17-walkthrough-scripts.md).",
           "",
           "**How to read the tags.**",
           "",
           "- **[Checked]**: I recomputed it from the paper's printed numbers.",
           "- **[Extracted, verify]**: a full-text extraction pass reported it. Confirm it in the PDF before you cite it.",
           "- **[Gap]**: not reported in the text that could be read. Several pages were truncated, and the entry says so where it matters.",
           "",
           "**Severity.** 🔴 fatal to a headline claim · 🟠 major · 🟡 minor.",
           "",
           "## Summary", "", "| Paper | Biggest problem | Why it matters to us |", "| --- | --- | --- |"]
    for p in P.REST:
        top = p["audit"]["flaws"][0]
        out.append(f"| [{p['title']}](#{p['slug']}) | {top[0]} {top[1]} | {p['audit']['us']} |")
    out += ["", "## Patterns in this batch", "",
            "- **The guarantee is contradicted, or never tested, by the experiment.** Conformal risk control in HRI claims 99% safety but measures 53% violations. In time-aware CP planning, the horizon bound goes negative. The conformal predictive safety filter never verifies the closed-loop distribution its calibration assumes.",
            "- **Success rates come from about 20 rollouts and no CI.** This covers VIDP, FR-VLA and Route-Guided repair. At n = 20, a 70% vs 40% difference has overlapping 95% CIs [Checked].",
            "- **Evaluation leaks or is circular.** USF-MAE's pretraining list includes its test sets. The quality-metric paper evaluates with the backbone it trained against. DefCor-Net uses an optical-flow estimate as its ground truth.",
            "- **Offline replay is reported as navigation.** Both spinal RL papers navigate recorded volumes, not a closed loop on a robot.",
            "- **Contact-rich VLAs have no force-safety layer.** FR-VLA, VIDP and Route-Guided repair all lack one. This is the policy class Thm 4 is built for.",
            ""]
    for p in P.REST:
        a = p["audit"]
        out += ["---", "", f'<a id="{p["slug"]}"></a>', f"## {p['title']}", "", f"*{p['cite']}* · [paper]({p['url']}) · animation and script: [docs/17](17-walkthrough-scripts.md#{p['slug']})", "",
                "**What they did.** " + " ".join(s[2] for s in p["scenes"]), "", "**Claims.**", ""]
        out += [f"- {c}" for c in a["claims"]]
        out += ["", "**Flaws.**", "", "| Severity | Finding | Evidence |", "| --- | --- | --- |"]
        out += [f"| {s} | {t} | {TAG[g]} |" for s, t, g in a["flaws"]]
        out += ["", "**How to fix it.** " + "; ".join(a["fixes"]) + ".", "", f"**What it means for us.** {a['us']}", ""]
    out += ["---", "", "## Survey and news cards", "",
            "These works don't need a full teardown. Each card gives what the work covers, its weakness, and what it means for us.", "",
            "| Work | Source | Covers | Weakness | For us |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {t} | {s} | {c} | {w} | {u} |" for t, s, c, w, u in P.CARDS]
    out += ["", "## Not read", ""]
    out += [f"- **{t}** ({s}): {why}" for t, s, why in P.NOT_READ]
    out += ["", '<p align="center"><a href="../README.md">← Back to overview</a></p>']
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    papers = P.FIRST8 + P.REST
    import make_explainers  # v2 scene-by-scene animations replace the v1 storyboards
    for p in papers:
        with open(os.path.join(OUT, p["slug"] + ".svg"), "w") as f:
            f.write(make_explainers.svg_for(p)[0])
    with open(os.path.join(ROOT, "docs", "17-walkthrough-scripts.md"), "w") as f:
        f.write(walkthrough_md(papers))
    with open(os.path.join(ROOT, "docs", "16-post-mortems-must-read.md"), "w") as f:
        f.write(audits_md())
    print(f"{len(papers)} animations, docs/16 and docs/17 written")
