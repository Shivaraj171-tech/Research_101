# 16. Post-mortems of the other must-read papers

*8 December 2026.* These are the 25 research papers from the must-read list that are not in [docs/15](15-paper-post-mortems.md), plus short cards for 10 surveys and news items. Each audit uses the same reviewer protocol as docs/15. Each paper has a whiteboard animation and a walkthrough script in [docs/17](17-walkthrough-scripts.md).

**How to read the tags.**

- **[Checked]**: I recomputed it from the paper's printed numbers.
- **[Extracted, verify]**: a full-text extraction pass reported it. Confirm it in the PDF before you cite it.
- **[Gap]**: not reported in the text that could be read. Several pages were truncated, and the entry says so where it matters.

**Severity.** 🔴 fatal to a headline claim · 🟠 major · 🟡 minor.

## Summary

| Paper | Biggest problem | Why it matters to us |
| --- | --- | --- |
| [Tractable compositions of discrete-time CBFs](#dt-cbf-compositions) | 🟠 Feasibility of the safe input set uses sup over U; attainment needs U compact, and the QP claim needs U convex; neither is stated in the visible text | Cite it for the discrete-time CBF form h(k+1) ≥ (1−γ)h(k) that Thm 4 uses; our feasibility condition is exact and our input box is stated. |
| [Contact-aware safety in soft robots with high-order CBFs](#soft-robot-contact-cbf) | 🔴 b = h² − r² is non-negative for h ≤ −r, so deeply penetrated states are certified as safe | Shows force-limit CBFs are active in soft robotics; none of it handles delay or measured-force uncertainty, which Thm 4 does. |
| [Conformal predictive safety filter for RL](#conformal-predictive-safety-filter) | 🟠 Assumption that the robot does not change the agents' distribution is broken by reactive agents; the guarantee is idealised (the authors say approximate optimisation voids exact coverage) | Same family as Thm 4, but for collision avoidance with an i.i.d. assumption; our ACI is online and assumption-free on the data sequence. |
| [Safe decentralised multi-agent control with conformal decision policies](#conformal-decision-policies) | 🟠 The guarantee is on average loss, not collisions (stated by the authors); the bounds E_v, E_d, M_h are never estimated | Closest in spirit to our ACI use; our bound links miscoverage to barrier violation through R. |
| [Safe probabilistic planning for HRI with conformal risk control](#conformal-risk-control-hri) | 🔴 Per-step guarantee at α = 0.01, but realised safety violations are 53.2% (multi-agent) and 15.0% (single-agent) | A clear example of a guarantee that the experiment contradicts; P5's falsification criterion exists to avoid exactly this. |
| [SPARC: prediction-based safe control with coupled agents](#sparc) | 🟠 Problem asks for safety for all t′ > t; the proof covers t + 1 only | Another one-step guarantee; our recovery bound (Thm 4 iii) covers what happens after a miss. |
| [Time-aware motion planning with conformal prediction](#time-aware-cp-planning) | 🔴 Thm 1's union bound 1 − Σ(1 − c_t) is vacuous for long horizons: k = 50, c = 0.95 gives −1.5 | Shows why we chose a long-run frequency bound rather than a per-horizon union bound. |
| [VIDP: variable impedance diffusion policy](#vidp) | 🟠 20 rollouts per cell: 70% (14/20) has Wilson 95% CI 48–85% and 40% (8/20) has 22–61%; no significance tests | A chunked generative policy that sets stiffness but has no force guarantee: exactly the policy class Thm 4 wraps. |
| [Passive variable impedance control for ultrasound](#passive-vic-ultrasound) | 🟠 Baseline CS run with kp = 0.05, kd = 0.0005 vs kp = 0.3, kd = 0.01 for the others | Closest ultrasound force-control setup to ours (UR, F/T sensor); P5 can use VS-CF as an additional baseline. |
| [PPT: contact-safe RL with ProMPs and energy tanks](#ppt-contact-safe-rl) | 🟠 Tank said to 'reliably enforce' the power budget, but overload occurs 2.3–3.1% of the time | Energy tanks are an alternative to our force CBF; cite as related, and note we bound force, not energy. |
| [FR-VLA: implicit force reasoning VLA](#fr-vla) | 🟠 No safety analysis or force limits for contact-rich tasks | Uses UR F/T sensing, like our rig; demonstrates that contact-rich VLAs lack a safety layer. |
| [Route-guided CBF-QP repair for VLAs](#route-guided-cbf-repair) | 🟠 Average SafeSuccess 47.19 → 49.69 with unreported totals and no variance | Closest 'CBF under a VLA' work; it is kinematic only, so our force-shield claim stays distinct. |
| [LIBERO-PRO: robust evaluation of VLAs](#libero-pro) | 🟠 Memorisation inferred from behaviour alone | Supports Area 7 issue 5 of the sonata-groot report: held-out rig episodes alone overstate performance. |
| [LIBERO-Plus: robustness analysis of VLAs](#libero-plus) | 🟠 Language and compositional claims generalised from one model (OpenVLA-OFT) | Evidence for the RSS paper's open language question (Area 7, issues 8 and 13). |
| [R3M: universal visual representation for manipulation](#r3m) | 🟠 Best online evaluation score used for model selection (optimistic) | The canonical 'better encoder' paper; Prop 1 states when a better encoder cannot help. |
| [USF-MAE: ultrasound foundation model](#usf-mae) | 🔴 Downstream datasets appear in the pretraining table: possible leakage | Candidate encoder for P1 only after an overlap check. |
| [Deviations from Rayleigh statistics in ultrasonic speckle](#rayleigh-deviations) | 🟡 1-D ideal pulses, no diffraction, first-order statistics only | Directly relevant to Prop 2's revised noise model and the open task in docs/11 (Rayleigh-envelope correlation variance). |
| [DefCor-Net: physics-aware deformation correction](#defcor-net) | 🟠 Ground truth is RAFT optical flow, not an independent measurement | Force-dependent deformation model; compare with our A_v(f) = A∞ + (A₀ − A∞)e^{−f/f_v}. |
| [Reslicing ultrasound for augmentation and vessel reconstruction](#resus) | 🟠 Table II n values sum to 8,678 vs 14,207 stated | Leave-one-subject-out is the right split; copy it for any learned component. |
| [Precise repositioning of robotic ultrasound](#precise-repositioning) | 🟠 Dice stop-threshold 0.95 exceeds the mean segmentation Dice 0.94; false stops untested | Loss-of-view handling for Project B; cite for motion compensation. |
| [RUSOpt: probe normalisation with Bayesian optimisation](#rusopt) | 🟠 Geometric phantoms and simulated meshes only | Same group as AURA-CVC; useful for probe alignment. |
| [Shadow-aware dual-agent RL for spinal sonography](#spinal-dual-agent) | 🟠 Evaluation in reconstructed volumes, not closed-loop on subjects | Offline replay inflates results; our P-tests run closed loop on the rig. |
| [Ultrasound-guided robotic navigation with deep RL](#hase-drl-navigation) | 🟠 Navigation is replay in a grid, no closed-loop robot run | Early RL-for-ultrasound reference; shows the replay-vs-closed-loop gap. |
| [Auto-RUSS: reproducibility of robotic thyroid scanning](#auto-russ-thyroid) | 🟠 No ICC, CIs or agreement statistic despite the title | Neck-scanning force level (2.0 N) for our central-line phantom work. |
| [Ultrasound quality metrics from a foundation model](#us-quality-fm) | 🟠 Evaluation uses the same backbone as the training loss (circular) | Candidate coupling-quality signal for the belief layer, after independent validation. |

## Patterns in this batch

- **The guarantee is contradicted, or never tested, by the experiment.** Conformal risk control in HRI claims 99% safety but measures 53% violations. In time-aware CP planning, the horizon bound goes negative. The conformal predictive safety filter never verifies the closed-loop distribution its calibration assumes.
- **Success rates come from about 20 rollouts and no CI.** This covers VIDP, FR-VLA and Route-Guided repair. At n = 20, a 70% vs 40% difference has overlapping 95% CIs [Checked].
- **Evaluation leaks or is circular.** USF-MAE's pretraining list includes its test sets. The quality-metric paper evaluates with the backbone it trained against. DefCor-Net uses an optical-flow estimate as its ground truth.
- **Offline replay is reported as navigation.** Both spinal RL papers navigate recorded volumes, not a closed loop on a robot.
- **Contact-rich VLAs have no force-safety layer.** FR-VLA, VIDP and Route-Guided repair all lack one. This is the policy class Thm 4 is built for.

---

<a id="dt-cbf-compositions"></a>
## Tractable compositions of discrete-time CBFs

*Cavorsi, Khajenejad, Niu, Shen, Yong, arXiv 2004.01858 (2020)* · [paper](https://arxiv.org/abs/2004.01858) · animation and script: [docs/17](17-walkthrough-scripts.md#dt-cbf-compositions)

**What they did.** They define a discrete-time barrier condition and prove it is necessary and sufficient for controlled invariance. For systems where part of the state does not depend on the input, a 'partially control-affine' barrier makes the constraint affine in the control, so a QP can solve it. Logical compositions of safe sets are encoded as mixed-integer constraints. The method is demonstrated in simulation on lane keeping and obstacle avoidance.

**Claims.**

- The discrete-time CBF condition is necessary and sufficient for invariance (Thm 1)
- Its safe input set contains those of earlier definitions (Prop 1)
- Mixed-integer encodings of logical compositions are tractable

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Feasibility of the safe input set uses sup over U; attainment needs U compact, and the QP claim needs U convex; neither is stated in the visible text | [Extracted, verify] |
| 🟡 | 'Least restrictive' and 'tractable' are asserted without proof or run-time measurements in the visible text | [Extracted, verify] |
| 🟡 | The experiments section was truncated in our read; trial counts and results could not be checked | [Gap] |

**How to fix it.** State U compact and convex; Report solve times and big-M sizes for the mixed-integer encodings.

**What it means for us.** Cite it for the discrete-time CBF form h(k+1) ≥ (1−γ)h(k) that Thm 4 uses; our feasibility condition is exact and our input box is stated.

---

<a id="soft-robot-contact-cbf"></a>
## Contact-aware safety in soft robots with high-order CBFs

*Wong, Stölzle, Xiao, Della Santina, Rus, Zardini, arXiv 2505.03841 (2025)* · [paper](https://arxiv.org/abs/2505.03841) · animation and script: [docs/17](17-walkthrough-scripts.md#soft-robot-contact-cbf)

**What they did.** A piecewise-constant-strain soft robot can touch obstacles anywhere along its body, not only at the tip. They smooth the separating-axis test with log-sum-exp so it is differentiable and conservative, giving a barrier on clearance. High-order CBF constraints bound contact force from ISO/TS 15066 limits while CLFs pull towards the goal, in one QP. Demonstrated in planar simulation only; the smoothed test runs faster than the earlier smooth version at most sizes.

**Claims.**

- Whole-body contact-force bounds via HOCBF + HOCLF
- A smooth, conservative separating-axis surrogate (DCSAT)
- DCSAT is 1.5–3× faster than the smooth SAT

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🔴 | b = h² − r² is non-negative for h ≤ −r, so deeply penetrated states are certified as safe | [Extracted, verify] |
| 🟠 | A figure reports the containment HOCBF 'temporarily violated', contradicting forward invariance | [Extracted, verify] |
| 🟠 | Simulation only, plots min–max normalised: no absolute forces, trial counts, seeds or variance | [Extracted, verify] |
| 🟡 | Table I: plain SAT is faster than DCSAT at N = 8 and 16 (0.007 vs 0.023 ms) | [Extracted, verify] |

**How to fix it.** Use a signed barrier (h − r); Report absolute forces, solve times, trial counts; Hardware test.

**What it means for us.** Shows force-limit CBFs are active in soft robotics; none of it handles delay or measured-force uncertainty, which Thm 4 does.

---

<a id="conformal-predictive-safety-filter"></a>
## Conformal predictive safety filter for RL

*Strawn, Ayanian, Lindemann, arXiv 2306.02551 (2023)* · [paper](https://arxiv.org/abs/2306.02551) · animation and script: [docs/17](17-walkthrough-scripts.md#conformal-predictive-safety-filter)

**What they did.** A frozen RL navigation policy (GA3C) moves among simulated agents in Collision Avoidance Gym at 10 Hz. A two-layer LSTM predicts each agent's trajectory 7 steps ahead. Calibration on 1,000 trajectories gives per-step radii with an overall miss probability of delta = 0.01. A small network adjusts the RL action to stay at least radius plus 0.5 m from predicted agents; 1,000 test runs per crowd size.

**Claims.**

- Collisions cut by about 80% vs GA3C
- Failures cut by 67% vs ORCA
- 18% shorter paths than a Gaussian filter

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Assumption that the robot does not change the agents' distribution is broken by reactive agents; the guarantee is idealised (the authors say approximate optimisation voids exact coverage) | [Extracted, verify] |
| 🟠 | Failures vs ORCA: 27 → 15 is a 44% cut, not the 67% claimed | [Checked] |
| 🟡 | 'Shorter paths' is time-to-goal (10.05 → 8.278 s, −17.6%); path length is never reported | [Checked] |
| 🟡 | Single training run, no seeds, no variance or test; T = 80 steps at 10 Hz is 8 s, but the text says about 88 s | [Extracted, verify] |

**How to fix it.** Weighted or adaptive conformal prediction for closed-loop shift; Seeds and CIs; Correct the 67% figure.

**What it means for us.** Same family as Thm 4, but for collision avoidance with an i.i.d. assumption; our ACI is online and assumption-free on the data sequence.

---

<a id="conformal-decision-policies"></a>
## Safe decentralised multi-agent control with conformal decision policies

*Huriot, Sibai, arXiv 2409.18862 (2024)* · [paper](https://arxiv.org/abs/2409.18862) · animation and script: [docs/17](17-walkthrough-scripts.md#conformal-decision-policies)

**What they did.** A double-integrator robot crosses scenes from the Stanford Drone Dataset, with pedestrians predicted by a black-box model. Each period, lambda moves by eta times (target loss minus observed loss), like adaptive conformal inference. Lambda enters each robot–pedestrian barrier constraint, making the robot more cautious when predictions miss. With target −0.4 there are no collisions, against 14 without learning, but goal time rises from 13.9 to 19.2 s.

**Claims.**

- Conformal CBF constraint with online lambda
- Average loss bounded by ε + o(1)
- Fewer collisions on SDD scenes

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | The guarantee is on average loss, not collisions (stated by the authors); the bounds E_v, E_d, M_h are never estimated | [Extracted, verify] |
| 🟠 | One run per setting; no variance | [Extracted, verify] |
| 🟡 | The Table I caption uses η = 100, while the text says feasibility held only for η ≤ 1; the text says 12 collisions where the table shows 13 | [Extracted, verify] |
| 🟡 | The QP outputs velocity targets, not the accelerations the analysis assumes | [Extracted, verify] |

**How to fix it.** Bound violations directly; Repeat with seeds; Estimate the constants used in Thm 2.

**What it means for us.** Closest in spirit to our ACI use; our bound links miscoverage to barrier violation through R.

---

<a id="conformal-risk-control-hri"></a>
## Safe probabilistic planning for HRI with conformal risk control

*Gonzales, Mizuta, Leung, Ratliff, arXiv 2603.10392 (2026)* · [paper](https://arxiv.org/abs/2603.10392) · animation and script: [docs/17](17-walkthrough-scripts.md#conformal-risk-control-hri)

**What they did.** A unicycle robot navigates around humans generated by a diffusion model, with unknown human policy. Non-exchangeable conformal risk control sizes a margin on the barrier prediction error. A two-layer LSTM predicts the margin at each step instead of a fixed calibrated value. Across 500 multi-agent runs, collisions fall to 3.0%, but goal success also drops from 96.4% to 84.8%.

**Claims.**

- Per-step probabilistic safety
- First use of conformal risk control for CBFs in joint human–robot systems
- Best safety–efficiency trade-off

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🔴 | Per-step guarantee at α = 0.01, but realised safety violations are 53.2% (multi-agent) and 15.0% (single-agent) | [Extracted, verify] |
| 🟠 | The LSTM-predicted margin is not calibrated, so the CRC guarantee does not transfer to what is deployed | [Extracted, verify] |
| 🟠 | Point estimates only; no variance or CIs | [Extracted, verify] |
| 🟡 | Proof treats B_k ≥ 0 as h(x_{k+1}) ≥ 0; naming CRC-CF vs CRC-SF | [Extracted, verify] |

**How to fix it.** Calibrate the deployed margin; Report realised vs nominal rates with CIs.

**What it means for us.** A clear example of a guarantee that the experiment contradicts; P5's falsification criterion exists to avoid exactly this.

---

<a id="sparc"></a>
## SPARC: prediction-based safe control with coupled agents

*Wang, Wang, Li, Yin, arXiv 2410.15660 (2024)* · [paper](https://arxiv.org/abs/2410.15660) · animation and script: [docs/17](17-walkthrough-scripts.md#sparc)

**What they did.** A one-dimensional vehicle crosses an 84 m road with a pedestrian whose motion depends on the car's state. A neural network predicts the pedestrian's next position from the joint state. Conformal prediction over the augmented joint state gives a confidence region for the pedestrian. A barrier-function filter uses the region to keep the car safe.

**Claims.**

- Joint-distribution conformal regions for coupled agents
- Provable safety at high confidence

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Problem asks for safety for all t′ > t; the proof covers t + 1 only | [Extracted, verify] |
| 🟠 | Per-coordinate 1 − α coverage is used as joint 1 − α coverage without a multiplicity correction | [Extracted, verify] |
| 🟠 | Exchangeability is assumed while the pedestrian reacts to the controlled car | [Extracted, verify] |
| 🟡 | One agent, 1-D dynamics; results section not visible in our read | [Gap] |

**How to fix it.** Bonferroni or joint calibration; Horizon-level statement; Multi-agent experiments.

**What it means for us.** Another one-step guarantee; our recovery bound (Thm 4 iii) covers what happens after a miss.

---

<a id="time-aware-cp-planning"></a>
## Time-aware motion planning with conformal prediction

*Liang et al., arXiv 2511.18170 (2025)* · [paper](https://arxiv.org/abs/2511.18170) · animation and script: [docs/17](17-walkthrough-scripts.md#time-aware-cp-planning)

**What they did.** Obstacle trajectories are predicted with errors, and the robot must plan through time. Conformal prediction gives safety margins for each confidence level. CP-SIPP plans globally; ACP-RRT replans locally with an adaptive quantile. Results are qualitative figures; one example shows a baseline collision avoided.

**Claims.**

- Distribution-free safety for long-horizon planning
- Robust to distribution shift
- Adaptive quantile tuned to the optimum

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🔴 | Thm 1's union bound 1 − Σ(1 − c_t) is vacuous for long horizons: k = 50, c = 0.95 gives −1.5 | [Checked] |
| 🟠 | Only qualitative figures: no success rates, path costs, run-times or trial counts | [Extracted, verify] |
| 🟠 | c(s,t) is an empirical fraction, not a conformal p-value, so 'c ≥ 1 − α implies safe w.p. ≥ 1 − α' does not follow | [Extracted, verify] |
| 🟡 | The 'adaptive' update in Eq. 8 is a fixed decay; the Thm 2 proof uses diminishing steps while the statement uses a constant step | [Extracted, verify] |

**How to fix it.** Monte-Carlo success rates; Non-vacuous horizon bound; Fix the p-value definition.

**What it means for us.** Shows why we chose a long-run frequency bound rather than a per-horizon union bound.

---

<a id="vidp"></a>
## VIDP: variable impedance diffusion policy

*Khalil, Fernandes, Kwok, Lin, Hu, arXiv 2608.06210 (2026)* · [paper](https://arxiv.org/abs/2608.06210) · animation and script: [docs/17](17-walkthrough-scripts.md#vidp)

**What they did.** Demonstrations are recorded with a handheld UMI gripper: poses only, no forces. Demonstrations are clustered; directions with large variance are mapped to low stiffness. A diffusion policy predicts both the next poses and the stiffness, run on a Franka with real-time chunking. Peg-in-hole 80% (same as the stiff baseline), pulley 70% vs 40%, cable routing 75% vs 60%.

**Claims.**

- Variable stiffness learned without force sensing
- Significantly outperforms fixed-impedance baselines
- Lower interaction forces, tracking error and work

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | 20 rollouts per cell: 70% (14/20) has Wilson 95% CI 48–85% and 40% (8/20) has 22–61%; no significance tests | [Checked] |
| 🟠 | Peg-in-hole: 80% vs 80% for the stiff baseline, yet 'significantly outperforms' in the abstract | [Extracted, verify] |
| 🟠 | Force and tracking metrics only from successful trials (survivorship bias); the force measurement method is not described | [Extracted, verify] |
| 🟡 | 'Nearly doubling' describes 70% vs 40% (1.75×) | [Checked] |

**How to fix it.** More rollouts and paired tests; Report forces on all trials; Ablate the clustering and stiffness map.

**What it means for us.** A chunked generative policy that sets stiffness but has no force guarantee: exactly the policy class Thm 4 wraps.

---

<a id="passive-vic-ultrasound"></a>
## Passive variable impedance control for ultrasound

*Beber, Lamon, Nardi, Fontanelli, Saveriano, Palopoli, arXiv 2309.14893 (2023)* · [paper](https://arxiv.org/abs/2309.14893) · animation and script: [docs/17](17-walkthrough-scripts.md#passive-vic-ultrasound)

**What they did.** A UR3e with a SensONE force sensor indents a COVID-19 chest phantom. Tissue parameters are fitted from force data and interpolated across the body with a Gaussian process. A QP adjusts stiffness each step, and an energy tank limits how much energy the controller can inject. Two variable-stiffness variants are compared with constant-stiffness and force controllers, with and without disturbances.

**Claims.**

- Force tracking 'as good as a force control' with VS-CF
- Penetration limited via the body map
- Passivity preserved by an energy tank

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Baseline CS run with kp = 0.05, kd = 0.0005 vs kp = 0.3, kd = 0.01 for the others | [Extracted, verify] |
| 🟠 | Disturbance tests only on VS-VF; VS-CF's safety is asserted | [Extracted, verify] |
| 🟠 | No trial counts, variance or CIs visible for controller comparisons | [Gap] |
| 🟡 | Fitted coefficients are said not to be real elasticity and viscosity, yet are labelled that way | [Extracted, verify] |

**How to fix it.** Match baseline tuning; Repeat trials; Measure tank energy.

**What it means for us.** Closest ultrasound force-control setup to ours (UR, F/T sensor); P5 can use VS-CF as an additional baseline.

---

<a id="ppt-contact-safe-rl"></a>
## PPT: contact-safe RL with ProMPs and energy tanks

*Huang, Gong, Yang, Ren, Figueredo, arXiv 2511.13459 (2025)* · [paper](https://arxiv.org/abs/2511.13459) · animation and script: [docs/17](17-walkthrough-scripts.md#ppt-contact-safe-rl)

**What they did.** Trajectories are ProMPs: a weighted sum of basis functions with a Gaussian prior on the weights. Reinforcement learning (PPO) learns residual updates to the ProMP weights. An energy-tank factor scales the commanded action so power stays within budget, tracked by an impedance controller. Trained in simulation and run on a Franka: success 89% vs 60% for a step-wise baseline.

**Claims.**

- Better success, smoothness and energy safety than step-wise baselines
- Sim-to-real without fine-tuning

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Tank said to 'reliably enforce' the power budget, but overload occurs 2.3–3.1% of the time | [Extracted, verify] |
| 🟠 | Real-world trial counts, seeds and variance not reported | [Extracted, verify] |
| 🟡 | PP described two different ways (text vs Table I); key hyperparameters missing | [Extracted, verify] |

**How to fix it.** Report n and CIs; State the overload rate as the guarantee.

**What it means for us.** Energy tanks are an alternative to our force CBF; cite as related, and note we bound force, not energy.

---

<a id="fr-vla"></a>
## FR-VLA: implicit force reasoning VLA

*He et al., arXiv 2610.25981 (2026)* · [paper](https://arxiv.org/abs/2610.25981) · animation and script: [docs/17](17-walkthrough-scripts.md#fr-vla)

**What they did.** Demonstration phases (free motion vs contact) are labelled offline from force and gripper state. Learnable force query tokens let the vision-language model predict which phase it is in. A signed admission score raises or lowers attention to tokenised 6-D wrench history. Mean success 58.3% across six stages, about 21 points over the best baseline.

**Claims.**

- Force relevance inferred from vision–language context
- 58.3% mean success, +20.8 points over the strongest baseline

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | No safety analysis or force limits for contact-rich tasks | [Extracted, verify] |
| 🟠 | 20 trials per cell; no variance, CIs or tests | [Extracted, verify] |
| 🟡 | Phase labels come from force thresholds, so 'vision–language grounding' is partly force-supervised | [Extracted, verify] |

**How to fix it.** Report peak forces and limits; CIs; Classical impedance baseline.

**What it means for us.** Uses UR F/T sensing, like our rig; demonstrates that contact-rich VLAs lack a safety layer.

---

<a id="route-guided-cbf-repair"></a>
## Route-guided CBF-QP repair for VLAs

*Park et al., arXiv 2611.01713 (2026)* · [paper](https://arxiv.org/abs/2611.01713) · animation and script: [docs/17](17-walkthrough-scripts.md#route-guided-cbf-repair)

**What they did.** The pretrained VLA predicts a short chunk of actions from image and instruction. The chunk is integrated into a path; if it is blocked, left and right detour routes are built and scored. A QP stays close to the VLA action, is pulled toward the detour, and keeps a hard barrier constraint. Small average gains over AEGIS, worse on the Goal suite, and 7.8% slower.

**Claims.**

- Route guidance improves CAR, TSR and SafeSuccess over AEGIS
- Local CBF-QP repair causes trajectory-recovery failure

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Average SafeSuccess 47.19 → 49.69 with unreported totals and no variance | [Extracted, verify] |
| 🟠 | Worse on the Goal suite on all three metrics; 7.8% slower (ETS 109.87 → 118.45) | [Checked] |
| 🟡 | Recovery claim from one qualitative episode; key gains (λ_r, α, ε, δ) not given | [Extracted, verify] |

**How to fix it.** Episode totals and CIs; Parameter sensitivity; Quantitative recovery metric.

**What it means for us.** Closest 'CBF under a VLA' work; it is kinematic only, so our force-shield claim stays distinct.

---

<a id="libero-pro"></a>
## LIBERO-PRO: robust evaluation of VLAs

*Zhou et al., arXiv 2510.03827 (2025)* · [paper](https://arxiv.org/abs/2510.03827) · animation and script: [docs/17](17-walkthrough-scripts.md#libero-pro)

**What they did.** They perturb LIBERO tasks: objects, initial positions, instructions and environments. Three VLAs are evaluated with 50 episodes per task. Models that score over 90% on LIBERO collapse under the perturbations. They argue that LIBERO scores reflect memorisation.

**Claims.**

- High LIBERO scores reflect memorisation
- Generalised setting drops models to 0%

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Memorisation inferred from behaviour alone | [Extracted, verify] |
| 🟠 | Unequal comparison: OpenVLA four suite-specific checkpoints, pi0 one | [Extracted, verify] |
| 🟡 | Baseline quoted as over 90% (abstract), over 95% (Sec. 2), over 70% (Fig. 1) | [Extracted, verify] |

**How to fix it.** Matched checkpoints; Seeds and CIs; Define perturbation units.

**What it means for us.** Supports Area 7 issue 5 of the sonata-groot report: held-out rig episodes alone overstate performance.

---

<a id="libero-plus"></a>
## LIBERO-Plus: robustness analysis of VLAs

*Fei et al., arXiv 2510.13626 (2025)* · [paper](https://arxiv.org/abs/2510.13626) · animation and script: [docs/17](17-walkthrough-scripts.md#libero-plus)

**What they did.** Controlled perturbations along seven dimensions of LIBERO tasks. Ten models are run under each perturbation. Camera viewpoint and robot initial state are the most damaging. Fine-tuning on generated data raises one model from 67.9 to 79.5.

**Claims.**

- VLAs are brittle to camera and initial state
- Models largely ignore language
- Fine-tuning on LIBERO-Plus improves robustness

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Language and compositional claims generalised from one model (OpenVLA-OFT) | [Extracted, verify] |
| 🟠 | Fine-tuned on the same perturbation generators used for testing | [Extracted, verify] |
| 🟡 | 67.9 → 79.5 in the table vs 79.6 in the text | [Extracted, verify] |

**How to fix it.** Run the language test on all models; Hold out perturbation generators.

**What it means for us.** Evidence for the RSS paper's open language question (Area 7, issues 8 and 13).

---

<a id="r3m"></a>
## R3M: universal visual representation for manipulation

*Nair, Rajeswaran, Kumar, Finn, Gupta, arXiv 2203.12601 (2022)* · [paper](https://arxiv.org/abs/2203.12601) · animation and script: [docs/17](17-walkthrough-scripts.md#r3m)

**What they did.** A ResNet-50 is pretrained on Ego4D egocentric video. Losses pull nearby frames together, align video with language, and keep features sparse. The encoder is frozen and policies are trained by imitation on 12 simulated and 5 real tasks. Beats CLIP and MoCo in simulation and on a small real-robot study.

**Claims.**

- R3M beats training from scratch by over 20% and CLIP/MoCo by over 10%
- Usable as an off-the-shelf perception module

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Best online evaluation score used for model selection (optimistic) | [Extracted, verify] |
| 🟠 | Frozen encoder only; no fine-tuning comparison | [Extracted, verify] |
| 🟡 | Text says removing L1 costs about 2%; the table shows 3.0 points (62.4 → 59.4) | [Checked] |
| 🟡 | Real world: n = 10 per task, no variance, one baseline | [Extracted, verify] |

**How to fix it.** Fixed-step or validation-based selection; Fine-tuning arm; Real-world CIs.

**What it means for us.** The canonical 'better encoder' paper; Prop 1 states when a better encoder cannot help.

---

<a id="usf-mae"></a>
## USF-MAE: ultrasound foundation model

*Megahed et al., arXiv 2510.22990 (2025)* · [paper](https://arxiv.org/abs/2510.22990) · animation and script: [docs/17](17-walkthrough-scripts.md#usf-mae)

**What they did.** OpenUS-46: public ultrasound datasets, overlays removed and resized. A ViT encoder learns to reconstruct masked patches, for 100 epochs. Breast, ovarian tumour and GIST datasets are used for fine-tuning. It beats CNN and ViT baselines on two of three tasks.

**Claims.**

- Consistently outperforms CNN/ViT baselines and UltraSam
- First large-scale ultrasound MAE

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🔴 | Downstream datasets appear in the pretraining table: possible leakage | [Extracted, verify] |
| 🟠 | Single runs, no seeds or CIs; ~5 F1 gaps without uncertainty | [Extracted, verify] |
| 🟠 | UltraSam wins one of three tasks, yet 'consistently outperformed' | [Extracted, verify] |
| 🟡 | 25% mask ratio is the reverse of the MAE default, unjustified | [Extracted, verify] |

**How to fix it.** Deduplicate pretraining vs evaluation; Patient-level splits; Seeds.

**What it means for us.** Candidate encoder for P1 only after an overlap check.

---

<a id="rayleigh-deviations"></a>
## Deviations from Rayleigh statistics in ultrasonic speckle

*Tuthill, Sperry, Parker, Ultrasonic Imaging 10:81–89 (1988)* · [paper](https://www.hajim.rochester.edu/ece/sites/parker/assets/pdf/20-deviations-from-rayleigh-statistics-in-ultrasonic-speckle.pdf) · animation and script: [docs/17](17-walkthrough-scripts.md#rayleigh-deviations)

**What they did.** A Gaussian-enveloped 2.5 MHz pulse is convolved with random scatterer trains. Few scatterers per pulse width, or a coherent periodic component, are added. At least about five scatterers per pulse width give Rayleigh statistics; otherwise the envelope deviates. Processing changes the histogram shape; one clinical liver scan is compared.

**Claims.**

- About five or more random scatterers per pulse width are needed for Rayleigh statistics
- Coherent components give Rician statistics
- Signal processing alters the distribution

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟡 | 1-D ideal pulses, no diffraction, first-order statistics only | [Extracted, verify] |
| 🟡 | One clinical scan | [Extracted, verify] |

**How to fix it.** Extend to correlation statistics and 3-D beams.

**What it means for us.** Directly relevant to Prop 2's revised noise model and the open task in docs/11 (Rayleigh-envelope correlation variance).

---

<a id="defcor-net"></a>
## DefCor-Net: physics-aware deformation correction

*Jiang, Zhou, Cao, Navab, arXiv 2308.03865 (Medical Image Analysis)* · [paper](https://arxiv.org/abs/2308.03865) · animation and script: [docs/17](17-walkthrough-scripts.md#defcor-net)

**What they did.** Palpation sequences on forearms and upper arms, 72 image sets. RAFT optical flow between a near-zero-force frame and a compressed frame is used as ground truth. A U-Net predicts a stiffness map; displacement is modelled as quadratic in force. Corrected images match the uncompressed anatomy much better.

**Claims.**

- First learning-based, pixel-wise, real-time deformation correction without reference images

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Ground truth is RAFT optical flow, not an independent measurement | [Extracted, verify] |
| 🟠 | Split (51/8/13) not stated as per-subject; six volunteers | [Extracted, verify] |
| 🟡 | Dice 14.3 ± 20.9: SD larger than mean, use medians and CIs | [Extracted, verify] |

**How to fix it.** Independent displacement truth (e.g. markers); Leave-one-subject-out.

**What it means for us.** Force-dependent deformation model; compare with our A_v(f) = A∞ + (A₀ − A∞)e^{−f/f_v}.

---

<a id="resus"></a>
## Reslicing ultrasound for augmentation and vessel reconstruction

*Morales et al., arXiv 2301.07286 (2023)* · [paper](https://arxiv.org/abs/2301.07286) · animation and script: [docs/17](17-walkthrough-scripts.md#resus)

**What they did.** A robot-held probe scans a gel phantom and eight anaesthetised pigs with tracked poses. Volumes are resliced at ±30 degrees to create new training images. Leave-one-pig-out training of a U-Net segmenter. RESUS beats no augmentation, ImageNet pretraining and standard augmentation on average.

**Claims.**

- RESUS improves segmentation over three alternatives
- +8%, +5%, +23% IoU

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Table II n values sum to 8,678 vs 14,207 stated | [Extracted, verify] |
| 🟠 | 'Consistently surpasses' contradicted on pigs 2, 5, 6 | [Extracted, verify] |
| 🟡 | p-values not tied to named comparisons; no SDs | [Extracted, verify] |

**How to fix it.** Correct counts; Per-pig paired tests.

**What it means for us.** Leave-one-subject-out is the right split; copy it for any learned component.

---

<a id="precise-repositioning"></a>
## Precise repositioning of robotic ultrasound

*Jiang et al., arXiv 2208.05383 (2022)* · [paper](https://arxiv.org/abs/2208.05383) · animation and script: [docs/17](17-walkthrough-scripts.md#precise-repositioning)

**What they did.** A segmentation network compares frames; if Dice drops below 0.95, the scan stops. The arm surface is re-registered, and the scan resumes from where it stopped. The confidence-map barycentre sets an in-plane rotation. Error under the 1 cm acceptance limit on a phantom and two volunteers.

**Claims.**

- Accurate repositioning after rigid arm motion
- Accurate 3-D images

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Dice stop-threshold 0.95 exceeds the mean segmentation Dice 0.94; false stops untested | [Extracted, verify] |
| 🟠 | 6–7 mm error called 'much smaller' than the 37.5 mm probe width | [Extracted, verify] |
| 🟡 | p = 0.14 interpreted as no difference | [Extracted, verify] |

**How to fix it.** False-stop analysis; Equivalence test.

**What it means for us.** Loss-of-view handling for Project B; cite for motion compensation.

---

<a id="rusopt"></a>
## RUSOpt: probe normalisation with Bayesian optimisation

*Raina et al., arXiv 2310.03406 (2023)* · [paper](https://arxiv.org/abs/2310.03406) · animation and script: [docs/17](17-walkthrough-scripts.md#rusopt)

**What they did.** Constant-force contact at candidate orientations, measured by a wrist force sensor. A heuristic objective rewards force aligned with the probe axis. A Gaussian process with expected improvement chooses poses. Mean angular error to the surface normal of about 2.4 ± 0.7 degrees over 5 runs.

**Claims.**

- 2.4 ± 0.7° (and 2.1 ± 1.3° in the abstract) normal error

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Geometric phantoms and simulated meshes only | [Extracted, verify] |
| 🟡 | Heuristic objective; λ and stopping rule unspecified | [Extracted, verify] |
| 🟡 | Abstract figure not found in the visible table | [Extracted, verify] |

**How to fix it.** Anatomical phantom and volunteers; Image-quality metric.

**What it means for us.** Same group as AURA-CVC; useful for probe alignment.

---

<a id="spinal-dual-agent"></a>
## Shadow-aware dual-agent RL for spinal sonography

*Li et al., arXiv 2111.02167 (2021)* · [paper](https://arxiv.org/abs/2111.02167) · animation and script: [docs/17](17-walkthrough-scripts.md#spinal-dual-agent)

**What they did.** 51 volumes (41 kept) become simulated patients with a virtual probe. Deep Q-learning on 4-frame inputs over 5 degrees of freedom. Shadow-aware rewards plus a pretrained view-recognition agent. Errors grow sharply on new subjects.

**Claims.**

- Autonomous navigation to three lumbar standard views

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Evaluation in reconstructed volumes, not closed-loop on subjects | [Extracted, verify] |
| 🟠 | 19.6% of volumes excluded, criteria not described | [Extracted, verify] |
| 🟡 | Cohort young, male, healthy; obesity cited as motivation but absent | [Extracted, verify] |

**How to fix it.** Closed-loop trials; Exclusion criteria; Diverse cohort.

**What it means for us.** Offline replay inflates results; our P-tests run closed loop on the rig.

---

<a id="hase-drl-navigation"></a>
## Ultrasound-guided robotic navigation with deep RL

*Hase et al., arXiv 2003.13321 (2020)* · [paper](https://arxiv.org/abs/2003.13321) · animation and script: [docs/17](17-walkthrough-scripts.md#hase-drl-navigation)

**What they did.** A KUKA robot records sweeps; frames are mapped to an 11 × 15 grid. Each grid cell holds five frames; moving between cells replays recorded images. MS-DQN adds frame and action memory and a binary stop network. In 5 unseen subjects' grid worlds, from 165 starts each.

**Claims.**

- MS-DQN reaches the sacrum 82.91% of the time
- 40–60% better reachability than baselines

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Navigation is replay in a grid, no closed-loop robot run | [Extracted, verify] |
| 🟠 | Baselines lack the stop classifier, so the gain is confounded | [Extracted, verify] |
| 🟡 | Against the classifier the gain is 23.27 points, outside the '40–60%' claim | [Checked] |
| 🟡 | 5 test subjects; no variance | [Extracted, verify] |

**How to fix it.** Stop classifier for all; Robot trials; CIs.

**What it means for us.** Early RL-for-ultrasound reference; shows the replay-vs-closed-loop gap.

---

<a id="auto-russ-thyroid"></a>
## Auto-RUSS: reproducibility of robotic thyroid scanning

*Lin et al., Frontiers in Robotics and AI 12 (2025)* · [paper](https://doi.org/10.3389/frobt.2025.1527686) · animation and script: [docs/17](17-walkthrough-scripts.md#auto-russ-thyroid)

**What they did.** A Franka Panda with a Robotiq F/T sensor holds 2.0 N with a PD controller. Phantom scans, plus force-only tests on one healthy volunteer. Coefficient of variation of 4,614 radiomics features, thyroid volume, classifier output. Feature reproducibility 75.7% vs 73.4% (experts); classifier COV 0.29 vs 0.74–2.01.

**Claims.**

- Robot reduces operator-dependent variability
- Thyroid volume matches CT

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | No ICC, CIs or agreement statistic despite the title | [Extracted, verify] |
| 🟠 | P = 0.285 vs CT used as evidence of accuracy | [Extracted, verify] |
| 🟡 | Expert definitions conflict (<3 vs 0–4 years; >5 vs >4) | [Extracted, verify] |

**How to fix it.** ICC and Bland–Altman; Equivalence test.

**What it means for us.** Neck-scanning force level (2.0 N) for our central-line phantom work.

---

<a id="us-quality-fm"></a>
## Ultrasound quality metrics from a foundation model

*Huang et al., arXiv 2604.19512 (2026)* · [paper](https://arxiv.org/abs/2604.19512) · animation and script: [docs/17](17-walkthrough-scripts.md#us-quality-fm)

**What they did.** Features at four layers of TinyUSFM. Feature-distance and likelihood-based image quality metrics. Clinician two-alternative choices: 72.8% agreement vs 47.2% for VGG-LPIPS. The same features become a loss for super-resolution.

**Claims.**

- Better rank correlation than VGG-LPIPS
- Clinician accuracy 72.8%
- Sonographers prefer the SR output

**Flaws.**

| Severity | Finding | Evidence |
| --- | --- | --- |
| 🟠 | Evaluation uses the same backbone as the training loss (circular) | [Extracted, verify] |
| 🟡 | Rater count and Kendall's W missing | [Extracted, verify] |
| 🟡 | Eq. 2 repeats a term | [Extracted, verify] |

**How to fix it.** Independent evaluators; Report raters and agreement.

**What it means for us.** Candidate coupling-quality signal for the belief layer, after independent validation.

---

## Survey and news cards

These works don't need a full teardown. Each card gives what the work covers, its weakness, and what it means for us.

| Work | Source | Covers | Weakness | For us |
| --- | --- | --- | --- | --- |
| A Survey of Autonomous Robotic Ultrasound Scanning Systems | Munir et al., IEEE Access 13:103178–103197 (2025), doi 10.1109/ACCESS.2025.3574464 | Over 60 publications, focus 2022–2025; robots with 6-axis F/T and RGB-D, RL, visual servoing, adaptive force control. | No search or inclusion method stated. | Its gaps (tangential force ignored; little real-time image feedback for path planning) support Project B. |
| Reinforcement Learning for Ultrasound Image Analysis: A Comprehensive Review | Ezzelarab et al., arXiv 2502.14995 (2025) | 14 papers from Scopus plus 2 from an earlier review; REINFORCE and DQN dominate; most data private. | No PRISMA flow or explicit criteria; Scopus only; small corpus; one 2006 paper despite a 'last decade' scope. | Confirms how thin RL-for-ultrasound evidence is. |
| An Anatomy of Vision-Language-Action Models | Xu et al., arXiv 2512.11362 (2025) | Narrative survey; five challenges: representation, execution, generalisation, safety, data/evaluation. | Selection criteria unstated; force and safety coverage brief. | Its short safety section is the gap Thm 4 fills. |
| A Comprehensive Survey on World Models for Embodied AI | Li et al., arXiv 2510.16732 (2025) | Taxonomy by function, temporal modelling and spatial representation. | Selection method unstated; medical use one line; relies on FID/FVD, which ignore physics. | World models are judged on images, not on observability; Prop 1 and 2 address that. |
| A Step Toward World Models: A Survey on Robotic Manipulation | Zhang et al., arXiv 2511.02097 (2025) | Manipulation methods with world-model capabilities, labelled or not. | Self-described initial version; duplicate table rows; citation mismatches. | Background only. |
| A Survey: Learning Embodied Intelligence from Physical Simulators and World Models | Long et al., arXiv 2507.00917 (2025) | 2018–2025, simulators and world models, mostly driving and robots. | Selection method not visible. | Background only. |
| A Survey on Active SLAM: State of the Art and New Frontiers | Placed et al., arXiv 2207.00254 (2022) | Unified POMDP view of active SLAM; belief-space planning; deep RL; multi-robot. | No literature selection criteria; table covers 'a subset'. | The active-perception framing that Thm 3 and Prop 2 instantiate for ultrasound. |
| Active Visual Perception: Opportunities and Challenges | Li et al., arXiv 2512.03687 (2025) | Applications and challenges of active visual perception. | No method; generic claims; some citations mismatched. | Low value; cite Placed et al. instead. |
| Mendaera Focalist FDA 510(k) clearance (news) | Medical Economics, 8 July 2025 | Handheld robotic needle guidance for ultrasound-guided procedures, including vascular access. | No autonomy level, accuracy or outcomes data in the article. | Market context only: cleared robots exist without published autonomy evidence. |
| ROPCA ARTHUR and DIANA FDA clearance (news) | Diagnostic Imaging Europe, article dated 04.09.2026 (K260190, K260192) | Automated hand/wrist joint ultrasound robot plus analysis software, operated under professional supervision. | No accuracy or outcome data; usage counts only. | Shows FDA accepts supervised automated scanning; useful for the IndiaAI translation section. |

## Not read

- **Intensity-based direct visual servoing of an ultrasound probe** (HAL record hal-00639689): The HAL page is behind bot protection; not opened.
- **Ultrasound confidence maps using random walks** (Karamalis et al., Medical Image Analysis 16(6) (2012)): Publisher page not reachable; only the citation was verified.

<p align="center"><a href="../README.md">← Back to overview</a></p>
