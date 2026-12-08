#!/usr/bin/env python3
"""Why the speckle simulation put the optimal dither below sigma_e, and what fixes it.

Diagnosis.  Prop. 2 (claim 3) assumed the correlation estimate has noise s that does NOT depend on rho.
A sample correlation does not behave that way: its spread shrinks as rho -> 1.  The standard large-sample
approximation for a sample correlation of N_eff independent pairs is
      sd(rho_hat) ~ (1 - rho^2) / sqrt(N_eff)                                     (approximation, see note)
With a frame-to-frame decorrelation factor c in (0, 1] (electronic noise, sub-sample jitter), the mean is
c*rho(D) and the spread at D = 0 no longer vanishes:  sd ~ (1 - c^2 rho^2)/sqrt(N_eff).

Prediction (derived in docs/09, Prop. 2 revised).  With rho(D) = exp(-D^2/(2 sigma_e^2)) and u = d^2/sigma_e^2,
the two-sided dither estimator variance at e = 0 is proportional to
      phi_c(u) = (1 - c^2 e^{-u})^2 e^{u} / u ,
so  d* = sigma_e * sqrt(u*(c)),  u*(c) = argmin phi_c.   Limits: noise independent of rho -> u* = 1 (old claim);
c -> 1  ->  u* ~ 1 - c^2  (d* -> 0).   N_eff cancels: d* depends on c, not on patch size.

Test.  Scenario A of prop2_speckle_sim.py (dense scatterers, Gaussian elevational beam), plus independent complex
Gaussian electronic noise added to the RF field of every frame at a range of SNRs.  c is MEASURED as the envelope
correlation of two frames at the same pose; sigma_e is fitted; d* is located on a fine grid and compared with
sigma_e*sqrt(u*(c_measured)).  Caveat: the sd formula above is exact only for bivariate-normal samples; speckle
envelopes are Rayleigh-like, so agreement must be checked, not assumed.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.optimize import curve_fit, minimize_scalar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prop2_speckle_sim import DY, corr, profile, volume, ys  # noqa: E402
from common import AMBER, CYAN, GREY, RED, TEAL, VIOLET, plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def u_star(c):
    phi = lambda u: (1 - c * c * math.exp(-u)) ** 2 * math.exp(u) / u
    return minimize_scalar(phi, bounds=(1e-6, 4.0), method="bounded", options={"xatol": 1e-8}).x


def field(layers, Y):
    w = profile("gauss", Y - ys)[:, None, None] * DY
    return (w * layers).sum(axis=0)


def run(snr_db, reps, seed, ds, e0=0.02):
    rng = np.random.default_rng(seed)
    Ds = np.round(np.arange(0.0, 3.0001, 0.1), 3)
    g = {d: {"+": [], "-": [], "0": []} for d in ds}
    rho_curves, c_samples = [], []
    cache = {}
    for _ in range(reps):
        L = volume(rng, 1.0)
        cache.clear()

        def F(Y):
            Y = round(Y, 4)
            if Y not in cache:
                cache[Y] = field(L, Y)
            return cache[Y]
        P = float(np.mean(np.abs(F(0.0)) ** 2))
        sn = 0.0 if snr_db is None else math.sqrt(P / 10 ** (snr_db / 10) / 2)

        def frame(Y):
            f = F(Y)
            if sn:
                f = f + sn * (rng.standard_normal(f.shape) + 1j * rng.standard_normal(f.shape))
            return np.abs(f)
        ref = frame(0.0)
        c_samples.append(corr(ref, frame(0.0)))
        rho_curves.append([corr(ref, frame(D)) for D in Ds])
        for d in ds:
            for tag, e in (("+", e0), ("-", -e0), ("0", 0.0)):
                g[d][tag].append(corr(ref, frame(e + d)) - corr(ref, frame(e - d)))
    mean_rho = np.array(rho_curves).mean(axis=0)
    c = float(np.mean(c_samples))
    (sig,), _ = curve_fit(lambda D, s_: c * np.exp(-D ** 2 / (2 * s_ ** 2)), Ds[1:], mean_rho[1:], p0=[1.0])
    sig = abs(float(sig))
    # slope of E[g](e) at e = 0 from the fitted mean curve: d/de [c rho(e+d) - c rho(e-d)] = -2 c rho'(d)... in magnitude
    # 2 c (d / sig^2) exp(-d^2 / 2 sig^2).  (A finite-difference slope from the +-e0 frames was too noisy at low SNR.)
    S_fd = np.array([(np.mean(g[d]["+"]) - np.mean(g[d]["-"])) / (2 * e0) for d in ds])
    S = 2 * c * ds / sig ** 2 * np.exp(-ds ** 2 / (2 * sig ** 2))
    V = np.array([np.var(g[d]["0"], ddof=1) for d in ds])
    var_e = V / S ** 2
    # fit a parabola in log(var_e) vs log(d) around the minimum for a sub-grid estimate
    i = int(np.argmin(var_e))
    # bootstrap the location of the minimum over speckle realisations
    G = np.array([g[d]["0"] for d in ds])            # (len(ds), reps)
    boot = []
    brng = np.random.default_rng(seed + 999)
    for _ in range(400):
        idx = brng.integers(0, G.shape[1], G.shape[1])
        boot.append(ds[np.argmin(G[:, idx].var(axis=1, ddof=1) / S ** 2)])
    ci = np.percentile(boot, [5, 95]) / sig
    lo, hi = max(i - 2, 0), min(i + 3, len(ds))
    p = np.polyfit(np.log(ds[lo:hi]), np.log(var_e[lo:hi]), 2)
    d_fit = float(np.exp(-p[1] / (2 * p[0]))) if p[0] > 0 and 0 < i < len(ds) - 1 else float(ds[i])
    us = u_star(c)
    return dict(snr_db=snr_db, reps=reps, c_measured=c, sigma_e_fit=sig, d_star_grid=float(ds[i]),
                d_star_fit=d_fit, d_star_over_sigma=d_fit / sig, ci90_over_sigma=ci.tolist(),
                fd_slope_over_fit_slope=(S_fd / S).tolist(), predicted_over_sigma=math.sqrt(us),
                ds=ds.tolist(), var_e=var_e.tolist(), Ds=Ds.tolist(), mean_rho=mean_rho.tolist())


def replot():
    """Redraw the figure from results/prop2_noise_floor.json (no re-simulation)."""
    J = json.load(open(os.path.join(HERE, "results", "prop2_noise_floor.json")))
    cols = [TEAL, CYAN, VIOLET, AMBER, RED, GREY]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for r, col in zip(J["runs"], cols):
        lab = "no noise" if r["snr_db"] is None else f"SNR {r['snr_db']} dB"
        ax[0].loglog(np.array(r["ds"]) / r["sigma_e_fit"], np.array(r["var_e"]) / min(r["var_e"]), "o-", ms=3,
                     color=col, label=f"{lab} (c = {r['c_measured']:.3f})")
        lo, hi = r["ci90_over_sigma"]
        y = r["d_star_over_sigma"]
        ax[1].errorbar(r["c_measured"], y, yerr=[[max(y - lo, 0)], [max(hi - y, 0)]], fmt="o", ms=7, color=col, capsize=3)
    cs = np.linspace(0.0, 0.9995, 300)
    ax[1].plot(cs, [math.sqrt(u_star(c)) for c in cs], color=GREY, lw=2, label="revised Prop. 2: √u*(c), Gaussian-noise theory")
    ax[1].axhline(1.0, color=GREY, ls=":", lw=1, label="original Prop. 2: d* = σₑ")
    ax[0].axvline(1.0, color=GREY, ls="--", lw=1)
    ax[0].set(xlabel="dither d / σₑ (fitted)", ylabel="Var(ê) / min", title="Estimator variance vs dither, speckle + electronic noise")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].set(xlabel="frame-to-frame correlation at rest, c (measured)", ylabel="optimal dither d* / σₑ", ylim=(0, 1.1),
              title="Optimal dither: simulation (90% bootstrap CI) vs theory")
    ax[1].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "results", "prop2_noise_floor.png"))


if __name__ == "__main__" and "--replot" in sys.argv:
    replot()
elif __name__ == "__main__":
    ds = np.round(np.concatenate([np.arange(0.05, 0.5, 0.05), np.arange(0.5, 2.01, 0.1)]), 3)
    configs = [(None, TEAL), (30, CYAN), (20, VIOLET), (10, AMBER), (3, RED), (0, GREY)]
    out = []
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for k, (snr, col) in enumerate(configs):
        r = run(snr, reps=int(os.environ.get("REPS", 60)), seed=100 + k, ds=ds)
        out.append(r)
        lab = "no noise" if snr is None else f"SNR {snr} dB"
        print(lab, {kk: round(v, 3) for kk, v in r.items() if isinstance(v, float)}, flush=True)
        ax[0].loglog(np.array(r["ds"]) / r["sigma_e_fit"], np.array(r["var_e"]) / min(r["var_e"]), "o-", ms=3,
                     color=col, label=f"{lab} (c = {r['c_measured']:.3f})")
    cs = np.linspace(0.0, 0.999, 200)
    ax[1].plot(cs, [math.sqrt(u_star(c)) for c in cs], color=GREY, lw=2, label="theory: √u*(c)")
    for r, (snr, col) in zip(out, configs):
        ax[1].plot(r["c_measured"], r["d_star_over_sigma"], "o", ms=8, color=col)
    ax[0].axvline(1.0, color=GREY, ls="--", lw=1)
    ax[0].set(xlabel="dither d / σₑ (fitted)", ylabel="Var(ê) / min", title="Estimator variance vs dither, speckle + electronic noise")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].set(xlabel="frame-to-frame correlation at rest, c (measured)", ylabel="optimal dither d* / σₑ",
              title="Optimal dither: simulation (dots) vs revised Prop. 2 (line)")
    ax[1].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "results", "prop2_noise_floor.png"))
    json.dump(dict(u_star_table={f"{c:.2f}": math.sqrt(u_star(c)) for c in (0.0, 0.5, 0.8, 0.9, 0.95, 0.99)}, runs=out),
              open(os.path.join(HERE, "results", "prop2_noise_floor.json"), "w"), indent=1)
    replot()
