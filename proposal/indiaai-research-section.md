# IndiaAI proposal: research section (draft v0.1)

> [!IMPORTANT]
> **Before submitting, fill in the scheme-specific parts.** I could not confirm which IndiaAI scheme this is for, or its deadline: the IndiaAI fellowship site was unreachable from my environment on 29 Nov 2026. Everything in `[[double brackets]]` is a placeholder. Check the section headings and word limits against the official call and re-order to match.
>
> **Confidentiality.** This section discloses the core ideas (docs/09). Ask your technology-transfer office whether to file an invention disclosure before you submit.
>
> **No invented numbers.** This draft contains no statistics about India's healthcare system. Where a number would strengthen the case, there is a `[[cite: …]]` marker. Fill each one from a primary source (WHO, ICMR, NHA, or a peer-reviewed paper).

---

## Title

**Safe Active Observability: provably safe, physics-grounded robotic ultrasound for vascular access**

*Short title:* Safe Active Observability for contact-imaging robots

## Abstract (≈200 words)

Ultrasound-guided vascular access, such as central venous catheterisation, needs a skilled operator to keep a vessel in view while applying safe probe pressure. Recent AI systems (vision-language-action models and ultrasound world models) learn to move a probe from images. However, a single ultrasound frame cannot reveal key hidden states: which way the probe drifted out of plane, and whether a vessel is a vein or an artery. We prove this formally. Larger neural networks cannot recover information that is not in the input.

This project develops **Safe Active Observability**, a control-theoretic framework in which the robot *deliberately excites* hidden states (small probe dithers and controlled compressions) while a *certified force shield* keeps contact force within limits. We derive (i) the optimal dither amplitude from speckle physics and the measured image noise, (ii) a lower bound on the number of compressions needed to tell a vein from an artery, which shows that every newton of safety margin costs identification information, and (iii) a delay-aware conformal force shield that makes any learned, chunked policy safe in contact. The theory makes falsifiable numerical predictions, which we test on a UR7e robot with vascular and central-line neck phantoms. The outputs are open algorithms, a public benchmark, and a pathway to affordable, safer robotic ultrasound for Indian hospitals.

## 1. Problem and significance

1. **Clinical need.** Vascular access is one of the most common invasive hospital procedures. Its complications include arterial puncture, multiple needle passes and infection `[[cite: complication rates for landmark vs ultrasound-guided CVC]]`. Ultrasound guidance reduces complications, but it depends on operator skill that is scarce in many district and rural hospitals `[[cite: availability of trained sonographers/anaesthetists in India]]`.
2. **Why current AI is not enough.** State-of-the-art robotic ultrasound learns probe motion from images. Our own measurements (sonata-groot report, RSS 2027 submission) show that changing the vision encoder moves the error by only 0.1–0.4× the noise floor, while adding a second viewpoint moves it by 33.7×. The limit is **observability**, not model size. Prop. 1 proves this.
3. **Why safety must be certified.** A robot pressing on the neck must never exceed safe force, even when the learned policy is wrong or late. Existing safety filters for AI policies handle collisions or energy, not contact force under inference delay (docs/01, Area 1).
4. **National relevance.** `[[Map to the scheme's priority areas, e.g. AI for healthcare, affordable medical devices, Make in India, sovereign AI capability. Use the call's own wording.]]`

## 2. Objectives

| # | Objective | Measurable outcome |
| --- | --- | --- |
| O1 | Prove which states are unobservable from passive ultrasound, and how to make them observable safely | Theorems with full proofs (Props 1–2, Thms 3–4); peer-reviewed paper |
| O2 | Build a certified contact-force shield for any chunked AI policy (VLA, diffusion, RL) | Long-run violation frequency within the predicted bound on hardware (prediction P5) |
| O3 | Build an active vessel-identification and view-recovery controller for vascular access | Fewer compressions than a fixed-ramp baseline at equal error (P4); validated dither law (P2–P3) |
| O4 | Release open-source code and a public loss-of-view benchmark | GitHub release, dataset DOI |

## 3. Methodology

**3.1 Theory (months 1–6).** Formalise the probe–tissue system. Prove encoder invariance (Prop. 1), speckle sign-blindness and the optimal dither (Prop. 2), the safety–information trade-off with a Wald–Wolfowitz lower bound (Thm. 3), and the delay-aware conformal shield (Thm. 4). Monte-Carlo checks are already done (docs/11). They sharpened Thm. 3. They found and corrected errors in Thm. 4. On simulated B-mode speckle, they showed that Prop. 2's optimal dither depends on image noise, so the claim was revised and re-checked.

