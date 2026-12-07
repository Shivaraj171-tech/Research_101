# 10. Verified reading list (papers, theses, reports) and where to publish

> **Confidential, private repo.** Compiled 29 Nov 2026.
> **Rule for this list:** every entry below has a link that appeared in a live search result or a page I fetched today.
> - **[V]** means I saw the title and the link myself today; for the rows marked "fetched", I opened the paper page itself to read off the title and authors.
> - **[S]** means the link is real but part of the bibliographic detail (full title, year or venue) comes from my memory. Check these before you cite them.
> - Nothing here is invented. Where I could not confirm a title, I dropped the paper.
>
> Authors are given only where I read them from the paper page. Otherwise the row says "et al." or gives no author.

## A. Robotic ultrasound: surveys and foundations
| # | Paper | Link | Tag | Why it matters to us |
|---|---|---|---|---|
| A1 | Robotic Ultrasound Imaging: State-of-the-Art and Future Perspectives | https://arxiv.org/abs/2307.05545 | V | The field map. Start here for related work. |
| A2 | Machine Learning in Robotic Ultrasound Imaging: Challenges and Perspectives (Bi, Jiang, Duelmer, Huang, Navab) | https://arxiv.org/abs/2401.02376 | V (fetched) | Lists the open learning problems in robotic ultrasound (RUS). |
| A3 | Medical Robotics for Ultrasound Imaging: Current Systems and Future Trends | https://pmc.ncbi.nlm.nih.gov/articles/PMC7898497 (Springer: https://link.springer.com/article/10.1007/s43154-020-00037-y) | V | Hardware and system survey. |
| A4 | A Survey of Autonomous Robotic Ultrasound Scanning Systems | https://pure.kfupm.edu.sa/en/publications/a-survey-of-autonomous-robotic-ultrasound-scanning-systems/ | V | A second survey, useful for cross-checking coverage. |
| A5 | Reinforcement Learning for Ultrasound Image Analysis: A Comprehensive Review | https://arxiv.org/abs/2502.14995 | V | RL in ultrasound (US). |

## B. Robotic vascular access (the Project B core)
| # | Paper | Link | Tag | Why |
|---|---|---|---|---|
| B1 | Deep learning robotic guidance for autonomous vascular access (Chen et al., *Nature Machine Intelligence* 2020) | https://www.nature.com/articles/s42256-020-0148-7 | V | The landmark baseline for autonomous venipuncture. |
| B2 | VeniBot: Towards Autonomous Venipuncture with Semi-supervised Vein Segmentation from Ultrasound Images | https://arxiv.org/abs/2105.12945 | V | Vein segmentation combined with robotic needling. |
| B3 | AURA-CVC: Autonomous Ultrasound-guided Robotic Assistance for Central Venous Catheterization (Raina, Al-Zogbi, ..., Bell, Pandian, Krieger) | https://arxiv.org/abs/2507.05979 | V (fetched) | **Closest prior work to Project B (central line).** |
| B4 | Robotic Ultrasound-Guided Femoral Artery Reconstruction of Anatomically-Representative Phantoms (Al-Zogbi, Raina, Pandian, Fleiter, Krieger) | https://arxiv.org/abs/2503.06795 | V (fetched) | Same group as B3; phantom-based protocol. |
| B5 | Automatic Cannulation of Femoral Vessels in a Porcine Shock Model | https://arxiv.org/abs/2506.14467 | V | In-vivo animal evidence for autonomous cannulation. |
| B6 | Force Sensing Guided Artery-Vein Segmentation via Sequential Ultrasound Images (Geng, Meng, Chen, Cao, Zhao, Zhao, Liu) | https://arxiv.org/abs/2407.21394 | V (fetched) | **Directly overlaps our compressibility idea; we must cite it and differentiate from it.** |
| B7 | Reslicing Ultrasound Images for Data Augmentation and Vessel Reconstruction | https://arxiv.org/abs/2301.07286 | V | Vessel reconstruction and augmentation. |

