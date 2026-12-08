#!/usr/bin/env python3
"""Generate the animated SVG figures used in the README.

Every curve is computed from the equations in docs/09. Nothing is hand-drawn.
Animations use SVG SMIL, which GitHub renders inside <img> tags (no JavaScript).

Run:  python3 scripts/make_figures.py      (needs numpy)
"""
import math
import os
import random

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
FONT = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif\""
MONO = "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,monospace\""

BG0, BG1 = "#0b1020", "#141c36"
INK, MUTED, GRID = "#e6edf7", "#93a4c3", "#26314f"
TEAL, CYAN, VIOLET, AMBER, RED = "#2dd4bf", "#38bdf8", "#a78bfa", "#fbbf24", "#f87171"


def write(name, body):
    path = os.path.join(OUT, name)
    with open(path, "w") as fh:
        fh.write(body)
    print("wrote", os.path.relpath(path))


def defs_bg(w, h, rx=18):
    return f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/>
    </linearGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="3" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <rect width="{w}" height="{h}" rx="{rx}" fill="url(#bg)"/>"""


def path_d(xs, ys):
    pts = [f"{x:.2f},{y:.2f}" for x, y in zip(xs, ys)]
    return "M" + " L".join(pts)


class Panel:
    """Maps data coordinates to a pixel box and draws axes."""

    def __init__(self, x0, y0, w, h, xlim, ylim):
        self.x0, self.y0, self.w, self.h = x0, y0, w, h
        self.xlim, self.ylim = xlim, ylim

    def X(self, x):
        return self.x0 + (np.asarray(x) - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * self.w

    def Y(self, y):
        return self.y0 + self.h - (np.asarray(y) - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * self.h

    def axes(self, xlabel, ylabel, xticks=(), yticks=()):
        s = []
        for t in xticks:
            s.append(f'<line x1="{self.X(t):.1f}" y1="{self.y0}" x2="{self.X(t):.1f}" y2="{self.y0+self.h}" stroke="{GRID}" stroke-width="1"/>')
            s.append(f'<text x="{self.X(t):.1f}" y="{self.y0+self.h+16}" fill="{MUTED}" font-size="11" text-anchor="middle" {FONT}>{t:g}</text>')
        for t in yticks:
            s.append(f'<line x1="{self.x0}" y1="{self.Y(t):.1f}" x2="{self.x0+self.w}" y2="{self.Y(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
            s.append(f'<text x="{self.x0-6}" y="{self.Y(t)+4:.1f}" fill="{MUTED}" font-size="11" text-anchor="end" {FONT}>{t:g}</text>')
        s.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.w}" height="{self.h}" fill="none" stroke="#33405f" stroke-width="1"/>')
        s.append(f'<text x="{self.x0+self.w/2:.1f}" y="{self.y0+self.h+34}" fill="{MUTED}" font-size="12" text-anchor="middle" {FONT}>{xlabel}</text>')
        s.append(f'<text transform="translate({self.x0-36},{self.y0+self.h/2:.1f}) rotate(-90)" fill="{MUTED}" font-size="12" text-anchor="middle" {FONT}>{ylabel}</text>')
        return "\n  ".join(s)


def draw_on(d, color, width=2.5, dur=6, begin=0.0, dash=None, glow=True, pid=None):
    """A path that draws itself, holds, then fades and repeats."""
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    idattr = f' id="{pid}"' if pid else ""
    filt = ' filter="url(#glow)"' if glow else ""
    if dash:  # dashed lines fade in rather than draw on
        return (f'<path{idattr} d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{extra} stroke-linecap="round" opacity="0">'
                f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.25;0.9;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></path>')
    return (f'<path{idattr} d="{d}" pathLength="1" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"'
            f' stroke-dasharray="1 1" stroke-dashoffset="1"{filt}>'
            f'<animate attributeName="stroke-dashoffset" values="1;0;0;0" keyTimes="0;0.4;0.9;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="1;1;1;0" keyTimes="0;0.4;0.9;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></path>')


# ---------------------------------------------------------------------------
# 1. Hero banner: probe compresses tissue; the vein collapses, the artery
#    stays patent and pulses; the force bar rises but stays under f_max - m.
# ---------------------------------------------------------------------------
def hero():
    W, H = 1280, 420
    random.seed(7)
    cx, top = 960, 92          # probe face centre
    period = 4.0               # seconds per compression cycle
    press = "0;0;14;14;0"      # probe travel (px)
    kt = "0;0.2;0.45;0.7;1"
    spline = 'calcMode="spline" keySplines="0 0 1 1;.4 0 .2 1;0 0 1 1;.4 0 .2 1"'

    speckle = []
    for _ in range(170):
        ang = math.radians(random.uniform(-33, 33))
        r = random.uniform(40, 290)
        x, y = cx + r * math.sin(ang), top + 18 + r * math.cos(ang)
        o = random.uniform(0.15, 0.55)
        dur = random.uniform(1.2, 3.2)
        speckle.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{random.uniform(0.8, 2.0):.1f}" fill="#cfe3ff" opacity="{o:.2f}">'
            f'<animate attributeName="opacity" values="{o:.2f};{o*0.25:.2f};{o:.2f}" dur="{dur:.2f}s" begin="{random.uniform(0, 3):.2f}s" repeatCount="indefinite"/></circle>')

    # sector path
    def sector(r0, r1, a):
        a = math.radians(a)
        x0l, y0l = cx - r0 * math.sin(a), top + 18 + r0 * math.cos(a)
        x0r = cx + r0 * math.sin(a)
        x1l, y1l = cx - r1 * math.sin(a), top + 18 + r1 * math.cos(a)
        x1r = cx + r1 * math.sin(a)
        return (f"M{x0l:.1f},{y0l:.1f} L{x1l:.1f},{y1l:.1f} A{r1},{r1} 0 0 0 {x1r:.1f},{y1l:.1f} "
                f"L{x0r:.1f},{y0l:.1f} A{r0},{r0} 0 0 1 {x0l:.1f},{y0l:.1f} Z")

    fan = sector(18, 300, 34)
    vein_y, art_y = top + 200, top + 205
    body = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Safe Active Observability: animated banner showing a probe compressing tissue; the vein collapses while the artery stays open, and the force stays below the safety limit.">
  {defs_bg(W, H, 22)}
  <defs>
    <radialGradient id="fanfill" cx="0.5" cy="0" r="1">
      <stop offset="0" stop-color="#1e3a5f" stop-opacity="0.95"/><stop offset="1" stop-color="#0d1730" stop-opacity="0.9"/>
    </radialGradient>
    <clipPath id="fanclip"><path d="{fan}"/></clipPath>
    <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.65"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="title" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{TEAL}"/><stop offset="0.5" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/>
    </linearGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#1d2747"/></pattern>
  </defs>
  <rect width="{W}" height="{H}" rx="22" fill="url(#dots)" opacity="0.8"/>

  <!-- text block -->
  <text x="64" y="86" fill="{MUTED}" font-size="15" letter-spacing="3" {FONT}>PHD RESEARCH PROGRAM · 2026–2030</text>
  <text x="62" y="152" fill="url(#title)" font-size="56" font-weight="800" {FONT}>Safe Active</text>
  <text x="62" y="214" fill="url(#title)" font-size="56" font-weight="800" {FONT}>Observability</text>
  <text x="64" y="256" fill="{INK}" font-size="21" {FONT}>for contact-imaging robots</text>
  <text x="64" y="300" fill="{MUTED}" font-size="15" {FONT}>Safe RL and manipulator control  ×  autonomous vascular ultrasound</text>
  <g {MONO} font-size="13">
    <rect x="64" y="328" width="96" height="28" rx="14" fill="#13324a" stroke="{CYAN}" stroke-opacity="0.5"/><text x="112" y="347" fill="{CYAN}" text-anchor="middle">UR7e</text>
    <rect x="170" y="328" width="150" height="28" rx="14" fill="#123b38" stroke="{TEAL}" stroke-opacity="0.5"/><text x="245" y="347" fill="{TEAL}" text-anchor="middle">control theory</text>
    <rect x="330" y="328" width="168" height="28" rx="14" fill="#2a2350" stroke="{VIOLET}" stroke-opacity="0.5"/><text x="414" y="347" fill="{VIOLET}" text-anchor="middle">information theory</text>
    <rect x="508" y="328" width="130" height="28" rx="14" fill="#3a2f14" stroke="{AMBER}" stroke-opacity="0.5"/><text x="573" y="347" fill="{AMBER}" text-anchor="middle">ultrasound</text>
  </g>

  <!-- ultrasound fan -->
  <path d="{fan}" fill="url(#fanfill)" stroke="#2b4a78" stroke-width="1.5"/>
  <g clip-path="url(#fanclip)">
    {''.join(speckle)}
    <!-- artery: patent, pulsatile -->
    <ellipse cx="{cx-62}" cy="{art_y}" rx="24" ry="24" fill="#05070f" stroke="{RED}" stroke-width="2.5" filter="url(#glow)">
      <animate attributeName="rx" values="24;27;24;24" keyTimes="0;0.15;0.4;1" dur="0.9s" repeatCount="indefinite"/>
      <animate attributeName="ry" values="24;27;24;24" keyTimes="0;0.15;0.4;1" dur="0.9s" repeatCount="indefinite"/>
    </ellipse>
    <!-- vein: collapses under compression -->
    <ellipse cx="{cx+58}" cy="{vein_y}" rx="34" ry="26" fill="#05070f" stroke="{CYAN}" stroke-width="2.5" filter="url(#glow)">
      <animate attributeName="ry" values="26;26;5;5;26" keyTimes="{kt}" dur="{period}s" {spline} repeatCount="indefinite"/>
      <animate attributeName="rx" values="34;34;40;40;34" keyTimes="{kt}" dur="{period}s" {spline} repeatCount="indefinite"/>
    </ellipse>
    <!-- sweeping scan beam -->
    <g>
      <path d="M{cx},{top+18} L{cx-9},{top+330} L{cx+9},{top+330} Z" fill="url(#beam)" opacity="0.55"/>
      <animateTransform attributeName="transform" type="rotate" values="-32 {cx} {top+18};32 {cx} {top+18};-32 {cx} {top+18}" dur="3.2s" repeatCount="indefinite"/>
    </g>
  </g>
  <text x="{cx-62}" y="{art_y+52}" fill="{RED}" font-size="12" text-anchor="middle" {FONT}>artery · patent</text>
  <text x="{cx+58}" y="{vein_y+52}" fill="{CYAN}" font-size="12" text-anchor="middle" {FONT}>vein · compressible</text>

  <!-- probe -->
  <g>
    <rect x="{cx-30}" y="{top-62}" width="60" height="64" rx="10" fill="#d7dfee"/>
    <rect x="{cx-38}" y="{top-6}" width="76" height="22" rx="7" fill="#aab7d1"/>
    <rect x="{cx-12}" y="{top-92}" width="24" height="34" rx="5" fill="#7f8ca8"/>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 {press.split(';')[2]};0 14;0 0" keyTimes="{kt}" dur="{period}s" {spline} repeatCount="indefinite"/>
  </g>

  <!-- force gauge -->
  <g {FONT}>
    <text x="1196" y="78" fill="{MUTED}" font-size="12" text-anchor="middle">contact force</text>
    <rect x="1178" y="92" width="36" height="270" rx="8" fill="#0c142a" stroke="#33405f"/>
    <rect x="1178" y="92" width="36" height="62" rx="8" fill="{RED}" opacity="0.12"/>
    <line x1="1166" y1="122" x2="1226" y2="122" stroke="{RED}" stroke-width="2" stroke-dasharray="5 4"/>
    <text x="1158" y="126" fill="{RED}" font-size="12" text-anchor="end">f_max</text>
    <line x1="1166" y1="154" x2="1226" y2="154" stroke="{AMBER}" stroke-width="1.5" stroke-dasharray="3 4"/>
    <text x="1158" y="158" fill="{AMBER}" font-size="12" text-anchor="end">f_max − m</text>
    <rect x="1184" width="24" rx="5" fill="{TEAL}" filter="url(#glow)" y="330" height="26">
      <animate attributeName="y" values="330;330;160;160;330" keyTimes="{kt}" dur="{period}s" {spline} repeatCount="indefinite"/>
      <animate attributeName="height" values="26;26;196;196;26" keyTimes="{kt}" dur="{period}s" {spline} repeatCount="indefinite"/>
    </rect>
  </g>
</svg>
"""
    write("hero.svg", body)


