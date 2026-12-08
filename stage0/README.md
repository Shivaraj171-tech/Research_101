# Stage 0 analysis

These scripts turn the Stage 0 rig recordings ([docs/13](../docs/13-experiment-protocol.md)) into the constants the theory needs.

```
python3 stage0/selftest.py                                     # synthetic data, known answers: must print ALL PASS
python3 stage0/analysis.py force hold_5N.csv --cutoff 20       # columns t,f
python3 stage0/analysis.py latency chunks.csv --rtde rtde.csv  # columns request_t,arrival_t ; seq
python3 stage0/analysis.py stiffness ramp.csv                  # columns depth_mm,force_n
python3 stage0/analysis.py sync tap.npz                        # force_t, force_n, frame_t, frames
python3 stage0/analysis.py elevational sweep.npz --patch 100 228 60 188   # frames (N,H,W), offsets_mm (N,)
python3 stage0/analysis.py collapse site1.csv                  # columns force_n,area_mm2
```

| Output | Feeds |
| --- | --- |
| σ_F (filtered, detrended), drift, and the gate "use the external sensor?" (σ_F > 1 N) | σ_A in Thm 3; r_k initialisation in Thm 4 |
| τ percentiles, RTDE packet loss | τ_k, τ₀ and the L·T term in Thm 4; trace replay in P5 |
| k̂ [N/mm], contact depth z₀ | The contact-aware predictor f̂ = max(f + k̂u, 0) (A4) |
| Image–force offset | Aligning frames with poses for P1–P3 (resolution of one frame period) |
| σₑ, c, d* = σₑ√u*(c) | The starting point of the P2 dither sweep (revised Prop 2) |
| f_v, A_v⁰, A_∞, σ_A | KL(Δ) and the SPRT in Thm 3 |

Notes:

- **Input format.** The scripts read CSV and `.npz`, not rosbag2/MCAP directly. Export each topic in the logging schema to CSV first, with whichever tool your ROS 2 setup uses. I have not written an MCAP reader, to avoid guessing an API I have not checked.
- **Elevational sweep.** It must include at least two frames at offset 0. They are used to measure c. Choose `--patch` inside speckle tissue, away from vessel lumens and walls.
- **Collapse fit.** It uses A(f) = A_∞ + (A_v⁰ − A_∞)·exp(−f/f_v). The A_∞ term follows the residual-area observation in Manicka et al. ([docs/12](../docs/12-novelty-check.md)). Thm 3 is unchanged by it. The paired difference A(f₀) − A(f₀+Δ) does not depend on A_∞, so use A_v⁰ − A_∞ wherever Thm 3 has A_v⁰.
