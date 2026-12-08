#!/usr/bin/env python3
"""Proposition 2 on simulated speckle images (beyond the idealised closed-form model).

Image formation (standard linear convolution model of B-mode speckle):
  complex scatterer field s(x, z, y) on a 3-D grid  ->  baseband RF image at elevation Y:
      F(x, z; Y) = sum_y  w(Y - y) * [ s(., ., y) (*) h ](x, z)      h: Gaussian lateral/axial PSF
  envelope E = |F|.  Correlation rho_hat(D) = Pearson(E(.;0), E(.;D)) over a patch.

Scenarios:
  A  dense scatterers (fully developed speckle), Gaussian elevational field profile w
  B  dense scatterers, sinc elevational field profile (focused rectangular aperture; has side lobes)
  C  sparse scatterers (~1 per resolution cell: partially developed speckle), Gaussian profile
For each scenario:
  1. measure the mean correlation curve rho(D) and fit a Gaussian -> sigma_e_fit
  2. two-sided dither: for each d, estimate slope S(d) of g_hat(e) = rho_hat(e+d) - rho_hat(e-d) at e = 0
     and the variance V(d) of g_hat(0) across speckle realisations; Var(e_hat) ~ V / S^2
  3. compare argmin_d Var(e_hat) with sigma_e_fit  (Prop. 2 predicts d* = sigma_e)
  4. check evenness: |rho(D) - rho(-D)|
Units: elevational distances in units of the Gaussian field-profile width s (scenario A has sigma_e = s in theory).
"""
import json
import math
import os

import numpy as np
from scipy.optimize import curve_fit

from common import AMBER, CYAN, GREY, RED, TEAL, VIOLET, plt

HERE = os.path.dirname(os.path.abspath(__file__))
NX = NZ = 64
DY = 0.05                      # elevational grid step (units of s)
YMAX = 6.0
ys = np.arange(-YMAX, YMAX + 1e-9, DY)
kx = np.fft.fftfreq(NX)[:, None]
kz = np.fft.fftfreq(NZ)[None, :]
H = np.exp(-2 * (math.pi ** 2) * ((1.2 * kx) ** 2 + (0.8 * kz) ** 2))   # Gaussian PSF in Fourier domain


def profile(kind, y):
    if kind == "gauss":
        return np.exp(-y ** 2 / 2)
    if kind == "sinc":
        return np.sinc(y / 1.6)          # first zero at |y| = 1.6 s
    raise ValueError(kind)


def volume(rng, density):
    """Filtered complex scatterer layers, shape (len(ys), NX, NZ)."""
    shape = (len(ys), NX, NZ)
    amp = (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / math.sqrt(2)
    if density < 1.0:
        amp *= rng.random(shape) < density
    return np.fft.ifft2(np.fft.fft2(amp, axes=(1, 2)) * H, axes=(1, 2))


def envelope(layers, kind, Y):
    w = profile(kind, Y - ys)[:, None, None] * DY
    return np.abs((w * layers).sum(axis=0))


def corr(a, b):
    a = a - a.mean(); b = b - b.mean()
    return float((a * b).sum() / math.sqrt((a * a).sum() * (b * b).sum()))


def scenario(kind, density, reps, seed):
    rng = np.random.default_rng(seed)
    Ds = np.round(np.arange(-3.0, 3.0001, 0.1), 3)
    ds = np.round(np.arange(0.2, 2.6001, 0.2), 3)
    e0 = 0.1
    rho_curves = []
    g = {d: {"+": [], "-": [], "0": []} for d in ds}
    for _ in range(reps):
        L = volume(rng, density)
        ref = envelope(L, kind, 0.0)
        cache = {}

        def rho(Y):
            Y = round(Y, 3)
            if Y not in cache:
                cache[Y] = corr(ref, envelope(L, kind, Y))
            return cache[Y]
        rho_curves.append([rho(D) for D in Ds])
        for d in ds:
            for tag, e in (("+", e0), ("-", -e0), ("0", 0.0)):
                g[d][tag].append(rho(e + d) - rho(e - d))
    R = np.array(rho_curves)
    mean_rho = R.mean(axis=0)
    pos = Ds >= 0
    (sig,), _ = curve_fit(lambda D, s_: np.exp(-D ** 2 / (2 * s_ ** 2)), Ds[pos], mean_rho[pos], p0=[1.0])
    S = np.array([(np.mean(g[d]["+"]) - np.mean(g[d]["-"])) / (2 * e0) for d in ds])
    V = np.array([np.var(g[d]["0"]) for d in ds])
    var_e = V / S ** 2
    return dict(kind=kind, density=density, reps=reps, sigma_e_fit=float(abs(sig)),
                d_star=float(ds[np.argmin(var_e)]), d_star_over_sigma=float(ds[np.argmin(var_e)] / abs(sig)),
                evenness_max=float(np.max(np.abs(mean_rho - mean_rho[::-1]))),
                Ds=Ds.tolist(), mean_rho=mean_rho.tolist(), ds=ds.tolist(), var_e=var_e.tolist())


if __name__ == "__main__":
    runs = [("A: dense, Gaussian beam", "gauss", 1.0, TEAL), ("B: dense, sinc beam (side lobes)", "sinc", 1.0, VIOLET),
            ("C: sparse (~1/cell), Gaussian beam", "gauss", 0.15, AMBER)]
    out = []
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    for i, (name, kind, dens, col) in enumerate(runs):
        r = scenario(kind, dens, reps=60, seed=10 + i)
        r["name"] = name
        out.append(r)
        print(name, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)})
        ax[0].plot(r["Ds"], r["mean_rho"], color=col, lw=2, label=f"{name}  (σₑ fit = {r['sigma_e_fit']:.2f})")
        ax[1].semilogy(np.array(r["ds"]) / r["sigma_e_fit"], r["var_e"], "o-", color=col, ms=3, label=name)
    ax[0].set(xlabel="elevational offset Δ  [units of beam parameter s]", ylabel="envelope correlation ρ̂(Δ)",
              title="Simulated speckle: correlation is even in Δ")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].axvline(1.0, color=GREY, ls="--", label="Prop. 2: d* = σₑ")
    ax[1].set(xlabel="dither amplitude d / σₑ(fitted)", ylabel="Var(ê) (relative)", title="Two-sided dither: estimator variance vs d")
    ax[1].legend(frameon=False, fontsize=8)
    fig.suptitle("Proposition 2 on simulated B-mode speckle (64×64 patches, 60 speckle realisations per scenario)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "results", "prop2_speckle_sim.png"))
    json.dump(out, open(os.path.join(HERE, "results", "prop2_speckle_sim.json"), "w"), indent=1)