## C. Probe control: force, deformation, visual servoing, confidence
| # | Paper | Link | Tag | Why |
|---|---|---|---|---|
| C1 | Deformation-Aware Robotic 3D Ultrasound (IEEE RA-L) | https://arxiv.org/abs/2107.08411, https://ieeexplore.ieee.org/abstract/document/9495243 | V | Probe-force deformation correction. |
| C2 | DefCor-Net: Physics-Aware Ultrasound Deformation Correction | https://arxiv.org/abs/2308.03865 | V | A physics prior on the force–deformation relation. |
| C3 | Visuotactile and Explicitly Force-Controlled Robotic Ultrasound for Abdominal Volumetric Reconstruction | https://arxiv.org/abs/2606.05848 | V | Recent force-controlled RUS. |
| C4 | Dual-Rate Force-Image Control with Model-Based Orientation Limits for Robotic Ultrasound | https://arxiv.org/abs/2610.05839 | V | **Recent and close to Project A's dual-rate structure; check for overlap.** |
| C5 | A Passive Variable Impedance Control Strategy with Viscoelastic Parameters Estimation of Soft Tissues for Safe Ultrasonography | https://arxiv.org/abs/2309.14893 | V | Passivity applied to ultrasonography. |
| C6 | Precise Repositioning of Robotic Ultrasound: Improving Registration-based Motion Compensation using Ultrasound Confidence Optimization | https://arxiv.org/abs/2208.05383 | V | Confidence maps used as a control signal. |
| C7 | Intensity-based ultrasound visual servoing: modeling and validation with 2D and 3D probes (Nadeau, Krupa) | https://hal.archives-ouvertes.fr/hal-00854100 | V | Image-Jacobian foundation for US servoing. |
| C8 | Intensity-based direct visual servoing of an ultrasound probe | https://hal.archives-ouvertes.fr/hal-00639689 | V | Earlier conference version of C7. |
| C9 | Ultrasound confidence maps (random walks), Karamalis: code page | https://campar.in.tum.de/Main/AthanasiosKaramalisCode.html | S | The confidence-map algorithm; the original MedIA 2012 paper is from my memory, so verify it. |
| C10 | Chatelain et al., confidence-driven probe control (ICRA 2015 / 2016) | https://www.campar.in.tum.de/pub/chatelain2015icra_1/chatelain2015icra_1.pdf, https://www.campar.in.tum.de/pub/chatelain2016icra/chatelain2016icra.pdf | S | Titles are from my memory; open the PDFs to confirm. |

## D. Learning for probe navigation (RL, imitation, world models)
| # | Paper | Link | Tag | Why |
|---|---|---|---|---|
| D1 | Autonomous Navigation of an Ultrasound Probe Towards Standard Scan Planes with Deep RL (Li et al.) | https://arxiv.org/abs/2103.00718 | V (fetched) | RL baseline. |
| D2 | VesNet-RL: Simulation-based RL for Real-World US Probe Navigation (Bi, Jiang, et al.) | https://arxiv.org/abs/2205.06676 | V (fetched) | **Vessel-centred RL, a baseline for Project B.** |
| D3 | Intelligent Robotic Sonographer: Mutual Information-based Disentangled Reward Learning from Few Demonstrations (Jiang, Bi, et al.) | https://arxiv.org/abs/2307.03705 | V (fetched) | Uses mutual information as reward. **Cite it when we use information-theoretic objectives.** |
| D4 | Image-Guided Navigation of a Robotic US Probe for Autonomous Spinal Sonography (Shadow-aware Dual-Agent) | https://arxiv.org/abs/2111.02167 | V (fetched) | Uses acoustic shadow as an observability cue. |
| D5 | Action-Conditioned World Model for Goal Plane Guidance in Robotic Neck Ultrasound | https://arxiv.org/abs/2607.21918 | V | **Neck anatomy, same as our central-line target.** |
| D6 | Scanning While Imagining: A Scene-Graph World Model for Robotic Ultrasound Navigation | https://arxiv.org/abs/2609.32837 | V | A world model for RUS. |
| D7 | SonoWorld: Towards Interactive Pose-Controllable Ultrasound World Models | https://arxiv.org/abs/2610.19327 | V | Generative US world model. |
| D8 | Medical world models in healthcare: capabilities, evidence, and trustworthy clinical translation | https://arxiv.org/abs/2607.25242 | V | Survey of medical world models. |

