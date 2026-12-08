# Safety-critical control

Control barrier functions, discrete-time, sampled-data and delay CBFs, adaptive and learned certificates. The math behind Theorem 4.

**10 papers** · ★★★ must-read · ★★ core · ★ reference · tag **V** verified, **S** check before citing

| | Paper | Authors | Year · Venue | Why it matters to us | Tag |
| :-: | --- | --- | --- | --- | :-: |
| ★★★ | [Control Barrier Functions: Theory and Applications](https://arxiv.org/abs/1903.11199) | Ames et al. | 2019 · ECC | The standard CBF reference; definitions and QP safety filters used throughout. | V |
| ★★★ | [Safety-Critical Control with Input Delay](https://arxiv.org/abs/2112.08445) | Molnar, Kiss, Ames, Orosz | 2021 · arXiv | Predictor-based CBFs under input delay; the starting point for the delay term in Thm. 4. | V |
| ★★★ | [Zero-Order Control Barrier Functions for Sampled-Data Systems with State and Input Dependent Safety Constraints](https://arxiv.org/abs/2411.17079) | Tan, Das, Ames, Burdick | 2024 · arXiv | Sampled-data safety: the gap between a continuous proof and a 500 Hz implementation. | V |
| ★★ | [Discrete Control Barrier Functions for Safety-Critical Control of Discrete Systems with Application to Bipedal Robot Navigation](https://roboticsproceedings.org/rss13/p73.html) | Ayush Agrawal, Koushil Sreenath | 2017 · RSS XIII (doi 10.15607/RSS.2017.XIII.073) | Our shield runs in discrete time at 500 Hz; this is the discrete-time CBF condition. Verified on the RSS proceedings page, 8 Dec 2026. | V |
| ★★ | [Safe Control with Learned Certificates: A Survey of Neural Lyapunov, Barrier, and Contraction Methods](https://arxiv.org/abs/2202.11762) | — | 2022 · IEEE (Xplore 10015199) | If any part of the barrier is learned, this is the map of guarantees. | V |
| ★★ | [Control Barrier Functionals: Safety-critical Control for Time Delay Systems](https://arxiv.org/abs/2206.08409) | — | 2022 · arXiv | State-delay generalization; useful if inference delay enters the state. | V |
| ★★ | [Survey Paper on Control Barrier Functions](https://arxiv.org/abs/2408.13271) | — | 2024 · arXiv | A recent survey to locate newer CBF variants. | V |
| ★★ | [Learning to Adapt Control Barrier Functions Under Epistemic and Aleatoric Uncertainty](https://arxiv.org/abs/2504.03038) | Kim, Kee, Panagou | 2025 · arXiv | Online CBF parameter adaptation; a baseline for adaptive margins. | V |
| ★ | [Tractable Compositions of Discrete-Time Control Barrier Functions with Application to Lane Keeping and Obstacle Avoidance](https://arxiv.org/abs/2004.01858) | — | 2020 · arXiv | Composing several discrete-time constraints (force + workspace). | V |
| ★ | [Contact-Aware Safety in Soft Robots Using High-Order Control Barrier and Lyapunov Functions](https://arxiv.org/abs/2505.03841) | — | 2025 · arXiv | High-order CBFs applied to contact. | V |

Zotero import list: [`../zotero/01-safety-critical-control.txt`](../zotero/01-safety-critical-control.txt)

<p align="center"><a href="../README.md">← Library index</a> · <a href="../../README.md">Repository overview</a></p>
