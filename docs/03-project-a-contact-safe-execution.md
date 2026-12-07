# 03. Project A: Contact-safe execution of chunked generative policies

CONFIDENTIAL. This document contains unfiled research ideas. Do not post it publicly or preprint it until you have consulted your technology-transfer office.

Tags: **[V]** verified source · **[R]** recalled · **[I]** inference or proposal · **[?]** uncertain.

## 1. One-sentence claim (target, not yet shown)

For any action-chunk policy, a chunk-to-control interface can keep contact force below a limit with probability at least 1−δ, under unknown surface stiffness and inference delays up to Δ_max. It can do this while staying closer to the policy's intended path than stop-based filters do [I].

## 2. Why now (gaps addressed)

See `01-gap-analysis.md`, items 1.1 to 1.8. In brief:

- Safety filters for generative policies constrain obstacles, joint positions or energy. They do not bound force.
- Passivity does not bound force.
- Latency methods (RTC, BID) make no safety claims.
- Conformal guarantees are rarely checked under closed-loop shift.

Our own rig shows the failure concretely [V, sonata-groot report]:

- 4.6% of chunks command 20–30 mm along the contact axis while the probe is stationary.
- Median inference is 93.9 ms and the maximum 812 ms, against a 55.6 ms step.

## 3. Scope boundary with the sonata-groot RSS paper

| sonata-groot (yours, submitted to RSS) | Project A (new) |
| --- | --- |
| Diagnoses what a VLA perceives, and why open-loop metrics reward momentum | Gives an execution layer with a theorem and closed-loop hardware evidence |
| Suggests that force "may belong in an outer impedance controller" (Chapter 14) | Builds that controller and proves its force property |
| GR00T-H only | Policy-agnostic: VLA, diffusion policy, RL policy |

Keep the RSS text phrased as a suggestion so that Project A is not anticipated by your own paper [I].

## 4. Formulation

### 4.1 Setting