**3.2 Platform (months 1–4).** A UR7e collaborative arm with its built-in F/T sensor, 500 Hz RTDE interface and ROS 2 driver; a linear ultrasound probe; a vascular phantom and a central-line neck phantom. Stage-0 characterisation covers the force noise floor, drift and latency trace.

**3.3 Project A, certified contact safety (months 4–12).** A 500 Hz admittance loop with a QP shield whose margin is set online by adaptive conformal inference and a staleness term. Evaluated on three tasks × three policies × a delay sweep against seven baselines.

**3.4 Project B, active observability (months 9–20).** A probe-to-vessel belief (offset, tilt, coupling, vessel identity) driven by information-optimal dithers and compressions, run only when the belief needs that information. Compared against AURA-CVC-style fixed-ramp discrimination and learned navigation baselines.

**3.5 Evaluation.** Pre-registered numerical predictions P1–P5, each with an explicit falsification criterion. Repeated trials, confidence intervals and an independent force reference.

## 4. Novelty

Each ingredient exists separately: force barriers, conformal CBFs, delay CBFs, compression-based vessel discrimination and active sensing. After a full-text comparison with the closest work (docs/12), the contributions not found elsewhere are:
1. a proof that learned perception cannot recover passive-unobservable contact-imaging states;
2. an optimal-excitation law derived from ultrasound speckle physics;
3. a lower bound linking the safety margin to identification sample complexity;
4. contact-force conformal safety under inference staleness for chunked AI policies, on hardware.

## 5. Work plan and milestones

| Quarter | Milestone | Deliverable |
| --- | --- | --- |
| Q1 | Theory v1; rig characterised | Technical report; Stage-0 data |
| Q2 | Shield on hardware; Decision 1 (does the calibrated margin beat the fixed one?) | Paper A draft; invention disclosure |
| Q3 | Belief estimator calibrated; Decision 2 | Workshop paper |
| Q4 | Active decision layer; phantom trials | Paper B draft; benchmark release |
| `[[Q5–Q8 if multi-year]]` | Clinical-partner study design; journal versions | IRB protocol; journal submissions |

## 6. Expected outcomes and impact

- **Scientific:** 2–3 peer-reviewed papers (targets: RSS/CoRL/ICRA for A; IPCAI/IJCARS/T-MRB for B), plus open-source code.
- **Technological:** a safety layer that works with any learned robot policy in contact, which also applies to physiotherapy, palpation and assembly.
- **Societal:** `[[link to the scheme's goals: affordable devices, rural reach, skill augmentation]]`. Note that phantom results do not support clinical claims. Clinical translation needs ethics approval and partner hospitals.

## 7. Risks and mitigation

| Risk | Mitigation |
| --- | --- |
| Phantom veins do not collapse realistically | Characterise first; use the vascular phantom for P4 and treat the neck phantom as qualitative |
| Gaussian beam model (A2) fits poorly | Prop. 2's structure holds for any smooth, even, unimodal correlation; fit ρ(Δ) empirically |
| A competing paper appears | Monthly arXiv watch; our claims are the bounds, not the heuristics |
| Latency is worse than expected | The shield's staleness term is designed for this; measure the trace at Stage 0 |

## 8. Ethics and data

Phantom-only in the funded period unless the scheme covers a clinical study. No patient data are collected. The benchmark will contain phantom data only. `[[Add institutional ethics committee details if required by the call.]]`

## 9. Budget outline

`[[Fill per the scheme's heads: fellowship/stipend, consumables (phantoms, gel, probe covers), compute, travel to conferences, publication charges.]]` The UR7e, probe and phantoms are already available, so hardware cost is low.

## 10. Team and facilities

`[[PI / supervisor, institution, lab facilities: UR7e, ultrasound system, phantoms, GPU.]]`

## Key references

All verified and linked in [`library/`](../library/README.md).
- Raina et al., AURA-CVC, arXiv 2507.05979.
- Chen et al., Deep learning robotic guidance for autonomous vascular access, *Nature Machine Intelligence* 2020.
- Jiang, Salcudean, Navab, Robotic Ultrasound Imaging: State-of-the-Art and Future Perspectives, arXiv 2307.05545.
- Ames et al., Control Barrier Functions: Theory and Applications, ECC 2019.
- Gibbs and Candès, Adaptive Conformal Inference Under Distribution Shift, NeurIPS 2021.
- Wang et al., Guarding Force, IEEE RA-L.
- Black, Galliker, Levine, Real-Time Execution of Action Chunking Flow Policies, NeurIPS 2025.
- Hermann and Krener, Nonlinear Controllability and Observability, IEEE TAC 1977.

<p align="center"><a href="../README.md">← Back to overview</a></p>
