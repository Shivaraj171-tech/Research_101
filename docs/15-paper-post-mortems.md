# 15. Post-mortems of the 8 closest competing papers

*8 December 2026. I read each paper's full arXiv HTML text. For each one, I list what it claims, what it actually shows, the assumptions it hides, its flaws, how those flaws could be fixed, and what that means for us. The last part runs the same audit on our own work.*

> 🎬 **Animations and walkthrough scripts** for all 8 papers are in [docs/17](17-walkthrough-scripts.md). Each paper gets a whiteboard storyboard that draws itself: four steps, then the flaw and the fix.

## How to read this

**Evidence labels.**

- **[Checked]** I recomputed or confirmed this myself from numbers printed in the paper.
- **[Extracted]** A full-text extraction pass reported this, and I did not check it line by line. Open the PDF and confirm before you cite it, especially equation-level points such as sign errors. An extraction tool can misread an equation.
- **[Gap]** Something the paper does not report. Absence was confirmed in the visible text. Where a page was truncated, I say so.

**Severity.**

- 🔴 **Fatal** to a headline claim.
- 🟠 **Major:** weakens a claim, or a reviewer would ask for it.
- 🟡 **Minor:** presentation or reproducibility.

**The reviewer protocol used on every paper.** You can reuse it on any paper.

1. What exactly is claimed? List every "we propose / we show / first".
2. What was actually done? Give the system, data, n, and whether it is simulation or hardware.
3. Claim vs evidence: does each claim have a measurement behind it?
4. Hidden assumptions: what must be true for the method or theorem to work, and is it checked?
5. Theory vs experiment: is the quantity guaranteed the same quantity that was measured?
6. Statistics: n, variance, CIs, tests, multiple comparisons.
7. Baselines and ablations: are the strongest alternatives present? Is each component isolated?
8. Leakage and tuning: are splits independent, and was tuning done on the test data?
9. Internal consistency: do the text, tables and abstract agree?
10. What breaks it in our setting: delay, contact, learned chunked policies, the UR7e, ultrasound.

---

## Summary

| # | Paper | Headline claim | Biggest problem | How we use it |
| --- | --- | --- | --- | --- |
| 1 | **AURA-CVC** (Raina et al., arXiv 2507.05979) | First autonomous robotic CVC pipeline; 10/10 placements | 🔴 Vein/artery labelling accuracy is never measured; n = 10 on one phantom | Thm 3 supplies the missing piece: how many compressions, at what force, at what error rate |
| 2 | **Guarding Force** (Wang et al., arXiv 2405.04859) | A force-CBF "safety patch" for any compliant controller | 🔴 The guarantee needs a known bound β on the second derivative of stiffness mismatch; β is never given; no quantitative results | Thm 4 replaces the β bound with online calibration and adds delay |
| 3 | **ACP-CBF** (Zhou, Zhang, Luo, arXiv 2407.03569) | High-probability, distribution-free safety | 🟠 The guarantee is a time-average over H steps, but is sold as high-probability; empirical coverage is never measured | Measure realised miscoverage against α; state frequency guarantees honestly |
| 4 | **MCA-CQR** (Zhou, Zhang, Lyu, Luo, arXiv 2609.23280) | Asymmetric conformal intervals give a less conservative CBF | 🟠 "Less conservative" rests only on min h; simulation only; tuning not separated from test | Use a one-sided upward residual (our A4); report task metrics, not just margins |
| 5 | **Geng et al.** (arXiv 2407.21394) | Force-guided artery–vein segmentation | 🟠 Key frames use argmin/argmax force over the *whole video*, so the method is not causal; no test set; split unclear | Our identification is causal and sequential (SPRT), with a stopping rule |
| 6 | **Dual-Rate Force-Image** (Foster et al., arXiv 2610.05839) | A closed-form orientation-rate cap limits force excursion | 🟠 Force is *estimated* (0.41 N RMS) against a 0.5 N budget; the gain bound was verified only to ±12°, but rotations reach 31.5° | The best-run statistics of the 8; copy its paired ABBA design |
| 7 | **Mirzaeedodangeh et al.** (arXiv 2606.15366) | Robust conformal CBF/CLF under policy-induced shift | 🟠 Between-episode only; the shift constant grows as e^{ΛT} | Our ACI runs within an episode; cite their Example 1 as the reason calibration must adapt |
| 8 | **Neck world model** (Fan et al., arXiv 2607.21918) | An action-conditioned world model guides to goal planes | 🟠 Closed-loop success of 70% / 65% has no trial count or CI visible; no force or safety handling visible | Prop 1 and 2: a world model cannot create information that a single frame lacks |

