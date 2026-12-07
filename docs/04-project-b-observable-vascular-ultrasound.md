# 04. Project B: Observable-by-design closed-loop vascular ultrasound

CONFIDENTIAL. This document contains unfiled research ideas.

Tags: **[V]** verified · **[R]** recalled · **[I]** inference or proposal · **[?]** uncertain.

## 1. One-sentence claim (target, not yet shown)

A robot that keeps a calibrated belief over the probe-to-vessel state can hold a clinically defined vascular view, and reacquire it after induced loss, more often and faster than the strongest 2025–2026 systems' approaches on the same phantoms [I]. That state includes in-plane position, out-of-plane offset, tilt, contact quality and vein-versus-artery identity.

## 2. Gaps addressed

See `01-gap-analysis.md`:

- 3.2: recovery is retries or heuristics.
- 3.3: servoing is translation-only and fragile to rotation.
- 3.4: a single frame cannot observe velocity or out-of-plane motion.
- 3.6: compression is under-used.
- 3.9: information-seeking has not reached hardware.
- 5.1: there is no shared closed-loop benchmark.

## 3. Scope boundary with the sonata-groot RSS paper

- Your paper uses a learned VLA and proposes image history as its next experiment.
- Project B uses a model-based estimator and a deterministic decision layer. It uses no VLA in the main system.
- If you later add a learned policy, it becomes the "policy under test" inside Project A's shield. It is not Project B's contribution [I].

## 4. State and belief

Probe-to-vessel state:

```
v = (u, d, e, θ_roll, θ_pitch, c, a, ρ)
```

| Symbol | Meaning |
| --- | --- |
| u | Lateral offset in the image |
| d | Depth |
| e | Out-of-plane (elevational) offset |
| θ_roll, θ_pitch | Probe tilt relative to the vessel axis |
| c | Coupling quality |
| a | Lumen cross-sectional area |
| ρ | Vein-versus-artery log-odds |

Measurements fused by an error-state Kalman filter (or a particle filter if the belief becomes multimodal):

1. Robot kinematics and calibrated TCP: the motion prior.
2. In-plane speckle tracking between frames.
3. Elevational speckle decorrelation for e [R: classical technique, see the sensorless freehand 3D ultrasound literature; verify the citations].
4. Vessel segmentation: center, area and contour.
5. Force: contact and coupling.
6. Image confidence near the vessel: coupling.

Calibration requirement: the predicted covariance must match the empirical error against ground truth. Ground truth comes from the phantom geometry plus robot kinematics. We report calibration curves; without them, "belief" is just a number [I].

## 5. Decision layer (deterministic)

- **Modes:** {search, servo, hold, info-seek, recover, escalate-to-human}.
- **Transitions:** belief statistics, for example p_visible < τ, tr(Σ) > τ_Σ, or coupling below c_min.
- **Servo:** image-based control of (u, d) plus tilt control of (θ_roll, θ_pitch) to keep the lumen in plane, with force from Project A's shield.
- **Information-seeking:** from a bounded set of micro-motions, pick the one that maximizes expected entropy reduction minus cost, subject to the shield. The set is:
    - ±2 mm lateral
    - ±3° tilt
    - ±1 N compression
- **Compression probe:** a deliberate ±1 to 2 N press, to update ρ from the area response. Veins collapse more than arteries under probe pressure [V: Manicka et al., arXiv 2611.12818]. Verify that your neck phantom reproduces this [?].
- **Recovery:** choose among primitives by context-conditioned Thompson sampling, with a no-repeat rule. The primitives are:
    - re-tilt
    - lateral sweep
    - lift-and-recontact
    - return to last good pose
- **Verification:** after each action, accept it only if the belief meets target thresholds within a settling window. Otherwise log a failure, which feeds the memory.

## 6. Experiments

### 6.1 Loss-of-view benchmark (to be released)

Induced events:

- lift-off of 2, 5 and 10 mm
- tilt step of 10°, 20° and 30°
- lateral step of 5, 10 and 20 mm
- coupling loss (gel removed)
- force step

Each event is repeated across randomized start poses on both phantoms.

### 6.2 Baselines

- BB1: fixed-force raster or spiral search.
- BB2: confidence-map servoing with fixed force (Chatelain and Jiang 2020 style).
- BB3: translation-only goal-image servoing (re-implementation in the style of Qian et al., [arXiv 2511.00983](https://arxiv.org/html/2511.00983v1)).
- BB4: heuristic recovery with a fixed retry count (EmbodiedUS-FS fast-brain style, [arXiv 2606.22319](https://arxiv.org/html/2606.22319)).
- Proposed method, plus ablations: without information-seeking, without memory, without compression probe, without elevational estimate, and without calibration.

### 6.3 Endpoints

- Vessel-visible time fraction.
- Centring error.
- Out-of-plane estimation error against ground truth.
- Reacquisition success within the time budget.
- Time to reacquire (survival analysis).
- Repeated failed actions.
- Force violations.
- Vein-versus-artery identification accuracy.
- Clinician ratings of recorded views, blinded.

### 6.4 Head-to-head claims we can and cannot make

| Prior work | What we can claim to beat | What we cannot claim |
| --- | --- | --- |
| Qian et al. 2025 [V] | View maintenance under tilt offsets of 15–30°, where their method is unstable at 20° and fails at 25° | Their 62 Hz rate or high-speed tracking, unless we measure it |
| EmbodiedUS-FS [V] | Reacquisition under a shared, published protocol (theirs reports 79% under their own perturbations) | Language-level planning |
| UltraBot, Nat. Commun. 2025 [V] | Runtime recovery capability | Population-level human performance (they tested 41 unseen volunteers) |
| AURA-CVC [V] | View stability during a simulated procedure | Needle placement (we do not attempt it) |

## 7. Translation pathway

Same gates as Part VI.9 of the main report. The first human step, if approved, is non-invasive scanning of healthy volunteers under supervision.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
