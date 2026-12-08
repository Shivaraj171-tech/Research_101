# 13. Experiment protocol for predictions P1–P5 (UR7e + phantoms)

Draft, 7 December 2026. Platform facts come from [docs/05](05-ur7e-platform.md), verified on official UR pages. Node and topic names below are **our proposed design**, not existing packages. Sample sizes are planning values, so revisit them after Stage 0.

> [!WARNING]
> **Force sensing is the first risk.** The UR7e built-in F/T sensor has a precision of ±3.5 N and an accuracy of ±4.0 N (datasheet). Your measured median probe force is 3.2–3.8 N. That noise is the same size as the signal, so Thm. 3 and Thm. 4 cannot be tested on the built-in sensor alone. **Recommendation:** mount an external 6-axis F/T sensor between flange and probe holder, and feed it to the controller. RTDE accepts an external wrench through the `external_force_torque` input (docs/05). Stage 0 decides whether this is needed.

---

## Stage 0: rig characterisation (weeks 1–4, before any prediction)

| Measure | How | Output used by |
| --- | --- | --- |
| Force noise σ_F and drift | Probe in free air, then on phantom at 2, 5 and 8 N; 10 min each; built-in and external sensors | σ_A in Thm. 3; r_k initialisation in Thm. 4 |
| Latency trace | Timestamp policy request → chunk arrival → RTDE command; 1 h of normal operation | τ_k distribution, τ₀, L in Thm. 4 (your report: median 93.9 ms, max 812 ms) |
| RTDE packet loss | Count missing sequence numbers at 500 Hz under load | Added to τ_k |
| Phantom stiffness | Indentation ramps at 3 locations per phantom | k̂ for the shield predictor |
| Image–pose sync | Tap test: a sharp probe tap, with the image event matched to the force spike | Timestamp offset for P1–P3 |
| **σₑ and c of your probe** | See P2; `stage0/analysis.py elevational` | Dither amplitude d* = σₑ√u*(c) |
| Vein collapse curve | Compression ramp 0 → f_max at 5 sites; segment the lumen area | f_v, A_v⁰, σ_A for Thm. 3 |

**Gate:** if σ_F from the built-in sensor exceeds 1 N at 500 Hz after filtering, switch to the external sensor before P4 and P5.

## Logging schema (one rosbag2/MCAP per trial)

| Stream | Rate | Fields |
| --- | --- | --- |
| `/rtde/state` | 500 Hz | `actual_TCP_pose`, `actual_TCP_speed`, `actual_TCP_force`, `ft_raw_wrench`, RTDE sequence number, timestamp |
| `/ft_external/wrench` | sensor rate | 6-axis wrench, timestamp |
| `/us/bmode` | ~18 Hz | raw frame, acquisition timestamp, depth, gain, probe settings |
| `/policy/chunk` | per chunk | chunk id, request time, arrival time, actions, policy id |
| `/shield/state` | 500 Hz | u_nom, u, r_k, α_t, τ_k, h_k, constraint active flag, feasibility flag |
| `/obs/belief` | ~18 Hz | ê, sign estimate, vessel identity posterior, coupling score |
| `/trial/meta` | once | phantom id, site, seed, condition, operator notes |

Every trial gets a unique id. Conditions are randomised by a script that writes `trial/meta` before the trial starts.

## Proposed ROS 2 nodes

```
ur_robot_driver (official)  ──►  rtde_bridge (500 Hz, timestamps, seq check)
                                        │
policy_server (GR00T-H / diffusion) ──► chunk_scheduler (RTC-style, staleness τ_k)
                                        │
obs_planner (Prop. 2 dither, Thm. 3 SPRT) ──► force_shield (Thm. 4 QP, ACI)  ──► admittance_500hz ──► RTDE
                                        │
us_acquisition ──► speckle_correlator ──► belief_filter
```

The UR robot's own safety configuration stays enabled as the final layer, with force, speed and plane limits below the shield's f_max.

---

## P1: encoder swaps do not move the stationary-phase error; a second frame or a known dither does

- **Design:** your existing GR00T-H setup. Four encoders (current, DINOv2, an ultrasound foundation encoder, and a JEPA-style encoder) × three inputs (one frame, two frames, one frame plus known dither phase).
- **Data:** your recorded holding-phase segments. Use the same splits as the RSS report.
- **Metric:** holding-phase action error relative to the 0.524 mm noise floor.
- **Prediction:** encoder effect < 0.5× the noise floor; second-frame and dither effects > 1×.
- **Falsified if:** any encoder change beats the noise floor by more than 1× with the single-frame input.
- **Analysis:** paired bootstrap over episodes (10,000 resamples), 95% CI.

