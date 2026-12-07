# Appendix A. Original Project A candidate scoring (29 Nov 2026, before the revision)

Superseded by docs/03. Kept for the record. Scores are expert judgments [I], not measurements.

The strongest candidate scores 73.6 of 100, and no direction scores above 7 on novelty, which is the honest picture: every single direction is already well studied, so the contribution has to come from a specific, testable combination on a specific task. All scores are my expert judgments [I], not measurements; challenge any of them with your advisor.

**Weights (sum to 100):** novelty 10, research gap 10, control contribution 10, mathematical depth 8, hardware feasibility 8, publication potential 8, RL contribution 6, manipulator relevance 6, experimental feasibility 6, measurable results 6, simulation feasibility 4, time (higher means less time) 4, risk (higher means lower risk) 4, PhD relevance 4, connection to Project B 4, patent potential 2. Patent potential is weighted lowest on purpose, because chasing claims early distorts research choices [I].

| Rank | Direction | Nov | Gap | Math | Ctrl | RL | Manip | HW | Sim | Exp | Meas | Time | Risk | Pub | PhD | B-link | Pat | **Weighted /100** | Evidence and verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Uncertainty-scheduled safety filter for residual RL in force-regulated contact (A+C+D+F+T) | 6 | 7 | 8 | 9 | 7 | 9 | 7 | 7 | 7 | 8 | 5 | 5 | 7 | 9 | 10 | 5 | **73.6** | Combines a classical base, a residual policy and a CBF filter whose margin follows calibrated uncertainty. Closest prior: OA-CBF (sim, mobile robots), Duan CMDP (fixed limit), Ford app (abandoned). Gap is the contact-force case on hardware with guarantees. Maps 1:1 to probe contact. |
| 2 | Adaptive safety (constraints scheduled by confidence and task phase) | 6 | 7 | 8 | 8 | 6 | 7 | 6 | 7 | 6 | 7 | 5 | 5 | 6 | 8 | 9 | 5 | **67.2** | Strong idea but alone it is a component, not a task; folded into #1. |
| 3 | Safe RL (constrained RL, CBF filters, safe exploration) | 4 | 5 | 9 | 8 | 8 | 7 | 6 | 8 | 6 | 7 | 5 | 5 | 7 | 8 | 7 | 3 | **65.2** | Deep theory, but generic safe RL is very crowded; novelty only when tied to a specific structure such as contact. |
| 4 | Belief-triggered recovery in hybrid contact tasks (B+N+P) | 6 | 7 | 7 | 7 | 5 | 8 | 6 | 6 | 6 | 7 | 5 | 5 | 6 | 8 | 9 | 5 | **65.0** | Recovery as a mode switch triggered by belief over contact mode. Novel on contact tasks, but evaluation design is hard; becomes the core of Project B. |
| 5 | Adaptive manipulation (unknown stiffness and dynamics) | 4 | 5 | 8 | 9 | 4 | 8 | 7 | 7 | 7 | 7 | 6 | 6 | 5 | 7 | 7 | 3 | **63.4** | Classical adaptive and impedance control is mature; contribution is thin unless combined with learning or safety. |
| 6 | Control under delayed or asynchronous sensing | 5 | 6 | 8 | 8 | 4 | 6 | 7 | 7 | 7 | 7 | 6 | 6 | 5 | 6 | 8 | 3 | **63.2** | Real issue for Project B (images about 30 fps vs 500 Hz force), well-founded theory; weaker standalone RL story. |
| 7 | Model-based RL and MPC | 4 | 5 | 8 | 8 | 7 | 8 | 6 | 8 | 6 | 7 | 4 | 5 | 6 | 8 | 6 | 3 | **62.8** | Good sample efficiency; MPC at 500 Hz with contact is hard on a PC; many prior works. |
| 8 | Information-seeking control | 6 | 7 | 8 | 6 | 5 | 6 | 6 | 7 | 6 | 6 | 5 | 5 | 6 | 7 | 8 | 5 | **62.6** | Real gap on hardware, but in Project A the information to seek is thin; stronger in Project B. |
| 9 | Uncertainty-aware manipulation (general) | 5 | 6 | 7 | 7 | 5 | 8 | 6 | 7 | 6 | 6 | 5 | 5 | 6 | 8 | 9 | 4 | **62.6** | Too broad as stated; needs a specific uncertainty and task. Narrowed into #1. |
| 10 | Residual RL on a classical controller | 3 | 4 | 6 | 7 | 7 | 8 | 8 | 7 | 8 | 8 | 7 | 7 | 5 | 7 | 7 | 3 | **62.4** | Safest and most feasible; alone it is incremental since 2018. |
| 11 | POMDP and belief-state control | 5 | 6 | 9 | 7 | 6 | 7 | 5 | 7 | 5 | 6 | 4 | 4 | 6 | 8 | 8 | 3 | **61.4** | Highest math depth, but exact belief planning is intractable at 500 Hz; risk of a theory paper with weak hardware. |
| 12 | Recovery-aware manipulation (general) | 6 | 7 | 5 | 6 | 5 | 7 | 6 | 6 | 6 | 6 | 5 | 5 | 6 | 7 | 9 | 5 | **60.8** | Recovery literature is large and often LLM-based; needs a crisp formal trigger to be new. |
| 13 | Contact-aware force regulation | 3 | 4 | 6 | 8 | 3 | 9 | 7 | 6 | 8 | 8 | 7 | 7 | 4 | 7 | 9 | 3 | **60.4** | Core skill, mature (force mode exists on the robot). A baseline, not a contribution. |
| 14 | Hybrid control (free, contact, sliding, lost) | 4 | 5 | 8 | 8 | 4 | 8 | 6 | 6 | 6 | 6 | 5 | 5 | 5 | 7 | 8 | 3 | **59.6** | Good formal framing, used inside #1 and #4. |
| 15 | Robust manipulation (H-infinity, sliding mode) | 3 | 4 | 8 | 8 | 3 | 8 | 7 | 7 | 7 | 7 | 6 | 6 | 4 | 6 | 6 | 2 | **58.0** | Mature theory; little RL; conservative. |
| 16 | Hybrid force-position coordination | 2 | 3 | 6 | 8 | 2 | 9 | 8 | 6 | 8 | 8 | 7 | 8 | 3 | 6 | 8 | 2 | **57.2** | Textbook (Raibert and Craig era [R]); baseline only. |
| 17 | Offline RL | 4 | 5 | 6 | 4 | 8 | 6 | 7 | 6 | 6 | 6 | 5 | 5 | 5 | 6 | 6 | 2 | **54.6** | Reduces unsafe exploration, but you have little data and offline RL on contact tasks is brittle. |
| 18 | Learning from demonstrations | 3 | 4 | 5 | 4 | 6 | 7 | 7 | 6 | 7 | 6 | 6 | 6 | 5 | 6 | 7 | 2 | **53.0** | Useful for initialization; not a control contribution on its own. |
| 19 | Memory-based control | 5 | 5 | 4 | 4 | 6 | 6 | 7 | 7 | 6 | 5 | 6 | 6 | 4 | 5 | 7 | 4 | **53.0** | Valuable in Project B for recovery choice; in Project A it is weak. |
| 20 | Human-in-the-loop control | 4 | 5 | 4 | 4 | 5 | 6 | 7 | 5 | 6 | 6 | 6 | 6 | 5 | 5 | 8 | 4 | **52.4** | Fits Project B supervision; weak control contribution in Project A. |
| 21 | Hierarchical RL and options | 3 | 4 | 6 | 5 | 7 | 6 | 5 | 7 | 5 | 5 | 4 | 4 | 5 | 6 | 6 | 2 | **49.8** | Hard to train, hard to show gains on one robot; reject for A. |
| 22 | Sim-to-real (domain randomization, system ID) | 2 | 3 | 5 | 5 | 6 | 7 | 6 | 8 | 6 | 6 | 5 | 5 | 4 | 6 | 5 | 2 | **49.0** | Necessary tooling, not a contribution here; reject as a topic. |


| Role | Candidate | Why |
| --- | --- | --- |
| Strongest | #1 Uncertainty-scheduled safety filter for residual RL | Highest control and PhD value, clean hardware task, direct transfer to ultrasound |
| Runner-up | #4 Belief-triggered recovery in hybrid contact tasks | Distinct from #1; becomes Project B's decision layer. (#2 adaptive safety ranks higher but is a component of #1) |
| Safest | #10 Residual RL on a classical controller | Will work on the UR7e, but alone it is incremental. Use it as the fallback for #1 |
| Most ambitious | #11 POMDP and belief-state control | Deepest math, highest risk of no hardware result in two semesters |
| Strongest link to ultrasound | #1 | Probe scanning is force-regulated sliding contact with uncertain stiffness |

**Top 5:** #1 uncertainty-scheduled safety filter for residual RL, #2 adaptive safety, #3 safe RL, #4 belief-triggered recovery, #5 adaptive manipulation.

**Rejected outright:** hierarchical RL (#21) and sim-to-real as a topic (#22), because neither gives a contribution you can show on one robot in two semesters [I].
---

<p align="center"><a href="../../README.md">← Back to overview</a></p>