# ---------------------------------------------------------------------------
# 2. Proposition 2: speckle decorrelation (three panels).
# ---------------------------------------------------------------------------
def speckle():
    W, H = 1000, 400
    pw, ph, top = 250, 210, 92
    P1 = Panel(70, top, pw, ph, (-3, 3), (0, 1.45))
    P2 = Panel(392, top, pw, ph, (-3, 3), (0, 0.56))
    P3 = Panel(714, top, pw, ph, (-3, 3), (-1.1, 1.5))
    d = np.linspace(-3, 3, 241)

    rho = np.exp(-d ** 2 / 2)                    # sigma_e = 1
    fisher = d ** 2 * np.exp(-d ** 2)            # up to constant 1/(sigma^4 s^2)
    curves3 = []
    for dd, col, w in [(0.3, MUTED, 1.6), (2.0, VIOLET, 1.6), (1.0, TEAL, 3)]:
        g = -2 * np.exp(-(d ** 2 + dd ** 2) / 2) * np.sinh(d * dd)
        curves3.append((dd, col, w, g))

    peak_y = 1 * math.exp(-1)
    p2 = path_d(P2.X(d), P2.Y(fisher))
    body = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Proposition 2: speckle correlation is even in displacement, its Fisher information is zero at rest and peaks at the elevational beam width, and a two-sided dither of that size recovers the sign.">
  {defs_bg(W, H)}
  <text x="32" y="40" fill="{INK}" font-size="20" font-weight="700" {FONT}>Proposition 2 · Speckle is sign-blind, and the best dither equals the beam width</text>
  <text x="32" y="64" fill="{MUTED}" font-size="13" {FONT}>Gaussian elevational profile, σₑ = 1. Curves computed from the closed forms in docs/09 §4.</text>

  {P1.axes("out-of-plane displacement Δ / σₑ", "ρ(Δ)", (-2, 0, 2), (0, 0.5, 1))}
  {draw_on(path_d(P1.X(d), P1.Y(rho)), CYAN, 3, 6)}
  <text x="{P1.x0+8}" y="{top+18}" fill="{CYAN}" font-size="13" {MONO}>ρ(Δ) = ρ(−Δ)</text>
  <text x="{P1.x0+8}" y="{top+36}" fill="{MUTED}" font-size="12" {FONT}>even ⇒ direction unidentifiable</text>

  {P2.axes("Δ / σₑ", "Fisher information 𝓘(Δ)", (-2, -1, 0, 1, 2), (0, 0.2, 0.4))}
  {draw_on(p2, AMBER, 3, 6, 0.3)}
  <line x1="{P2.X(1):.1f}" y1="{P2.Y(peak_y):.1f}" x2="{P2.X(1):.1f}" y2="{P2.y0+ph}" stroke="{AMBER}" stroke-dasharray="4 4" opacity="0.7"/>
  <line x1="{P2.X(-1):.1f}" y1="{P2.Y(peak_y):.1f}" x2="{P2.X(-1):.1f}" y2="{P2.y0+ph}" stroke="{AMBER}" stroke-dasharray="4 4" opacity="0.7"/>
  <circle cx="{P2.X(0):.1f}" cy="{P2.Y(0):.1f}" r="5" fill="{RED}"><animate attributeName="r" values="4;7;4" dur="1.6s" repeatCount="indefinite"/></circle>
  <line x1="{P2.X(0):.1f}" y1="{P2.Y(0)-6:.1f}" x2="{P2.X(0):.1f}" y2="{P2.Y(0.44):.1f}" stroke="{RED}" stroke-width="1" opacity="0.6"/>
  <text x="{P2.X(0):.1f}" y="{P2.Y(0.46):.1f}" fill="{RED}" font-size="12" text-anchor="middle" {FONT}>𝓘(0) = 0 at rest</text>
  <circle r="6" fill="{AMBER}" filter="url(#glow)">
    <animateMotion dur="6s" repeatCount="indefinite" path="{p2}" keyPoints="0.5;0.667;0.667;0.5" keyTimes="0;0.45;0.8;1" calcMode="spline" keySplines=".4 0 .2 1;0 0 1 1;.4 0 .2 1"/>
  </circle>
  <text x="{P2.X(1)+4:.1f}" y="{P2.Y(peak_y)-10:.1f}" fill="{AMBER}" font-size="13" {MONO}>|Δ| = σₑ</text>

  {P3.axes("true offset e / σₑ", "ρ(e+d) − ρ(e−d)", (-2, 0, 2), (-1, 0, 1))}
  {''.join(draw_on(path_d(P3.X(d), P3.Y(g)), col, w, 6, 0.6 + 0.2 * i, glow=(dd == 1.0)) for i, (dd, col, w, g) in enumerate(curves3))}
  <text x="{P3.x0+pw-6}" y="{top+18}" fill="{TEAL}" font-size="12" text-anchor="end" {MONO}>d = σₑ  (steepest)</text>
  <text x="{P3.x0+pw-6}" y="{top+34}" fill="{VIOLET}" font-size="12" text-anchor="end" {MONO}>d = 2σₑ</text>
  <text x="{P3.x0+pw-6}" y="{top+50}" fill="{MUTED}" font-size="12" text-anchor="end" {MONO}>d = 0.3σₑ</text>
  <text x="{P3.x0+6}" y="{top+18}" fill="{MUTED}" font-size="12" {FONT}>odd in e ⇒</text><text x="{P3.x0+6}" y="{top+34}" fill="{MUTED}" font-size="12" {FONT}>sign recovered</text>

  <text x="32" y="{H-18}" fill="{MUTED}" font-size="12" {FONT}>Slope at e = 0 is −(2d/σₑ²)·exp(−d²/2σₑ²): 0.57 at d = 0.3σₑ, 1.21 at d = σₑ, 0.54 at d = 2σₑ. Constant-noise view; with ρ-dependent noise the optimum is smaller (docs/09 §4a).</text>
