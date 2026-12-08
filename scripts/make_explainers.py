#!/usr/bin/env python3
"""Scene-by-scene animated explainers (SVG) for the 33 reviewed papers, v2.

Each animation plays one scene at a time (about 50 s, then loops):
  Goal -> Step 1..4 -> Their results (chart redrawn from the paper's reported numbers) -> The flaw -> The fix / for us
Left: a drawn illustration or the redrawn chart. Right: a plain-language explanation that appears line by line.
Bottom: a progress bar with the scene names.  Pure SVG + CSS, no JavaScript, so it plays inside <img> on GitHub.

Data: scripts/paper_reviews.py (steps, flaw, fix) and scripts/paper_results.py (goal, numbers).
"""
import os
import sys
import textwrap
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_results as PR  # noqa: E402
import paper_reviews as P  # noqa: E402
from make_whiteboards import ICONS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "papers")
W, H = 1280, 720
INK, BLUE, RED, GREEN, MUTED, GREY, AMBER = "#111827", "#1d4ed8", "#c0262d", "#15803d", "#6b7280", "#9ca3af", "#b45309"
SANS = "Inter,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
KIND = {"them": BLUE, "base": GREY, "warn": RED}


class Anim:
    def __init__(self, cycle):
        self.cycle, self.css, self.n = cycle, [], 0

    def _name(self):
        self.n += 1
        return f"a{self.n}"

    def pct(self, t):
        return f"{100 * max(0.0, min(t, self.cycle)) / self.cycle:.2f}%"

    def draw(self, start, dur):
        k = self._name()
        self.css.append(f"@keyframes {k}{{0%,{self.pct(start)}{{stroke-dashoffset:1}}{self.pct(start + dur)},99.6%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:1}}}}")
        return f"stroke-dasharray:1;animation:{k} {self.cycle}s linear infinite"

    def show(self, start, dur=0.45, dx=0, dy=8):
        k = self._name()
        self.css.append(f"@keyframes {k}{{0%,{self.pct(start)}{{opacity:0;transform:translate({dx}px,{dy}px)}}"
                        f"{self.pct(start + dur)},99.6%{{opacity:1;transform:none}}100%{{opacity:0}}}}")
        return f"opacity:0;animation:{k} {self.cycle}s ease-out infinite"

    def grow(self, start, dur=0.9, neg=False):
        k = self._name()
        self.css.append(f"@keyframes {k}{{0%,{self.pct(start)}{{transform:scaleY(0)}}{self.pct(start + dur)},99.6%{{transform:scaleY(1)}}100%{{transform:scaleY(0)}}}}")
        return (f"transform-box:fill-box;transform-origin:{'top' if neg else 'bottom'};transform:scaleY(0);"
                f"animation:{k} {self.cycle}s cubic-bezier(.2,.8,.2,1) infinite")

    def window(self, start, end, fade=0.35):
        k = self._name()
        a, b, c, d = self.pct(start), self.pct(start + fade), self.pct(end - fade), self.pct(end)
        if start <= 0.01:
            self.css.append(f"@keyframes {k}{{0%,{c}{{opacity:1}}{d},100%{{opacity:0}}}}")
        else:
            self.css.append(f"@keyframes {k}{{0%,{a}{{opacity:0}}{b},{c}{{opacity:1}}{d},100%{{opacity:0}}}}")
        return f"animation:{k} {self.cycle}s linear infinite"


def icon(A, key, cx, cy, scale, color, start, dur=1.8):
    d = ICONS[key]
    tx, ty = cx - 50 * scale, cy - 35 * scale
    return (f'<path d="{d}" pathLength="1" fill="none" stroke="{color}" stroke-width="{2.6 / scale:.2f}" stroke-linecap="round" '
            f'stroke-linejoin="round" transform="translate({tx:.0f} {ty:.0f}) scale({scale})" filter="url(#rough)" style="{A.draw(start, dur)}"/>')


def nb(s):
    for a in ("n = ", "N = ", "p = ", "α = ", "= "):
        s = s.replace(a, a.replace(" ", "\u00a0"))
    return s


