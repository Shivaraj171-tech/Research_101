# 01. Gap analysis: loopholes and drawbacks in current research (2024–2026)

As of 29 November 2026. CONFIDENTIAL: the "Opportunity" lines contain unfiled research ideas.

## How to read this

Each item has four parts:

- **Drawback**: what is missing or broken in the current research.
- **Evidence**: the source, with a tag.
- **Why it matters**: what goes wrong because of it.
- **Opportunity**: what would fix it, and which of our projects uses it (A = contact-safe execution of chunked policies, B = observable-by-design vascular ultrasound).

Tags:

- **[V]** verified on a primary page opened for this work. Numbers quoted are from that page.
- **[R]** recalled from training knowledge, not re-opened. Check before citing.
- **[I]** my inference or argument. Not an established result.
- **[?]** uncertain.

"I found no work that does X" means only that a single-pass search did not find it. It is not proof that none exists. A systematic search is still required before claiming novelty in a paper.

Severity reflects how much the drawback blocks real deployment in contact-rich or medical settings, in my judgment [I]:

- **High**: blocks safe or valid use.
- **Medium**: limits generality or evidence.
- **Low**: an inconvenience.

---

## Area 1. Executing chunked, diffusion and VLA policies safely

### 1.1 Safety filters for generative policies ignore contact force (High)

