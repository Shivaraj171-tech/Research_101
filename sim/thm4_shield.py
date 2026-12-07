#!/usr/bin/env python3
"""Simulation check of Theorem 4 (delay-aware conformal force shield).

1-D normal-axis model at T = 2 ms (500 Hz):
  contact force f_{k+1} = f_k + k_t * u_k + w_k  (+ staleness drift when the command is stale)
  k_t: unknown, slowly varying surface stiffness;  w_k: sensor/process noise with occasional bursts.
  nominal input u_nom: a chunked policy that pushes towards 1.15 f_max and jumps at chunk switches.
  predictor:  f_hat = f_k + k_hat * u  with k_hat a crude constant guess (deliberately mis-specified).
  ACI (Gibbs & Candes 2021) adapts the quantile level of the residual score |f_{k+1} - f_hat|.
Shield: largest u <= u_nom with  f_hat(u) + r_k + L T 1[tau_k > tau0] <= f_max - (1-gamma) h_k.
Checks:
  (1) feasibility when (1-gamma) h_k <= kappa T - r_k - L T   (docs/09 statement; sufficient)
  (2) one-step invariance: when the conformal event holds, h_{k+1} >= (1-gamma) h_k.
      (docs/09 wrote gamma*h_k; we test both to see which one the shield actually enforces)
  (3) empirical miscoverage vs alpha, and violation frequency vs R*(miscoverage frequency).
"""
import json
import math
import os

import numpy as np

from common import AMBER, GREY, RED, TEAL, plt

HERE = os.path.dirname(os.path.abspath(__file__))


def run(alpha, gamma=0.3, K=60_000, seed=0, eta=0.005, record=False):
    rng = np.random.default_rng(seed)
    T, fmax = 0.002, 10.0
    k_hat = 900.0                                 # N/m guess
    u_max = 0.4e-3                                # m per step (retract authority)
    L, tau0 = 2.0 / T * 0.002, 3                  # drift allowance per stale step: 2 N/s -> 0.004 N/step
    f = 2.0
    alpha_t = alpha
    scores = []
    hist = dict(f=[], fnom=[], r=[], h=[])
    misc = viol = 0
    ev_ok = ev_hold = 0
    ev_ok_gamma = 0
    feas_ok = feas_n = 0
    chunk = 120                                    # steps per action chunk (0.24 s)
    target = 1.15 * fmax
    for k in range(K):
        k_true = 1000.0 + 250.0 * math.sin(2 * math.pi * k / 7000) + 50 * rng.standard_normal()
        tau = rng.integers(0, 8)                   # staleness in steps (0-14 ms)
        phase = k % chunk
        u_nom = 0.02 * (target - f) / k_hat + (2.5e-4 if phase < 6 else 0.0)   # jump at chunk switch
        # conformal radius from ACI quantile of recent scores
        if len(scores) >= 50:
            q = float(np.quantile(scores[-2000:], min(max(1 - alpha_t, 0.0), 1.0)))
        else:
            q = 1.0
        r = q
        h = fmax - f
        stale = L * T if tau > tau0 else 0.0
        stale = 0.004 if tau > tau0 else 0.0
        rhs = fmax - (1 - gamma) * h
        # largest u <= u_nom satisfying f + k_hat u + r + stale <= rhs ; also |u| <= u_max
        u_cap = (rhs - f - r - stale) / k_hat
        u = max(min(u_nom, u_cap), -u_max)
        # feasibility check (docs/09 sufficient condition)
        kappaT = k_hat * u_max
        if (1 - gamma) * max(h, 0) <= kappaT - r - stale:
            feas_n += 1
            feas_ok += int(u_cap >= -u_max)
        # plant
        burst = rng.standard_normal() * (0.6 if rng.random() < 0.01 else 0.04)
        drift = (0.004 * rng.random()) if tau > tau0 else 0.0
        f_next = f + k_true * u + burst + drift
        f_hat = f + k_hat * u
        score = abs(f_next - f_hat - drift) if False else abs(f_next - f_hat - (drift if tau > tau0 else 0.0))
        covered = score <= r
        # ACI update
        alpha_t = alpha_t + eta * (alpha - (0.0 if covered else 1.0))
        scores.append(score)
        h_next = fmax - f_next
        if covered and h >= 0:
            ev_hold += 1
            ev_ok += int(h_next >= (1 - gamma) * h - 1e-12)
            ev_ok_gamma += int(h_next >= gamma * h - 1e-12)
        misc += int(not covered)
        viol += int(h_next < 0)
        if record and k < 3000:
            hist["f"].append(f_next); hist["fnom"].append(f + k_true * u_nom); hist["r"].append(r); hist["h"].append(h_next)
        f = f_next
    return dict(alpha=alpha, gamma=gamma, K=K, miscoverage=misc / K, violation=viol / K,
                invariance_1_minus_gamma=ev_ok / max(ev_hold, 1), invariance_gamma_as_written=ev_ok_gamma / max(ev_hold, 1),
                feasible_when_condition_holds=feas_ok / max(feas_n, 1), condition_held_frac=feas_n / K), hist


results = []
for a in [0.01, 0.02, 0.05, 0.1, 0.2]:
    for seed in range(3):
        res, _ = run(a, seed=seed)
        results.append(res)
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})

_, hist = run(0.05, seed=0, record=True)
fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
t = np.arange(len(hist["f"])) * 0.002
ax[0].plot(t, hist["fnom"], color=RED, lw=0.8, alpha=0.7, label="force if nominal input were applied")
ax[0].plot(t, hist["f"], color=TEAL, lw=1.2, label="shielded force")
ax[0].axhline(10.0, color=RED, ls="--", lw=1, label="f_max")
ax[0].set(xlabel="time [s]", ylabel="normal force [N]", title="Shield on a chunked policy (α = 0.05)", ylim=(0, 13))
ax[0].legend(frameon=False, fontsize=8, loc="lower right")
al = sorted({r["alpha"] for r in results})
mis = [np.mean([r["miscoverage"] for r in results if r["alpha"] == a]) for a in al]
vio = [np.mean([r["violation"] for r in results if r["alpha"] == a]) for a in al]
ax[1].plot(al, al, color=GREY, ls=":", label="target α")
ax[1].plot(al, mis, "o-", color=AMBER, label="empirical miscoverage (ACI)")
ax[1].plot(al, vio, "s-", color=TEAL, label="force-limit violation frequency")
ax[1].set(xscale="log", yscale="log", xlabel="α", ylabel="frequency", title="Long-run frequencies vs α")
ax[1].legend(frameon=False, fontsize=8)
fig.suptitle("Theorem 4 simulation check (synthetic 1-D contact model, 500 Hz, 60k steps × 3 seeds)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "results", "thm4_check.png"))
json.dump(results, open(os.path.join(HERE, "results", "thm4_check.json"), "w"), indent=2)

# Discriminating test for claim (2): with gamma > 0.5, "h_{k+1} >= gamma h_k" (as first written in docs/09)
# is stronger than what the constraint enforces, "h_{k+1} >= (1-gamma) h_k".
gsweep = []
for g in [0.3, 0.8, 1.0]:
    res, _ = run(0.05, gamma=g, seed=0)
    gsweep.append(res)
    print("gamma sweep", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})
json.dump(gsweep, open(os.path.join(HERE, "results", "thm4_gamma_sweep.json"), "w"), indent=2)