def text_block(A, x, y, s, start, width=36, size=24, color=INK, lh=1.5, gap=0.32, maxlines=9, weight="normal", anchor="start"):
    out = []
    s = nb(s)
    for j, ln in enumerate(textwrap.wrap(s, width)[:maxlines]):
        out.append(f'<text x="{x}" y="{y + j * size * lh:.0f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}" '
                   f'style="{A.show(start + gap * j, dx=-10 if anchor == "start" else 0, dy=0)}">{escape(ln)}</text>')
    return "".join(out), len(textwrap.wrap(s, width)[:maxlines])


def chart(A, r, x, y, w, h, start):
    vals = [v for _, v, _ in r["bars"]] + ([r["ref"][0]] if r.get("ref") else [])
    vmax = max(max(vals), 0) * 1.15 or 1
    vmin = r.get("ymin", 0)
    vmin = min(vmin, min(vals + [0]))
    def Y(v):
        return y + h - (v - vmin) / (vmax - vmin) * h
    ttl = r["title"] + (f" ({r['unit']})" if r["unit"] else "")
    tl = textwrap.wrap(ttl, 46)[:2]
    out = [f'<text x="{x}" y="{y - 22 - 24 * (len(tl) - 1 - j)}" font-size="20" font-weight="600" fill="{INK}" style="{A.show(start)}">{escape(t_)}</text>'
           for j, t_ in enumerate(tl)]
    y0 = Y(0)
    out.append(f'<path d="M{x} {y} V{y + h} M{x} {y0:.0f} H{x + w}" stroke="{INK}" stroke-width="2" fill="none" pathLength="1" style="{A.draw(start, 0.6)}"/>')
    n = len(r["bars"])
    slot = w / n
    bw = min(90, slot * 0.58)
    for i, (lab, v, kind) in enumerate(r["bars"]):
        cx = x + slot * (i + 0.5)
        top, bot = (Y(v), y0) if v >= 0 else (y0, Y(v))
        t = start + 0.7 + 0.45 * i
        col = KIND[kind]
        out.append(f'<rect x="{cx - bw / 2:.0f}" y="{top:.1f}" width="{bw:.0f}" height="{max(bot - top, 1.5):.1f}" rx="4" fill="{col}" '
                   f'opacity="{0.95 if kind != "base" else 0.8}" style="{A.grow(t, neg=v < 0)}"/>')
        vy = top - 10 if v >= 0 else bot - 12
        txt = f"{v:g}"
        vcol = "#ffffff" if v < 0 else (col if kind != "base" else MUTED)
        out.append(f'<text x="{cx:.0f}" y="{vy:.0f}" font-size="19" font-weight="700" fill="{vcol}" text-anchor="middle" style="{A.show(t + 0.7)}">{txt}</text>')
        for j, ln in enumerate(textwrap.wrap(lab, 14)[:3]):
            out.append(f'<text x="{cx:.0f}" y="{y + h + 26 + j * 18:.0f}" font-size="15" fill="{INK}" text-anchor="middle" style="{A.show(t)}">{escape(ln)}</text>')
    if r.get("ref"):
        rv, rl = r["ref"]
        out.append(f'<path d="M{x} {Y(rv):.0f} H{x + w}" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="8 6" style="{A.show(start + 0.8 + 0.45 * n)}"/>')
    kinds = [k_ for k_ in ("them", "base", "warn") if any(b_[2] == k_ for b_ in r["bars"])]
    lx = x
    for k_ in kinds:
        lab_ = {"them": "their method", "base": "baseline / comparison", "warn": "the problem number"}[k_]
        out.append(f'<rect x="{lx}" y="{y + h + 72}" width="14" height="14" rx="3" fill="{KIND[k_]}" style="{A.show(start + 0.5)}"/>'
                   f'<text x="{lx + 20}" y="{y + h + 84}" font-size="14" fill="{INK}" style="{A.show(start + 0.5)}">{lab_}</text>')
        lx += 40 + 8 * len(lab_)
    if r.get("ref"):
        out.append(f'<path d="M{lx} {y + h + 79} h22" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="6 4" style="{A.show(start + 0.5)}"/>'
                   f'<text x="{lx + 28}" y="{y + h + 84}" font-size="14" fill="{AMBER}" font-weight="600" style="{A.show(start + 0.5)}">{escape(r["ref"][1])}</text>')
    for j, ln in enumerate(textwrap.wrap("Redrawn from the paper's reported numbers: " + r["source"], 72)[:2]):
        out.append(f'<text x="{x}" y="{y + h + 108 + 18 * j}" font-size="14" fill="{MUTED}" style="{A.show(start + 0.5)}">{escape(ln)}</text>')
    return "".join(out)