- **Drawback.** The recent safety-filter line for diffusion, flow and VLA policies constrains obstacles, joint positions or kinetic energy. None that I verified bounds the *normal contact force* during intended contact.
- **Evidence.**
  - [PACS, Römer et al., arXiv 2511.06385](https://arxiv.org/pdf/2511.06385) [V]. Uses reachability with ISO/TS 15066 speed-and-separation (no contact) and power-and-force limiting via a kinetic-energy threshold.
  - [DASF](https://dasf-project.github.io/) [V]. An anonymous ICRA 2027 submission covering obstacle constraints only, translation only.
  - [Barrier-enhanced flow matching, Sinaei et al., arXiv 2607.29569](https://arxiv.org/html/2607.29569) [V]. Joint-space goal constraints.
  - [AEGIS/VLSA, Hu et al., arXiv 2512.11891](https://arxiv.org/abs/2512.11891v1) [V]. Collision.
  - [Route-guided CBF-QP repair, Park et al., arXiv 2611.01713](https://arxiv.org/html/2611.01713) [V]. Ellipsoidal obstacles, simulation only.
- **Why it matters.** In ultrasound, wiping, polishing and insertion, contact is the task, not a hazard to avoid. A filter that only stops or slows motion cannot deliver a bounded force while still doing the task [I].
- **Opportunity (A).** A force-invariance constraint on the contact axis, with a margin from calibrated stiffness and contact-mode uncertainty.

### 1.2 Passivity is treated as if it were force safety (High)

- **Drawback.** Contact-safe learning increasingly uses energy tanks and passivity filters. Passivity guarantees that the controller does not inject net energy. It does not bound peak force. On a stiff surface, force ≈ k·δ, so a small indentation can produce a large force with little energy [I].
- **Evidence.**
  - [PaCo-VLA, Cao et al., arXiv 2606.00515](https://arxiv.org/html/2606.00515) [V]. Claims a "sampled-passive runtime contract", with 0.000 passivity-margin violations versus 0.505 without projection. It adds a separate force/torque governor, but the page gives no force thresholds and no explicit uncertainty quantification.
  - [Passivity-centric safe RL, Zhang et al., arXiv 2503.00287](https://arxiv.org/abs/2503.00287) [V].
  - [PPT, Huang et al., arXiv 2511.13459](https://arxiv.org/pdf/2511.13459) [V]. Reports a 95th-percentile peak wrench of 8.5 N versus 11.2 N, an empirical number with no guarantee.
- **Why it matters.** Clinical and ISO-style limits are stated in force or pressure, not energy. A paper claiming "safe contact" from passivity alone answers a different question [I].
- **Opportunity (A).** Combine passivity (for stability) with an explicit probabilistic force bound, and report both.

### 1.3 Latency methods optimize smoothness, not safety (High)

- **Drawback.** Methods for executing action chunks under inference delay improve smoothness, consistency and throughput, but make no safety or force claims.
- **Evidence.**
  - [RTC, Black, Galliker, Levine, arXiv 2506.07339](https://arxiv.org/abs/2506.07339v2) [V]. Freezes actions that will execute and inpaints the rest. No contact or safety analysis.
  - [BID, Liu et al., arXiv 2408.17355](https://arxiv.org/abs/2408.17355v4) [V]. Covers the consistency-versus-reactivity trade-off.
  - [VIDP, arXiv 2608.06210](https://arxiv.org/pdf/2608.06210) [V]. Uses RTC but reports no latency measurements and no safety guarantees.
  - Our own rig [V, from the sonata-groot report]. Median inference 93.9 ms and maximum 812 ms, against a 55.6 ms step. 4.6% of chunks command 20–30 mm along the contact axis while the probe is stationary.
- **Why it matters.** During an 812 ms stall, a stale chunk keeps executing. If that chunk contains a contact-axis plunge, smooth execution makes it worse, not better [I].
- **Opportunity (A).** A guarantee stated for every delay up to Δ_max, tested across a delay sweep that includes our measured distribution.

### 1.4 Statistical guarantees assume conditions that closed-loop control breaks (High)

- **Drawback.** Conformal and probabilistic guarantees rest on exchangeability between calibration data and deployment. In closed loop, the controller's own actions change the data distribution, so the guarantee can silently fail [R: a known limitation of standard split conformal prediction; I: its application here].
- **Evidence.**
  - [CP-NCBF, Tayal et al., arXiv 2503.17395](https://arxiv.org/html/2503.17395v2) [V]. Conformal-verified neural CBFs, tested on vehicles, aerial and legged robots.
  - [FAIL-Detect, Xu et al., arXiv 2503.08558](https://arxiv.org/abs/2503.08558v3) [V] and [FIPER, Römer et al., arXiv 2510.09459](https://arxiv.org/abs/2510.09459v2) [V]. Both calibrate on successful rollouts only.
  - [OA-CBF, Kim et al., arXiv 2504.03038](https://arxiv.org/abs/2504.03038) [V]. Adapts CBF parameters with a neural ensemble, in simulation on mobile and aerial platforms.
- **Why it matters.** A "1−δ" claim that holds only on the calibration distribution is a loophole reviewers increasingly catch [I].
- **Opportunity (A).**
  - Use calibration that holds under shift, such as adaptive or online conformal methods [R: these exist; verify specific papers before citing].
  - Empirically measure the realized violation rate against the target δ under deliberate distribution shift (new stiffness, new delay).

### 1.5 Failure detectors raise alarms but do not act (Medium)

- **Drawback.** Runtime failure predictors output an alarm. What the robot should do next is left open.
- **Evidence.** FIPER and FAIL-Detect, above [V].
- **Why it matters.** Detection without a verified response does not reduce harm. It hands the problem to a human [I].
- **Opportunity (A, B).** Couple the uncertainty signal directly to the safety margin and to a verified recovery mode.

### 1.6 Evidence is mostly simulation, with few hardware trials (Medium)

- **Drawback.** Many of these papers report no hardware numbers, or small hardware samples.
- **Evidence.**
  - Route-guided CBF-QP: SafeLIBERO simulation only [V].
  - AEGIS: the SafeLIBERO benchmark it introduced, in simulation [V].
  - DASF: qualitative UR3 demonstration only [V].
  - VIDP: 20 rollouts per method across three tasks [V].
  - OA-CBF: simulation only [V].
- **Why it matters.** Safety claims for contact need hardware, because simulated soft contact is approximate [I].
- **Opportunity (A).** Pre-registered hardware trials, with enough rollouts to bound violation rates. For example, showing a violation rate below 1% with 95% confidence needs roughly 300 consecutive violation-free trials (the "rule of three", [R]).

### 1.7 Learned compliance has no guarantees (Medium)

- **Drawback.** Policies that learn stiffness or compliance profiles report better success and lower forces empirically, but give no bound.
- **Evidence.**
  - [Adaptive Compliance Policy, Hou et al., arXiv 2410.09309](https://arxiv.org/abs/2410.09309) [V]. Says computing full compliance from demonstrations is "an ill-defined problem" and uses an approximate profile.
  - VIDP [V]. No safety guarantees, translational stiffness only, and it struggles with visually occluded contacts.
- **Opportunity (A).** Let the policy propose compliance, and let a shield certify it. This is the same split PaCo-VLA makes for passivity, applied to force [I].

### 1.8 VLA benchmarks hide memorization and fragility (Medium; context for A)

- **Drawback.** High benchmark success hides near-total collapse under modest changes.
- **Evidence.**
  - [LIBERO-PRO, Zhou et al., arXiv 2510.03827](https://arxiv.org/html/2510.03827v2) [V]. Models above 90% on standard LIBERO collapse to 0.0% in their generalized setting. They also act nearly unchanged on meaningless instructions.
  - [LIBERO-Plus, Fei et al., arXiv 2510.13626](https://arxiv.org/html/2510.13626v3) [V]. Success drops "from 95% to below 30% under modest perturbations". For OpenVLA-OFT, robot initial-state perturbation costs 59.9 points. Removing the instruction barely changes object-suite performance.
- **Why it matters.** Any learned policy, VLA included, will sometimes output wrong actions, so the execution layer must be safe regardless of policy quality. This is the core argument for Project A being policy-agnostic [I].

### 1.9 Open-loop chunk error measures momentum, not task competence (High; already shown in our report)

- **Drawback.** Offline chunk error on smooth demonstrations rewards extrapolation.
- **Evidence.** The sonata-groot report [V, from the PDF]:
  - copy_last achieves 0.40 mm on the rig.
  - constant_velocity, which reads no image, beats copy_last.
  - On the 2% of chunks where the probe should hold still, every trained policy is worse than not moving.
- **Opportunity (A, B).** All new evaluation is closed loop on hardware. This finding is yours. Cite your own paper and do not re-claim it.

---

## Area 2. Contact-rich control and force sensing

### 2.1 Force-sensing noise floors are rarely reported (Medium)

- **Drawback.** Force-regulation results are reported without the sensor's noise and drift, so a "0.5 N error" can sit inside sensor noise.
- **Evidence.** The UR7e built-in F/T sensor is specified at precision ±3.5 N and accuracy ±4.0 N ([datasheet](https://www.universal-robots.com/manuals/latest/en/datasheets/ur7e/)) [V]. Typical probe forces are around 2–4 N:
  - [Lin et al., Frontiers 2025](https://frontiersin.org/articles/10.3389/frobt.2025.1527686/full) hold 2.0 N [V].
  - Our recordings sit at a median of 3.2–3.8 N [V, PDF].
- **Why it matters.** On our hardware, the datasheet uncertainty is the same size as the target force. Any force claim must be benchmarked against an independent measurement [I].
- **Opportunity (A, B).** Measure σ_F and drift in Stage 0, report it, and make the shield's margin depend on it explicitly.

### 2.2 Impedance control instability in repeated scanning (Medium)

- **Evidence.** Lin et al. 2025 found impedance control "increasingly unstable over repeated scans" and chose a PD controller instead [V].
- **Why it matters.** The textbook choice (impedance) is not automatically right on real setups. It needs stability analysis that accounts for sampling and delay [I].
- **Opportunity (A).** A sampled-data, delay-aware stability argument for the admittance base.

### 2.3 Stiffness and contact mode are assumed, not estimated with uncertainty (Medium)

- **Drawback.** Force controllers assume a stiffness or tune gains per surface. Learning methods infer compliance implicitly. Few quantify uncertainty over stiffness and contact mode (no contact, partial coupling, full coupling) and use it online [I, based on the papers above].
- **Opportunity (A, B).** Online stiffness estimation (recursive least squares) plus a contact-mode belief, both feeding the shield.

---

## Area 3. Autonomous robotic ultrasound

### 3.1 No standard, validated image-quality metric (High)

- **Evidence.**
  - [Qin et al., Sensors 26:2081, 2026](https://www.mdpi.com/1424-8220/26/7/2081) [V]. "No unified, objective standard"; metrics are task-specific and device-dependent.
  - [Huang et al., arXiv 2604.19512](https://arxiv.org/pdf/2604.19512) [V]. PSNR and SSIM are oversensitive to benign brightness changes. VGG-LPIPS and FID use natural-image priors. BRISQUE and NIQE generalize poorly across organs and devices.
- **Why it matters.** Without a validated quality metric, "image-quality-driven control" optimizes a proxy that may not track what clinicians value [I].
- **Opportunity (B).** Validate any quality metric Q against blinded expert ratings on our phantoms before using it as a control objective.

### 3.2 Recovery is retries or heuristics, evaluated on synthetic or self-chosen perturbations (High)

- **Evidence.**
  - [UltraBot, Jiang et al., Nat. Commun. 16:7893, 2025](https://www.nature.com/articles/s41467-025-62865-w.pdf) [V]. Up to three trial runs per participant; failure handling is not described as a runtime policy.
  - [EmbodiedUS-FS, arXiv 2606.22319](https://arxiv.org/html/2606.22319) [V]. Fixed retry count M, then escalation. Planning was evaluated on 1,000 synthetic handbook samples and 1,000 API samples; recovery success rose from 26% to 79% under the authors' own perturbations.
- **Why it matters.** No shared protocol for inducing and scoring loss of view means recovery numbers cannot be compared across papers [I].
- **Opportunity (B).** A published, reproducible loss-of-view protocol (lift-off, tilt step, lateral step, coupling loss), plus belief-triggered recovery with outcome memory.

### 3.3 Servoing is translation-only and fragile to rotation (High)

- **Evidence.** [Qian et al., arXiv 2511.00983](https://arxiv.org/html/2511.00983v1) [V]:
  - 62 Hz closed loop; tracking error under 6.5 mm; reacquisition after 173.2 mm.
  - Scope is limited to 3D translation and excludes X/Y tilts.
  - Stable up to a 15° Z offset, unstable at 20°, failed at 25°.
  - The goal is a static image (NCC similarity), not a vessel model.
- **Why it matters.** Vascular views depend on probe tilt, for example to keep the vessel lumen in plane. Translation-only control cannot hold such a view [I].
- **Opportunity (B).** A 6-DoF probe-to-vessel state with tilt in the loop; compare under 15–30° rotation offsets.

### 3.4 Single-frame ultrasound cannot observe velocity or out-of-plane intent (High; our finding)

- **Evidence.** The sonata-groot report [V, PDF]:
  - Stationary and sweeping frames are nearly identical.
  - Lift-off is bimodal operator intent the image does not contain.
  - A wrist camera is worth −17.6 mm (33.7× the noise floor).
- **Opportunity (B).** Model-based estimation of out-of-plane motion from multi-frame speckle decorrelation (a classical technique [R]) fused with kinematics and force. Do not frame it as "add frames to the VLA", which is your report's own next experiment.

### 3.5 Contact-force set points are chosen empirically; comfort is unmodeled (Medium)

- **Evidence.**
  - Qin et al. 2026 [V]: constant-force settings are often chosen empirically, and comfort is not mapped to force control.
  - UltraBot lowers stiffness when force exceeds a threshold [V].
- **Opportunity (B).** Learn an online model of image quality as a function of force and tilt, with uncertainty, and choose the lowest force that achieves the target quality [I].

### 3.6 Deformation, physiological motion and vessel compression are under-used (Medium)

- **Evidence.**
  - Qin et al. 2026 [V]: motion compensation under non-rigid deformation and breathing remains unresolved.
  - [Manicka et al., JMRR 2027 (in press), arXiv 2611.12818](https://arxiv.org/pdf/2611.12818) [V]. Vein collapse versus arterial patency under probe pressure is a clinical cue. Their simulator has no blood pressure or flow, its full loop takes 56.4 ms per frame (above the 16.7 ms real-time limit), and it was validated on one gel phantom.
  - Deformation-aware robotic 3D ultrasound exists ([arXiv 2107.08411](https://ar5iv.labs.arxiv.org/html/2107.08411)) [title verified via search only].
- **Opportunity (B).** Use controlled compression as an *information-seeking action* to separate vein from artery, rather than a nuisance. This is a strong, physically grounded instance of active sensing [I].

### 3.7 Generalization is narrow: one organ, one machine, one phantom (Medium)

- **Evidence.**
  - Qin et al. 2026 [V]: most systems are tailored to one organ.
  - Lin et al. 2025 [V]: one machine and probe, two phantoms, one volunteer, force-only human test.
  - Qian et al.: one phantom (CIRS 057A) plus a forearm demonstration [V].
- **Opportunity (B).** Test on two phantoms (your vascular and neck phantoms) and pre-register cross-phantom transfer as an endpoint.

### 3.8 RL for probe navigation relies on simplified simulation (Medium)

- **Evidence.**
  - [VesNet-RL, Bi et al., arXiv 2205.06676](https://arxiv.org/abs/2205.06676) [V]. Transfers through binary vessel masks, which discard texture and coupling information.
  - [Hase et al., arXiv 2003.13321](https://arxiv.org/pdf/2003.13321) [V]. 82.91% reachability, in simulated environments built from 34 volunteers.
  - [CN117058267B](https://patents.google.com/patent/CN117058267B/zh) [V]. Patents RL with image-quality rewards in simulation.
- **Opportunity (B).** Use RL only where it beats a model-based or bandit alternative in a direct comparison.

### 3.9 Information-seeking has not reached real probe motion (Medium)

- **Evidence.**
  - [SonoSelect, arXiv 2604.05933](https://arxiv.org/html/2604.05933v2) [V]. Simulation on CT volumes only. Its abstract and Table 2 disagree on cyst coverage (35.13% versus 27.13%).
  - [van Sloun, IEEE TUFFC 2024](https://arxiv.org/pdf/2410.13310) [V]. Active inference over beamforming, not probe pose.
- **Opportunity (B).** Information-gain selection of bounded probe micro-motions under the force shield, on hardware.

### 3.10 LLM or VLA supervisors are validated on synthetic tasks (Medium)

- **Evidence.** EmbodiedUS-FS's planning success rose from 22% (LLM-only) to 74% (full system), on synthetic data [V].
- **Opportunity.** Keep the supervisor deterministic. Use a language model only as an ablation, and measure whether it adds anything [I].

---

## Area 4. Ultrasound-guided vascular access

### 4.1 Validation is on phantoms or animals with small n (High)

- **Evidence.**
  - [Chen et al., Nat. Mach. Intell. 2:104–115, 2020](https://www.nature.com/articles/s42256-020-0148-7) [V]. Phantom and animal models.
  - [AURA-CVC, Raina et al., IJCARS 2026](https://arxiv.org/abs/2507.05979) [V]. 10 simulated clinical scenarios on one commercial phantom, with operator feedback in the needle-guidance module.
- **Why it matters.** 10 out of 10 successes bounds the true failure rate only loosely. The exact one-sided 95% upper bound is about 26% [I: Clopper–Pearson calculation].
- **Opportunity (B).** Focus on view maintenance during a simulated procedure, which allows many more trials per hour than needle insertion.

### 4.2 Phantoms lack physiology (Medium)

- **Evidence.**
  - Manicka et al.: no pressure or flow in their phantom or simulation [V].
  - Our phantoms' properties are not yet characterized [?].
- **Opportunity (B).** Document phantom properties and avoid metrics the phantom cannot support. If budget allows, add a perfused or pulsatile phantom later [I].

### 4.3 Cleared commercial systems are supervised accessories or handheld guidance (Context)

- **Evidence.**
  - [Mendaera Focalist](https://medicaleconomics.com/view/mendaera-receives-fda-clearance-for-handheld-robotic-system-for-ultrasound-guided-procedures) [V]. Handheld robotic needle positioning; FDA 510(k); article dated 8 July 2025; autonomy level not stated.
  - [ROPCA ARTHUR and DIANA](https://dieurope.com/ultrasound/fda-clears-ropcas-automated-ultrasound-robot-and-ai-software.html) [V]. 510(k) K260190 and K260192, reported 4 September 2026. ARTHUR images hand and wrist joints "under healthcare-professional supervision" and is described as an accessory to cleared ultrasound machines.
- **Why it matters.** The realistic near-term regulatory and clinical model is supervised autonomy. This supports Project B's human-supervised scope [I].
- **Caveat.** I found no cleared fully autonomous vascular-access robot, but my search was not exhaustive [?].

---

## Area 5. Evaluation, statistics and reproducibility

### 5.1 No shared closed-loop benchmark for robotic ultrasound (High)

- **Evidence.**
  - Recovery and tracking numbers in Qian et al., EmbodiedUS-FS and UltraBot use different protocols, phantoms and success definitions [V, from each page].
  - Existing shared challenges target reconstruction, not control, for example [TUS-REC2024](https://arxiv.org/html/2506.21765v1) [title verified via search only].
- **Opportunity (B).** Release the loss-of-view and view-maintenance protocol, and the replay data, as a benchmark. This is a citable contribution in its own right [I].

### 5.2 Wrong unit of analysis, aggregate-only reporting, unmeasured noise floors (High)

- **Evidence.** All three are documented in your own report [V, PDF]:
  - The run, not the episode, is the unit of analysis for a training-configuration claim.
  - Chunk-weighted aggregates hide the per-phase picture.
  - A seed-to-seed floor of 0.524 mm invalidated two of your own effects.
- Most papers above report results from a single training run [I: none of the pages I read reported seed replicates].
- **Opportunity (A, B).** Seed replicates for any learned component, per-phase reporting, and mixed-effects models with session and start pose as random effects.

### 5.3 Small, hand-picked hardware trials and missing baselines (Medium)

- **Evidence.** Sections 1.6 and 4.1. Duan et al. ([T-ASE 2025](https://ira.lib.polyu.edu.hk/bitstream/10397/113798/1/Duan_Safe_Learning_Constraint-aware.pdf)) used six key locations on one phantom [V].
- **Opportunity.** Power analysis from a pilot, randomized order, and strong tuned classical baselines.

---

## Area 6. Clinical translation

### 6.1 Phantom success is routinely presented as clinical readiness (Medium)

- **Evidence.**
  - AURA-CVC says its results show "potential for clinical translation", not that translation was achieved [V].
  - Lin et al.'s human test measured force only [V].
  - UltraBot is the notable exception, with 41 unseen volunteers [V].
- **Opportunity (B).** State the evidence gate for each translation phase in advance (Part VI.9 of the main report).

### 6.2 Autonomy level and regulatory class are rarely stated (Medium)

- **Drawback.** Papers say "autonomous" without specifying which steps a human supervises or how autonomy maps to a regulatory pathway [I].
- **Opportunity (B).** Report autonomy per step on a published autonomy scale [R: medical-robot autonomy levels exist; verify the citation], and discuss the regulatory path with your institution.

---

## Area 7. Loopholes in our own sonata-groot report that reviewers will probe

These come from reading your PDF. They are worth fixing before the RSS deadline (Stage 1: 4 December 2026, [V](https://roboticsconference.org/information/cfp/)).

| # | Issue | Where | Suggested fix [I] |
| --- | --- | --- | --- |
| 1 | Bibliography [11] gives arXiv:2307.04080; the record opened for that title is [2307.05545](https://arxiv.org/abs/2307.05545v2) | Bibliography | Correct the identifier |
| 2 | §12.5 says "The noise floor has never been measured" and that the seeded replicate "has not been run", but §7.13 reports the measured seed-42/43 floor of 0.524 mm | §12.5 vs §7.13 | Update §12.5. It reads as stale text written before §7.13 |
| 3 | §1.4 item 3 points to Chapter 8 for the six evaluation failures, but the audit is in Chapter 12 | §1.4 | Check the cross-reference |
| 4 | The noise floor is one seed pair at six checkpoints; the report itself says it "bounds the floor, it does not estimate its distribution" | §7.13 | Add at least one more seed, or soften every "×floor" claim |
| 5 | The deployment domain is 0.09% of the training data, with four held-out rig episodes | §1.2, §8.6 | Present rig results as a case study, not a performance claim |
| 6 | Training uses all phantoms while evaluation filters to the arm phantom | §12.5 | State this in the main results, not only in the audit |
| 7 | ±5° rotation augmentation is applied to B-mode, where it corresponds to no probe motion; the ablation never finished | §12.5 | Run it, or list it as a threat to validity |
| 8 | Language conditioning is untested, yet the held-out-instruction split shows an 8–10% degradation | §12.6, §13 | Drop "language is inert" anywhere it remains |
| 9 | Checkpoints are stamped -dirty and runs are not reproducible from the commit record | §13 | Commit and tag before submission; release configurations |
| 10 | Nothing runs closed loop on the target robot, and the best model needs a camera the rig lacks | §15.1 | Frame the contribution as diagnostic; do not imply deployment |
| 11 | Six references are marked NEEDS-CONFIRMATION | Chapter 2 caveat | Resolve them before submission |

---

## Summary: the five loopholes worth building a PhD on

1. **Contact-force safety for any chunked generative policy under delay** (1.1, 1.2, 1.3, 1.4, 1.8). Project A.
2. **Guarantees that survive closed-loop distribution shift** (1.4, 1.5). Project A's theory core.
3. **Observable-by-design estimation of the probe-to-vessel state** (3.3, 3.4, 3.6). Project B's estimator.
4. **Verified, belief-triggered recovery with a shared loss-of-view benchmark** (3.2, 5.1). Project B's decision layer and benchmark.
5. **Compression as an information-seeking action for vein–artery discrimination** (3.6, 3.9). A distinct, physically grounded Project B paper.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