</svg>
"""
    write("prop2-speckle.svg", body)


# ---------------------------------------------------------------------------
# 3. Theorem 3: safety margin vs. expected compressions (illustrative values).
# ---------------------------------------------------------------------------
def tradeoff():
    W, H = 1000, 420
    A0, f0, fv, fmax, sA, eps = 1.0, 1.0, 4.0, 10.0, 0.25, 0.01
    m = np.linspace(0, 8, 161)
    delta = fmax - m - f0
    mu = A0 * math.exp(-f0 / fv) * (1 - np.exp(-delta / fv))
    kl = mu ** 2 / (4 * sA ** 2)
    n = math.log(1 / eps) / kl

    P = Panel(90, 92, 520, 250, (0, 8), (0, 40))
    d_main = path_d(P.X(m), P.Y(n))
    # right panel: KL(Delta)
    D = np.linspace(0, 9, 181)
    muD = A0 * math.exp(-f0 / fv) * (1 - np.exp(-D / fv))
    klD = muD ** 2 / (4 * sA ** 2)
    Q = Panel(700, 92, 260, 250, (0, 10), (0, 2.2))
    d_kl = path_d(Q.X(D), Q.Y(klD))
    i2, i6 = 40, 120  # m = 2 and m = 6 sample points
    body = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Theorem 3: the expected number of compressions to tell vein from artery grows as the safety margin grows; information per compression rises monotonically with excitation.">
  {defs_bg(W, H)}
  <text x="32" y="40" fill="{INK}" font-size="20" font-weight="700" {FONT}>Theorem 3 · Every newton of safety margin costs identification information</text>
  <text x="32" y="64" fill="{MUTED}" font-size="13" {FONT}>Illustrative parameters, not measured: f_max = 10 N, f₀ = 1 N, f_v = 4 N, A_v⁰ = 1, σ_A = 0.25, ε = 0.01.</text>

  {P.axes("safety margin m  [N]", "expected compressions  n ≈ ln(1/ε) / KL(Δ*)", (0, 2, 4, 6, 8), (0, 10, 20, 30, 40))}
  <path d="{d_main} L{P.X(8):.1f},{P.Y(0):.1f} L{P.X(0):.1f},{P.Y(0):.1f} Z" fill="{TEAL}" opacity="0.07"/>
  {draw_on(d_main, TEAL, 3.2, 7, pid="nm")}
  <circle r="7" fill="{TEAL}" filter="url(#glow)">
    <animateMotion dur="7s" repeatCount="indefinite" keyPoints="0;0.95;0.95;0" keyTimes="0;0.55;0.8;1" calcMode="spline" keySplines=".4 0 .2 1;0 0 1 1;.4 0 .2 1" path="{d_main}"/>
  </circle>
  <g {FONT} font-size="12">
    <circle cx="{P.X(m[i2]):.1f}" cy="{P.Y(n[i2]):.1f}" r="4" fill="{AMBER}"/>
    <text x="{P.X(m[i2])+8:.1f}" y="{P.Y(n[i2])-8:.1f}" fill="{AMBER}">m = 2 N → n ≈ {n[i2]:.1f}</text>
    <circle cx="{P.X(m[i6]):.1f}" cy="{P.Y(n[i6]):.1f}" r="4" fill="{RED}"/>
    <text x="{P.X(m[i6])-8:.1f}" y="{P.Y(n[i6])-10:.1f}" fill="{RED}" text-anchor="end">m = 6 N → n ≈ {n[i6]:.1f}</text>
  </g>
  <text x="{P.x0+14}" y="{P.y0+24}" fill="{TEAL}" font-size="13" {MONO}>∂KL/∂m &lt; 0</text>
  <text x="{P.x0+14}" y="{P.y0+42}" fill="{MUTED}" font-size="12" {FONT}>tighter (still valid) margins ⇒ fewer compressions</text>

  {Q.axes("excitation Δ  [N]", "KL per compression pair", (0, 3, 6, 9), (0, 1, 2))}
  {draw_on(d_kl, VIOLET, 3, 7, 0.4)}
  <line x1="{Q.X(fmax-f0):.1f}" y1="{Q.y0}" x2="{Q.X(fmax-f0):.1f}" y2="{Q.y0+Q.h}" stroke="{RED}" stroke-dasharray="5 4"/>
  <text x="{Q.X(fmax-f0)-6:.1f}" y="{Q.y0+16}" fill="{RED}" font-size="12" text-anchor="end" {MONO}>Δ ≤ f_max − m − f₀</text>
  <text x="{Q.x0+10}" y="{Q.y0+40}" fill="{MUTED}" font-size="12" {FONT}>monotone ⇒ Δ* sits</text><text x="{Q.x0+10}" y="{Q.y0+56}" fill="{MUTED}" font-size="12" {FONT}>on the safety boundary</text>

  <text x="32" y="{H-18}" fill="{MUTED}" font-size="12" {FONT}>KL(Δ) = μ_v(Δ)² / 4σ_A²,  μ_v(Δ) = A_v⁰ e^(−f₀/f_v) (1 − e^(−Δ/f_v)).  SPRT sample size from Wald. Fit f_v and σ_A on your phantoms (prediction P4).</text>
</svg>
"""
    write("thm3-tradeoff.svg", body)


