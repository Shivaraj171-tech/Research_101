#!/usr/bin/env python3
"""Monte-Carlo check of Theorem 3 (safety-information trade-off for vein/artery identification).

Model (assumption A3): artery area constant; vein area A_v(f) = A0 exp(-f / f_v); measured with N(0, sA^2).
Each compression pair gives D = A(f0) - A(f0 + Delta) + noise, noise var 2 sA^2.
  H_artery: D ~ N(0, 2 sA^2);   H_vein: D ~ N(mu_v(Delta), 2 sA^2),  mu_v = A0 e^{-f0/fv}(1 - e^{-Delta/fv}).
Checks:
  (a) KL per pair = mu_v^2 / (4 sA^2)  (Monte-Carlo estimate of E[log-likelihood ratio]).
  (b) Wald SPRT with error target eps: empirical error rates <= eps, and mean sample number vs
      Wald's approximation (1-2eps) ln((1-eps)/eps) / KL  and the headline ln(1/eps)/KL.
  (c) Monotonicity: mean sample number increases with the safety margin m (Delta* = fmax - m - f0).
Parameters are illustrative, not measured.
"""
import json
import math
import os

import numpy as np

from common import AMBER, GREY, RED, TEAL, plt

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1)
A0, f0, fv, fmax, sA, eps = 1.0, 1.0, 4.0, 10.0, 0.25, 0.01
TRIALS = 20_000
a_lo, a_hi = math.log(eps / (1 - eps)), math.log((1 - eps) / eps)


def mu_v(delta):
    return A0 * math.exp(-f0 / fv) * (1 - math.exp(-delta / fv))


def sprt(mu, vein, trials):
    """Vectorised SPRT. Returns (decisions_vein, n_used)."""
    var = 2 * sA ** 2
    llr = np.zeros(trials)
    n = np.zeros(trials, dtype=int)
    done = np.zeros(trials, dtype=bool)
    dec = np.zeros(trials, dtype=bool)
    for step in range(1, 5000):
        act = ~done
        if not act.any():
            break
        x = rng.normal(mu if vein else 0.0, math.sqrt(var), act.sum())
        llr[act] += (mu * x - mu ** 2 / 2) / var          # log N(x;mu,var) - log N(x;0,var)
        n[act] = step
        hi, lo = llr >= a_hi, llr <= a_lo
        newly = act & (hi | lo)
        dec[newly & hi] = True
        done |= newly
    return dec, n


rows = []
for m in np.arange(0.0, 8.01, 0.5):
    delta = fmax - m - f0
    mu = mu_v(delta)
    kl = mu ** 2 / (4 * sA ** 2)
    # (a) KL by Monte-Carlo
    x = rng.normal(mu, math.sqrt(2) * sA, 200_000)
    kl_mc = float(np.mean((mu * x - mu ** 2 / 2) / (2 * sA ** 2)))
    dv, nv = sprt(mu, True, TRIALS)
    da, na = sprt(mu, False, TRIALS)
    rows.append(dict(
        m=float(m), delta=delta, kl=kl, kl_mc=kl_mc,
        n_vein=float(nv.mean()), n_artery=float(na.mean()),
        wald=(1 - 2 * eps) * math.log((1 - eps) / eps) / kl, headline=math.log(1 / eps) / kl,
        miss_rate=float(1 - dv.mean()), false_alarm=float(da.mean()),
    ))

out = {
    "params": dict(A0=A0, f0=f0, fv=fv, fmax=fmax, sigma_A=sA, eps=eps, trials=TRIALS),
    "kl_rel_err_max": max(abs(r["kl_mc"] - r["kl"]) / r["kl"] for r in rows),
    "max_error_rate": max(max(r["miss_rate"], r["false_alarm"]) for r in rows),
    "n_monotone_in_m": all(rows[i + 1]["n_vein"] >= rows[i]["n_vein"] for i in range(len(rows) - 1)),
    "ratio_mc_over_wald_range": [min(r["n_vein"] / r["wald"] for r in rows), max(r["n_vein"] / r["wald"] for r in rows)],
    "ratio_mc_over_headline_range": [min(r["n_vein"] / r["headline"] for r in rows), max(r["n_vein"] / r["headline"] for r in rows)],
    "rows": rows,
}

ms = [r["m"] for r in rows]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
ax[0].plot(ms, [r["headline"] for r in rows], color=TEAL, lw=2.5, label="ln(1/ε)/KL(Δ*)  (Thm 3 headline)")
ax[0].plot(ms, [r["wald"] for r in rows], color=AMBER, lw=1.5, ls="--", label="Wald: (1-2ε)ln((1-ε)/ε)/KL")
ax[0].plot(ms, [r["n_vein"] for r in rows], "o", color=GREY, ms=4, label=f"SPRT Monte-Carlo, vein ({TRIALS:,} runs)")
ax[0].plot(ms, [r["n_artery"] for r in rows], "s", color=RED, ms=3, mfc="none", label="SPRT Monte-Carlo, artery")
ax[0].set(yscale="log", xlabel="safety margin m [N]", ylabel="mean compression pairs", title="(b,c) Sample number rises with margin")
ax[0].legend(frameon=False, fontsize=8)
ax[1].plot(ms, [r["miss_rate"] for r in rows], "o-", color=TEAL, ms=3, label="vein called artery")
ax[1].plot(ms, [r["false_alarm"] for r in rows], "s-", color=RED, ms=3, label="artery called vein")
ax[1].axhline(eps, color=GREY, ls=":", label="target ε = 0.01")
ax[1].set(xlabel="safety margin m [N]", ylabel="error rate", title="SPRT error rates stay below ε")
ax[1].legend(frameon=False, fontsize=8)
fig.suptitle("Theorem 3 numerical check (illustrative parameters, not measured)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "results", "thm3_check.png"))
json.dump(out, open(os.path.join(HERE, "results", "thm3_check.json"), "w"), indent=2)
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=2))
for r in rows[::4]:
    print({k: round(v, 3) for k, v in r.items()})