## P2: the variance-optimal dither is d* = σₑ√u*(c), below σₑ, and grows as c falls

*(Revised 8 Dec 2026. The first version predicted d* = σₑ. A speckle simulation showed that this holds only when noise dominates. See docs/09 §4a.)*

- **Step 1, measure ρ(Δ):** On the vascular phantom, in a tissue-mimicking (non-lumen) region, command pure elevational translations Δ ∈ [−3, 3] mm in 0.1 mm steps under force control at a constant 3 N. Repeat 20 times per step. Correlate speckle patches against the Δ = 0 frame. Fit σₑ by nonlinear least squares, and check whether a Gaussian fits better than a generic even, unimodal curve.
- **Step 1b, measure c:** take 20 repeat frames at Δ = 0, without moving the probe. c is their mean correlation with the reference frame. Run `python3 stage0/analysis.py elevational frames.npz --patch r0 r1 c0 c1`, which returns σₑ, c and d*.
- **Step 2, estimator variance vs d:** For d ∈ {0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5} σₑ, place the probe at random known offsets e ~ U(−0.3σₑ, 0.3σₑ) using robot kinematics as ground truth (±0.03 mm repeatability). Execute ±d, and estimate ê from the correlation difference. 50 trials per d.
- **Step 3, vary c:** repeat Step 2 at a second gain or depth setting that lowers c by at least 0.1.
- **Prediction:**
  - Var(ê) is minimised below σₑ.
  - The minimum lies within [0.5, 1.1] × σₑ√u*(c). The simulation ran 0.67–0.85× the formula.
  - The minimum moves up when c falls.
- **Falsified if:**
  - the minimum is at or above σₑ when c > 0.9, or
  - it does not move up when c falls, with CIs that exclude both.

## P3: a two-sided dither recovers sign(e) at the predicted rate

- **Design:** reuse the P2 offsets, with d = the measured P2 optimum; 200 trials at |e| ∈ {0.05, 0.1, 0.2} σₑ.
- **Prediction:** accuracy = Φ(|g(e)| / √2 ŝ), where ŝ is the measured correlation noise.
- **Falsified if:** measured accuracy is more than 10 points below the prediction at any |e|.
- **Control:** a one-sided measurement only, which should give 50%.

## P4: compressions to identify the vessel scale with KL(Δ*); fewer than a fixed-ramp baseline

- **Sites:** at least 10 vessel sites per phantom, mixing veins and arteries. Identity is known from phantom design.
- **Conditions:** safety margin m ∈ {1, 2, 4, 6} N × method ∈ {SPRT with Δ* (ours), AURA-CVC-style fixed 5→10 N ramp with K-means, Geng-style passive force cue (if reproducible)}.
- **Repeats:** 10 per site × condition, in randomised order.
- **Metrics:** compressions to decision, error rate, peak force, time.
- **Prediction:** the mean compressions for the SPRT lie within [1, 1.5]× of the lower bound (1−2ε)ln((1−ε)/ε)/KL̂(Δ*), using f_v and σ_A fitted in Stage 0, and they increase as m increases. At equal error, the SPRT needs fewer compressions than the fixed ramp.
- **Falsified if:** compressions do not increase with m, or exceed 2× the bound.
- **Caveat:** phantoms have no venous pressure, respiration or posture effects. Results test the structure of Thm. 3, not clinical numbers.

## P5: violation frequency ≤ R(α + C/(ηK)), C = max(α₁, 1−α₁) + η, under the measured delay trace

- **Design:** 3 tasks (surface following, wiping, ultrasound sweep) × 3 policies (GR00T-H, diffusion, scripted adversarial with 4.6% plunges) × delays {0, 50, 100, 200, 400, 800 ms, measured-trace replay} × 8 baselines (B0–B7 in docs/03).
- **Repeats:** 5 seeds per cell. Each trial lasts 60 s (30,000 control steps).
- **Metrics:** violation frequency, p95 and p99 peak force, task success, path deviation, realised miscoverage vs α.
- **Prediction:** the realised violation frequency is ≤ R̂(α + C/(ηK)), using the R̂ measured from recovery events.
- **Falsified if:** the realised frequency exceeds the bound in any cell, with a CI excluding the bound.
- **Safety:** start every new cell at f_max − 2 N, and run the scripted adversarial policy first on the soft phantom.

## Statistics, pre-registration, ethics

- Write the predictions and falsification criteria (this file) into a timestamped commit **before** collecting data. Git history then serves as the pre-registration record.
- Use bootstrap CIs and mixed-effects models with site and seed as random effects. Correct for multiple comparisons across cells (Holm).
- Phantom-only. Any volunteer or patient work needs institutional ethics approval first.

<p align="center"><a href="../README.md">← Back to overview</a></p>