## E. Ultrasound physics: speckle, elevational motion, trackerless 3D
| # | Paper | Link | Tag | Why |
|---|---|---|---|---|
| E1 | Sensorless freehand 3D ultrasound in real tissue: speckle decorrelation without fully developed speckle (Gee et al., Cambridge TR510) | https://mi.eng.cam.ac.uk/reports/abstracts/gee_tr510.html | V | **The physics basis for Prop. 2 (ρ(Δ) and sign-blindness).** |
| E2 | Sensorless reconstruction of unconstrained freehand 3D ultrasound data (Housden et al., TR553) | https://mi.eng.cam.ac.uk/reports/abstracts/biomed/housden_tr553.html | V | Elevational estimation in practice. |
| E3 | Using image-based regression to acquire freehand 3D ultrasound (Prager et al., TR436) | https://mi.eng.cam.ac.uk/reports/abstracts/prager_tr436.html | V | Earlier regression approach. |
| E4 | Sensorless Out-of-Plane Displacement Estimation for Freehand 3D Ultrasound Applications (Carleton thesis) | https://curve.carleton.ca/15940bd5-fc2f-46a3-b9b2-4fd9dd6aa909 | V | A thesis that collects the decorrelation literature in one place. |
| E5 | Sensorless Freehand 3D Ultrasound Reconstruction via Deep Contextual Learning | https://arxiv.org/abs/2006.07694 | V | Deep-learning version of E1–E3. |
| E6 | TUS-REC2024: A Challenge to Reconstruct 3D Freehand Ultrasound Without External Tracker | https://arxiv.org/abs/2506.21765 | V | Public benchmark and data. |
| E7 | Statistics of speckle in ultrasound B-scans (Wagner et al., IEEE Trans. Sonics & Ultrasonics, 1983) | Duke record: https://scholars.duke.edu/publication/914472 | S | The Rayleigh speckle model. The Duke record exists, but I am matching it to this paper from memory. |
| E8 | Deviations from Rayleigh statistics in ultrasonic speckle | https://www.hajim.rochester.edu/ece/sites/parker/assets/pdf/20-deviations-from-rayleigh-statistics-in-ultrasonic-speckle.pdf | V | Covers the cases where the Prop. 2 assumptions break. |

## F. Ultrasound vision encoders and foundation models (Prop. 1 targets)
| # | Paper | Link | Tag |
|---|---|---|---|
| F1 | A Fully Open and Generalizable Foundation Model for Ultrasound Clinical Applications | https://arxiv.org/abs/2509.11752 | V |
| F2 | OpenUS: A Fully Open-Source Foundation Model for Ultrasound Image Analysis via Self-Adaptive Masked Contrastive Learning | https://arxiv.org/abs/2511.11510 | V |
| F3 | USF-MAE: Ultrasound Self-Supervised Foundation Model with Masked Autoencoding | https://arxiv.org/abs/2510.22990 | V |
| F4 | US-JEPA: A Joint Embedding Predictive Architecture for Medical Ultrasound | https://arxiv.org/abs/2602.19322 | V |
| F5 | DINOv2: Learning Robust Visual Features without Supervision | https://arxiv.org/abs/2304.07193 | V |
| F6 | R3M: A Universal Visual Representation for Robot Manipulation | https://arxiv.org/abs/2203.12601 | V |
| F7 | V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning | https://arxiv.org/abs/2506.09985 | V |
| F8 | RAFT: Recurrent All-Pairs Field Transforms for Optical Flow | https://arxiv.org/abs/2003.12039 | V |

The F-group is where Prop. 1 applies. A frame-wise encoder, however large, cannot recover the sign of elevational motion: the information is not in a single frame. Benchmark F1–F4 and F7 against that bound.

## G. VLA, chunked generative policies, world-action models
| # | Paper | Link | Tag |
|---|---|---|---|
| G1 | π0: A Vision-Language-Action Flow Model for General Robot Control | https://arxiv.org/abs/2410.24164 | V |
| G2 | OpenVLA: An Open-Source Vision-Language-Action Model (CoRL, PMLR v270) | https://arxiv.org/abs/2406.09246 | V |
| G3 | Octo: An Open-Source Generalist Robot Policy (RSS 2024) | https://arxiv.org/abs/2405.12213 | V |
| G4 | RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control (CoRL, PMLR v229) | https://arxiv.org/abs/2307.15818 | V |
| G5 | Diffusion Policy: Visuomotor Policy Learning via Action Diffusion | https://arxiv.org/abs/2303.04137 | V |
| G6 | Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware (ACT / ALOHA) | https://arxiv.org/abs/2304.13705 | V |
| G7 | Real-Time Execution of Action Chunking Flow Policies (RTC, NeurIPS 2025) | https://arxiv.org/abs/2506.07339 | V |
| G8 | Bidirectional Decoding: Improving Action Chunking via Guided Test-Time Sampling (ICLR 2025) | https://arxiv.org/abs/2408.17355 | V |
| G9 | ForceVLA: Enhancing VLA Models with a Force-aware MoE for Contact-rich Manipulation | https://arxiv.org/abs/2505.22159 | V |
| G10 | FR-VLA: Implicit Force Reasoning VLA for Contact-Rich Manipulation | https://arxiv.org/abs/2610.25981 | V |
| G11 | Large VLM-based Vision-Language-Action Models for Robotic Manipulation: A Survey | https://arxiv.org/abs/2508.13073 | V |
| G12 | An Anatomy of Vision-Language-Action Models: From Modules to Milestones and Challenges | https://arxiv.org/abs/2512.11362 | V |
| G13 | Mastering Diverse Domains through World Models (DreamerV3) | https://arxiv.org/abs/2301.04104 | V |
| G14 | A Comprehensive Survey on World Models for Embodied AI | https://arxiv.org/abs/2510.16732 | V |
| G15 | A Step Toward World Models: A Survey on Robotic Manipulation | https://arxiv.org/abs/2511.02097 | V |
| G16 | A Survey: Learning Embodied Intelligence from Physical Simulators and World Models | https://arxiv.org/abs/2507.00917 | V |