def scenes_for(p):
    s = [("GOAL", "What they want to do", "target", PR.GOAL[p["slug"]], INK, 5.0)]
    for i, (ic, cap, nar) in enumerate(p["scenes"]):
        s.append((f"STEP {i + 1}", cap, ic, nar, BLUE, 6.0))
    s.append(("RESULTS", "What they found", "chart", None, BLUE, 7.5))
    s.append(("FLAW", p["flaw"][0], "warn", p["flaw"][1], RED, 7.0))
    s.append(("FIX", p["fix"][0], "bulb", p["fix"][1], GREEN, 7.0))
    return s


def svg_for(p):
    sc = scenes_for(p)
    cycle = sum(x[-1] for x in sc) + 1.0
    A = Anim(cycle)
    body = []
    t = 0.0
    marks = []
    for k, (kicker, head, ic, nar, col, dur) in enumerate(sc):
        st = t
        g = [f'<g style="{A.window(st, st + dur)}"{" opacity=\"1\"" if st == 0 else ""}>']
        g.append(f'<text x="60" y="112" font-size="15" letter-spacing="3" font-weight="700" fill="{col}" style="{A.show(st + 0.1)}">{kicker}'
                 f'{" OF 4" if kicker.startswith("STEP") else ""}</text>')
        htxt, hl = text_block(A, 60, 150, head, st + 0.2, width=58, size=32, color=INK if kicker not in ("FLAW", "FIX") else col, lh=1.25, gap=0.15, maxlines=2, weight="700")
        g.append(htxt)
        top = 150 + 40 * hl
        # left visual card
        g.append(f'<rect x="60" y="{top + 10}" width="640" height="{620 - top - 30}" rx="16" fill="#f8fafc" stroke="#e5e7eb" style="{A.show(st + 0.2, dy=0)}"/>')
        cy = top + 10 + (620 - top - 30) / 2
        if kicker == "RESULTS":
            r = PR.RESULTS.get(p["slug"])
            if r:
                g.append(chart(A, r, 120, top + 100, 540, 590 - top - 250, st + 0.3))
                nar = r["takeaway"]
            else:
                g.append(icon(A, "chart", 380, cy - 20, 3.0, GREY, st + 0.3))
                g.append(f'<text x="380" y="{cy + 120:.0f}" font-size="22" fill="{MUTED}" text-anchor="middle" style="{A.show(st + 1.2)}">No headline numbers to plot</text>')
                nar = PR.NO_NUMBERS.get(p["slug"], "No numbers were extracted.")
        elif kicker in ("FLAW", "FIX"):
            a_ = p.get("audit")
            if kicker == "FLAW":
                l1, t1 = "What they claim", (PR.CLAIM8.get(p["slug"]) or a_["claims"][0])
                l2, t2 = "What the evidence shows", p["flaw"][0]
                c1, c2 = MUTED, RED
            else:
                l1, t1 = "Fix for the paper", (PR.PAPERFIX8.get(p["slug"]) or "; ".join(f_[0].lower() + f_[1:] if i_ else f_ for i_, f_ in enumerate(a_["fixes"])))
                l2, t2 = "What it means for us", (p["fix"][0] if not a_ else a_["us"])
                c1, c2 = INK, GREEN
            bx, bw_, bh = 84, 592, (620 - top - 30 - 72) / 2
            for j_, (lab_, txt_, cc) in enumerate(((l1, t1, c1), (l2, t2, c2))):
                by = top + 34 + j_ * (bh + 24)
                g.append(f'<rect x="{bx}" y="{by:.0f}" width="{bw_}" height="{bh:.0f}" rx="12" fill="#ffffff" stroke="{cc}" stroke-width="2" style="{A.show(st + 0.4 + 1.2 * j_)}"/>')
                g.append(f'<text x="{bx + 20}" y="{by + 30:.0f}" font-size="15" font-weight="700" letter-spacing="1.5" fill="{cc}" style="{A.show(st + 0.5 + 1.2 * j_)}">{lab_.upper()}</text>')
                tt, _ = text_block(A, bx + 20, by + 62, txt_, st + 0.7 + 1.2 * j_, width=46, size=20, color=INK, lh=1.35, gap=0.2, maxlines=max(1, int((bh - 60) / 27) + 1))
                g.append(tt)
            g.append(f'<text x="{bx + bw_ / 2:.0f}" y="{top + 34 + bh + 18:.0f}" font-size="22" text-anchor="middle" fill="{c2}" style="{A.show(st + 1.4)}">{"≠" if kicker == "FLAW" else "↓"}</text>')
        else:
            g.append(icon(A, ic, 380, cy, 3.4 if kicker.startswith("STEP") or kicker == "GOAL" else 3.0, col if kicker != "GOAL" else BLUE, st + 0.3))
        # right explanation
        g.append(f'<path d="M738 {top + 14} V{top + 200}" stroke="{col}" stroke-width="4" stroke-linecap="round" style="{A.show(st + 0.3, dy=0)}"/>')
        tb, _ = text_block(A, 760, top + 40, nar, st + 0.6, width=34, size=24, lh=1.45, gap=0.38, maxlines=11)
        g.append(tb)
        g.append("</g>")
        body.append("".join(g))
        marks.append((kicker, st))
        t += dur
    # header (always visible)
    hdr = (f'<rect width="{W}" height="64" fill="#0f172a"/><text x="40" y="41" font-size="21" font-weight="700" fill="#f8fafc">{escape(p["title"])}</text>'
           f'<text x="{W - 40}" y="41" font-size="15" fill="#cbd5e1" text-anchor="end">{escape(p["cite"])}</text>')
    # progress bar
    px0, px1, py = 60, W - 60, 668
    prog = [f'<rect x="{px0}" y="{py - 3}" width="{px1 - px0}" height="6" rx="3" fill="#e5e7eb"/>']
    k = A._name()
    A.css.append(f"@keyframes {k}{{0%{{transform:scaleX(0)}}{A.pct(cycle - 1.0)}{{transform:scaleX(1)}}100%{{transform:scaleX(1)}}}}")
    prog.append(f'<rect x="{px0}" y="{py - 3}" width="{px1 - px0}" height="6" rx="3" fill="{BLUE}" style="transform-box:fill-box;transform-origin:left;animation:{k} {cycle}s linear infinite"/>')
    for kicker, st in marks:
        x = px0 + (px1 - px0) * st / (cycle - 1.0)
        col = RED if kicker == "FLAW" else GREEN if kicker == "FIX" else BLUE
        prog.append(f'<circle cx="{x:.0f}" cy="{py}" r="7" fill="#fff" stroke="{col}" stroke-width="3"/>')
        lab = {"GOAL": "Goal", "RESULTS": "Results", "FLAW": "Flaw", "FIX": "Fix"}.get(kicker, kicker.replace("STEP ", "Step "))
        prog.append(f'<text x="{x:.0f}" y="{py + 28}" font-size="13" fill="{MUTED}" text-anchor="middle">{lab}</text>')
    style = f"<style>text{{font-family:{SANS}}}{''.join(A.css)}</style>"
    defs = ('<defs><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4"/>'
            '<feDisplacementMap in="SourceGraphic" scale="1.4"/></filter></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="Animated explainer: {escape(p["title"])}">{style}{defs}<rect width="{W}" height="{H}" fill="#ffffff"/>'
            f'{hdr}{"".join(body)}{"".join(prog)}</svg>'), cycle


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for p in P.FIRST8 + P.REST:
        svg, cyc = svg_for(p)
        with open(os.path.join(OUT, p["slug"] + ".svg"), "w") as f:
            f.write(svg)
    print("33 explainers written, cycle", round(cyc, 1), "s")
