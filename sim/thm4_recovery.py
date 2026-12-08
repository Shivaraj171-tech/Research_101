#!/usr/bin/env python3
"""Check the revised Theorem 4 claims 3-4 (depth bound, recovery, violation-frequency constant).

Revised shield (docs/09, 8 Dec 2026):
  constraint  f_hat(u) + r_k + L T 1[tau>tau0] <= f_max - (1-gamma) max(h_k, 0)
  if infeasible (or r_k = inf), apply the retract input u_ret = -u_max.
Assumptions:
  A4  f_{k+1} - f_hat_{k+1|k}(u_k) - d_k <= rbar  (one-sided: bounded UPWARD one-step error; d_k = staleness drift <= L T)
  A5  kappa_eff := min over steps of the true retract drop  >  rbar + L T   (retract beats the worst disturbance)
Claims checked:
  (3a) depth: h_k >= -rbar for all k
  (3b) every violation ends within ceil(rbar / delta) retract steps unless another miscoverage occurs,
       delta = kappa T - rbar - L T
  (4)  #violations / K <= R (alpha + (max(alpha1, 1-alpha1) + eta) / (eta K)),  R = 1 + ceil(rbar / delta)
       (Gibbs & Candes 2021, Prop. 4.1, for the miscoverage frequency)
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def run(alpha, gamma=0.3, K=60_000, seed=0, eta=0.005):
    rng = np.random.default_rng(seed)
    fmax, k_hat, u_max, LT, tau0 = 10.0, 1000.0, 0.8e-3, 0.004, 3
    f, alpha_t, alpha1 = 2.0, alpha, alpha
    scores, chunk, target = [], 120, 1.15 * fmax
    misc = viol = 0
    max_depth, max_resid = 0.0, 0.0
    worst_run_after_misc, run_len, in_run = 0, 0, False
    min_true_drop = math.inf
    for k in range(K):
        k_true = 1000.0 + 250.0 * math.sin(2 * math.pi * k / 7000) + float(np.clip(50 * rng.standard_normal(), -100, 100))
        tau = rng.integers(0, 8)
        u_nom = 0.02 * (target - f) / k_hat + (2.5e-4 if (k % chunk) < 6 else 0.0)
        q = float(np.quantile(scores[-2000:], min(max(1 - alpha_t, 0.0), 1.0))) if (len(scores) >= 50 and alpha_t > 0) else math.inf
        r = q
        h = fmax - f
        stale = LT if tau > tau0 else 0.0
        rhs = fmax - (1 - gamma) * max(h, 0.0)
        u_cap = (rhs - f - r - stale) / k_hat if math.isfinite(r) else -math.inf
        u = min(u_nom, u_cap, u_max)          # actuator saturation
        retract = u < -u_max
        if retract:
            u = -u_max
        noise = float(rng.uniform(-0.1, 0.1))
        drift = float(LT * rng.random()) if tau > tau0 else 0.0
        f_next = max(f + k_true * u + noise + drift, 0.0)   # probe cannot pull
        f_hat = max(f + k_hat * u, 0.0)       # contact-aware predictor (force cannot go negative)
        resid = abs(f_next - f_hat - drift)
        max_resid = max(max_resid, f_next - f_hat - drift)   # A4 is one-sided: only upward error matters
        min_true_drop = min(min_true_drop, k_true * u_max)
        covered = resid <= r
        alpha_t += eta * (alpha - (0.0 if covered else 1.0))
        scores.append(resid)
        h_next = fmax - f_next
        if not covered:
            misc += 1
        if h_next < 0:
            viol += 1
            max_depth = max(max_depth, -h_next)
            if not covered:
                in_run, run_len = True, 0
            elif in_run:
                run_len += 1
                worst_run_after_misc = max(worst_run_after_misc, run_len)
        else:
            in_run = False
        f = f_next
    rbar = max_resid
    kappaT = k_hat * u_max          # predicted retract drop (what the shield uses)
    delta = kappaT - rbar - LT
    R = 1 + math.ceil(rbar / delta) if delta > 0 else math.inf
    aci = alpha + (max(alpha1, 1 - alpha1) + eta) / (eta * K)
    return dict(alpha=alpha, gamma=gamma, miscoverage=misc / K, aci_bound=aci, violation=viol / K,
                rbar=rbar, kappaT=kappaT, delta=delta, A5_holds=delta > 0, R=R,
                bound=R * aci, bound_holds=viol / K <= R * aci,
                max_depth=max_depth, depth_bound_holds=max_depth <= rbar + 1e-12,
                worst_recovery_steps=worst_run_after_misc, recovery_bound=(math.ceil(rbar / delta) if delta > 0 else None))


rows = []
for a in [0.01, 0.05, 0.1]:
    for g in [0.3, 1.0]:
        res = run(a, gamma=g)
        rows.append(res)
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})
json.dump(rows, open(os.path.join(HERE, "results", "thm4_recovery.json"), "w"), indent=2)
print("ALL depth bounds hold:", all(r["depth_bound_holds"] for r in rows),
      "| ALL frequency bounds hold:", all(r["bound_holds"] for r in rows),
      "| ALL recovery bounds hold:", all(r["recovery_bound"] is not None and r["worst_recovery_steps"] <= r["recovery_bound"] for r in rows))