# ---------------------------------------------------------------------------
# 4. Theorem 4: schematic force shield on a chunked policy with delay.
# ---------------------------------------------------------------------------
def shield():
    W, H = 1000, 380
    rng = np.random.default_rng(3)
    t = np.linspace(0, 10, 501)
    chunk = 1.25
    phase = (t % chunk) / chunk
    base = 6.0 + 1.0 * np.sin(2 * np.pi * t / 6.0)
    spikes = 5.6 * np.exp(-((phase - 0.08) / 0.045) ** 2) * (0.75 + 0.25 * np.sin(3.1 * t) ** 2)
    noise = np.convolve(rng.standard_normal(t.size), np.ones(9) / 9, mode='same')
    nominal = base + spikes + 0.35 * noise
    fmax = 10.0
    margin = 0.6 + 1.6 * np.exp(-t / 3.0)        # adaptive (ACI-style) margin shrinks
    limit = fmax - margin
    shielded = np.minimum(nominal, limit - 0.15)
    # first-order smoothing of the shielded trace (actuator)
    for i in range(1, t.size):
        shielded[i] = 0.75 * shielded[i] + 0.25 * shielded[i - 1]

    P = Panel(80, 84, 860, 230, (0, 10), (0, 14))
    d_nom, d_sh, d_lim = path_d(P.X(t), P.Y(nominal)), path_d(P.X(t), P.Y(shielded)), path_d(P.X(t), P.Y(limit))
    band = path_d(P.X(t), P.Y(limit)) + " " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in zip(P.X(t[::-1]), P.Y(np.full(t.size, fmax))))
    chunks = "".join(
        f'<line x1="{P.X(k*chunk):.1f}" y1="{P.y0}" x2="{P.X(k*chunk):.1f}" y2="{P.y0+P.h}" stroke="#3b4a72" stroke-dasharray="2 5"/>'
        for k in range(1, 8))
    body = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Theorem 4 schematic: a chunked policy's commanded force spikes past the limit at chunk boundaries; the conformal, delay-aware shield keeps the executed force below a margin that shrinks as calibration improves.">
  {defs_bg(W, H)}
  <text x="32" y="38" fill="{INK}" font-size="20" font-weight="700" {FONT}>Theorem 4 · Delay-aware conformal force shield for chunked policies</text>
  <text x="32" y="62" fill="{MUTED}" font-size="13" {FONT}>Schematic illustration with synthetic signals, not measured data. Dotted verticals mark action-chunk boundaries.</text>
  {P.axes("time  [s]", "normal force  [N]", (0, 2, 4, 6, 8, 10), (0, 5, 10))}
  {chunks}
  <path d="{band} Z" fill="{AMBER}" opacity="0.10"/>
  <line x1="{P.x0}" y1="{P.Y(fmax):.1f}" x2="{P.x0+P.w}" y2="{P.Y(fmax):.1f}" stroke="{RED}" stroke-width="2" stroke-dasharray="6 5"/>
  <text x="{P.x0+P.w-6}" y="{P.Y(fmax)-8:.1f}" fill="{RED}" font-size="12" text-anchor="end" {MONO}>f_max</text>
  <path d="{d_lim}" fill="none" stroke="{AMBER}" stroke-width="1.5" stroke-dasharray="3 4"/>
  <text x="{P.x0+P.w-6}" y="{P.Y(limit[-1])+16:.1f}" fill="{AMBER}" font-size="12" text-anchor="end" {MONO}>f_max − calibrated margin (shrinks as ACI learns)</text>
  <clipPath id="reveal"><rect x="{P.x0}" y="0" height="{H}" width="0">
    <animate attributeName="width" values="0;{P.w};{P.w};{P.w}" keyTimes="0;0.7;0.92;1" dur="9s" repeatCount="indefinite"/></rect></clipPath>
  <g clip-path="url(#reveal)">
    <path d="{d_nom}" fill="none" stroke="{RED}" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.9"/>
    <path d="{d_sh}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linejoin="round" filter="url(#glow)"/>
  </g>
  <line y1="{P.y0}" y2="{P.y0+P.h}" stroke="{INK}" stroke-width="1" opacity="0.5">
    <animate attributeName="x1" values="{P.x0};{P.x0+P.w};{P.x0+P.w};{P.x0}" keyTimes="0;0.7;0.92;1" dur="9s" repeatCount="indefinite"/>
    <animate attributeName="x2" values="{P.x0};{P.x0+P.w};{P.x0+P.w};{P.x0}" keyTimes="0;0.7;0.92;1" dur="9s" repeatCount="indefinite"/>
  </line>
  <g {FONT} font-size="12">
    <rect x="{P.x0+520}" y="{P.y0+P.h-56}" width="330" height="46" rx="8" fill="#0c142a" stroke="#33405f"/>
    <line x1="{P.x0+534}" y1="{P.y0+P.h-38}" x2="{P.x0+562}" y2="{P.y0+P.h-38}" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>
    <text x="{P.x0+570}" y="{P.y0+P.h-34}" fill="{INK}">policy command (spikes at chunk switches + delay)</text>
    <line x1="{P.x0+534}" y1="{P.y0+P.h-20}" x2="{P.x0+562}" y2="{P.y0+P.h-20}" stroke="{TEAL}" stroke-width="3"/>
    <text x="{P.x0+570}" y="{P.y0+P.h-16}" fill="{INK}">executed force after the QP shield</text>
  </g>
  <text x="32" y="{H-16}" fill="{MUTED}" font-size="12" {FONT}>Guarantee is a long-run violation frequency ≤ R(α + C/(ηK)), not a per-step probability. Test against the measured delay trace (prediction P5).</text>
</svg>
"""
    write("thm4-shield.svg", body)


# ---------------------------------------------------------------------------
# 5. Small local badges (no third-party badge service, so nothing leaks).
# ---------------------------------------------------------------------------
def badge(name, left, right, color):
    lw, rw = 8 + 7 * len(left), 10 + 7 * len(right)
    w = lw + rw
    body = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="22" role="img" aria-label="{left}: {right}">
  <clipPath id="r"><rect width="{w}" height="22" rx="5"/></clipPath>
  <g clip-path="url(#r)"><rect width="{lw}" height="22" fill="#1f2a44"/><rect x="{lw}" width="{rw}" height="22" fill="{color}"/></g>
  <g fill="#fff" font-size="11.5" {FONT} text-anchor="middle">
    <text x="{lw/2}" y="15">{left}</text><text x="{lw+rw/2}" y="15" fill="#0b1020" font-weight="700">{right}</text>
  </g>
</svg>
"""
    write(f"badge-{name}.svg", body)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    hero()
    speckle()
    tradeoff()
    shield()
    badge("status", "status", "proposal", AMBER)
    badge("access", "access", "private", RED)
    badge("robot", "robot", "UR7e", CYAN)
    badge("theory", "results", "2 props · 2 thms", TEAL)
    badge("refs", "library", "131 papers", VIOLET)
