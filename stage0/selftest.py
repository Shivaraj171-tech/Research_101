#!/usr/bin/env python3
"""Synthetic data with known parameters -> check that analysis.py recovers them. Run: python3 stage0/selftest.py"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A  # noqa: E402

rng = np.random.default_rng(0)
ok = True


def check(name, got, want, tol):
    global ok
    good = abs(got - want) <= tol
    ok &= good
    print(f"{'PASS' if good else 'FAIL'}  {name}: got {got:.4g}, want {want:.4g} ± {tol:.3g}")


# force: 500 Hz, 10 min, 0.3 N white noise (above 20 Hz partly removed), 0.05 N/min drift
t = np.arange(0, 600, 1 / 500); f = 5 + 0.05 / 60 * t + 0.3 * rng.standard_normal(t.size)
r = A.force_noise(t, f, cutoff_hz=20)
check("drift N/min", r["drift_n_per_min"], 0.05, 0.005)
check("filtered SD = 0.3*sqrt(20/250)", r["sd_filtered_detrended_n"], 0.3 * math.sqrt(20 / 250), 0.01)

# latency: lognormal, median 93.9 ms; 0.5% RTDE packets dropped
req = np.cumsum(rng.uniform(0.2, 0.3, 5000)); tau = 0.0939 * np.exp(0.4 * rng.standard_normal(5000))
seq = np.arange(100000); seq = seq[rng.random(seq.size) > 0.005]
r = A.latency(req, req + tau, seq)
check("median ms", r["median_ms"], 93.9, 3.0)
check("RTDE loss", r["rtde_loss_fraction"], 0.005, 0.001)

# stiffness: k = 0.8 N/mm, contact at z0 = 2 mm
z = np.linspace(0, 10, 400); fz = np.maximum(0.8 * (z - 2), 0) + 0.05 * rng.standard_normal(z.size)
r = A.stiffness(z, fz)
check("k N/mm", r["k_n_per_mm"], 0.8, 0.02); check("z0 mm", r["z0_mm"], 2.0, 0.1)

# sync: tap at 3.000 s, images lag 40 ms, 18 Hz frames
ft = np.arange(0, 6, 1 / 500); fn = 3 + 0.1 * rng.standard_normal(ft.size); fn[ft >= 3.0] += 6
frt = np.arange(0, 6, 1 / 18.0); frames = rng.random((frt.size, 32, 32)) * 0.05
frames[frt >= 3.04] += 1.0
r = A.sync_offset(ft, fn, frt, frames)
check("offset s (within one frame)", r["offset_s"], 0.04, 1 / 18.0)

# elevational: Gaussian-correlated frames via a smooth latent field along elevation
sig_true, c_true = 0.8, 0.9
ys = np.arange(-6, 6, 0.02)
def frames_at(offsets):
    lat = rng.standard_normal((ys.size, 48, 48))
    out = []
    for D in offsets:
        w = np.exp(-(ys - D) ** 2 / (sig_true ** 2))       # field corr = exp(-D^2/(2 sig^2)) for this kernel
        s = np.tensordot(w, lat, axes=1); s /= s.std()
        n = rng.standard_normal(s.shape) * math.sqrt(1 / c_true - 1)   # makes corr at rest = c_true
        out.append(s + n)
    return np.array(out)
offs = np.concatenate([[0, 0, 0], np.round(np.arange(-2.4, 2.41, 0.2), 2)])
offs = offs[~((offs == 0) & (np.arange(offs.size) > 2))]
r = A.elevational(frames_at(offs), offs)
check("sigma_e mm", r["sigma_e_mm"], sig_true, 0.08)
check("c at rest", r["c_at_rest"], c_true, 0.03)

# collapse: A_inf 1, A0 12, f_v 2 N, sigma_A 0.3
fc = np.linspace(0, 10, 120); ac = A.collapse_model(fc, 1, 12, 2) + 0.3 * rng.standard_normal(fc.size)
r = A.collapse(fc, ac)
check("f_v N", r["f_v_n"], 2.0, 0.15); check("sigma_A", r["sigma_a_mm2"], 0.3, 0.05)

print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