The VLA/WAM papers already in docs/02 and docs/09 (DreamZero, PACS, DASF, AEGIS, etc.) still apply and are not repeated here.

## H. Safety-critical control: CBFs, delay, discrete time, passivity
| # | Paper | Link | Tag |
|---|---|---|---|
| H1 | Control Barrier Functions: Theory and Applications (Ames et al., ECC 2019) | https://arxiv.org/abs/1903.11199 | V |
| H2 | Survey Paper on Control Barrier Functions | https://arxiv.org/abs/2408.13271 | V |
| H3 | Safe Control with Learned Certificates: A Survey of Neural Lyapunov, Barrier, and Contraction Methods (IEEE T-RO) | https://arxiv.org/abs/2202.11762 | V |
| H4 | Discrete-time CBFs, Agrawal & Sreenath, RSS XIII (2017), paper p73 | https://roboticsproceedings.org/rss13/p73.html | S (full title from memory) |
| H5 | Tractable Compositions of Discrete-Time Control Barrier Functions | https://arxiv.org/abs/2004.01858 | V |
| H6 | Safety-Critical Control with Input Delay | https://arxiv.org/abs/2112.08445 | V |
| H7 | Control Barrier Functionals: Safety-critical Control for Time Delay Systems | https://arxiv.org/abs/2206.08409 | V |
| H8 | Guarding Force: Safety-Critical Compliant Control for Robot-Environment Interaction (RA-L) | https://arxiv.org/abs/2405.04859 | V |
| H9 | Contact-Aware Safety in Soft Robots Using High-Order Control Barrier and Lyapunov Functions | https://arxiv.org/abs/2505.03841 | V |
| H10 | Impedance Control: An Approach to Manipulation, Parts I–III (Hogan, ASME JDSMC 1985) | https://scilit.com/publications/335aee0a2f3f59cf337fed2dd4afc238 | V |
| H11 | Passivity-Guaranteed Variable Impedance and Compliance Control via Online Parameter Optimization | https://arxiv.org/abs/2611.10778 | V |
| H12 | Ferraguti et al., energy-tank variable-stiffness impedance (post-print) | https://iris.unimore.it/bitstream/11380/1113265/6/POST_PRINT_14-0333_04_MS.pdf | S (title from memory) |

## I. Conformal prediction and uncertainty-aware control (Thm. 4 basis)
| # | Paper | Link | Tag |
|---|---|---|---|
| I1 | A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification | https://arxiv.org/abs/2107.07511 | V |
| I2 | Adaptive Conformal Inference Under Distribution Shift (NeurIPS 2021) | https://arxiv.org/abs/2106.00170 | V |
| I3 | Conformal PID Control for Time Series Prediction (NeurIPS 2023) | https://arxiv.org/abs/2307.16895 | V |
| I4 | Safe Planning in Dynamic Environments using Conformal Prediction (Lindemann et al.) | https://arxiv.org/abs/2210.10254 | V |
| I5 | Conformal Predictive Safety Filter | https://arxiv.org/abs/2306.02551 | V |
| I6 | Safety-Critical Control with Uncertainty Quantification using Adaptive Conformal Prediction (Zhou, Zhang, Luo) | https://arxiv.org/abs/2407.03569 | V (fetched) |
| I7 | CP-NCBF: Conformal-Prediction-based Verified Neural CBFs (Tayal, Singh, Jagtap, Kolathaya) | https://arxiv.org/abs/2503.17395 | V (fetched) |
| I8 | Safe Decentralized Multi-Agent Control using Black-Box Predictors, Conformal Decision Policies, and CBFs (Huriot, Sibai) | https://arxiv.org/abs/2409.18862 | V (fetched) |
| I9 | Safe Probabilistic Planning for HRI using Conformal Risk Control (Gonzales, Mizuta, Leung, Ratliff) | https://arxiv.org/abs/2603.10392 | V (fetched) |
| I10 | SPARC: Prediction-Based Safe Control ... with Conformal Predictions | https://arxiv.org/abs/2410.15660 | V |
| I11 | Time-aware Motion Planning in Dynamic Environments with Conformal Prediction | https://arxiv.org/abs/2511.18170 | V |