- The policy π emits chunks a_{k:k+H} at times t_k. They arrive after a random delay Δ_k ≤ Δ_max.
- The robot runs a 500 Hz loop. 500 Hz is the RTDE ceiling on e-Series [V, [RTDE guide](https://docs.universal-robots.com/tutorials/communication-protocol-tutorials/rtde-guide.html)].
- The task frame has a contact normal n (estimated online) and a tangent plane T.

### 4.2 Decomposition (the interface)

- **Tangential.** The chunk is converted into a time-parameterized intended path p_T(s) in the tangent plane. Execution follows the path, with speed scaled by the shield. This keeps path consistency, as in PACS [V](https://arxiv.org/pdf/2511.06385).
- **Normal.** The chunk's normal component is never executed as a position. It is mapped to a force reference:

```
f_ref = clip( f_d + κ·(n·Δp_chunk), 0, f_max_policy )
```

  - f_d is the nominal contact force.
  - κ converts the policy's intended press or lift into force.
  - A lift-off intent becomes a ramp of f_ref to zero, followed by a capped-speed withdrawal [I].

### 4.3 Base admittance law (normal axis)

```
m_d·z̈_c + d_d·ż_c = (f_ref − f̃_n) + u_shield
```

f̃_n is the filtered measured force. The tangential axes use stiff Cartesian tracking of p_T.

### 4.4 Contact model and uncertainty

```
f_n = k_e·(z_s − z)_+ + ν,   k_e ∈ [k_min, k_max],   ν ~ noise with std σ_F
```

- Recursive least squares estimates k̂_e and ẑ_s.
- A contact-mode belief P(mode | history) covers {free, partial, coupled}.
- σ_F is measured in Stage 0. The datasheet gives precision ±3.5 N and accuracy ±4.0 N [V](https://www.universal-robots.com/manuals/latest/en/datasheets/ur7e/).

### 4.5 Force-invariance shield

Barrier:

```
h(x) = f_max − f̂_n(x)
```

Condition, enforced by a QP at 500 Hz:

```
ḣ + α·h ≥ β·σ̂_t + L·Δ̂_t
```

- σ̂_t is the calibrated prediction uncertainty of f̂_n, from a conformal quantile.
- Δ̂_t is the age of the newest executed chunk.
- L bounds how fast force can change while executing stale commands.

The delay term makes the margin grow as the command goes stale. This is the new element relative to OA-CBF and CP-NCBF, which are not contact-specific and not delay-aware [I].

An energy tank runs in parallel for passivity, as in PaCo-VLA [V](https://arxiv.org/html/2606.00515). We report both properties separately.

### 4.6 Target theorem (to be proved; sketch only)

Assume:

1. The force residual f_n − f̂_n is bounded by β·σ̂_t with probability ≥ 1−δ_1 per step. For this to hold under shift, use an online or adaptive conformal method [R: verify the specific method].
2. Force changes at rate at most L per unit stale time.
3. The QP is feasible, which is guaranteed because "retract" is always feasible.

Then, over a horizon of N steps, P(h ≥ 0 throughout) ≥ 1 − N·δ_1. A union bound is the simple version; a tighter martingale argument may exist [I].

The proof needs care with sampled-data effects at 2 ms and with RTDE packet skipping (the RTDE guide says the controller may skip output packages under load [V]).

### 4.7 Delay-aware chunk switching

- Asynchronous RTC-style execution [V](https://arxiv.org/abs/2506.07339v2).
- When a chunk's age exceeds Δ_hold, the normal axis decays f_ref toward f_d and tangential speed decays to zero.
- The shield stays active across chunk boundaries.

## 5. What is learned and what is not

- **Learned.** The policy (any). Optionally, a small force-residual predictor.
- **Deterministic.** The decomposition, the admittance law, the shield, the RLS estimator, the energy tank and the watchdog.

## 6. Experiments

### 6.1 Tasks (at least two outside ultrasound, so it is not an application paper)

1. Surface following with constant-force targets on three stiffnesses, including a step edge.
2. Wiping or polishing along a curved surface.
3. Robotic ultrasound sweep on the vascular phantom.

### 6.2 Policies under test

1. Your GR00T-H rig policy.
2. A diffusion policy trained on the same tasks.
3. A scripted "adversarial" policy that injects contact-axis plunges at the measured rate (4.6% of chunks).

### 6.3 Delay sweep

- 0, 50, 100, 200, 400 and 800 ms.
- Also replay of the measured latency trace, which has a median of 93.9 ms and a maximum of 812 ms [V, PDF].

### 6.4 Baselines (re-implement where code is unavailable)

- B0: raw policy, position execution.
- B1: UR `force_mode` on the normal axis.
- B2: energy tank only (PaCo-VLA-style passivity).
- B3: path-consistent slow or stop (PACS-style), with an energy limit.
- B4: CBF force filter with a fixed worst-case margin.
- B5: RTC execution, no shield.
- B6: proposed method without the delay term.
- B7: proposed method without calibration (raw ensemble variance).

### 6.5 Primary endpoints

- Force-violation rate (fraction of time, and events per minute).
- Peak force (95th and 99th percentile).
- Task success.
- Tangential path deviation from the intended path.
- Throughput (task time).
- Realized versus target δ under shift.

### 6.6 Statistics

- Mixed-effects models with task, surface and session as random effects.
- Exact binomial intervals for violation rates.
- Enough trials to bound violation rates: roughly 300 violation-free trials to claim below 1% at 95% confidence [R: rule of three].
- Seed replicates for every learned component.

## 7. What would sink it, and the fallback

- If the delay term adds nothing over B4 on hardware, the contribution reduces to "calibrated force CBF for chunked policies". That is still publishable with the theorem and the comparisons [I].
- If the built-in F/T noise makes a 1−δ claim meaningless, add an external sensor through RTDE `external_force_torque` [V].

## 8. Venues

Targets: CoRL 2027 [?: dates not verified], ICRA 2028, or RA-L. Aim for RSS 2028 if the theorem is tight and the hardware results are strong.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