**Patterns across all 8 (details in the cross-paper section):**

- **No paper has delay in its guarantee.** Only Dual-Rate models a frame delay, and it found no resolvable effect.
- **None of the 5 safety-control papers (2, 3, 4, 6, 7) bounds what happens after a violation.**
- **6 of 8 report no variance or CI** on their headline numbers.

These three gaps are exactly where Thm 4 and our protocol sit.

---

## 1. AURA-CVC: Autonomous Ultrasound-guided Robotic Assistance for Central Venous Catheterization

Raina, Al-Zogbi, Teixeira, Singh, Kapoor, Fleiter, Bell, Pandian, Krieger. arXiv 2507.05979v2 (11 Jan 2026), with no peer-reviewed venue listed. [Read the paper](https://arxiv.org/abs/2507.05979)

**Claims.**

1. "First robotic CVC system … with integrated planning, scanning, and insertion."
2. Scan-region prediction from a single depth image.
3. Automated scanning and vascular reconstruction.
4. Feasibility across "10 diverse clinical scenarios"; 10/10 first-attempt placements.

**What was done.**

- **Hardware:** UR10e, Clarius C3 HD3 *convex* probe, RealSense D415.
- **Phantom:** one CAE Blue Phantom, internal jugular (IJ) only.
- **Trials:** 10 experiments. Exp 1–5 vary phantom orientation; Exp 6–10 add start/end deviations.
- **Vein/artery identification:** force ramps from 5 N to 10 N and back; KMeans (k = 2) on vessel centroids; the cluster with more area change is labelled "vein".

**Claim-vs-evidence audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| Vein and artery identified by compression | Procedure described. **No identification accuracy is reported, and no failure case** [Gap] | 🔴 Unsupported as a measured result. The pipeline worked 10 times, so labelling presumably worked 10 times on one phantom, but that is never isolated |
| 10/10 success | 10 runs, one phantom, success judged by blue fluid and catheter passage [Extracted] | 🟠 0/10 failures gives a one-sided 95% upper bound of **25.9%** on the failure rate (Clopper–Pearson) [Checked]. It is a feasibility result, not a reliability result |
| 2.15 mm combined error | Appears only in the Discussion. It is close to the mean of the vein and artery centreline errors, (3.15 + 1.11)/2 = 2.13 mm [Checked] | 🟡 The derivation is not shown |
| Robot comparable to an expert | Table 4: robot vs expert, n = 5 per block, no test [Extracted] | 🟠 There is no statistical comparison, and the expert is a co-author, so evaluation is not independent [Extracted] |
| "Closed-loop, autonomous" | The centreline and needle tip are marked manually [Extracted; authors list it as a limitation] | 🟠 Overstated |

**Hidden assumptions.**

- **10 N is "clinically safe".** No citation or measurement is given [Extracted].
- **A single 5→10 N ramp is enough to separate the vessels.** Nothing is said about phantom vein pressure, patient variability, or a non-collapsing vein, for example a distended IJ or a Valsalva manoeuvre.
- **Two clusters always exist and are spatially separable.** Overlapping vessels and a third vessel in view are not handled.
- **"More deformation" means vein,** using an uncalibrated threshold.

**Internal-consistency flag [Extracted, verify].** The extraction reported per-experiment expert centreline errors for Exp 1–5 of 0.45, 1.14, 0.72, 0.78 and 0.96 mm. Those average 0.81 mm [Checked arithmetic], but the table's mean row reads 0.63. A second pass could not reproduce the row verbatim. **Open Table 4 and check before you mention this anywhere.**

**How the flaws could be fixed.**

- Report identification accuracy on its own, over many sites and phantoms, with a confusion matrix.
- Sweep peak force and report accuracy against force: that curve is exactly Thm 3's trade-off.
- Repeat each scenario at least 5 times, use an independent rater, and report CIs.

**What it means for us.**

- This is the highest-overlap paper for Thm 3 (see [docs/12](12-novelty-check.md)). They *use* compression and we *quantify* it:
  - how many compressions are needed (the lower bound);
  - at what force (Δ* = f_max − m − f₀);
  - at what error (ε);
  - and how the safety margin m costs information (∂KL/∂m < 0).
- **Use AURA-CVC's fixed ramp as the P4 baseline.** It is a fair, published method.
- **Do not repeat their n.** P4 needs at least 5 sites × 2 phantoms × multiple m values, with CIs.

---

## 2. Guarding Force: Safety-Critical Compliant Control for Robot-Environment Interaction

Wang, Yang, Mao, Liang, Li, Yan. arXiv 2405.04859, with no venue on the arXiv page. [Read the paper](https://arxiv.org/abs/2405.04859)

**Claims.**

1. A CBF "safety patch" that works with most compliant controllers without redesign.
2. An uncertainty estimator with Lyapunov-bounded error "under mild assumptions".
3. Experiments with springs and sponges on a UR3e.

**What was done.**

- **Robot:** UR3e with velocity commands. The F/T sensor model is not specified, and data were logged at 50 Hz.
- **Environments:** a spring, sponges, and the two in series.
- **Force limits:** 3–9 N.
- **Baseline:** admittance control only.

**Claim-vs-evidence audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| Force stays below h_max | Figures only. **No peak-force numbers, no number of trials, no variance** [Extracted] | 🔴 A guarantee paper with no quantitative check |
| Bounded estimator error "under mild assumptions" | Needs ‖δ‖ ≤ β, with β known, where δ contains the *second derivative* of the stiffness mismatch [Extracted] | 🔴 This is not mild. β is never given a value, so σ(t) in the constraint cannot be computed as the theory requires |
| Works with "most" compliant controllers | One admittance controller tested [Extracted] | 🟠 Overgeneralised |
| Dynamics extension (Thms 3–4) | Not tested on hardware [Extracted] | 🟠 |

**Hidden assumptions.**

- Ideal velocity tracking by the UR3e's low-level controller.
- No delay. The ROS 2 link is 50 Hz, with QP solve time and sampling on top.
- Contact detection is never described, although the barrier is defined piecewise by contact state.
- The guarantee is kinematic only, so inertial overshoot is not covered [Extracted].

**Possible maths issues [Extracted, verify in the PDF before citing].**

- Eq. (14) gives the error bound as β²/(2ε), while Eq. (15) gives β²/(2αε − ε²) with no derivation.
- The proof of Thm 1 uses σ ≥ z₂ − δ̇ₑ where the conclusion needs σ ≥ δ̇ₑ − z₂. This is fine if the bound is two-sided, but it is written loosely.
- "Convergence to h_max" is claimed, but forward invariance only gives ≤.

**How the flaws could be fixed.**

- Estimate β from data and report the resulting margin.
- Report peak force, violation count and the number of trials.
- Sweep the prior-stiffness mismatch.
- Add a delay analysis.

**What it means for us.**

- Our Thm 4 replaces "known β" with an online-calibrated r_k (ACI). It adds staleness τ_k and gives recovery and frequency bounds.
- **Honest caveat, our own A4 is a cousin of their β.** We also assume a bound, r̄ on the upward one-step force error. The difference:
  - our bound is on a *measured, one-step* quantity that Stage 0 records directly;
  - our guarantee degrades gracefully: R grows with r̄, rather than the guarantee being lost.
- Say this explicitly in the paper, before a reviewer does.

---

## 3. ACP-CBF: Safety-Critical Control with Uncertainty Quantification using Adaptive Conformal Prediction

Zhou, Zhang, Luo. arXiv 2407.03569. [Read the paper](https://arxiv.org/abs/2407.03569)

**Claims.**

1. ACP-SBC, a probabilistic barrier certificate for unknown noise.
2. A "high-probability", distribution-free safety guarantee.
3. Multi-robot simulations.

**What was done.**

- Simulation only:
  - single-integrator swarms (30 robots, 20 seeds);
  - unicycles in CoppeliaSim.
- Noise is i.i.d. Gaussian, uniform, or a random mix.

**Claim-vs-evidence audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| High-probability safety | The actual result (Prop 2, cited from prior work) is a **time-average over H steps**: (1/H)Σ P(h ≥ 0) ≥ 1 − α − p, with p = (α+δ)/(Hδ) [Extracted] | 🟠 With H = 8 and step size δ, p is large; the abstract overstates the result |
| Distribution-free, handles non-stationarity | All tested noise is i.i.d. or an i.i.d. mixture; no drift and no heavy tails [Extracted] | 🟠 The motivating case is untested |
| Safety achieved | Figures; **the realised violation rate is never compared with α** [Extracted] | 🟠 The one number that would test the theory is missing |
| Thm 1, single-step safety | The step from \|B̂−B\| ≤ E to B − E ≥ 0 relies on an asserted "B ≥ 0 by the CBF" [Extracted, verify] | 🟠 Possible proof gap |

**Hidden assumptions.**

- Known f and g (needed to compute B_k).
- No delay, and no feasibility analysis of the nonlinear MPC.
- No recovery after a violation.
- Robot radius R = 0 in several runs, which removes most of the safety margin under test [Extracted].

**How the flaws could be fixed.**

- Report empirical miscoverage against α and the violation frequency, with CIs.
- Test under drift and heavy-tailed noise.
- Add a fallback for when the problem is infeasible.

**What it means for us.**

- Our P5 measures the realised violation frequency and miscoverage against the bound, cell by cell, with CIs. That directly fills this gap.
- We state the guarantee as a frequency bound in the theorem itself (docs/09, honesty note).

---

## 4. MCA-CQR: Safety-Critical Control under Uncertainty via Adaptive Conformal Quantile Prediction Intervals

Zhou, Zhang, Lyu, Luo. arXiv 2609.23280. [Read the paper](https://arxiv.org/abs/2609.23280)

**Claims.**

1. CQR plus ACP gives adaptive, asymmetric intervals.
2. Plugged into a DT-CBF and MPC, they give high-probability safety and are "less conservative".

**What was done.**

- Simulation only:
  - a single integrator with one obstacle;
  - a planar quadrotor;
  - a 3-D quadrotor.
- 100 seeds for navigation; tracking results are shown as figures only.

**Claim-vs-evidence audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| 100% success vs 0–45% for MPC-CBF | Table I, 100 seeds [Extracted] | ✅ Clear, but MCA (residual ACP) also scores 100%, so CQR's *added* value is not shown by success |
| Less conservative than MCA | Only the worst-case **min h** over 100 runs: 0.006–0.012 vs 0.027–0.032 (mobile) [Extracted] | 🟠 A smaller worst-case margin is not efficiency. No path length, time or control effort is reported |
| Coverage guarantee holds in the adaptive time-lagged setting | CQR coverage is cited from exchangeable-data work; the extension is asserted [Extracted] | 🟠 |
| Proof of Prop 1 | The extraction reports an expectation step that treats the random e_k as its own expectation [Extracted, verify] | 🟠 Check before citing |

**Hidden assumptions and gaps.**

- Additive, state-independent noise.
- The score uses the true next state, which is not available at decision time.
- η, α₀, γ and H are not reported per experiment, and the H/γ sweep runs in the same environment as the test [Extracted].
- No code is released.

**How the flaws could be fixed.**

- Report task-efficiency metrics.
- Keep validation seeds separate for tuning.
- Report the hyperparameters.
- Prove the time-lagged CQR coverage.

**What it means for us.**

- Their asymmetry idea is right for contact. Our A4 is one-sided because over-prediction and lift-off are harmless.
- When we claim "less conservative", measure it in task terms: tracking error, scan coverage, and compressions saved (Thm 3 links margin to information).

---

## 5. Geng et al.: Force Sensing Guided Artery-Vein Segmentation via Sequential Ultrasound Images

Geng, Meng, Chen, Cao, Zhao, Zhao, Liu. arXiv 2407.21394. [Read the paper](https://arxiv.org/abs/2407.21394)

**Claims.**

1. Force data improves artery–vein segmentation.
2. The gain holds across several backbones.
3. "First publicly available" artery–vein dataset with force (Mus-V). It is stated as a future release.

**What was done.**

- Mus-V: 3,114 images from 105 videos, carotid and femoral vessels.
- 2,203 training and 911 validation images. **No test set.**
- Backbones: UNet, Swin-UNet and TransUNet, each with and without force guidance.

**Claim-vs-evidence audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| Force improves segmentation | +1.20 / +2.79 / +1.25 mIoU [Checked against Table 1 as extracted] | 🟠 There are no seeds, variance or tests, so gains of 1–3 points may be within run-to-run noise |
| Real-time robotic relevance | Key frames are **argmin and argmax of force over the whole video** [Extracted from the equations] | 🔴 for online use. The method needs the future, so it is offline |
| Ablation of key-frame selection | The text says removing it costs 1.14 mIoU and 0.039 Dice. The table gives 71.36 → 70.22 (1.14, but that comparison also removes FBW) and a Dice change of 0.8244 → 0.8205 = **0.0039** [Checked] | 🟡 Arithmetic error and a confounded ablation |
| Artery–vein discrimination | Only overall mIoU and Dice; **no per-class IoU** [Gap] | 🟠 The task's main quantity is not reported |

**Hidden assumptions.**

- Deformation scales with force.
- The split is not per subject. Frames from the same video can appear in both training and validation, so leakage is likely [Gap].
- No subject count and no annotator agreement.

**How the flaws could be fixed.**

- Use a subject-level train/val/test split.
- Use a causal key-frame rule (running min and max).
- Report per-class IoU and seeds with CIs.
- Release the data.

**What it means for us.**

- Force here is *passive*: it is whatever was applied. Ours is an *action*, chosen as Δ* under the safety constraint, and identification is a causal sequential test with a stopping rule. That is the clean difference.
- The same group (Hongbin Liu and Mingcong Chen) also wrote paper 8. Keep watching them (docs/12).

---

## 6. Dual-Rate Force-Image Control with Model-Based Orientation Limits for Robotic Ultrasound

Foster, Zhang, Haque, Nguyen. arXiv 2610.05839. [Read the paper](https://arxiv.org/abs/2610.05839)

**Claims.**

1. A closed-form maximum orientation rate that limits modelled force excursion over a horizon.
2. A paired hardware evaluation with ablations.
3. Single-subject popliteal feasibility.

**What was done.**

- Kinova Gen3 with force *estimated from joint torques*. There is no F/T sensor.
- 1 kHz force loop and 30 Hz image loop.
- Gelatin phantom: 7 comparisons, each of 20 interleaved ABBA runs (10 pairs).
- One volunteer, 6 paired runs.

**This is the most rigorous of the 8.** It has paired differences with 95% CIs, ablations that isolate each component, a stated limitations section, and an acknowledgement that no multiple-comparison correction was applied.

**Remaining issues.**

| Issue | Evidence | Severity |
| --- | --- | --- |
| Force estimate error is about the same size as the budget | 0.41 N RMS (static, 40 dwells) against a 0.5 N budget. Inertial terms add an estimated 1.2–2.1 N in motion [Extracted; authors acknowledge] | 🟠 Results are "in estimate space" |
| Prop 1 is used outside its verified range | The gain bound ḡ = 40 N/rad was verified to ±12°, but rotations reach 31.5° [Extracted] | 🟠 |
| No closed-loop stability or safety proof | Prop 1 is an open-loop excursion bound over 100 ms; the hard stop is at 30 N [Extracted] | 🟠 |
| Latency | The scanner's internal delay was never resolved; delay reconstruction showed no resolvable effect [Extracted] | 🟡 Untested at large delays |
| Generalisation | One phantom geometry and one volunteer; failed volunteer setups were excluded [Extracted] | 🟡 Stated |

**What it means for us.**

- **Copy their design:** paired ABBA interleaving, paired-difference CIs, and one ablation per component. Make it the template for P5.
- Their force-estimate problem is the same as our UR7e problem: the built-in sensor is ±3.5 N precision against 3–4 N signals. Our Stage 0 gate (an external F/T sensor if σ_F > 1 N) answers it. Cite their 0.41 N against 0.5 N as the motivation.
- Our Thm 4 adds what they lack: a closed-loop invariance and recovery guarantee, and delay τ_k inside the guarantee.

---

## 7. Mirzaeedodangeh, Shekhtman, Matni, Lindemann: Robust Conformal CBF and CLF Controllers via Iterative Policy Updates

arXiv 2606.15366. [Read the paper](https://arxiv.org/abs/2606.15366)

**Claims.**

1. Conformal CLF/CBF policies induce distribution shift. Their Example 1 shows safety failing.
2. Adversarially robust CP with a shift budget gives guarantees that transfer across episodes, with convergence conditions.

**What was done.**

- Simulation:
  - an inverted pendulum;
  - a 17-obstacle maze (20 episodes, N_eval = 500);
  - a quadcopter (appendix, which was truncated in my read).

**Audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| Guarantees transfer across episodes | Theorem with explicit assumptions (i.i.d. within an episode, Lipschitz on compact Ω, QP regularity) [Extracted] | ✅ Rigorous and well stated |
| Practical margins | β_T contains (e^{ΛT} − 1), so it grows exponentially with the horizon; the authors call it conservative and propose a data estimate [Extracted] | 🟠 Long-horizon contact tasks (60 s = 30,000 steps at 500 Hz) would make it vacuous |
| Robust method reaches target coverage | Maze score coverage: 0.998 robust vs 0.668 calibrate-once vs 0.872 naive (target 0.9) [Extracted] | 🟡 Strongly over-covers. Variance is not visible in the truncated read |

**Gaps.**

- Between episodes only, with no within-episode adaptation.
- No delay and no contact.
- Needs a control-affine QP with a known nominal model, so end-to-end chunked policies are not covered.
- No recovery analysis.

**What it means for us.**

- Their Example 1 is the best citation for *why* the calibration must adapt inside the closed loop.
- Our ACI bound is per-step-adaptive with no exponential horizon constant. The price is that it is a frequency statement. Present the two as complementary: theirs is episodic and probabilistic, ours is online and a long-run frequency bound.

---

## 8. Fan et al.: Action-Conditioned World Model for Goal Plane Guidance in Robotic Neck Ultrasound

Fan, Liu, Yang, Fu, Gao, Xing, Liu, Liu, Chen. arXiv 2607.21918v3. [Read the paper](https://arxiv.org/abs/2607.21918)

**Claims.**

1. A goal-independent, action-conditioned world model, trained without expert-optimal actions.
2. A frozen world model used to refine the policy with RL.
3. Sequential goal-plane guidance on carotid and thyroid scans.

**What was done.**

- 20 people. Carotid: 184 trajectories (147 train / 37 test). Thyroid: 150 trajectories (120 / 30).
- Latent diffusion transformer world model; actor-critic refinement.

**Audit.**

| Claim | Evidence | Verdict |
| --- | --- | --- |
| Closed-loop guidance works | 70.0% carotid and 65.0% thyroid success. **Trial count, CI and success criterion were not visible** [Gap; parts of the page were truncated] | 🟠 Check the PDF; if they are absent, this is the main weakness |
| World model predicts action effects | Carotid identification accuracy by horizon: 30.0% (0.5 s), 52.8% (1 s), 60.0% (5 s), 70.0% (10 s), 91.7% (20 s) [Extracted] | 🟠 **Short-horizon prediction is weakest**, which is where control acts. The rater count and blinding are not given |
| Split by subject | The text says "by individual", but counts are given per trajectory [Extracted] | 🟡 Ambiguous |
| STOP threshold | "Calibrated from held-out examples", source unspecified [Extracted] | 🟡 Possible leakage |
| Safety | No contact-force control or safety handling visible [Gap] | 🟠 For a neck task |

**What it means for us.**

- Prop 1 and 2 predict their short-horizon weakness. From one frame, out-of-plane motion is sign-blind and locally unobservable at rest. A world model conditioned on a frame cannot recover information the frame lacks; only motion (a dither) or history can supply it.
- This is a testable, physics-based explanation of their Table II trend. Use it in the RSS/PhD framing.
- None of their pipeline has a force shield. Thm 4 is the natural safety layer for any such policy.

---

## Cross-paper patterns

| Pattern | Papers | What we do instead |
| --- | --- | --- |
| **Delay absent from the guarantee** | 1, 2, 3, 4, 5, 7, 8. Paper 6 models a frame delay but found no resolvable effect | τ_k and the L·T staleness term are inside Thm 4; P5 replays the measured delay trace (median 93.9 ms, max 812 ms) |
| **No bound after a violation** | 2, 3, 4, 7 (6 has only a 30 N hard stop) | Thm 4(iii): depth ≤ r̄, recovery within ⌈r̄/δ⌉ steps |
| **Guarantee and experiment measure different things** | 2 (no numbers), 3 (coverage never measured), 4 (min h only) | P5 measures exactly the bounded quantity: violation frequency against R(α + C/(ηK)) |
| **No variance or CI on headline numbers** | 1, 2, 3, 4, 5, 8 | Pre-registered predictions with bootstrap CIs (docs/13) |
| **n too small for the claim** | 1 (n = 10), 6 (1 volunteer), 8 (trial count not visible) | Sample sizes are set in docs/13; revisit after Stage 0 |
| **Simulation only for the conformal-safety family** | 3, 4, 7 | Hardware on the UR7e with contact |
| **Force sensing weaker than the force budget** | 6 (0.41 N vs 0.5 N); our own UR7e (±3.5 N vs 3–4 N) | Stage 0 gate for an external F/T sensor |
| **"First" claims not checked** | 1, 5 | Monthly arXiv watch; novelty check (docs/12) |
| **Non-causal or offline methods sold for robotics** | 5 | Causal SPRT with a stopping rule |

---

## Self-audit: running the same protocol on our own work

A reviewer will do this to us, so we do it first.

| Our claim | Weak point a reviewer will find | Status / fix |
| --- | --- | --- |
| Thm 4 guarantee | A4 assumes a bound r̄, the same kind of assumption we criticise in Guarding Force | Say so. Report r̄'s empirical distribution from Stage 0. If it is heavy-tailed, restate with a high-probability r̄ |
| Thm 4 "high safety" | It is a long-run **frequency** bound, not a per-step probability (the same issue as paper 3) | Already stated in the theorem. Keep it in the abstract too |
| Prop 2 optimal dither | The closed form overestimates the simulated optimum by 1.2–1.5× (docs/11) | Present it as a seed for the P2 sweep. Derive the Rayleigh-envelope version |
| Thm 3 vs AURA-CVC | "They already do compression" | Our contribution is the sample-complexity bound and the margin–information coupling, not the heuristic. P4 uses their ramp as the baseline |
| All P-tests | Phantom only; one robot | State it. Use paired designs (copy paper 6) and CIs. No clinical claims |
| Simulations | All theory checks are our own simulations | Hardware P2–P5 are the real tests; the simulations are only sanity checks |

---

## Before citing any flaw publicly

Items tagged **[Extracted, verify]** are equation-level or table-level points that I could not confirm verbatim:

- AURA-CVC Table 4;
- Guarding Force Eqs. (14)–(15) and the proof of Thm 1;
- ACP-CBF Thm 1;
- MCA-CQR Prop 1.

Open each PDF at the cited equation before you put the point in a paper or a review. Arithmetic marked **[Checked]** was recomputed here from the printed numbers.

<p align="center"><a href="../README.md">← Back to overview</a></p>