I6 is **the closest prior work to Thm. 4** (ACI combined with a CBF). Our difference is the delay- and chunk-aware term and the force channel. Read I6 in full before you claim the difference.

## J. Safe RL and residual RL (Project A)
| # | Paper | Link | Tag |
|---|---|---|---|
| J1 | Constrained Policy Optimization (ICML 2017) | https://arxiv.org/abs/1705.10528 | V |
| J2 | Safe Learning in Robotics: From Learning-Based Control to Safe RL (Annual Review) | https://arxiv.org/abs/2108.06266 | V |
| J3 | Residual Reinforcement Learning for Robot Control | https://arxiv.org/abs/1812.03201 | V |

## K. Active sensing, information gathering, observability (Thm. 3 basis)
| # | Paper | Link | Tag |
|---|---|---|---|
| K1 | Nonlinear controllability and observability (Hermann & Krener, IEEE TAC 1977), DOI 10.1109/TAC.1977.1101601 | https://www.fs.isy.liu.se/Edu/Courses/ObserversPhD/CourseMaterial/Hermann_Krener_1977.pdf | V |
| K2 | Ergodic Exploration of Distributed Information (Miller, Murphey et al., IEEE T-RO) | https://arxiv.org/abs/1708.09352 | V |
| K3 | A Survey on Active SLAM: State of the Art and New Frontiers (IEEE T-RO 2023) | https://arxiv.org/abs/2207.00254 | V |
| K4 | Active Visual Perception: Opportunities and Challenges | https://arxiv.org/abs/2512.03687 | V |

Textbooks we need but that I have not linked, so check the editions yourself:
- Cover & Thomas, *Elements of Information Theory*: the data processing inequality and KL divergence.
- Kay, *Fundamentals of Statistical Signal Processing, Vol. I*: Fisher information and the Cramér–Rao bound.
- Wald, *Sequential Analysis*: the SPRT.
- Szabo, *Diagnostic Ultrasound Imaging: Inside Out*: speckle and the beam point-spread function.

## L. Where to publish
These are real venue names. I have not linked them, to avoid giving you guessed URLs. Look up the deadlines on each official site.
- **Robotics and control journals:** IEEE Transactions on Robotics (T-RO); IEEE Robotics and Automation Letters (RA-L, which can be paired with ICRA/IROS); International Journal of Robotics Research (IJRR); Science Robotics; IEEE Transactions on Automatic Control (TAC); Automatica; IEEE Control Systems Letters (L-CSS, which can be paired with CDC/ACC).
- **Medical robotics and imaging journals:** IEEE Transactions on Medical Robotics and Bionics (T-MRB); IEEE Transactions on Medical Imaging (TMI); Medical Image Analysis (MedIA); IEEE Transactions on Ultrasonics, Ferroelectrics, and Frequency Control (TUFFC); Ultrasound in Medicine & Biology; International Journal of Computer Assisted Radiology and Surgery (IJCARS); Nature Machine Intelligence, where B1 was published.
- **Conferences:** RSS, CoRL, ICRA, IROS, MICCAI, IPCAI, Hamlyn Symposium, CDC, L4DC, NeurIPS/ICLR (for the conformal/learning theory).

## M. What this sweep changes in our plan
1. **B3 (AURA-CVC) and B6 (force-guided artery–vein segmentation)** are the two papers reviewers will compare Project B against. Our claim has to be the *theorem* (Thm. 3: the safety-margin vs. information trade-off and its sample complexity) plus the active policy that follows from it. Compressibility-based discrimination by itself is not our claim, because B6 already does it.
2. **C4 (dual-rate force-image control)** and **H8 (Guarding Force)** narrow Project A further. The defensible novelty is the delay- and chunk-aware conformal shield (Thm. 4) on top of a generative chunked policy, not force CBFs in general.
3. **D3** already uses mutual information as a *reward*. Our difference is a *bound*: we derive the KL sample complexity and its monotonicity in the safety margin rather than learning a reward. This needs one sentence in related work.
4. **I6** is the nearest conformal-CBF result. Read it in full before submission.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
