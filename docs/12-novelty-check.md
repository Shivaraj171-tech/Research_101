# 12. Novelty check: the closest papers, read in full

Read on 7 December 2026 from the arXiv HTML full text. For AURA-CVC, the last ~15% of the page (its limitations section) did not load, so its limitations are taken from the discussion. Reviewers will compare us with these papers, so this file shows exactly where we overlap and where we differ.

## Bottom line

| Our claim | Closest paper | Overlap | Our defensible difference |
| --- | --- | --- | --- |
| **Thm. 3**: compression identifies vein vs artery, with an optimal and safe excitation | **AURA-CVC** (Raina et al., arXiv 2507.05979) | ⚠️ **High.** They already discriminate vein from artery by compression: a 5 N → 10 N → 5 N force ramp, vessel-area change, then K-means; "veins exhibit greater deformation than arteries under low external pressure." | They use a fixed ramp and clustering, with no error rate, no sample count, no optimal excitation and no enforced force limit ("10 N … considered clinically safe" is asserted, not enforced). We give **a lower bound on compressions for any test**, **the optimal excitation (at the safety boundary)**, **a sequential test with controlled error ε**, and **the coupling between safety margin and information**. **We must cite AURA-CVC as the compression baseline** and present Thm. 3 as the theory that explains and optimises it. |
| Thm. 3 (force as a vessel-identity signal) | **Geng et al.** (arXiv 2407.21394) | Medium. Uses probe force as an input to a segmentation network | Force is *passive* and the key-frame selection is non-causal (it needs the whole video). There is no theory and no compression design: "Deformation magnitude correlates directly with force magnitude" is asserted. Our use of force is active, causal and optimal. |
| **Thm. 4**: conformal CBF shield | **ACP-CBF** (Zhou, Zhang, Luo, arXiv 2407.03569) and **MCA-CQR** (Zhou, Zhang, Lyu, Luo, arXiv 2609.23280) | Medium–high on the *method family*. Both use adaptive conformal prediction inside a discrete-time CBF constraint with time-averaged guarantees | Both are **simulation-only**, on **non-contact** systems (single integrator, unicycle, quadrotor), with **no delay, no action chunks and no learned policy**. ACP-CBF also leans on exchangeability for its per-step claim, which it admits may fail. We work on **contact force** with an **explicit staleness term** for **chunked generative policies**, with **recovery and violation-frequency** guarantees and **hardware** experiments. Cite both. Do not claim "first conformal CBF". |
| Thm. 4 (force barrier, unknown stiffness) | **Guarding Force** (Wang et al., RA-L, arXiv 2405.04859) | Medium. A force CBF with an uncertainty observer on a UR3e | Needs a known disturbance bound β and a prior stiffness and rest position. It runs at 50 Hz via ROS 2–Simulink, has no delay analysis and no learned policy, uses single-axis pressing tests, reports single trials, and its "strict" guarantee is ultimate boundedness. We replace β with online calibration, add staleness, run at 500 Hz, and test chunked policies with repeated trials. |
| Project A architecture (fast force loop + slow image loop) | **Dual-Rate Force-Image Control** (Foster, Zhang, Haque, Nguyen, arXiv 2610.05839) | Medium on architecture | Kinova Gen3 with *no F/T sensor* (force estimated from joint torques); a 1 kHz force loop and 30 Hz image loop; its "guarantee" is a bound on a linearised rotation-to-force error model, not a CBF. Delay reconstruction "had no resolvable effect". No learning, no chunks, no vessels, no out-of-plane estimation. We use a measured F/T channel, a certified shield and learned chunked policies. Cite it as the closest model-based dual-rate controller. |

## What this changes

1. **Thm. 3 is a theory paper, and AURA-CVC is its empirical baseline.** The experiment for prediction P4 should include an *AURA-style* baseline: the fixed 5→10 N ramp with K-means. On the same phantom, report its error rate and compression count against our SPRT at the same safety margin. If our sequential test needs fewer compressions at equal or lower error, that is the headline result.
2. **Do not claim "first to use compression"** or "first conformal CBF". Claim the *bound*, the *optimality at the safety boundary*, the *margin–information coupling*, and *contact-force conformal safety under staleness for chunked policies, on hardware*.
3. **The (1−γ) correction in Thm. 4** (see [docs/11](11-numerical-validation.md)) matches the form MCA-CQR uses. Use the same notation, so reviewers see the standard discrete-time CBF.
4. **Experimental bar from Guarding Force and the dual-rate paper:** both report thin statistics (single trials, or 6–10 pairs). Repeated trials, confidence intervals and an independent force reference will set our work apart.

## Still to read in full

- Mirzaeedodangeh, Shekhtman, Matni, Lindemann, *Robust Conformal CBF and CLF Controllers via Iterative Policy Updates* (arXiv 2606.15366). This is the closed-loop-shift paper, and it may be closer to Thm. 4 than ACP-CBF.
- Manicka et al., *Simulating Vein Compressibility for Femoral Access* (arXiv 2611.12818). Check its collapse model against Thm. 3's $A_v(f)$.
- *Action-Conditioned World Model for Goal Plane Guidance in Robotic Neck Ultrasound* (arXiv 2607.21918). This is the same anatomy as our central-line target.

<p align="center"><a href="../README.md">← Back to overview</a></p>
