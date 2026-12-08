#!/usr/bin/env python3
"""Stage 0 rig characterisation (docs/13): turns rig recordings into the constants the theory needs.

Every function takes plain NumPy arrays, so it works whatever tool exports the rosbag2/MCAP logs.
The CLI reads CSV (header row, column names below) or .npz files. selftest.py feeds each function
synthetic data with known parameters and checks they are recovered.

  quantity                     function             feeds
  sigma_F, drift, gate         force_noise          sigma_A (Thm 3), r_k init (Thm 4), external-sensor gate
  tau_k trace, tau0, loss      latency              tau distribution, L*T term (Thm 4), P5 trace replay
  k_hat (phantom stiffness)    stiffness            contact-aware predictor f_hat = max(f + k_hat*u, 0) (Thm 4)
  image-force time offset      sync_offset          aligning images with poses for P1-P3
  sigma_e, c, d*               elevational          Prop 2 (revised): d* = sigma_e * sqrt(u*(c))
  f_v, A_v0, A_inf, sigma_A    collapse             KL(Delta) in Thm 3
"""
import argparse
import json
import math
import sys

import numpy as np
from scipy.optimize import curve_fit, minimize_scalar
from scipy.signal import butter, sosfiltfilt


# ---------------------------------------------------------------- force noise
def force_noise(t, f, cutoff_hz=20.0, gate_n=1.0):
    """t [s], f [N] (one axis, probe held still). Returns raw / filtered SD, linear drift, gate decision."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    fs = 1.0 / np.median(np.diff(t))
    sos = butter(4, min(cutoff_hz, 0.45 * fs), fs=fs, output="sos")
    ff = sosfiltfilt(sos, f)
    slope, icpt = np.polyfit(t - t[0], ff, 1)
    resid = ff - (slope * (t - t[0]) + icpt)
    sd_filt = float(np.std(resid, ddof=1))
    return dict(fs_hz=float(fs), mean_n=float(np.mean(f)), sd_raw_n=float(np.std(f, ddof=1)),
                sd_filtered_detrended_n=sd_filt, drift_n_per_min=float(slope * 60.0), cutoff_hz=float(cutoff_hz),
                gate_use_external_sensor=bool(sd_filt > gate_n), gate_threshold_n=gate_n)


# ---------------------------------------------------------------- latency and packet loss
def latency(request_t, arrival_t, rtde_seq=None):
    """Chunk request/arrival times [s]; optional RTDE sequence numbers (int, wrap-free)."""
    tau = np.asarray(arrival_t, float) - np.asarray(request_t, float)
    if np.any(tau < 0):
        raise ValueError("arrival before request: check clock sources")
    q = np.percentile(tau, [50, 90, 95, 99])
    out = dict(n=int(tau.size), median_ms=1e3 * q[0], p90_ms=1e3 * q[1], p95_ms=1e3 * q[2], p99_ms=1e3 * q[3],
               max_ms=float(1e3 * tau.max()), mean_ms=float(1e3 * tau.mean()))
    if rtde_seq is not None:
        s = np.sort(np.asarray(rtde_seq, np.int64))
        expected = int(s[-1] - s[0] + 1)
        out.update(rtde_received=int(np.unique(s).size), rtde_expected=expected,
                   rtde_loss_fraction=1.0 - np.unique(s).size / expected,
                   rtde_longest_gap_packets=int(np.max(np.diff(np.unique(s))) - 1) if s.size > 1 else 0)
    return {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in out.items()}


# ---------------------------------------------------------------- phantom stiffness
def stiffness(depth_mm, force_n, contact_threshold_n=0.3):
    """Indentation ramp: fit f = k (z - z0) on the in-contact part. Returns k [N/mm], z0, R^2."""
    z = np.asarray(depth_mm, float); f = np.asarray(force_n, float)
    m = f > contact_threshold_n
    k, b = np.polyfit(z[m], f[m], 1)
    pred = k * z[m] + b
    r2 = 1 - np.sum((f[m] - pred) ** 2) / np.sum((f[m] - f[m].mean()) ** 2)
    return dict(k_n_per_mm=float(k), z0_mm=float(-b / k), r2=float(r2), n_contact=int(m.sum()))


# ---------------------------------------------------------------- image/force sync (tap test)
def sync_offset(force_t, force_n, frame_t, frames):
    """Tap test: time of the force spike vs time of the largest frame-to-frame change.
    Returns offset = t_image_event - t_force_event [s] (positive: images lag)."""
    force_t = np.asarray(force_t, float); df = np.abs(np.diff(np.asarray(force_n, float)))
    t_force = force_t[1:][np.argmax(df)]
    frames = np.asarray(frames, float)
    energy = np.mean(np.abs(np.diff(frames, axis=0)), axis=(1, 2))
    t_img = np.asarray(frame_t, float)[1:][np.argmax(energy)]
    return dict(t_force_event=float(t_force), t_image_event=float(t_img), offset_s=float(t_img - t_force),
                frame_period_s=float(np.median(np.diff(frame_t))))


# ---------------------------------------------------------------- elevational decorrelation (Prop 2)
def _corr(a, b):
    a = a - a.mean(); b = b - b.mean()
    return float((a * b).sum() / math.sqrt((a * a).sum() * (b * b).sum()))


def u_star(c):
    """Revised Prop 2: minimiser of phi_c(u) = (1 - c^2 e^-u)^2 e^u / u."""
    phi = lambda u: (1 - c * c * math.exp(-u)) ** 2 * math.exp(u) / u
    return minimize_scalar(phi, bounds=(1e-8, 4.0), method="bounded", options={"xatol": 1e-9}).x


def elevational(frames, offsets_mm, ref_index=None, patch=None):
    """frames: (N, H, W) envelope/B-mode frames from robot-controlled elevational offsets offsets_mm (N,).
    Include at least two frames at offset 0 (repeat acquisitions) so that c can be measured.
    patch: (r0, r1, c0, c1) speckle-only region (avoid vessel walls and the probe face reverberation)."""
    F = np.asarray(frames, float); D = np.asarray(offsets_mm, float)
    if patch is not None:
        r0, r1, c0, c1 = patch
        F = F[:, r0:r1, c0:c1]
    zeros = np.flatnonzero(np.isclose(D, 0.0))
    if zeros.size < 2:
        raise ValueError("need >= 2 frames at offset 0 to measure c")
    ref = zeros[0] if ref_index is None else ref_index
    rho = np.array([_corr(F[ref], F[i]) for i in range(len(F))])
    others0 = [i for i in zeros if i != ref]
    c = float(np.mean(rho[others0]))
    keep = ~np.isin(np.arange(len(F)), zeros)
    (sig,), cov = curve_fit(lambda x, s: c * np.exp(-x ** 2 / (2 * s ** 2)), D[keep], rho[keep], p0=[np.std(D[keep]) or 1.0])
    sig = abs(float(sig))
    pos, neg = D > 0, D < 0
    even = None
    if pos.any() and neg.any():
        common = np.intersect1d(np.round(D[pos], 3), np.round(-D[neg], 3))
        if common.size:
            even = float(max(abs(rho[np.isclose(D, x)].mean() - rho[np.isclose(D, -x)].mean()) for x in common))
    us = u_star(min(c, 0.999999))
    return dict(sigma_e_mm=sig, sigma_e_se_mm=float(math.sqrt(cov[0, 0])), c_at_rest=c,
                max_evenness_gap=even, d_star_mm_revised=sig * math.sqrt(us), d_star_over_sigma=math.sqrt(us),
                d_star_mm_original_prop2=sig, note="d* from the revised Prop 2 (docs/09 sec. 4); confirm with the P2 variance sweep",
                offsets_mm=D.tolist(), rho=rho.tolist())


# ---------------------------------------------------------------- vein collapse (Thm 3)
def collapse_model(f, a_inf, a0, f_v):
    return a_inf + (a0 - a_inf) * np.exp(-f / f_v)


def collapse(force_n, area_mm2):
    """Compression ramp at one site: lumen area vs probe force. Fit A(f) = A_inf + (A0 - A_inf) exp(-f/f_v).
    sigma_A is the residual SD, used as the area noise in KL(Delta) for Thm 3."""
    f = np.asarray(force_n, float); a = np.asarray(area_mm2, float)
    p0 = [a.min(), a.max(), max(np.ptp(f) / 3, 1e-3)]
    p, cov = curve_fit(collapse_model, f, a, p0=p0, bounds=([-np.inf, 0, 1e-6], [np.inf, np.inf, np.inf]))
    resid = a - collapse_model(f, *p)
    return dict(a_inf_mm2=float(p[0]), a0_mm2=float(p[1]), f_v_n=float(p[2]),
                f_v_se_n=float(math.sqrt(cov[2, 2])), sigma_a_mm2=float(np.std(resid, ddof=3)), n=int(f.size))


# ---------------------------------------------------------------- CLI
def _csv(path):
    d = np.genfromtxt(path, delimiter=",", names=True)
    return {k: d[k] for k in d.dtype.names}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("force", help="CSV columns: t,f  (also --cutoff, --gate)"); s.add_argument("csv")
    s.add_argument("--cutoff", type=float, default=20.0); s.add_argument("--gate", type=float, default=1.0)
    s = sub.add_parser("latency", help="CSV columns: request_t,arrival_t ; optional --rtde CSV with column seq"); s.add_argument("csv")
    s.add_argument("--rtde")
    s = sub.add_parser("stiffness", help="CSV columns: depth_mm,force_n"); s.add_argument("csv")
    s = sub.add_parser("sync", help="NPZ with force_t, force_n, frame_t, frames"); s.add_argument("npz")
    s = sub.add_parser("elevational", help="NPZ with frames (N,H,W), offsets_mm (N,); optional --patch r0 r1 c0 c1")
    s.add_argument("npz"); s.add_argument("--patch", type=int, nargs=4)
    s = sub.add_parser("collapse", help="CSV columns: force_n,area_mm2"); s.add_argument("csv")
    a = ap.parse_args(argv)
    if a.cmd == "force":
        d = _csv(a.csv); r = force_noise(d["t"], d["f"], a.cutoff, a.gate)
    elif a.cmd == "latency":
        d = _csv(a.csv); r = latency(d["request_t"], d["arrival_t"], _csv(a.rtde)["seq"] if a.rtde else None)
    elif a.cmd == "stiffness":
        d = _csv(a.csv); r = stiffness(d["depth_mm"], d["force_n"])
    elif a.cmd == "sync":
        d = np.load(a.npz); r = sync_offset(d["force_t"], d["force_n"], d["frame_t"], d["frames"])
    elif a.cmd == "elevational":
        d = np.load(a.npz); r = elevational(d["frames"], d["offsets_mm"], patch=a.patch)
        r.pop("rho"); r.pop("offsets_mm")
    else:
        d = _csv(a.csv); r = collapse(d["force_n"], d["area_mm2"])
    json.dump(r, sys.stdout, indent=1); print()


if __name__ == "__main__":
    main()
