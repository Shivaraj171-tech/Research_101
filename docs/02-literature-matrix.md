# 02. Literature matrix

Every source used in this repository. All pages were opened on 29 November 2026 unless the tag says otherwise. Key numbers come from the opened page.

Tags:

- **[V]** opened and checked
- **[S]** title confirmed in search results only (page not opened)
- **[R]** recalled from training knowledge

## Safety and execution for chunked, diffusion and VLA policies

| Work | Link | Key content | Stated or observed limitation | Tag |
| --- | --- | --- | --- | --- |
| PACS: Path-Consistent Safety Filtering for Diffusion Policies (Römer, Balletshofer, Thumm, Pavone, Schoellig, Althoff) | [arXiv 2511.06385](https://arxiv.org/pdf/2511.06385) | Reachability-verified, path-consistent slowing or stopping; SSM and PFL (energy) constraints; 1 kHz; Franka FR3; up to 68% higher success than a CBF baseline in sim | No force regulation; contact handled as an energy limit | [V] |
| DASF: Denoising-Time Safety Filtering (anonymous, ICRA 2027 submission) | [project page](https://dasf-project.github.io/) | CBF projection inside denoising; 42.7% joint success-and-safety across 300 sim trials per method | Obstacles only; translation only; qualitative UR3 demo | [V] |
| Safe VLA via Barrier Enhanced Flow Matching (Sinaei, Wu, Ebeigbe) | [arXiv 2607.29569](https://arxiv.org/html/2607.29569) | Log-sum-exp barrier over chunks; Wasserstein bound | Joint-space constraints; no force | [V] |
| VLSA / AEGIS (Hu et al.) | [arXiv 2512.11891](https://arxiv.org/abs/2512.11891v1) | CBF safety constraint layer; SafeLIBERO benchmark; obstacle avoidance improved by over 50% | Collision only; simulation | [V] |
| Route-Guided CBF-QP Repair (Park et al.) | [arXiv 2611.01713](https://arxiv.org/html/2611.01713) | SafeSuccess 49.69% vs AEGIS 47.19% | Simulation only; obstacles | [V] |
| PaCo-VLA (Cao, Li, You) | [arXiv 2606.00515](https://arxiv.org/html/2606.00515) | Passivity shield plus F/T governor; 0.000 vs 0.505 passivity violations | No explicit uncertainty quantification; force thresholds not given | [V] |
| Real-Time Execution of Action Chunking Flow Policies, RTC (Black, Galliker, Levine) | [arXiv 2506.07339](https://arxiv.org/abs/2506.07339v2) | Freeze plus inpaint for asynchronous chunks | No safety or force claims | [V] |
| Bidirectional Decoding, BID (Liu et al.) | [arXiv 2408.17355](https://arxiv.org/abs/2408.17355v4) | Consistency vs reactivity trade-off; test-time sampling | No safety | [V] |
| OA-CBF (Kim, Kee, Panagou) | [arXiv 2504.03038](https://arxiv.org/abs/2504.03038) | Online CBF parameter adaptation under epistemic and aleatoric uncertainty | Simulation; non-contact platforms | [V] |
| CP-NCBF (Tayal, Singh, Jagtap, Kolathaya) | [arXiv 2503.17395](https://arxiv.org/html/2503.17395v2) | Split-conformal verification of neural CBFs | Vehicles, aerial and legged; not contact | [V] |
| FAIL-Detect (Xu et al.) | [arXiv 2503.08558](https://arxiv.org/abs/2503.08558v3) | Failure detection without failure data; conformal | Detects only; no response | [V] |
| FIPER (Römer, Kobras, Worbis, Schoellig) | [arXiv 2510.09459](https://arxiv.org/abs/2510.09459v2) | Embedding OOD plus action-chunk entropy; conformal | Detects only | [V] |
| LIBERO-PRO (Zhou et al.) | [arXiv 2510.03827](https://arxiv.org/html/2510.03827v2) | Models above 90% collapse to 0.0% under generalized perturbation | Simulation benchmark | [V] |
| LIBERO-Plus (Fei et al.) | [arXiv 2510.13626](https://arxiv.org/html/2510.13626v3) | 95% to below 30% under modest perturbations; language often ignored | Simulation benchmark | [V] |
| Control Barrier Functions: Theory and Applications (Ames et al., ECC 2019) | [arXiv 1903.11199](https://arxiv.org/pdf/1903.11199) | Foundational | n/a | [S] |
| Safe Learning in Robotics (Brunke et al.) | [arXiv 2108.06266](https://arxiv.org/abs/2108.06266v1) | Survey | n/a | [S] |

## Contact-rich learning and compliance

| Work | Link | Key content | Limitation | Tag |
| --- | --- | --- | --- | --- |
| Passivity-Centric Safe RL (Zhang, Solak, Hjorth, Ajoudani) | [arXiv 2503.00287](https://arxiv.org/abs/2503.00287) | Passivity constraints in training plus a deployment filter | Energy, not force | [V] |
| PPT: Contact-Safe RL with ProMP and Energy Awareness (Huang et al.) | [arXiv 2511.13459](https://arxiv.org/pdf/2511.13459) | 89% vs 60% maze success; p95 peak wrench 8.5 vs 11.2 N | Empirical force only | [V] |
| Adaptive Compliance Policy (Hou et al.) | [arXiv 2410.09309](https://arxiv.org/abs/2410.09309) | Learns approximate compliance; over 50% better than baselines | "Ill-defined" full compliance; no bound | [V] |
| VIDP (Khalil et al.) | [arXiv 2608.06210](https://arxiv.org/pdf/2608.06210) | Diffusion policy with stiffness; uses RTC | No guarantees; translational stiffness only; 20 rollouts per method | [V] |
| Residual RL for Robot Control (Johannink et al.) | [arXiv 1812.03201](https://arxiv.org/abs/1812.03201v2) | RL residual on a classical controller | Foundational | [V] |
| VICES (Martín-Martín et al.) | [arXiv 1906.08880](https://arxiv.org/abs/1906.08880v2) | Variable impedance action space | Foundational | [S] |
| SERL (Luo et al.) | [arXiv 2401.16013](https://arxiv.org/abs/2401.16013) | Real-world RL suite | n/a | [S] |
| Safe Learning by Constraint-Aware Policy Optimization for Robotic Ultrasound (Duan et al., IEEE T-ASE 22:2349–2360, 2025) | [PDF](https://ira.lib.polyu.edu.hk/bitstream/10397/113798/1/Duan_Safe_Learning_Constraint-aware.pdf) | CMDP with 10 N limit; xArm; spine phantom | Six key locations; fixed limit | [V] |

## Robotic ultrasound

| Work | Link | Key content | Limitation | Tag |
| --- | --- | --- | --- | --- |
| Robotic Ultrasound Imaging: State-of-the-Art and Future Perspectives (Jiang, Salcudean, Navab) | [arXiv 2307.05545](https://arxiv.org/abs/2307.05545v2) | Survey | n/a | [V] |
| Machine Learning in Robotic Ultrasound Imaging (Bi, Jiang et al.) | [arXiv 2401.02376](https://arxiv.org/abs/2401.02376v1) | Annual Review survey | n/a | [S] |
| A Review and Perspective of Techniques for Autonomous Robotic Ultrasound Acquisitions (Qin et al., Sensors 26:2081, 2026) | [MDPI](https://www.mdpi.com/1424-8220/26/7/2081) | Lists open problems: recovery, quality metric, force, deformation, generalization | Review | [V] |
| Breaking the Latency Barrier (Qian et al.) | [arXiv 2511.00983](https://arxiv.org/html/2511.00983v1) | 62 Hz; error under 6.5 mm; reacquisition after 173.2 mm; UR3e; CIRS 057A | Translation only; unstable at 20° | [V] |
| UltraBot (Jiang et al., Nat. Commun. 16:7893, 2025) | [PDF](https://www.nature.com/articles/s41467-025-62865-w.pdf) | 247,297 image-action pairs; 41 unseen volunteers; stage success above 90% | Retries, not runtime recovery | [V] |
| EmbodiedUS-FS (Zhang et al.) | [arXiv 2606.22319](https://arxiv.org/html/2606.22319) | Slow/fast brain; safety shield; recovery 26% to 79% | Synthetic planning data; heuristic triggers | [V] |
| Auto-RUSS thyroid (Lin et al., Frontiers in Robotics and AI 12, 2025) | [Frontiers](https://frontiersin.org/articles/10.3389/frobt.2025.1527686/full) | 2.0 N PD force; COV comparisons with eight physicians | One volunteer; force only; one machine | [V] |
| Defining Robust Ultrasound Quality Metrics via an Ultrasound Foundation Model (Huang et al.) | [arXiv 2604.19512](https://arxiv.org/pdf/2604.19512) | Critique of PSNR/SSIM/LPIPS/BRISQUE; NRQ metric | Reconstruction focus | [V] |
| Confidence-driven control of an ultrasound probe (Chatelain, Krupa, Navab) | [ICRA 2015 PDF](https://www.campar.in.tum.de/pub/chatelain2015icra_1/chatelain2015icra_1.pdf) | Confidence-map servoing | Foundational | [S] |
| Automatic Normal Positioning of Robotic Ultrasound Probe (Jiang et al., RA-L 2020) | [PDF](https://campar.in.tum.de/pub/jiang2020ral/jiang2020ral.pdf) | Confidence map plus force | Foundational | [S] |
| Ultrasound-Guided Robotic Navigation with Deep RL (Hase et al.) | [arXiv 2003.13321](https://arxiv.org/pdf/2003.13321) | 82.91% reachability in sim | Simulated environments | [V] |
| VesNet-RL (Bi et al.) | [arXiv 2205.06676](https://arxiv.org/abs/2205.06676) | Sim-trained RL on masks to gel phantoms | Masks discard information | [V] |
| RUSOpt (Raina et al.) | [arXiv 2310.03406](https://arxiv.org/pdf/2310.03406) | Bayesian optimization probe normalization | n/a | [S] |
| SonoSelect (Zhang et al.) | [arXiv 2604.05933](https://arxiv.org/html/2604.05933v2) | Entropy plus coverage next-view selection | Sim only; abstract and Table 2 disagree on cyst coverage | [V] |
| Active inference for cognitive ultrasound (van Sloun, IEEE TUFFC 2024) | [arXiv 2410.13310](https://arxiv.org/pdf/2410.13310) | Information-seeking over beamforming | Not probe motion | [V] |
| Simulating Vein Compressibility for Femoral Access (Manicka et al., JMRR 2027) | [arXiv 2611.12818](https://arxiv.org/pdf/2611.12818) | Vein collapse vs artery patency; 56.4 ms per frame full loop | No flow or pressure; one phantom | [V] |
| Deformation-Aware Robotic 3D Ultrasound (Jiang et al.) | [arXiv 2107.08411](https://ar5iv.labs.arxiv.org/html/2107.08411) | Deformation correction | n/a | [S] |
| TUS-REC2024 challenge | [arXiv 2506.21765](https://arxiv.org/html/2506.21765v1) | Trackerless 3D reconstruction challenge | Not a control benchmark | [S] |

## Vascular access

| Work | Link | Key content | Limitation | Tag |
| --- | --- | --- | --- | --- |
| Deep learning robotic guidance for autonomous vascular access (Chen et al., Nat. Mach. Intell. 2:104–115, 2020) | [Nature](https://www.nature.com/articles/s42256-020-0148-7) | Phantom and animal models | Peripheral vessels | [V] |
| AURA-CVC (Raina et al., IJCARS 2026) | [arXiv 2507.05979](https://arxiv.org/abs/2507.05979) | 2.15 mm reconstruction error; 10 of 10 placements | 10 scenarios; operator feedback | [V] |
| Mendaera Focalist (FDA 510(k)) | [news, 8 Jul 2025](https://medicaleconomics.com/view/mendaera-receives-fda-clearance-for-handheld-robotic-system-for-ultrasound-guided-procedures) | Handheld robotic needle guidance | Autonomy not stated | [V] |
| ROPCA ARTHUR and DIANA (K260190, K260192) | [news, 4 Sep 2026](https://dieurope.com/ultrasound/fda-clears-ropcas-automated-ultrasound-robot-and-ai-software.html) | Supervised automated musculoskeletal ultrasound | Hand and wrist only | [V] |

## UR7e platform

See `05-ur7e-platform.md`.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
