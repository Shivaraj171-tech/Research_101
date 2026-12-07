#!/usr/bin/env python3
"""Monte-Carlo check of Proposition 2 (speckle sign-blindness and optimal dither).

Model (assumption A2): rho(D) = exp(-D^2 / (2 s_e^2)); measured rho_hat = rho + N(0, s^2).
Checks:
  (a) Fisher information I(D) = rho'(D)^2 / s^2 peaks at |D| = s_e with value 1/(e s_e^2 s^2).
  (b) Two-sided dither +-d: the estimator e_hat = g_hat / g'(0), g(e) = rho(e+d) - rho(e-d),
      has variance 2 s^2 / g'(0)^2, minimised at d = s_e.  Monte-Carlo vs closed form.
  (c) Sign recovery accuracy P(sign correct) = Phi(|g(e)| / (sqrt(2) s)).
  (d) Without dither (one-sided, |e| only), sign accuracy is 50 %.
"""
import json
import math
import os

import numpy as np
from scipy.stats import norm

from common import AMBER, CYAN, GREY, RED, TEAL, plt

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(0)
se, s = 1.0, 0.02           # beam width (normalised) and correlation-noise std
N = 200_000

out = {}

# (a) Fisher information: numeric derivative vs closed form
D = np.linspace(-3, 3, 6001)
rho = lambda x: np.exp(-x ** 2 / (2 * se ** 2))
drho = np.gradient(rho(D), D)
I_num = drho ** 2 / s ** 2
I_cf = D ** 2 / (se ** 4 * s ** 2) * np.exp(-D ** 2 / se ** 2)
out["fisher_max_abs_error_rel"] = float(np.max(np.abs(I_num - I_cf)) / I_cf.max())
out["fisher_argmax_abs"] = float(abs(D[np.argmax(I_num)]))
out["fisher_peak_value"] = float(I_num.max())
out["fisher_peak_closed_form"] = 1 / (math.e * se ** 2 * s ** 2)

# (b) dither amplitude sweep, Monte-Carlo variance of the linearised estimator
ds = np.linspace(0.1, 3.0, 59)
e_true = rng.normal(0, 0.02 * se, N)          # small offsets around the current plane
var_mc, var_cf = [], []
for d in ds:
    gp0 = -2 * d / se ** 2 * math.exp(-d ** 2 / (2 * se ** 2))
    g_hat = (rho(e_true + d) + rng.normal(0, s, N)) - (rho(e_true - d) + rng.normal(0, s, N))
    e_hat = g_hat / gp0
    var_mc.append(float(np.var(e_hat - e_true)))
    var_cf.append(2 * s ** 2 / gp0 ** 2)
var_mc, var_cf = np.array(var_mc), np.array(var_cf)
out["dither_argmin_mc"] = float(ds[np.argmin(var_mc)])
out["dither_argmin_closed_form"] = float(ds[np.argmin(var_cf)])
out["dither_var_ratio_mc_over_cf_median"] = float(np.median(var_mc / var_cf))

# (c) sign accuracy vs true offset, d = se, Monte-Carlo vs Phi formula
es = np.linspace(0.0, 0.2, 21)
acc_mc, acc_cf = [], []
for e in es[1:]:
    g = rho(e + se) - rho(e - se)
    g_hat = g + rng.normal(0, s, N) - rng.normal(0, s, N)
    acc_mc.append(float(np.mean(np.sign(g_hat) == -np.sign(e))))
    acc_cf.append(float(norm.cdf(abs(g) / (math.sqrt(2) * s))))
out["sign_acc_max_abs_diff"] = float(np.max(np.abs(np.array(acc_mc) - np.array(acc_cf))))

# (d) one-sided measurement is sign-blind: rho(e) == rho(-e) exactly
out["one_sided_sign_info"] = float(np.max(np.abs(rho(es) - rho(-es))))

# figure
fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
ax[0].plot(D, I_cf * s ** 2, color=AMBER, lw=2.5, label="closed form")
ax[0].plot(D[::150], I_num[::150] * s ** 2, "o", ms=3, color=GREY, label="numeric")
ax[0].axvline(se, ls="--", color=AMBER, alpha=.6); ax[0].axvline(-se, ls="--", color=AMBER, alpha=.6)
ax[0].set(title="(a) Fisher information, peaks at |Δ| = σₑ", xlabel="Δ / σₑ", ylabel="I(Δ)·s²"); ax[0].legend(frameon=False)
ax[1].semilogy(ds, var_cf, color=TEAL, lw=2.5, label="closed form 2s²/g'(0)²")
ax[1].semilogy(ds, var_mc, "o", ms=3, color=GREY, label=f"Monte-Carlo (N={N:,})")
ax[1].axvline(1.0, ls="--", color=TEAL, alpha=.6)
ax[1].set(title="(b) Offset-estimate variance vs dither d", xlabel="d / σₑ", ylabel="Var(ê)"); ax[1].legend(frameon=False)
ax[2].plot(es[1:], acc_cf, color=CYAN, lw=2.5, label="Φ(|g(e)| / √2 s), d = σₑ")
ax[2].plot(es[1:], acc_mc, "o", ms=3, color=GREY, label="Monte-Carlo")
ax[2].axhline(0.5, color=RED, ls=":", label="no dither (sign-blind)")
ax[2].set(title="(c) Sign recovered by two-sided dither", xlabel="true offset e / σₑ", ylabel="P(sign correct)", ylim=(0.45, 1.02)); ax[2].legend(frameon=False, fontsize=8)
fig.suptitle(f"Proposition 2 numerical check  (σₑ = 1, correlation noise s = {s})", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "results", "prop2_check.png"))
json.dump(out, open(os.path.join(HERE, "results", "prop2_check.json"), "w"), indent=2)
print(json.dumps(out, indent=2))
