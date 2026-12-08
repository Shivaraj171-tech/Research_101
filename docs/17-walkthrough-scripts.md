# 17. Walkthrough scripts and whiteboard animations

*8 December 2026.* For each paper, this gives a step-by-step script of what the authors did, then the main flaw and the fix. Each script is also the narration for that paper's animation. The animation plays one scene at a time: the goal, four steps, a results chart, the flaw (the claim set against the evidence), and the fix (for the paper, and what it means for us). It runs about 50 s and loops, with a progress bar along the bottom. The results charts are **redrawn from the numbers each paper reports**, with the source table named on screen. The papers' own figure images could not be downloaded here, and redrawing also avoids copying figures under restrictive licences.

All facts come from reading each paper's full text on 8 December 2026. The full audits are in [docs/15](15-paper-post-mortems.md) (the 8 closest competitors) and [docs/16](16-post-mortems-must-read.md) (the other must-read papers).

To regenerate: `python3 scripts/make_whiteboards.py`.

## Contents

- [AURA-CVC: robotic central venous catheterisation](#aura-cvc)
- [Guarding Force: force CBF for compliant control](#guarding-force)
- [ACP-CBF: adaptive conformal barrier certificates](#acp-cbf)
- [MCA-CQR: conformal quantile intervals for CBFs](#mca-cqr)
- [Force-guided artery-vein segmentation](#geng-force-seg)
- [Dual-rate force-image control](#dual-rate)
- [Robust conformal CBF/CLF via iterative policy updates](#robust-conformal-cbf)
- [Action-conditioned world model for neck ultrasound](#neck-world-model)
- [Tractable compositions of discrete-time CBFs](#dt-cbf-compositions)
- [Contact-aware safety in soft robots with high-order CBFs](#soft-robot-contact-cbf)
- [Conformal predictive safety filter for RL](#conformal-predictive-safety-filter)
- [Safe decentralised multi-agent control with conformal decision policies](#conformal-decision-policies)
- [Safe probabilistic planning for HRI with conformal risk control](#conformal-risk-control-hri)
- [SPARC: prediction-based safe control with coupled agents](#sparc)
- [Time-aware motion planning with conformal prediction](#time-aware-cp-planning)
- [VIDP: variable impedance diffusion policy](#vidp)
- [Passive variable impedance control for ultrasound](#passive-vic-ultrasound)
- [PPT: contact-safe RL with ProMPs and energy tanks](#ppt-contact-safe-rl)
- [FR-VLA: implicit force reasoning VLA](#fr-vla)
- [Route-guided CBF-QP repair for VLAs](#route-guided-cbf-repair)
- [LIBERO-PRO: robust evaluation of VLAs](#libero-pro)
- [LIBERO-Plus: robustness analysis of VLAs](#libero-plus)
- [R3M: universal visual representation for manipulation](#r3m)
- [USF-MAE: ultrasound foundation model](#usf-mae)
- [Deviations from Rayleigh statistics in ultrasonic speckle](#rayleigh-deviations)
- [DefCor-Net: physics-aware deformation correction](#defcor-net)
- [Reslicing ultrasound for augmentation and vessel reconstruction](#resus)
- [Precise repositioning of robotic ultrasound](#precise-repositioning)
- [RUSOpt: probe normalisation with Bayesian optimisation](#rusopt)
- [Shadow-aware dual-agent RL for spinal sonography](#spinal-dual-agent)
- [Ultrasound-guided robotic navigation with deep RL](#hase-drl-navigation)
- [Auto-RUSS: reproducibility of robotic thyroid scanning](#auto-russ-thyroid)
- [Ultrasound quality metrics from a foundation model](#us-quality-fm)

---

<a id="aura-cvc"></a>
## AURA-CVC: robotic central venous catheterisation

*Raina et al., arXiv 2507.05979 (2026)* · [paper](https://arxiv.org/abs/2507.05979) · library folder `11-vascular-access`

<p align="center"><img src="../assets/papers/aura-cvc.svg" alt="Whiteboard animation: AURA-CVC: robotic central venous catheterisation" width="100%"></p>

**Goal.** Automate central-line placement: find the neck vein with a robot and guide a needle into it, without CT or an expert.

**Headline claim.** First autonomous robotic central-line system; 10 of 10 first-attempt placements.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Depth camera picks the neck scan region | A single RGB-D depth image of the phantom is used to predict where on the neck to scan, so no CT or expert is needed to plan. |
| Step 2 | UR10e scans the neck at 5 N | A UR10e holding a convex probe sweeps the region under hybrid force-position control at 5 N and reconstructs the vessels in 3-D. |
| Step 3 | Press 5 to 10 N: the vessel that squashes is the vein | The robot ramps the contact force from 5 N to 10 N and back. KMeans groups the vessel centroids into two clusters; the cluster whose area changes more is labelled vein. |
| Step 4 | Needle placed: 10 of 10 on one phantom | A 2-DoF needle mechanism inserts under supervision. All 10 runs on one CAE Blue Phantom reach the internal jugular vein on the first attempt. |
| 📊 Results | Needle tip to vein centre-point error (mm) | Robot, Exp 1–5: **3.47**; Expert, Exp 1–5: **2.49**; Robot, Exp 6–10: **2.28**; Expert, Exp 6–10: **2.06**. Source: Table 4 (n = 5 per block). Robot and expert are close, but n = 5 per block with no test, and vein-vs-artery accuracy is never scored. |
| ⚠️ Flaw | Vein-vs-artery accuracy is never measured; 0/10 failures still allows up to 26% | The labelling step is never scored on its own, and with 0 failures in 10 runs the one-sided 95% upper bound on the failure rate is 25.9%. |
| 💡 Fix | Our Thm 3: how many presses, how hard, at what error | We turn their heuristic into a bound: the number of compressions needed for error epsilon, the optimal force step under the safety margin, and how margin costs information. Their fixed ramp is our P4 baseline. Fix for the paper itself: Score vein/artery labelling on its own over many sites; repeat runs; independent rater; CIs.. |

---

<a id="guarding-force"></a>
## Guarding Force: force CBF for compliant control

*Wang et al., arXiv 2405.04859* · [paper](https://arxiv.org/abs/2405.04859) · library folder `01-safety-critical-control`

<p align="center"><img src="../assets/papers/guarding-force.svg" alt="Whiteboard animation: Guarding Force: force CBF for compliant control" width="100%"></p>

**Goal.** Stop a robot pressing too hard on soft or unknown surfaces, as an add-on to any compliant controller.

**Headline claim.** A safety patch that provably keeps force below the limit, under mild assumptions.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Model the environment as a spring with a prior stiffness | Contact force is modelled as stiffness times penetration, using a prior stiffness of 200 N/m and a prior rest position; the mismatch is lumped into one uncertainty term. |
| Step 2 | An observer estimates the mismatch online | A second-order observer estimates the lumped uncertainty from the force sensor. Its error is bounded only if the second derivative of the mismatch is bounded by a known beta. |
| Step 3 | A CBF-QP keeps force below the limit | A control barrier function on (force limit minus force) is added as a QP constraint on top of an admittance controller, acting as a safety patch. |
| Step 4 | UR3e presses springs and sponges | Experiments on a UR3e with springs, sponges and their combinations, under 3 to 9 N limits. Results are shown as plots. |
| 📊 Results | No numbers plotted | No quantitative results: the paper shows plots only, with no peak forces, trial counts or variance. |
| ⚠️ Flaw | Guarantee needs beta, which is never given; no numbers, no trial counts | The margin depends on beta, but no value is reported; the experiments give no peak forces, no trial counts and no variance, and delay is not analysed. |
| 💡 Fix | Our Thm 4: calibrate the margin online and include delay | We replace the assumed beta with an online conformal radius and add the staleness of the policy's commands. Our own A4 is also an assumed bound, so we measure it in Stage 0 and say so. Fix for the paper itself: Estimate beta from data; report peak forces, violations and trial counts; add delay.. |

---

<a id="acp-cbf"></a>
## ACP-CBF: adaptive conformal barrier certificates

*Zhou, Zhang, Luo, arXiv 2407.03569* · [paper](https://arxiv.org/abs/2407.03569) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/acp-cbf.svg" alt="Whiteboard animation: ACP-CBF: adaptive conformal barrier certificates" width="100%"></p>

**Goal.** Keep robots safe when their motion noise is unknown, without assuming its distribution.

**Headline claim.** High-probability, distribution-free safety for robots with unknown noise.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Robots move with unknown noise | Single-integrator swarms and simulated unicycle robots move with Gaussian, uniform or mixed noise of unknown distribution. |
| Step 2 | Conformal prediction sizes the error on the barrier | A nonconformity score measures the error in the predicted barrier value, and adaptive conformal prediction keeps updating its quantile. |
| Step 3 | The quantile is subtracted inside the CBF constraint | The safe control set requires the barrier condition minus the conformal quantile to stay non-negative, solved inside an MPC. |
| Step 4 | Sim: fewer collisions than a plain CBF | In simulation, with 20 seeds, the method collides less than a CBF without uncertainty handling. Results are shown in figures. |
| 📊 Results | No numbers plotted | No numbers: results are figures only, and the realised violation rate is never compared with α. |
| ⚠️ Flaw | A time-averaged bound sold as high-probability; coverage never measured | The guarantee averages over a window of H steps, and the experiments never compare the realised violation rate with alpha. |
| 💡 Fix | Measure miscoverage against alpha, with CIs (our P5) | Our P5 measures exactly the bounded quantity, the violation frequency, against the bound, on hardware with contact. Fix for the paper itself: Report realised miscoverage vs alpha with CIs; test under drift and heavy tails.. |

---

<a id="mca-cqr"></a>
## MCA-CQR: conformal quantile intervals for CBFs

*Zhou, Zhang, Lyu, Luo, arXiv 2609.23280* · [paper](https://arxiv.org/abs/2609.23280) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/mca-cqr.svg" alt="Whiteboard animation: MCA-CQR: conformal quantile intervals for CBFs" width="100%"></p>

**Goal.** Make conformal safety margins tighter by letting them be lopsided (asymmetric).

**Headline claim.** High-probability safety that is less conservative than earlier conformal CBFs.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Quantile regression predicts an asymmetric error band | Conformalised quantile regression predicts upper and lower error quantiles, so the band can be lopsided. |
| Step 2 | Adaptive conformal updates keep coverage on track | An adaptive conformal update shifts the level online to keep the long-run coverage near the target. |
| Step 3 | The band tightens a discrete-time CBF in an MPC | The lower edge of the band enters a discrete-time CBF constraint inside an MPC. |
| Step 4 | Sim: point robot and quadrotors, 100 seeds | Navigation and tracking in simulation: 100% success against 0 to 45% for MPC-CBF; MCA without CQR also reaches 100%. |
| 📊 Results | Navigation success, quadrotor, Gaussian noise (%) | MPC-CBF: **41**; MCA (residual): **100**; MCA-CQR: **100**. Source: Table I (100 seeds). CQR ties the simpler residual version on success; its only advantage shown is a smaller worst-case margin. |
| ⚠️ Flaw | 'Less conservative' rests only on worst-case min h | The efficiency claim is a smaller worst-case margin, not path length, time or effort; tuning and test share the environment. |
| 💡 Fix | Keep the one-sided idea; report task metrics | Our A4 is one-sided because over-prediction is harmless in contact. We will report scan quality and compressions saved, not just margins. Fix for the paper itself: Report path length, time and effort; separate tuning seeds; release code.. |

---

<a id="geng-force-seg"></a>
## Force-guided artery-vein segmentation

*Geng et al., arXiv 2407.21394* · [paper](https://arxiv.org/abs/2407.21394) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/geng-force-seg.svg" alt="Whiteboard animation: Force-guided artery-vein segmentation" width="100%"></p>

**Goal.** Tell arteries from veins in ultrasound better by using the probe force as an extra input.

**Headline claim.** Force guidance improves artery-vein segmentation across backbones.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Record videos with a force sensor on the probe | Mus-V: 3,114 images from 105 carotid and femoral videos, each frame paired with the probe's 6-axis force. |
| Step 2 | Pick the least- and most-compressed frames | Key frames are the frames of minimum and maximum force over the whole video, so the vein looks most open and most squashed. |
| Step 3 | Attention blends key frames into the segmenter | A force-guided attention block weights the two key frames by the current force and feeds them to a UNet-type network. |
| Step 4 | +1.2 to +2.8 mIoU over three backbones | On the validation split the force-guided versions gain 1.2 to 2.8 mIoU; there is no separate test set. |
| 📊 Results | Segmentation mIoU, with and without force guidance (mIoU %) | UNet: **69.23**; FG-UNet: **72.02**; Swin-UNet: **68.36**; FG-Swin: **69.56**; TransUNet: **74.38**; FG-TransUNet: **75.63**. Source: Table 1 (validation split, single runs). Gains of 1.2–2.8 points, with no seeds or test set, so they may be within run-to-run noise. |
| ⚠️ Flaw | Uses min/max force over the whole video: needs the future | Choosing key frames over the full video is not causal, so it cannot run live on a robot; the split may mix frames of one video. |
| 💡 Fix | Make force an action, not a by-product (our Thm 3) | We choose the compression on purpose under the safety constraint and test sequentially with a stopping rule, which is causal. Fix for the paper itself: Causal key frames (running min/max); subject-level test split; per-class IoU; seeds.. |

---

<a id="dual-rate"></a>
## Dual-rate force-image control

*Foster, Zhang, Haque, Nguyen, arXiv 2610.05839* · [paper](https://arxiv.org/abs/2610.05839) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/dual-rate.svg" alt="Whiteboard animation: Dual-rate force-image control" width="100%"></p>

**Goal.** Let an image loop tilt the probe for better images without causing force spikes.

**Headline claim.** A closed-form tilt-rate cap limits force excursion during image-guided tilting.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Kinova arm estimates force from joint torques | A Kinova Gen3 holds a linear probe. There is no force sensor: contact force is estimated from joint torques, to about 0.41 N RMS when static. |
| Step 2 | Fast force loop at 1 kHz, image loop at 30 Hz | A 1 kHz loop holds the normal force while a 30 Hz image loop tilts the probe to improve the confidence map. |
| Step 3 | A closed-form cap on how fast the probe may tilt | From a linear model of how tilt changes force, they derive the maximum tilt rate that keeps the force excursion within budget over 100 ms. |
| Step 4 | Paired ABBA trials with 95% CIs, plus one volunteer | Seven paired comparisons of 10 pairs each on a gelatin phantom, every component ablated, and six paired runs on one volunteer. |
| 📊 Results | Force excursion on the volunteer (median) (N) | Their method (P): **2.02**; Newest-frame (B2): **3.09**; Force-estimate error (RMS): **0.41**. Reference line: 0.5 N budget. Source: Sec. VI, volunteer n = 6 pairs; estimator 40 dwells. Clear improvement, but the force estimate's error (0.41 N) is almost the whole 0.5 N budget. |
| ⚠️ Flaw | Force error 0.41 N vs a 0.5 N budget; bound used past its tested range | Results live in estimate space, and the tilt-to-force gain was verified only to plus or minus 12 degrees while tilts reach 31.5. |
| 💡 Fix | Copy their paired design; add a real sensor and a closed-loop proof | We copy the ABBA design for P5, gate on an external force sensor in Stage 0, and add a closed-loop invariance and recovery guarantee with delay. Fix for the paper itself: Measure force with a real sensor; verify the gain bound over the full tilt range.. |

---

<a id="robust-conformal-cbf"></a>
## Robust conformal CBF/CLF via iterative policy updates

*Mirzaeedodangeh, Shekhtman, Matni, Lindemann, arXiv 2606.15366* · [paper](https://arxiv.org/abs/2606.15366) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/robust-conformal-cbf.svg" alt="Whiteboard animation: Robust conformal CBF/CLF via iterative policy updates" width="100%"></p>

**Goal.** Keep conformal safety guarantees valid when the controller itself changes the data.

**Headline claim.** Conformal CBF/CLF guarantees that survive policy-induced distribution shift.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Calibrating changes the policy, which changes the data | They show that a conformal CBF policy shifts the very distribution it was calibrated on, and give an example where safety fails. |
| Step 2 | Robust conformal margins with a shift budget | Each episode recalibrates the margin with adversarially robust conformal prediction plus a budget for the policy-induced shift. |
| Step 3 | Guarantees carry across episodes | Under Lipschitz and i.i.d.-per-episode assumptions, the probabilistic guarantee transfers to the next episode, with convergence conditions. |
| Step 4 | Sim: pendulum and a 17-obstacle maze | In simulation the robust update meets target coverage where calibrate-once and naive updates fail. |
| 📊 Results | Score coverage in the maze (target 0.9) (coverage) | Calibrate once: **0.668**; Naive update: **0.872**; Robust (theirs): **0.998**. Reference line: target 0.9. Source: Maze experiment, 20 episodes. Only the robust update reaches the target, and it over-covers (0.998), a sign of conservative margins. |
| ⚠️ Flaw | Between episodes only; constant grows like e^(Lambda T) | There is no within-episode adaptation and the shift constant grows exponentially with the horizon, which is vacuous for a 30,000-step contact task. |
| 💡 Fix | Online ACI inside the episode (our Thm 4) | Our margin adapts every control step with no horizon blow-up; the price is a frequency guarantee. Cite their example as the reason calibration must adapt. Fix for the paper itself: Data-driven shift constants; within-episode adaptation; long-horizon tests.. |

---

<a id="neck-world-model"></a>
## Action-conditioned world model for neck ultrasound

*Fan et al., arXiv 2607.21918* · [paper](https://arxiv.org/abs/2607.21918) · library folder `06-world-models`

<p align="center"><img src="../assets/papers/neck-world-model.svg" alt="Whiteboard animation: Action-conditioned world model for neck ultrasound" width="100%"></p>

**Goal.** Guide a probe to standard neck views by learning how images change when the probe moves.

**Headline claim.** An action-conditioned world model guides the probe to standard neck views.

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Record neck sweeps with probe poses from 20 people | Carotid, thyroid and random sweeps with synchronised 6-DoF probe poses, split by person. |
| Step 2 | Learn a diffusion world model of the next image | A latent diffusion transformer predicts the future ultrasound image given the current one and a probe motion. |
| Step 3 | Train a policy inside the model to reach goal planes | A goal-conditioned policy is trained by imitation, then refined with RL inside the frozen world model. |
| Step 4 | Closed loop: 70% carotid, 65% thyroid | On real scans the policy reaches the goal planes 70% and 65% of the time; trial counts and CIs were not visible. |
| 📊 Results | Experts identify the action from predicted images (%) | 0.5 s: **30**; 1 s: **52.8**; 5 s: **60**; 10 s: **70**; 20 s: **91.7**. Source: Table II, carotid. Prediction is weakest at short horizons (30% at 0.5 s), where the controller acts. |
| ⚠️ Flaw | Short-horizon prediction is weakest: 30% at 0.5 s | Experts identified the action from predicted images only 30% of the time at 0.5 s, exactly where control acts; there is no force or safety layer. |
| 💡 Fix | Physics says why: one frame cannot show out-of-plane motion | Prop 1 and 2: from a single frame, out-of-plane motion is sign-blind and unobservable at rest; a known dither or image history is needed. Thm 4 adds the missing force shield. Fix for the paper itself: Report trial counts and CIs for closed loop; add a force/safety layer.. |

---

<a id="dt-cbf-compositions"></a>
## Tractable compositions of discrete-time CBFs

*Cavorsi, Khajenejad, Niu, Shen, Yong, arXiv 2004.01858 (2020)* · [paper](https://arxiv.org/abs/2004.01858) · library folder `01-safety-critical-control`

<p align="center"><img src="../assets/papers/dt-cbf-compositions.svg" alt="Whiteboard animation: Tractable compositions of discrete-time CBFs" width="100%"></p>

**Goal.** Make discrete-time barrier functions solvable as QPs and combine safe sets with logic.

**Headline claim.** The discrete-time CBF condition is necessary and sufficient for invariance (Thm 1)

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Define a discrete-time CBF that is necessary and sufficient | They define a discrete-time barrier condition and prove it is necessary and sufficient for controlled invariance. |
| Step 2 | Split the state so the constraint is affine in u | For systems where part of the state does not depend on the input, a 'partially control-affine' barrier makes the constraint affine in the control, so a QP can solve it. |
| Step 3 | Combine safe sets with AND, OR, NOT using integers | Logical compositions of safe sets are encoded as mixed-integer constraints. |
| Step 4 | Simulated lane keeping and obstacle avoidance | The method is demonstrated in simulation on lane keeping and obstacle avoidance. |
| 📊 Results | No numbers plotted | Results section not visible in our read; no numbers were extracted. |
| ⚠️ Flaw | Feasibility needs U compact and convex, which is not stated | The condition uses a supremum over inputs, which is not guaranteed to be attained unless the input set is compact, and the QP claim needs it convex. |
| 💡 Fix | Our shield states |u| <= u_max and has a retract fallback | Thm 4's input box is compact and convex, and when the QP is infeasible we apply a retract input, with a proof of what follows. Fix for the paper itself: State U compact and convex; Report solve times and big-M sizes for the mixed-integer encodings. |

---

<a id="soft-robot-contact-cbf"></a>
## Contact-aware safety in soft robots with high-order CBFs

*Wong, Stölzle, Xiao, Della Santina, Rus, Zardini, arXiv 2505.03841 (2025)* · [paper](https://arxiv.org/abs/2505.03841) · library folder `01-safety-critical-control`

<p align="center"><img src="../assets/papers/soft-robot-contact-cbf.svg" alt="Whiteboard animation: Contact-aware safety in soft robots with high-order CBFs" width="100%"></p>

**Goal.** Limit contact force anywhere along a soft robot's body, not only at the tip.

**Headline claim.** Whole-body contact-force bounds via HOCBF + HOCLF

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A planar soft robot touches objects along its whole body | A piecewise-constant-strain soft robot can touch obstacles anywhere along its body, not only at the tip. |
| Step 2 | A smooth separating-axis distance makes a barrier | They smooth the separating-axis test with log-sum-exp so it is differentiable and conservative, giving a barrier on clearance. |
| Step 3 | High-order CBFs cap contact force, CLFs track goals | High-order CBF constraints bound contact force from ISO/TS 15066 limits while CLFs pull towards the goal, in one QP. |
| Step 4 | Planar simulation; 1.5 to 3x faster than smooth SAT | Demonstrated in planar simulation only; the smoothed test runs faster than the earlier smooth version at most sizes. |
| 📊 Results | Distance-test solve time, N = 8 (ms) | Plain SAT: **0.007**; DCSAT (theirs): **0.023**. Source: Table I (hardware and trial count not given). At N = 8 the plain test is faster than the new smooth one, despite the 'faster' headline. |
| ⚠️ Flaw | The barrier h^2 - r^2 also counts deep penetration as safe | b = h squared minus r squared is non-negative when h is very negative, so penetrated states pass; one plot shows the containment barrier violated. |
| 💡 Fix | Signed barriers, hardware forces, and absolute numbers | Use a signed barrier, report absolute forces and trial counts, and test on hardware; our shield acts on a measured force, not a geometric proxy. Fix for the paper itself: Use a signed barrier (h − r); Report absolute forces, solve times, trial counts; Hardware test. |

---

<a id="conformal-predictive-safety-filter"></a>
## Conformal predictive safety filter for RL

*Strawn, Ayanian, Lindemann, arXiv 2306.02551 (2023)* · [paper](https://arxiv.org/abs/2306.02551) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/conformal-predictive-safety-filter.svg" alt="Whiteboard animation: Conformal predictive safety filter for RL" width="100%"></p>

**Goal.** Make a learned (RL) navigation policy safe around moving people using predicted paths.

**Headline claim.** Collisions cut by about 80% vs GA3C

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | An RL robot navigates among moving agents | A frozen RL navigation policy (GA3C) moves among simulated agents in Collision Avoidance Gym at 10 Hz. |
| Step 2 | An LSTM predicts the other agents' paths | A two-layer LSTM predicts each agent's trajectory 7 steps ahead. |
| Step 3 | Conformal prediction puts a radius around each prediction | Calibration on 1,000 trajectories gives per-step radii with an overall miss probability of delta = 0.01. |
| Step 4 | A learned filter keeps the robot outside the radii | A small network adjusts the RL action to stay at least radius plus 0.5 m from predicted agents; 1,000 test runs per crowd size. |
| 📊 Results | Collisions / failures out of 1,000 runs (4 agents) (count) | GA3C collisions: **49**; + filter: **10**; ORCA failures: **27**; + filter: **15**. Source: Table I, N = 4. Real reductions (−80% and −44%), but the abstract says −67% for ORCA, and there is one training run. |
| ⚠️ Flaw | Calibrated on data the filter itself changes; one training run | Agents react to the robot, so filtering shifts the distribution the radii were calibrated on; no seeds or variance, and one stated percentage does not match its table. |
| 💡 Fix | Adapt the calibration online (ACI), as in our Thm 4 | Online adaptive conformal updates do not need exchangeability, which is why Thm 4 uses them. Fix for the paper itself: Weighted or adaptive conformal prediction for closed-loop shift; Seeds and CIs; Correct the 67% figure. |

---

<a id="conformal-decision-policies"></a>
## Safe decentralised multi-agent control with conformal decision policies

*Huriot, Sibai, arXiv 2409.18862 (2024)* · [paper](https://arxiv.org/abs/2409.18862) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/conformal-decision-policies.svg" alt="Whiteboard animation: Safe decentralised multi-agent control with conformal decision policies" width="100%"></p>

**Goal.** Keep a robot safe among pedestrians predicted by a black-box model, learning caution online.

**Headline claim.** Conformal CBF constraint with online lambda

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A robot walks through real pedestrian tracks | A double-integrator robot crosses scenes from the Stanford Drone Dataset, with pedestrians predicted by a black-box model. |
| Step 2 | A conformal variable lambda is learned online | Each period, lambda moves by eta times (target loss minus observed loss), like adaptive conformal inference. |
| Step 3 | Lambda tightens the pairwise CBF constraints | Lambda enters each robot–pedestrian barrier constraint, making the robot more cautious when predictions miss. |
| Step 4 | 0 collisions vs 14 for the plain predictor | With target −0.4 there are no collisions, against 14 without learning, but goal time rises from 13.9 to 19.2 s. |
| 📊 Results | Collisions in the SDD scenes (count) | Prediction, no learning: **14**; Ground truth, no learning: **13**; Theirs, target −0.4: **0**; Theirs, target +0.4: **18**. Source: Table I (one run per setting). Safety depends strongly on the target setting, and goal time rises from 13.9 to 19.2 s. |
| ⚠️ Flaw | Guarantee bounds an average loss, not collisions; one run each | The theorem bounds the average loss; the paper itself says it does not guarantee collision avoidance; n = 1 per setting and table/text mismatches. |
| 💡 Fix | Tie the guarantee to the safety event and repeat runs | Our Thm 4 ties the conformal event directly to the barrier, so the frequency bound is on violations themselves. Fix for the paper itself: Bound violations directly; Repeat with seeds; Estimate the constants used in Thm 2. |

---

<a id="conformal-risk-control-hri"></a>
## Safe probabilistic planning for HRI with conformal risk control

*Gonzales, Mizuta, Leung, Ratliff, arXiv 2603.10392 (2026)* · [paper](https://arxiv.org/abs/2603.10392) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/conformal-risk-control-hri.svg" alt="Whiteboard animation: Safe probabilistic planning for HRI with conformal risk control" width="100%"></p>

**Goal.** Plan robot motion around humans with a calibrated safety margin.

**Headline claim.** Per-step probabilistic safety

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A robot plans around simulated humans | A unicycle robot navigates around humans generated by a diffusion model, with unknown human policy. |
| Step 2 | Conformal risk control calibrates a safety margin | Non-exchangeable conformal risk control sizes a margin on the barrier prediction error. |
| Step 3 | An LSTM predicts the margin online | A two-layer LSTM predicts the margin at each step instead of a fixed calibrated value. |
| Step 4 | Collisions 3.0% vs 38.8% for CBF-QP | Across 500 multi-agent runs, collisions fall to 3.0%, but goal success also drops from 96.4% to 84.8%. |
| 📊 Results | Multi-agent collision rate (500 runs) (%) | CBF-QP: **38.8**; MPPI: **34.4**; Fixed CRC: **10.2**; Online CRC (theirs): **3**. Reference line: claimed α = 1%. Source: Table I. A big improvement, but still three times the 1% the guarantee promises; safety violations reach 53%. |
| ⚠️ Flaw | Claims 99% per-step safety; measured violations reach 53% | Safety violations of 53.2% (multi-agent) and collisions of 2–3% are far above alpha = 0.01, and the LSTM margin is not itself calibrated. |
| 💡 Fix | Report realised miscoverage and keep the calibrated quantity in the loop | If a learned model sets the margin, recalibrate its output; P5 reports realised against nominal rates. Fix for the paper itself: Calibrate the deployed margin; Report realised vs nominal rates with CIs. |

---

<a id="sparc"></a>
## SPARC: prediction-based safe control with coupled agents

*Wang, Wang, Li, Yin, arXiv 2410.15660 (2024)* · [paper](https://arxiv.org/abs/2410.15660) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/sparc.svg" alt="Whiteboard animation: SPARC: prediction-based safe control with coupled agents" width="100%"></p>

**Goal.** Stay safe when another agent's motion depends on yours (a car and a pedestrian).

**Headline claim.** Joint-distribution conformal regions for coupled agents

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A car approaches a crossing pedestrian | A one-dimensional vehicle crosses an 84 m road with a pedestrian whose motion depends on the car's state. |
| Step 2 | A neural predictor forecasts the pedestrian | A neural network predicts the pedestrian's next position from the joint state. |
| Step 3 | Conformal regions over the joint state | Conformal prediction over the augmented joint state gives a confidence region for the pedestrian. |
| Step 4 | A CBF filter keeps the car outside the region | A barrier-function filter uses the region to keep the car safe. |
| 📊 Results | No numbers plotted | Results section not visible in our read; no numbers were extracted. |
| ⚠️ Flaw | Proves one step, claims all future steps; per-coordinate vs joint coverage | Prop 2 covers only the next step while the problem asks for all future times, and per-coordinate 1-alpha regions are combined without a correction. |
| 💡 Fix | Union bounds or a frequency statement over the horizon | State the horizon guarantee honestly, as Thm 4 does with a frequency bound and R. Fix for the paper itself: Bonferroni or joint calibration; Horizon-level statement; Multi-agent experiments. |

---

<a id="time-aware-cp-planning"></a>
## Time-aware motion planning with conformal prediction

*Liang et al., arXiv 2511.18170 (2025)* · [paper](https://arxiv.org/abs/2511.18170) · library folder `02-uncertainty-and-conformal`

<p align="center"><img src="../assets/papers/time-aware-cp-planning.svg" alt="Whiteboard animation: Time-aware motion planning with conformal prediction" width="100%"></p>

**Goal.** Plan through time among moving obstacles whose predictions are wrong.

**Headline claim.** Distribution-free safety for long-horizon planning

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A robot plans among moving obstacles with wrong predictions | Obstacle trajectories are predicted with errors, and the robot must plan through time. |
| Step 2 | Conformal margins indexed by confidence | Conformal prediction gives safety margins for each confidence level. |
| Step 3 | A global planner and a local RRT use the margins | CP-SIPP plans globally; ACP-RRT replans locally with an adaptive quantile. |
| Step 4 | One run: plain RRT collides, ACP-RRT does not | Results are qualitative figures; one example shows a baseline collision avoided. |
| 📊 Results | Their horizon bound with 50 steps at 95% each (probability) | Per-step coverage: **0.95**; Bound: 1 − 50 × 0.05: **-1.5**. Reference line: 0 (a probability can't go lower). Source: Thm 1, our arithmetic. The guarantee becomes negative, i.e. empty, for long horizons. |
| ⚠️ Flaw | The horizon bound goes negative: 1 - 50 x 0.05 = -1.5 | With 50 steps at 95% each, the union bound in Thm 1 is vacuous; there are no success rates or trial counts. |
| 💡 Fix | Measure success over many runs; use non-vacuous horizon bounds | Report statistics, and use bounds that stay meaningful over long horizons, such as frequency bounds. Fix for the paper itself: Monte-Carlo success rates; Non-vacuous horizon bound; Fix the p-value definition. |

---

<a id="vidp"></a>
## VIDP: variable impedance diffusion policy

*Khalil, Fernandes, Kwok, Lin, Hu, arXiv 2608.06210 (2026)* · [paper](https://arxiv.org/abs/2608.06210) · library folder `03-contact-force-and-compliance`

<p align="center"><img src="../assets/papers/vidp.svg" alt="Whiteboard animation: VIDP: variable impedance diffusion policy" width="100%"></p>

**Goal.** Learn when a robot should be soft or stiff from demonstrations, without a force sensor.

**Headline claim.** Variable stiffness learned without force sensing

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Collect about 300 handheld demos per task, no force sensor | Demonstrations are recorded with a handheld UMI gripper: poses only, no forces. |
| Step 2 | Where demos vary, be soft; where they agree, be stiff | Demonstrations are clustered; directions with large variance are mapped to low stiffness. |
| Step 3 | A diffusion policy outputs pose and stiffness | A diffusion policy predicts both the next poses and the stiffness, run on a Franka with real-time chunking. |
| Step 4 | 20 rollouts per method on 3 tasks | Peg-in-hole 80% (same as the stiff baseline), pulley 70% vs 40%, cable routing 75% vs 60%. |
| 📊 Results | Success out of 20 rollouts (%) | Pulley: VIDP: **70**; Pulley: Compliant: **40**; Cable: VIDP: **75**; Cable: Compliant: **60**; Peg: VIDP: **80**; Peg: Stiff: **80**. Source: Sec. V, 20 rollouts each. With 20 rollouts, 70% vs 40% has overlapping 95% CIs (48–85% vs 22–61%), and peg-in-hole is a tie. |
| ⚠️ Flaw | 20 rollouts: 70% vs 40% has overlapping 95% CIs | Pulley 14/20 has a 95% interval of 48–85%, and 8/20 has 22–61%; peg-in-hole shows no gain, yet the abstract says 'significantly'. |
| 💡 Fix | More rollouts and paired tests; measure force on all trials | Report forces on failed trials too and test significance; our P5 uses paired designs with CIs. Fix for the paper itself: More rollouts and paired tests; Report forces on all trials; Ablate the clustering and stiffness map. |

---

<a id="passive-vic-ultrasound"></a>
## Passive variable impedance control for ultrasound

*Beber, Lamon, Nardi, Fontanelli, Saveriano, Palopoli, arXiv 2309.14893 (2023)* · [paper](https://arxiv.org/abs/2309.14893) · library folder `03-contact-force-and-compliance`

<p align="center"><img src="../assets/papers/passive-vic-ultrasound.svg" alt="Whiteboard animation: Passive variable impedance control for ultrasound" width="100%"></p>

**Goal.** Control probe force on a body with varying stiffness while staying passive (energy-safe).

**Headline claim.** Force tracking 'as good as a force control' with VS-CF

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | UR3e with a force sensor presses a chest phantom | A UR3e with a SensONE force sensor indents a COVID-19 chest phantom. |
| Step 2 | Fit a Hunt-Crossley tissue model at each spot | Tissue parameters are fitted from force data and interpolated across the body with a Gaussian process. |
| Step 3 | Tune stiffness online; an energy tank keeps it passive | A QP adjusts stiffness each step, and an energy tank limits how much energy the controller can inject. |
| Step 4 | Compare with constant-stiffness and constant-force control | Two variable-stiffness variants are compared with constant-stiffness and force controllers, with and without disturbances. |
| 📊 Results | No numbers plotted | No trial counts or controller-comparison numbers were visible; only tissue-model fit residuals. |
| ⚠️ Flaw | Baseline gains differ: kp 0.05 vs 0.3; no trial counts | The constant-stiffness baseline used much lower gains, so the comparison is confounded, and no repeats or variance are visible. |
| 💡 Fix | Matched tuning and repeated trials | Tune baselines to equal performance, repeat trials, and measure the energy flow that passivity claims. Fix for the paper itself: Match baseline tuning; Repeat trials; Measure tank energy. |

---

<a id="ppt-contact-safe-rl"></a>
## PPT: contact-safe RL with ProMPs and energy tanks

*Huang, Gong, Yang, Ren, Figueredo, arXiv 2511.13459 (2025)* · [paper](https://arxiv.org/abs/2511.13459) · library folder `04-safe-and-real-world-rl`

<p align="center"><img src="../assets/papers/ppt-contact-safe-rl.svg" alt="Whiteboard animation: PPT: contact-safe RL with ProMPs and energy tanks" width="100%"></p>

**Goal.** Make reinforcement learning safe in contact by limiting the power it can inject.

**Headline claim.** Better success, smoothness and energy safety than step-wise baselines

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Represent motions as probabilistic movement primitives | Trajectories are ProMPs: a weighted sum of basis functions with a Gaussian prior on the weights. |
| Step 2 | PPO learns small corrections to the weights | Reinforcement learning (PPO) learns residual updates to the ProMP weights. |
| Step 3 | An energy tank scales actions to cap power | An energy-tank factor scales the commanded action so power stays within budget, tracked by an impedance controller. |
| Step 4 | Franka: box pushing and maze sliding | Trained in simulation and run on a Franka: success 89% vs 60% for a step-wise baseline. |
| 📊 Results | Real maze: success rate (%) | Step-wise baseline (ST): **60**; PPT (theirs): **89**. Source: Real-world table (trial count not reported). Better (and P95 wrench 8.5 vs 11.2 N), but trial counts are missing and overload still happens 2.3% of the time. |
| ⚠️ Flaw | 'Reliably enforces' the budget, yet overload happens 2.3% of the time | Overload persists, real-world trial counts are not reported, and the baseline gets extra regularisation that PPT does not. |
| 💡 Fix | State the guarantee as a frequency and report n | A frequency bound with a measured rate, like Thm 4's, is the honest form. Fix for the paper itself: Report n and CIs; State the overload rate as the guarantee. |

---

<a id="fr-vla"></a>
## FR-VLA: implicit force reasoning VLA

*He et al., arXiv 2610.25981 (2026)* · [paper](https://arxiv.org/abs/2610.25981) · library folder `05-vla-and-generative-policies`

<p align="center"><img src="../assets/papers/fr-vla.svg" alt="Whiteboard animation: FR-VLA: implicit force reasoning VLA" width="100%"></p>

**Goal.** Teach a VLA when force matters, not just how much force there is.

**Headline claim.** Force relevance inferred from vision–language context

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Label contact phases from force data | Demonstration phases (free motion vs contact) are labelled offline from force and gripper state. |
| Step 2 | The VLA predicts the phase from vision and language | Learnable force query tokens let the vision-language model predict which phase it is in. |
| Step 3 | The phase decides how much the force tokens count | A signed admission score raises or lowers attention to tokenised 6-D wrench history. |
| Step 4 | UR5e/UR3e: 5 tasks, 20 trials per method | Mean success 58.3% across six stages, about 21 points over the best baseline. |
| 📊 Results | Mean success across six stages (%) | Best baseline (implied): **37.5**; No admission gate: **35**; No tokenizer: **40**; FR-VLA: **58.3**. Source: Main results and ablations, 20 trials per cell. A large gain, but with 20 trials per cell and no force limits checked. |
| ⚠️ Flaw | No force limits or safety analysis for contact tasks | Success rates only, with no variance, and failures cluster at contact onset and release, which is where force spikes happen. |
| 💡 Fix | Wrap it in a force shield | This is the policy class Thm 4 is built for: keep the VLA, add a delay-aware force barrier underneath. Fix for the paper itself: Report peak forces and limits; CIs; Classical impedance baseline. |

---

<a id="route-guided-cbf-repair"></a>
## Route-guided CBF-QP repair for VLAs

*Park et al., arXiv 2611.01713 (2026)* · [paper](https://arxiv.org/abs/2611.01713) · library folder `05-vla-and-generative-policies`

<p align="center"><img src="../assets/papers/route-guided-cbf-repair.svg" alt="Whiteboard animation: Route-guided CBF-QP repair for VLAs" width="100%"></p>

**Goal.** Fix VLA actions that would hit obstacles without derailing the task.

**Headline claim.** Route guidance improves CAR, TSR and SafeSuccess over AEGIS

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | A VLA (pi 0.5) proposes an action chunk | The pretrained VLA predicts a short chunk of actions from image and instruction. |
| Step 2 | If the path hits an obstacle, plan a detour | The chunk is integrated into a path; if it is blocked, left and right detour routes are built and scored. |
| Step 3 | A CBF-QP follows the detour and stays safe | A QP stays close to the VLA action, is pulled toward the detour, and keeps a hard barrier constraint. |
| Step 4 | SafeLIBERO: SafeSuccess 47.2% to 49.7% | Small average gains over AEGIS, worse on the Goal suite, and 7.8% slower. |
| 📊 Results | SafeSuccess on SafeLIBERO (%) | AEGIS, average: **47.19**; Theirs, average: **49.69**; AEGIS, Goal suite: **73.75**; Theirs, Goal suite: **67.5**. Source: Table I (episode totals not stated). +2.5 points on average, but worse on the Goal suite, and no variance is given. |
| ⚠️ Flaw | Gains of 1.5–2.5 points with unknown n; worse on one suite | No variance or episode totals, ablation gaps of under 2 points, and the 'recovery' claim rests on one example. |
| 💡 Fix | Report n and CIs; add delay and contact | Obstacles are known ellipsoids with no delay or contact; Thm 4 handles the contact-force side. Fix for the paper itself: Episode totals and CIs; Parameter sensitivity; Quantitative recovery metric. |

---

<a id="libero-pro"></a>
## LIBERO-PRO: robust evaluation of VLAs

*Zhou et al., arXiv 2510.03827 (2025)* · [paper](https://arxiv.org/abs/2510.03827) · library folder `05-vla-and-generative-policies`

<p align="center"><img src="../assets/papers/libero-pro.svg" alt="Whiteboard animation: LIBERO-PRO: robust evaluation of VLAs" width="100%"></p>

**Goal.** Test whether VLA benchmark scores reflect real generalisation or memorisation.

**Headline claim.** High LIBERO scores reflect memorisation

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Swap, move or remove the target objects | They perturb LIBERO tasks: objects, initial positions, instructions and environments. |
| Step 2 | Run OpenVLA, pi0 and pi0.5 | Three VLAs are evaluated with 50 episodes per task. |
| Step 3 | Scores fall from over 90% to 0% | Models that score over 90% on LIBERO collapse under the perturbations. |
| Step 4 | Conclusion: they memorise, not generalise | They argue that LIBERO scores reflect memorisation. |
| 📊 Results | Success under object-position change (%) | OpenVLA: **0**; pi0: **0**; pi0.5: **38**. Reference line: LIBERO score (over 90%). Source: Sec. 4, 50 episodes per task. Models that score over 90% on standard LIBERO mostly collapse when objects move. |
| ⚠️ Flaw | Memorisation inferred from behaviour only; unequal checkpoints | OpenVLA uses four suite-specific checkpoints and pi0 one; no seeds or CIs; units of displacement undefined. |
| 💡 Fix | Matched checkpoints, CIs, and internal analysis | For us: the rig evaluation must include perturbations, not only held-out episodes. Fix for the paper itself: Matched checkpoints; Seeds and CIs; Define perturbation units. |

---

<a id="libero-plus"></a>
## LIBERO-Plus: robustness analysis of VLAs

*Fei et al., arXiv 2510.13626 (2025)* · [paper](https://arxiv.org/abs/2510.13626) · library folder `05-vla-and-generative-policies`

<p align="center"><img src="../assets/papers/libero-plus.svg" alt="Whiteboard animation: LIBERO-Plus: robustness analysis of VLAs" width="100%"></p>

**Goal.** Measure how fragile VLAs are to camera, robot, language and scene changes.

**Headline claim.** VLAs are brittle to camera and initial state

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Perturb 7 factors: camera, robot start, language... | Controlled perturbations along seven dimensions of LIBERO tasks. |
| Step 2 | Evaluate 10 open VLA checkpoints | Ten models are run under each perturbation. |
| Step 3 | OpenVLA: 76.5% to 1.1% when the camera moves | Camera viewpoint and robot initial state are the most damaging. |
| Step 4 | Fine-tune on 20,000 perturbed trajectories | Fine-tuning on generated data raises one model from 67.9 to 79.5. |
| 📊 Results | OpenVLA success: original vs camera moved (%) | Original LIBERO: **76.5**; Camera perturbed: **1.1**. Source: Main table. Moving the camera almost completely breaks the policy. |
| ⚠️ Flaw | 'Models ignore language' tested on one model only | Blank-instruction and compositional tests used only OpenVLA-OFT; fine-tuned and tested on the same perturbation generators. |
| 💡 Fix | Test claims on all models; hold out generators | For us: Area 7 issue 8 (language) needs a proper test, not an assumption. Fix for the paper itself: Run the language test on all models; Hold out perturbation generators. |

---

<a id="r3m"></a>
## R3M: universal visual representation for manipulation

*Nair, Rajeswaran, Kumar, Finn, Gupta, arXiv 2203.12601 (2022)* · [paper](https://arxiv.org/abs/2203.12601) · library folder `07-vision-encoders-and-optical-flow`

<p align="center"><img src="../assets/papers/r3m.svg" alt="Whiteboard animation: R3M: universal visual representation for manipulation" width="100%"></p>

**Goal.** Build one reusable visual encoder for robot learning from human videos.

**Headline claim.** R3M beats training from scratch by over 20% and CLIP/MoCo by over 10%

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Pretrain on 3,500 hours of human video (Ego4D) | A ResNet-50 is pretrained on Ego4D egocentric video. |
| Step 2 | Time-contrastive + language alignment + sparsity | Losses pull nearby frames together, align video with language, and keep features sparse. |
| Step 3 | Freeze it; train behaviour cloning on top | The encoder is frozen and policies are trained by imitation on 12 simulated and 5 real tasks. |
| Step 4 | Sim average 62.4%; real 56% vs CLIP 24% | Beats CLIP and MoCo in simulation and on a small real-robot study. |
| 📊 Results | Franka Kitchen success (frozen encoders) (%) | MVP: **27**; MoCo-Ego4D: **42**; R3M: **53.1**. Source: Sim results, 3 seeds. R3M wins in simulation; best checkpoints were chosen on the evaluation score, which is optimistic. |
| ⚠️ Flaw | Best checkpoint picked by online score; real tests n=10, one baseline | Model selection on the evaluation score is optimistic, and real-world results have no variance and one baseline. |
| 💡 Fix | Our Prop 1: an encoder cannot add information the frame lacks | Encoder swaps change representation, not observability; P1 tests that on our rig. Fix for the paper itself: Fixed-step or validation-based selection; Fine-tuning arm; Real-world CIs. |

---

<a id="usf-mae"></a>
## USF-MAE: ultrasound foundation model

*Megahed et al., arXiv 2510.22990 (2025)* · [paper](https://arxiv.org/abs/2510.22990) · library folder `07-vision-encoders-and-optical-flow`

<p align="center"><img src="../assets/papers/usf-mae.svg" alt="Whiteboard animation: USF-MAE: ultrasound foundation model" width="100%"></p>

**Goal.** Pretrain a general-purpose ultrasound image encoder without labels.

**Headline claim.** Consistently outperforms CNN/ViT baselines and UltraSam

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Gather 374,192 frames from 46 public datasets | OpenUS-46: public ultrasound datasets, overlays removed and resized. |
| Step 2 | Masked autoencoder pretraining (ViT) | A ViT encoder learns to reconstruct masked patches, for 100 epochs. |
| Step 3 | Fine-tune on three classification tasks | Breast, ovarian tumour and GIST datasets are used for fine-tuning. |
| Step 4 | F1 81.6, 79.6, 82.4 | It beats CNN and ViT baselines on two of three tasks. |
| 📊 Results | F1 on downstream classification (F1) | BUS-BRA: UltraSam: **87.5**; BUS-BRA: USF-MAE: **81.6**; MMOTU-2D: USF-MAE: **79.6**; GIST514: USF-MAE: **82.4**. Source: Results tables (single runs). Loses on one of three tasks, and the test datasets appear in its pretraining list. |
| ⚠️ Flaw | The test datasets appear in the pretraining list | BUS-BRA, MMOTU-2D and GIST514-DB are listed as pretraining sources, contradicting 'no downstream data used'. |
| 💡 Fix | Exclude evaluation sets from pretraining; patient-level splits | For us: any encoder in P1 must be checked for overlap with our phantom data. Fix for the paper itself: Deduplicate pretraining vs evaluation; Patient-level splits; Seeds. |

---

<a id="rayleigh-deviations"></a>
## Deviations from Rayleigh statistics in ultrasonic speckle

*Tuthill, Sperry, Parker, Ultrasonic Imaging 10:81–89 (1988)* · [paper](https://www.hajim.rochester.edu/ece/sites/parker/assets/pdf/20-deviations-from-rayleigh-statistics-in-ultrasonic-speckle.pdf) · library folder `09-ultrasound-physics-and-3d`

<p align="center"><img src="../assets/papers/rayleigh-deviations.svg" alt="Whiteboard animation: Deviations from Rayleigh statistics in ultrasonic speckle" width="100%"></p>

**Goal.** Explain when ultrasound speckle stops following Rayleigh statistics.

**Headline claim.** About five or more random scatterers per pulse width are needed for Rayleigh statistics

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Simulate a pulse hitting random scatterers (1-D) | A Gaussian-enveloped 2.5 MHz pulse is convolved with random scatterer trains. |
| Step 2 | Vary scatterer density; add strong regular scatterers | Few scatterers per pulse width, or a coherent periodic component, are added. |
| Step 3 | Few scatterers: pre-Rayleigh; coherent part: Rician | At least about five scatterers per pulse width give Rayleigh statistics; otherwise the envelope deviates. |
| Step 4 | Envelope detection and log compression also shift it | Processing changes the histogram shape; one clinical liver scan is compared. |
| 📊 Results | No numbers plotted | A modelling paper: its results are histogram shapes, not a single headline number. |
| ⚠️ Flaw | 1-D, first-order statistics only; one clinical scan | No diffraction or elevational beam; correlation (second-order) statistics are not studied. |
| 💡 Fix | Our Prop 2 assumes fully developed speckle: test it | Our simulation found the Gaussian-noise formula off by 1.2–1.5x; envelope statistics like these are the likely cause, so derive Prop 2 for Rayleigh envelopes. Fix for the paper itself: Extend to correlation statistics and 3-D beams. |

---

<a id="defcor-net"></a>
## DefCor-Net: physics-aware deformation correction

*Jiang, Zhou, Cao, Navab, arXiv 2308.03865 (Medical Image Analysis)* · [paper](https://arxiv.org/abs/2308.03865) · library folder `09-ultrasound-physics-and-3d`

<p align="center"><img src="../assets/papers/defcor-net.svg" alt="Whiteboard animation: DefCor-Net: physics-aware deformation correction" width="100%"></p>

**Goal.** Undo the tissue squashing caused by probe pressure, in real time.

**Headline claim.** First learning-based, pixel-wise, real-time deformation correction without reference images

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | KUKA arm with force sensor palpates arms of 6 volunteers | Palpation sequences on forearms and upper arms, 72 image sets. |
| Step 2 | Optical flow between light and pressed frames = 'truth' | RAFT optical flow between a near-zero-force frame and a compressed frame is used as ground truth. |
| Step 3 | A network learns stiffness and undoes the squash | A U-Net predicts a stiffness map; displacement is modelled as quadratic in force. |
| Step 4 | Dice 14.3 to 82.6 at 6 N | Corrected images match the uncompressed anatomy much better. |
| 📊 Results | Dice after correction at 6 N (Dice %) | Compressed image: **14.3**; Corrected (theirs): **82.6**. Source: Abstract/results (mean ± SD: 14.3 ± 20.9, 82.6 ± 12.1). A large improvement, but the 'truth' is itself an optical-flow estimate. |
| ⚠️ Flaw | Ground truth is itself an optical-flow estimate; split may not be by person | RAFT is used as truth without independent displacement measurement, and Dice 14.3 ± 20.9 shows a skewed metric. |
| 💡 Fix | Independent ground truth and subject-level splits | For us: Thm 3's lumen area under force needs a measured, not estimated, reference (Stage 0 collapse curve). Fix for the paper itself: Independent displacement truth (e.g. markers); Leave-one-subject-out. |

---

<a id="resus"></a>
## Reslicing ultrasound for augmentation and vessel reconstruction

*Morales et al., arXiv 2301.07286 (2023)* · [paper](https://arxiv.org/abs/2301.07286) · library folder `09-ultrasound-physics-and-3d`

<p align="center"><img src="../assets/papers/resus.svg" alt="Whiteboard animation: Reslicing ultrasound for augmentation and vessel reconstruction" width="100%"></p>

**Goal.** Create more vessel-segmentation training data by reslicing 3-D ultrasound volumes.

**Headline claim.** RESUS improves segmentation over three alternatives

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Robot scans femoral vessels: phantom and 8 pigs | A robot-held probe scans a gel phantom and eight anaesthetised pigs with tracked poses. |
| Step 2 | Rebuild 3-D volumes, then cut new slices at angles | Volumes are resliced at ±30 degrees to create new training images. |
| Step 3 | Train a U-Net on originals plus reslices | Leave-one-pig-out training of a U-Net segmenter. |
| Step 4 | IoU 0.557 to 0.638 | RESUS beats no augmentation, ImageNet pretraining and standard augmentation on average. |
| 📊 Results | Leave-one-pig-out IoU (average) (IoU) | Common augmentation: **0.408**; U-Net: **0.557**; ImageNet init: **0.592**; RESUS (theirs): **0.638**. Source: Table II. Best on average, but not on every pig, and the table's counts do not add up. |
| ⚠️ Flaw | Table counts don't add up; not better on every pig | The per-pig n sum to 8,678, not 14,207; RESUS trails on pigs 2, 5 and 6, yet 'consistently surpasses'. |
| 💡 Fix | Per-pig CIs and corrected counts | For us: reslicing is a cheap way to probe Prop 2's elevational decorrelation from recorded volumes. Fix for the paper itself: Correct counts; Per-pig paired tests. |

---

<a id="precise-repositioning"></a>
## Precise repositioning of robotic ultrasound

*Jiang et al., arXiv 2208.05383 (2022)* · [paper](https://arxiv.org/abs/2208.05383) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/precise-repositioning.svg" alt="Whiteboard animation: Precise repositioning of robotic ultrasound" width="100%"></p>

**Goal.** Resume a robotic scan accurately after the patient's arm moves.

**Headline claim.** Accurate repositioning after rigid arm motion

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | RGB camera segments the arm and watches for motion | A segmentation network compares frames; if Dice drops below 0.95, the scan stops. |
| Step 2 | Register the CT surface to the new arm pose (ICP) | The arm surface is re-registered, and the scan resumes from where it stopped. |
| Step 3 | Confidence map corrects the probe angle | The confidence-map barycentre sets an in-plane rotation. |
| Step 4 | Compensation error 6.1 and 6.9 mm, 20 repeats | Error under the 1 cm acceptance limit on a phantom and two volunteers. |
| 📊 Results | Repositioning error, 20 repeats each (mm) | Case 1: **6.1**; Case 2: **6.9**. Reference line: 1 cm acceptance limit. Source: Results, p = 0.14 between cases. Within the limit, but at 60–70% of it; p = 0.14 does not show the cases are equal. |
| ⚠️ Flaw | Stop threshold (0.95) above mean segmentation Dice (0.94) | Static frames may trigger false stops; errors of 6–7 mm are compared to the probe width; p = 0.14 read as 'no difference'. |
| 💡 Fix | Test false-stop rates; report equivalence properly | For us: loss-of-view recovery needs a measured false-alarm rate (our belief layer). Fix for the paper itself: False-stop analysis; Equivalence test. |

---

<a id="rusopt"></a>
## RUSOpt: probe normalisation with Bayesian optimisation

*Raina et al., arXiv 2310.03406 (2023)* · [paper](https://arxiv.org/abs/2310.03406) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/rusopt.svg" alt="Whiteboard animation: RUSOpt: probe normalisation with Bayesian optimisation" width="100%"></p>

**Goal.** Find the probe angle perpendicular to the skin automatically.

**Headline claim.** 2.4 ± 0.7° (and 2.1 ± 1.3° in the abstract) normal error

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Press the probe at different angles | Constant-force contact at candidate orientations, measured by a wrist force sensor. |
| Step 2 | Score: force along the probe axis vs sideways | A heuristic objective rewards force aligned with the probe axis. |
| Step 3 | Bayesian optimisation picks the next angle | A Gaussian process with expected improvement chooses poses. |
| Step 4 | About 2.4 degrees error on phantoms | Mean angular error to the surface normal of about 2.4 ± 0.7 degrees over 5 runs. |
| 📊 Results | Out-of-plane angle error vs search range (degrees) | ±5°: **1.35**; ±15°: **3.49**. Source: Table I, 5 runs per cell. Error grows with the search range; tested on geometric phantoms only. |
| ⚠️ Flaw | Geometric phantoms only; the score is a heuristic; lambda unspecified | No anatomical or in-vivo test, success is angle not image quality, and the abstract's 2.1 ± 1.3 is not in the table. |
| 💡 Fix | Anatomical tests and image-quality outcomes | For us: probe normalisation is a Stage 0 helper, not a contribution. Fix for the paper itself: Anatomical phantom and volunteers; Image-quality metric. |

---

<a id="spinal-dual-agent"></a>
## Shadow-aware dual-agent RL for spinal sonography

*Li et al., arXiv 2111.02167 (2021)* · [paper](https://arxiv.org/abs/2111.02167) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/spinal-dual-agent.svg" alt="Whiteboard animation: Shadow-aware dual-agent RL for spinal sonography" width="100%"></p>

**Goal.** Navigate a probe to standard spine views with reinforcement learning.

**Headline claim.** Autonomous navigation to three lumbar standard views

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Scan 17 volunteers' lower backs; build 3-D volumes | 51 volumes (41 kept) become simulated patients with a virtual probe. |
| Step 2 | A DQN chooses among 10 probe moves | Deep Q-learning on 4-frame inputs over 5 degrees of freedom. |
| Step 3 | Reward uses acoustic shadows; a second agent recognises views | Shadow-aware rewards plus a pretrained view-recognition agent. |
| Step 4 | 5.2 mm / 5.3 degrees intra-subject; 12.9 mm / 17.5 degrees across | Errors grow sharply on new subjects. |
| 📊 Results | Navigation error to the target view (mm) | Same subject: **5.18**; New subject: **12.87**. Source: Abstract. Error more than doubles on unseen people, and navigation is in replayed volumes. |
| ⚠️ Flaw | Navigation in replayed volumes, not on a robot with a person | Evaluation is simulated; 10 of 51 volumes excluded without criteria; young healthy men only. |
| 💡 Fix | Closed-loop robot tests and stated exclusion criteria | For us: offline replay is not closed loop, same caution as the sonata-groot report. Fix for the paper itself: Closed-loop trials; Exclusion criteria; Diverse cohort. |

---

<a id="hase-drl-navigation"></a>
## Ultrasound-guided robotic navigation with deep RL

*Hase et al., arXiv 2003.13321 (2020)* · [paper](https://arxiv.org/abs/2003.13321) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/hase-drl-navigation.svg" alt="Whiteboard animation: Ultrasound-guided robotic navigation with deep RL" width="100%"></p>

**Goal.** Navigate a probe to the sacrum using only ultrasound images.

**Headline claim.** MS-DQN reaches the sacrum 82.91% of the time

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Record lower-back sweeps from 34 volunteers | A KUKA robot records sweeps; frames are mapped to an 11 × 15 grid. |
| Step 2 | Turn the sweeps into a grid world | Each grid cell holds five frames; moving between cells replays recorded images. |
| Step 3 | DQN with memory plus a stop classifier | MS-DQN adds frame and action memory and a binary stop network. |
| Step 4 | Reaches the sacrum 82.9% of the time | In 5 unseen subjects' grid worlds, from 165 starts each. |
| 📊 Results | Reaching the sacrum (reachability) (%) | V-DQN: **18.3**; M-DQN: **36.97**; Classifier: **59.64**; MS-DQN (theirs): **82.91**. Source: Table II, 5 test subjects. Best result, but only MS-DQN gets the stop classifier, so the comparison is confounded. |
| ⚠️ Flaw | Simulated replay only; baselines lack the stop classifier | No closed-loop robot run, and the gain is confounded because only MS-DQN has the stop classifier. |
| 💡 Fix | Give baselines the same stop rule; test on the robot | For us: compare like with like, one component at a time (the Dual-Rate design). Fix for the paper itself: Stop classifier for all; Robot trials; CIs. |

---

<a id="auto-russ-thyroid"></a>
## Auto-RUSS: reproducibility of robotic thyroid scanning

*Lin et al., Frontiers in Robotics and AI 12 (2025)* · [paper](https://doi.org/10.3389/frobt.2025.1527686) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/auto-russ-thyroid.svg" alt="Whiteboard animation: Auto-RUSS: reproducibility of robotic thyroid scanning" width="100%"></p>

**Goal.** Show that robotic thyroid scanning is more repeatable than human operators.

**Headline claim.** Robot reduces operator-dependent variability

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Franka + force sensor + camera scan the neck | A Franka Panda with a Robotiq F/T sensor holds 2.0 N with a PD controller. |
| Step 2 | Scan phantoms at six speeds, 10 scans each | Phantom scans, plus force-only tests on one healthy volunteer. |
| Step 3 | Compare robot vs 4 experts and 4 non-experts | Coefficient of variation of 4,614 radiomics features, thyroid volume, classifier output. |
| Step 4 | Robot is more repeatable | Feature reproducibility 75.7% vs 73.4% (experts); classifier COV 0.29 vs 0.74–2.01. |
| 📊 Results | Variability of the classifier output (COV, lower is better) (COV) | Robot: **0.29**; Physicians (lowest): **0.74**; Physicians (highest): **2.01**. Source: Results. The robot is far more repeatable, but on identical phantoms with one benign lesion. |
| ⚠️ Flaw | 'Observer consistency' with no ICC or CIs; p = 0.285 used as proof of accuracy | Non-significance is not equivalence; one benign lesion; the robot repeats a fixed protocol on identical phantoms. |
| 💡 Fix | ICC with CIs and an equivalence test | For us: 2.0 N PD force control is a realistic baseline for neck scanning. Fix for the paper itself: ICC and Bland–Altman; Equivalence test. |

---

<a id="us-quality-fm"></a>
## Ultrasound quality metrics from a foundation model

*Huang et al., arXiv 2604.19512 (2026)* · [paper](https://arxiv.org/abs/2604.19512) · library folder `10-robotic-ultrasound`

<p align="center"><img src="../assets/papers/us-quality-fm.svg" alt="Whiteboard animation: Ultrasound quality metrics from a foundation model" width="100%"></p>

**Goal.** Score ultrasound image quality the way clinicians judge it.

**Headline claim.** Better rank correlation than VGG-LPIPS

| Scene | On screen | Narration |
| --- | --- | --- |
| Step 1 | Take features from an ultrasound foundation model | Features at four layers of TinyUSFM. |
| Step 2 | Build reference and no-reference quality scores | Feature-distance and likelihood-based image quality metrics. |
| Step 3 | Check against Dice drops and clinician choices | Clinician two-alternative choices: 72.8% agreement vs 47.2% for VGG-LPIPS. |
| Step 4 | Use the metric to train super-resolution | The same features become a loss for super-resolution. |
| 📊 Results | Agreement with clinicians' choices (%) | VGG-LPIPS: **47.2**; Theirs: **72.8**. Reference line: chance. Source: 2AFC study, 540 pairs (95% CI 68.9–76.4%). Clear gain over a generic metric; the rater count is not stated. |
| ⚠️ Flaw | Circular: evaluated with the backbone it was trained against | The super-resolution model is scored by the same TinyUSFM features used to train it; rater counts are missing. |
| 💡 Fix | Independent evaluators and rater statistics | For us: a learned coupling-quality score must be validated against an independent measure. Fix for the paper itself: Independent evaluators; Report raters and agreement. |

<p align="center"><a href="../README.md">← Back to overview</a></p>
