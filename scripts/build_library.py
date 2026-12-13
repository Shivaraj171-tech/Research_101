#!/usr/bin/env python3
"""Build the paper library from one source of truth (the PAPERS list below).

Outputs:
  library/<folder>/README.md     one sorted reading table per topic
  library/library.csv            everything in one spreadsheet
  library/zotero/<folder>.txt    arXiv IDs / DOIs for Zotero "Add Item by Identifier"
  library/README.md              index, reading path, how to use

Rules: every entry has a link that was seen in a live search result or opened.
tag V = title (and authors, where given) read from the paper page or a search result.
tag S = link is real but part of the bibliographic detail is from memory; verify before citing.
Authors are only listed where they were read from the page.
Run: python3 scripts/build_library.py
"""
import csv
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..", "library")

FOLDERS = {
    "01-safety-critical-control": ("Safety-critical control", "Control barrier functions, discrete-time, sampled-data and delay CBFs, adaptive and learned certificates. The math behind Theorem 4."),
    "02-uncertainty-and-conformal": ("Uncertainty and conformal prediction", "Distribution-free uncertainty, adaptive conformal inference, conformal CBFs, runtime failure detection. Gives Theorem 4 its calibrated margin."),
    "03-contact-force-and-compliance": ("Contact, force and compliance", "Impedance and admittance, passivity and energy tanks, force barriers, learned compliance. The physics of pressing safely."),
    "04-safe-and-real-world-rl": ("Safe and real-world RL", "Constrained RL, residual RL, real-robot RL toolkits, contact-safe RL. Project A's learning side."),
    "05-vla-and-generative-policies": ("VLA and generative policies", "Foundation policies, diffusion and flow policies, action chunking, real-time execution, and safety filters for them."),
    "06-world-models": ("World models", "General and ultrasound-specific world models, world action models, surveys. What they can and cannot observe (Prop. 1)."),
    "07-vision-encoders-and-optical-flow": ("Vision encoders and optical flow", "Self-supervised encoders, ultrasound foundation models, optical flow and flow-based pose. The targets of Prop. 1."),
    "08-active-sensing-and-observability": ("Active sensing and observability", "Nonlinear observability, observability-aware trajectories, information-seeking control. The core of Prop. 2 and Thm. 3."),
    "09-ultrasound-physics-and-3d": ("Ultrasound physics and 3D reconstruction", "Speckle statistics, speckle decorrelation, trackerless freehand 3D, tissue deformation. The physics of Prop. 2."),
    "10-robotic-ultrasound": ("Robotic ultrasound", "Surveys, visual servoing, confidence maps, force control, RL and learned navigation, recent systems."),
    "11-vascular-access": ("Vascular access", "Autonomous venipuncture and central-line systems, artery/vein discrimination, vein compressibility, regulatory milestones."),
}

P3, P2, P1 = "★★★", "★★", "★"

# (folder, priority, title, authors, year, venue, url, tag, why)
PAPERS = [
    # 01 safety-critical control
    ("01-safety-critical-control", P3, "Control Barrier Functions: Theory and Applications", "Ames et al.", "2019", "ECC", "https://arxiv.org/abs/1903.11199", "V", "The standard CBF reference; definitions and QP safety filters used throughout."),
    ("01-safety-critical-control", P2, "Survey Paper on Control Barrier Functions", "", "2024", "arXiv", "https://arxiv.org/abs/2408.13271", "V", "A recent survey to locate newer CBF variants."),
    ("01-safety-critical-control", P2, "Safe Control with Learned Certificates: A Survey of Neural Lyapunov, Barrier, and Contraction Methods", "", "2022", "IEEE (Xplore 10015199)", "https://arxiv.org/abs/2202.11762", "V", "If any part of the barrier is learned, this is the map of guarantees."),
    ("01-safety-critical-control", P2, "Discrete Control Barrier Functions for Safety-Critical Control of Discrete Systems with Application to Bipedal Robot Navigation", "Ayush Agrawal, Koushil Sreenath", "2017", "RSS XIII (doi 10.15607/RSS.2017.XIII.073)", "https://roboticsproceedings.org/rss13/p73.html", "V", "Our shield runs in discrete time at 500 Hz; this is the discrete-time CBF condition. Verified on the RSS proceedings page, 8 Dec 2026."),
    ("01-safety-critical-control", P1, "Tractable Compositions of Discrete-Time Control Barrier Functions with Application to Lane Keeping and Obstacle Avoidance", "", "2020", "arXiv", "https://arxiv.org/abs/2004.01858", "V", "Composing several discrete-time constraints (force + workspace)."),
    ("01-safety-critical-control", P3, "Zero-Order Control Barrier Functions for Sampled-Data Systems with State and Input Dependent Safety Constraints", "Tan, Das, Ames, Burdick", "2024", "arXiv", "https://arxiv.org/abs/2411.17079", "V", "Sampled-data safety: the gap between a continuous proof and a 500 Hz implementation."),
    ("01-safety-critical-control", P3, "Safety-Critical Control with Input Delay", "Molnar, Kiss, Ames, Orosz", "2021", "arXiv", "https://arxiv.org/abs/2112.08445", "V", "Predictor-based CBFs under input delay; the starting point for the delay term in Thm. 4."),
    ("01-safety-critical-control", P2, "Control Barrier Functionals: Safety-critical Control for Time Delay Systems", "", "2022", "arXiv", "https://arxiv.org/abs/2206.08409", "V", "State-delay generalization; useful if inference delay enters the state."),
    ("01-safety-critical-control", P2, "Learning to Adapt Control Barrier Functions Under Epistemic and Aleatoric Uncertainty", "Kim, Kee, Panagou", "2025", "arXiv", "https://arxiv.org/abs/2504.03038", "V", "Online CBF parameter adaptation; a baseline for adaptive margins."),
    ("01-safety-critical-control", P1, "Contact-Aware Safety in Soft Robots Using High-Order Control Barrier and Lyapunov Functions", "", "2025", "arXiv", "https://arxiv.org/abs/2505.03841", "V", "High-order CBFs applied to contact."),

    # 02 uncertainty & conformal
    ("02-uncertainty-and-conformal", P3, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", "Angelopoulos et al.", "2021", "Found. Trends ML", "https://arxiv.org/abs/2107.07511", "V", "Read first for conformal prediction."),
    ("02-uncertainty-and-conformal", P3, "Adaptive Conformal Inference Under Distribution Shift", "", "2021", "NeurIPS", "https://arxiv.org/abs/2106.00170", "V", "The ACI update and its long-run coverage bound, the core of Thm. 4's frequency guarantee."),
    ("02-uncertainty-and-conformal", P2, "Conformal PID Control for Time Series Prediction", "", "2023", "NeurIPS", "https://arxiv.org/abs/2307.16895", "V", "Faster-adapting online conformal; candidate replacement for plain ACI."),
    ("02-uncertainty-and-conformal", P2, "Safe Planning in Dynamic Environments using Conformal Prediction", "", "2022", "arXiv", "https://arxiv.org/abs/2210.10254", "V", "Classic conformal-plus-control paper."),
    ("02-uncertainty-and-conformal", P1, "Conformal Predictive Safety Filter", "", "2023", "arXiv", "https://arxiv.org/abs/2306.02551", "V", "Conformal safety filter design."),
    ("02-uncertainty-and-conformal", P3, "Safety-Critical Control with Uncertainty Quantification using Adaptive Conformal Prediction", "Zhou, Zhang, Luo", "2024", "arXiv", "https://arxiv.org/abs/2407.03569", "V", "Closest prior work to Thm. 4 (ACI + CBF). Read in full."),
    ("02-uncertainty-and-conformal", P3, "Safety-Critical Control under Uncertainty via Adaptive Conformal Quantile Prediction Intervals", "Zhou, Zhang, Lyu, Luo", "2026", "arXiv", "https://arxiv.org/abs/2609.23280", "V", "Follow-up of the ACP-CBF line; also close to Thm. 4."),
    ("02-uncertainty-and-conformal", P3, "Robust Conformal CBF and CLF Controllers via Iterative Policy Updates", "Mirzaeedodangeh, Shekhtman, Matni, Lindemann", "2026", "arXiv", "https://arxiv.org/abs/2606.15366", "V", "Handles the closed-loop distribution shift that breaks naive conformal guarantees."),
    ("02-uncertainty-and-conformal", P2, "CP-NCBF: A Conformal Prediction-based Approach to Synthesize Verified Neural Control Barrier Functions", "Tayal, Singh, Jagtap, Kolathaya", "2025", "arXiv", "https://arxiv.org/abs/2503.17395", "V", "Conformal verification of learned barriers."),
    ("02-uncertainty-and-conformal", P1, "Safe Decentralized Multi-Agent Control using Black-Box Predictors, Conformal Decision Policies, and Control Barrier Functions", "Huriot, Sibai", "2024", "arXiv", "https://arxiv.org/abs/2409.18862", "V", "Conformal decision policies with CBFs."),
    ("02-uncertainty-and-conformal", P1, "Safe Probabilistic Planning for Human-Robot Interaction using Conformal Risk Control", "Gonzales, Mizuta, Leung, Ratliff", "2026", "arXiv", "https://arxiv.org/abs/2603.10392", "V", "Conformal risk control instead of coverage."),
    ("02-uncertainty-and-conformal", P1, "SPARC: Prediction-Based Safe Control for Coupled Controllable and Uncontrollable Agents with Conformal Predictions", "", "2024", "arXiv", "https://arxiv.org/abs/2410.15660", "V", "Prediction-based safe control."),
    ("02-uncertainty-and-conformal", P1, "Time-aware Motion Planning in Dynamic Environments with Conformal Prediction", "", "2025", "arXiv", "https://arxiv.org/abs/2511.18170", "V", "Time-varying conformal sets."),
    ("02-uncertainty-and-conformal", P2, "Can We Detect Failures Without Failure Data? Uncertainty-Aware Runtime Failure Detection for Imitation Learning Policies", "Xu et al.", "2025", "arXiv", "https://arxiv.org/abs/2503.08558", "V", "FAIL-Detect: conformal failure detection; detects but does not act (gap we fill)."),
    ("02-uncertainty-and-conformal", P2, "Failure Prediction at Runtime for Generative Robot Policies", "Römer, Kobras, Worbis, Schoellig", "2025", "arXiv", "https://arxiv.org/abs/2510.09459", "V", "FIPER: chunk-entropy failure prediction; a baseline signal."),

    # 03 contact, force, compliance
    ("03-contact-force-and-compliance", P3, "Impedance Control: An Approach to Manipulation (Parts I–III)", "Hogan", "1985", "ASME J. Dyn. Syst. Meas. Control", "https://scilit.com/publications/335aee0a2f3f59cf337fed2dd4afc238", "V", "The foundation for admittance/impedance control on the UR7e."),
    ("03-contact-force-and-compliance", P3, "Guarding Force: Safety-Critical Compliant Control for Robot-Environment Interaction", "Wang et al.", "2024", "IEEE RA-L (2025)", "https://arxiv.org/abs/2405.04859", "V", "Force CBF with unknown stiffness on a UR3e. The prior art that narrows Project A."),
    ("03-contact-force-and-compliance", P2, "An Energy Tank-Based Interactive Control Architecture for Autonomous and Teleoperated Robotic Surgery", "Ferraguti, Preda, Manurung, Bonfe, Lambercy, Gassert, Muradore, Fiorini, Secchi", "2015", "IEEE T-RO 31(5):1073-1088", "https://iris.unimore.it/bitstream/11380/1113265/6/POST_PRINT_14-0333_04_MS.pdf", "V", "Energy tanks for passivity in surgical robot control. Title and venue read from the post-print, 8 Dec 2026."),
    ("03-contact-force-and-compliance", P2, "Passivity-Guaranteed Variable Impedance and Compliance Control via Online Parameter Optimization", "", "2026", "arXiv", "https://arxiv.org/abs/2611.10778", "V", "Recent passivity-guaranteed variable impedance."),
    ("03-contact-force-and-compliance", P2, "PaCo-VLA: Passivity-Shielded Compliance Prior for Contact-Rich Vision-Language-Action Manipulation", "Cao, Li, You", "2026", "arXiv", "https://arxiv.org/abs/2606.00515", "V", "Passivity shield on a VLA; energy, not force (our gap 1.2)."),
    ("03-contact-force-and-compliance", P2, "Adaptive Compliance Policy: Learning Approximate Compliance for Diffusion Guided Control", "Hou et al.", "2024", "arXiv", "https://arxiv.org/abs/2410.09309", "V", "Learned compliance without bounds."),
    ("03-contact-force-and-compliance", P1, "VIDP: Variable Impedance Diffusion Policy for Compliant Robot Manipulation from Diverse Demonstrations", "Khalil, Fernandes, Kwok, Lin, Hu", "2026", "arXiv", "https://arxiv.org/abs/2608.06210", "V", "Diffusion policy that outputs stiffness; uses RTC."),
    ("03-contact-force-and-compliance", P1, "A Passive Variable Impedance Control Strategy with Viscoelastic Parameters Estimation of Soft Tissues for Safe Ultrasonography", "", "2023", "arXiv", "https://arxiv.org/abs/2309.14893", "V", "Passivity specifically for ultrasonography."),

    # 04 safe RL
    ("04-safe-and-real-world-rl", P2, "Constrained Policy Optimization", "Achiam et al.", "2017", "ICML", "https://arxiv.org/abs/1705.10528", "V", "The CMDP baseline for safe RL."),
    ("04-safe-and-real-world-rl", P3, "Safe Learning in Robotics: From Learning-Based Control to Safe Reinforcement Learning", "Brunke et al.", "2021", "arXiv", "https://arxiv.org/abs/2108.06266", "V", "The survey that bridges control theory and safe RL."),
    ("04-safe-and-real-world-rl", P3, "Residual Reinforcement Learning for Robot Control", "Johannink et al.", "2018", "arXiv", "https://arxiv.org/abs/1812.03201", "V", "RL as a residual on a classical controller, as in Project A."),
    ("04-safe-and-real-world-rl", P2, "SERL: A Software Suite for Sample-Efficient Robotic Reinforcement Learning", "Luo et al.", "2024", "arXiv", "https://arxiv.org/abs/2401.16013", "V", "Practical real-robot RL toolkit."),
    ("04-safe-and-real-world-rl", P2, "Variable Impedance Control in End-Effector Space: An Action Space for Reinforcement Learning in Contact-Rich Tasks", "Martín-Martín et al.", "2019", "arXiv", "https://arxiv.org/abs/1906.08880", "V", "VICES: why the action space matters for contact RL."),
    ("04-safe-and-real-world-rl", P2, "Passivity-Centric Safe Reinforcement Learning", "Zhang, Solak, Hjorth, Ajoudani", "2025", "arXiv", "https://arxiv.org/abs/2503.00287", "V", "Passivity constraints in training plus a deployment filter."),
    ("04-safe-and-real-world-rl", P1, "PPT: Contact-Safe RL with ProMP and Energy Awareness", "Huang et al.", "2025", "arXiv", "https://arxiv.org/abs/2511.13459", "V", "Reports peak-wrench statistics; a measurement template."),
    ("04-safe-and-real-world-rl", P3, "Safe Learning by Constraint-Aware Policy Optimization for Robotic Ultrasound", "Duan et al.", "2025", "IEEE T-ASE 22:2349–2360", "https://ira.lib.polyu.edu.hk/bitstream/10397/113798/1/Duan_Safe_Learning_Constraint-aware.pdf", "V", "Safe RL with a 10 N limit in robotic ultrasound; direct Project A/B baseline."),

    # 05 VLA & generative policies
    ("05-vla-and-generative-policies", P3, "π0: A Vision-Language-Action Flow Model for General Robot Control", "", "2024", "arXiv", "https://arxiv.org/abs/2410.24164", "V", "Flow-matching VLA with action chunks: a policy under test."),
    ("05-vla-and-generative-policies", P2, "OpenVLA: An Open-Source Vision-Language-Action Model", "Kim et al.", "2024", "CoRL (PMLR v270)", "https://arxiv.org/abs/2406.09246", "V", "Open VLA baseline."),
    ("05-vla-and-generative-policies", P2, "Octo: An Open-Source Generalist Robot Policy", "", "2024", "RSS", "https://arxiv.org/abs/2405.12213", "V", "Open generalist diffusion-head policy."),
    ("05-vla-and-generative-policies", P2, "RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control", "Zitkovich et al.", "2023", "CoRL (PMLR v229)", "https://arxiv.org/abs/2307.15818", "V", "The paper that defined VLA."),
    ("05-vla-and-generative-policies", P3, "Diffusion Policy: Visuomotor Policy Learning via Action Diffusion", "", "2023", "arXiv", "https://arxiv.org/abs/2303.04137", "V", "The diffusion-policy reference; a policy under test."),
    ("05-vla-and-generative-policies", P2, "Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware (ACT)", "", "2023", "arXiv", "https://arxiv.org/abs/2304.13705", "V", "Introduced action chunking and temporal ensembling."),
    ("05-vla-and-generative-policies", P3, "Real-Time Execution of Action Chunking Flow Policies (RTC)", "Black, Galliker, Levine", "2025", "NeurIPS", "https://arxiv.org/abs/2506.07339", "V", "Asynchronous chunk execution under delay; the execution baseline for Thm. 4."),
    ("05-vla-and-generative-policies", P2, "Bidirectional Decoding: Improving Action Chunking via Guided Test-Time Sampling (BID)", "Liu et al.", "2024", "ICLR 2025", "https://arxiv.org/abs/2408.17355", "V", "Consistency versus reactivity in chunking."),
    ("05-vla-and-generative-policies", P2, "ForceVLA: Enhancing VLA Models with a Force-aware MoE for Contact-rich Manipulation", "", "2025", "arXiv", "https://arxiv.org/abs/2505.22159", "V", "Force as a VLA input; no guarantee."),
    ("05-vla-and-generative-policies", P1, "FR-VLA: Implicit Force Reasoning VLA for Contact-Rich Manipulation", "", "2026", "arXiv", "https://arxiv.org/abs/2610.25981", "V", "Recent force-aware VLA."),
    ("05-vla-and-generative-policies", P3, "PACS: Path-Consistent Safety Filtering for Diffusion Policies", "Römer, Balletshofer, Thumm, Pavone, Schoellig, Althoff", "2025", "arXiv", "https://arxiv.org/abs/2511.06385", "V", "Strongest safety filter for diffusion policies; no force regulation."),
    ("05-vla-and-generative-policies", P2, "DASF: Denoising-Time Safety Filtering (project page)", "anonymous", "2026", "ICRA 2027 submission", "https://dasf-project.github.io/", "V", "CBF projection inside denoising."),
    ("05-vla-and-generative-policies", P2, "Safe VLA via Barrier Enhanced Flow Matching", "Sinaei, Wu, Ebeigbe", "2026", "arXiv", "https://arxiv.org/abs/2607.29569", "V", "Barrier over chunks with a Wasserstein bound; joint space only."),
    ("05-vla-and-generative-policies", P2, "VLSA: Vision-Language-Action Models with Plug-and-Play Safety Constraint Layer", "Hu et al.", "2025", "arXiv", "https://arxiv.org/abs/2512.11891", "V", "AEGIS layer and SafeLIBERO benchmark; collisions only."),
    ("05-vla-and-generative-policies", P1, "Route-Guided CBF-QP Repair", "Park et al.", "2026", "arXiv", "https://arxiv.org/abs/2611.01713", "V", "Repairs VLA actions with a CBF-QP."),
    ("05-vla-and-generative-policies", P1, "LIBERO-PRO (benchmark, short name)", "Zhou et al.", "2025", "arXiv", "https://arxiv.org/abs/2510.03827", "V", "Shows VLA success collapsing under perturbation (benchmark critique)."),
    ("05-vla-and-generative-policies", P1, "LIBERO-Plus (benchmark, short name)", "Fei et al.", "2025", "arXiv", "https://arxiv.org/abs/2510.13626", "V", "Same: robustness critique of VLA benchmarks."),
    ("05-vla-and-generative-policies", P2, "Large VLM-based Vision-Language-Action Models for Robotic Manipulation: A Survey", "", "2025", "arXiv", "https://arxiv.org/abs/2508.13073", "V", "VLA survey."),
    ("05-vla-and-generative-policies", P1, "An Anatomy of Vision-Language-Action Models: From Modules to Milestones and Challenges", "", "2025", "arXiv", "https://arxiv.org/abs/2512.11362", "V", "VLA survey, module view."),

    # 06 world models
    ("06-world-models", P2, "Mastering Diverse Domains through World Models (DreamerV3)", "", "2023", "arXiv", "https://arxiv.org/abs/2301.04104", "V", "Reference latent world model."),
    ("06-world-models", P3, "World Action Models are Zero-shot Policies (DreamZero)", "Ye et al.", "2026", "arXiv", "https://arxiv.org/abs/2602.15922", "V", "Joint video-action world model; no contact or force handling."),
    ("06-world-models", P2, "V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning", "", "2025", "arXiv", "https://arxiv.org/abs/2506.09985", "V", "Latent predictive world model; candidate encoder for P1."),
    ("06-world-models", P3, "Action-Conditioned World Model for Goal Plane Guidance in Robotic Neck Ultrasound", "", "2026", "arXiv", "https://arxiv.org/abs/2607.21918", "V", "Neck ultrasound, same anatomy as our central-line target."),
    ("06-world-models", P3, "SonoWorld: Towards Interactive Pose-Controllable Ultrasound World Models", "", "2026", "arXiv", "https://arxiv.org/abs/2610.19327", "V", "States that pose alone does not determine appearance, which supports Prop. 1."),
    ("06-world-models", P2, "Scanning While Imagining: A Scene-Graph World Model for Robotic Ultrasound Navigation", "", "2026", "arXiv", "https://arxiv.org/abs/2609.32837", "V", "Scene-graph world model for robotic ultrasound."),
    ("06-world-models", P2, "Medical world models in healthcare: capabilities, evidence, and trustworthy clinical translation", "", "2026", "arXiv", "https://arxiv.org/abs/2607.25242", "V", "Survey of medical world models."),
    ("06-world-models", P1, "A Comprehensive Survey on World Models for Embodied AI", "", "2025", "arXiv", "https://arxiv.org/abs/2510.16732", "V", "Survey."),
    ("06-world-models", P1, "A Step Toward World Models: A Survey on Robotic Manipulation", "", "2025", "arXiv", "https://arxiv.org/abs/2511.02097", "V", "Survey."),
    ("06-world-models", P1, "A Survey: Learning Embodied Intelligence from Physical Simulators and World Models", "", "2025", "arXiv", "https://arxiv.org/abs/2507.00917", "V", "Survey."),

    # 07 encoders & optical flow
    ("07-vision-encoders-and-optical-flow", P2, "DINOv2: Learning Robust Visual Features without Supervision", "", "2023", "arXiv", "https://arxiv.org/abs/2304.07193", "V", "Frame-wise encoder: a P1 test case."),
    ("07-vision-encoders-and-optical-flow", P1, "R3M: A Universal Visual Representation for Robot Manipulation", "Nair et al.", "2022", "CoRL (PMLR v205)", "https://arxiv.org/abs/2203.12601", "V", "Robotics-pretrained encoder."),
    ("07-vision-encoders-and-optical-flow", P2, "A Fully Open and Generalizable Foundation Model for Ultrasound Clinical Applications", "", "2025", "arXiv", "https://arxiv.org/abs/2509.11752", "V", "Ultrasound foundation encoder: a P1 test case."),
    ("07-vision-encoders-and-optical-flow", P2, "OpenUS: A Fully Open-Source Foundation Model for Ultrasound Image Analysis via Self-Adaptive Masked Contrastive Learning", "", "2025", "arXiv", "https://arxiv.org/abs/2511.11510", "V", "Open ultrasound encoder."),
    ("07-vision-encoders-and-optical-flow", P1, "USF-MAE: Ultrasound Self-Supervised Foundation Model with Masked Autoencoding", "", "2025", "arXiv", "https://arxiv.org/abs/2510.22990", "V", "MAE-pretrained ultrasound encoder."),
    ("07-vision-encoders-and-optical-flow", P2, "US-JEPA: A Joint Embedding Predictive Architecture for Medical Ultrasound", "", "2026", "arXiv", "https://arxiv.org/abs/2602.19322", "V", "JEPA-style ultrasound encoder."),
    ("07-vision-encoders-and-optical-flow", P2, "RAFT: Recurrent All-Pairs Field Transforms for Optical Flow", "", "2020", "ECCV", "https://arxiv.org/abs/2003.12039", "V", "Standard optical flow; in-plane motion only (cannot see out-of-plane, cf. Prop. 2)."),
    ("07-vision-encoders-and-optical-flow", P2, "UltrasODM: A Dual Stream Optical Flow Mamba Network for 3D Freehand Ultrasound Reconstruction", "Anand et al.", "2025", "arXiv", "https://arxiv.org/abs/2512.07756", "V", "Flow-based 6-DoF pose; fails under abrupt motion."),
    ("07-vision-encoders-and-optical-flow", P3, "Recon2Servo: Robotic Ultrasound Visual Servoing via Learned Image-to-Motion Inference", "Zhang et al.", "2026", "arXiv", "https://arxiv.org/abs/2610.06010", "V", "DINOv3 encoder for pose from image pairs; a direct comparison for Project B."),

    # 08 active sensing & observability
    ("08-active-sensing-and-observability", P3, "Nonlinear Controllability and Observability", "Hermann, Krener", "1977", "IEEE TAC, doi:10.1109/TAC.1977.1101601", "https://www.fs.isy.liu.se/Edu/Courses/ObserversPhD/CourseMaterial/Hermann_Krener_1977.pdf", "V", "The definition of nonlinear observability used in Prop. 1–2."),
    ("08-active-sensing-and-observability", P3, "Observability-Aware Trajectory Optimization: Theory, Viability, and State of the Art", "Grebe, Wise, Kelly", "2021", "arXiv", "https://arxiv.org/abs/2109.09007", "V", "Gramians and Fisher information for planning; names the open problem we address."),
    ("08-active-sensing-and-observability", P2, "Ergodic Exploration of Distributed Information", "Miller, Murphey et al.", "2017", "arXiv", "https://arxiv.org/abs/1708.09352", "V", "Information-driven motion planning."),
    ("08-active-sensing-and-observability", P1, "A Survey on Active Simultaneous Localization and Mapping: State of the Art and New Frontiers", "Placed et al.", "2022", "IEEE T-RO 2023", "https://arxiv.org/abs/2207.00254", "V", "Information-theoretic action selection."),
    ("08-active-sensing-and-observability", P1, "Active Visual Perception: Opportunities and Challenges", "", "2025", "arXiv", "https://arxiv.org/abs/2512.03687", "V", "Recent active perception overview."),
    ("08-active-sensing-and-observability", P3, "Intelligent Robotic Sonographer: Mutual Information-based Disentangled Reward Learning from Few Demonstrations", "Jiang, Bi, et al.", "2023", "arXiv", "https://arxiv.org/abs/2307.03705", "V", "Mutual information as a reward in robotic ultrasound; we derive a bound instead."),
    ("08-active-sensing-and-observability", P2, "SonoSelect: Efficient Ultrasound Perception via Active Probe Exploration", "Zhang et al.", "2026", "arXiv", "https://arxiv.org/abs/2604.05933", "V", "Entropy-based next-view selection for ultrasound."),
    ("08-active-sensing-and-observability", P2, "Active inference and deep generative modeling for cognitive ultrasound", "van Sloun", "2024", "IEEE TUFFC", "https://arxiv.org/abs/2410.13310", "V", "Information-seeking ultrasound (beamforming, not probe motion)."),

    # 09 US physics & 3D
    ("09-ultrasound-physics-and-3d", P3, "Sensorless freehand 3D ultrasound in real tissue: speckle decorrelation without fully developed speckle (TR510)", "Gee et al.", "", "Cambridge tech. report", "https://mi.eng.cam.ac.uk/reports/abstracts/gee_tr510.html", "V", "Physics basis of Prop. 2 and its limits in real tissue."),
    ("09-ultrasound-physics-and-3d", P3, "Sensorless reconstruction of unconstrained freehand 3D ultrasound data (TR553)", "Housden et al.", "", "Cambridge tech. report", "https://mi.eng.cam.ac.uk/reports/abstracts/biomed/housden_tr553.html", "V", "Elevational estimation in practice."),
    ("09-ultrasound-physics-and-3d", P2, "Using image-based regression to acquire freehand 3D ultrasound (TR436)", "Prager et al.", "", "Cambridge tech. report", "https://mi.eng.cam.ac.uk/reports/abstracts/prager_tr436.html", "V", "Early regression approach."),
    ("09-ultrasound-physics-and-3d", P2, "Sensorless Out-of-Plane Displacement Estimation for Freehand 3D Ultrasound Applications (thesis)", "", "", "Carleton University", "https://curve.carleton.ca/15940bd5-fc2f-46a3-b9b2-4fd9dd6aa909", "V", "A thesis collecting the decorrelation literature."),
    ("09-ultrasound-physics-and-3d", P2, "Statistics of Speckle in Ultrasound B-Scans", "Wagner, Smith, Sandrik, Lopez", "1983", "IEEE Trans. Sonics Ultrason. 30(3):156-163", "https://doi.org/10.1109/T-SU.1983.31404", "V", "The Rayleigh speckle model behind Prop. 2. Verified on the Duke Scholars record, 8 Dec 2026."),
    ("09-ultrasound-physics-and-3d", P1, "Deviations from Rayleigh statistics in ultrasonic speckle", "Tuthill, Sperry, Parker", "1988", "Ultrasonic Imaging 10:81-89", "https://www.hajim.rochester.edu/ece/sites/parker/assets/pdf/20-deviations-from-rayleigh-statistics-in-ultrasonic-speckle.pdf", "V", "When Prop. 2's assumption A2 breaks."),
    ("09-ultrasound-physics-and-3d", P2, "Sensorless Freehand 3D Ultrasound Reconstruction via Deep Contextual Learning", "", "2020", "arXiv", "https://arxiv.org/abs/2006.07694", "V", "Deep-learning trackerless 3D."),
    ("09-ultrasound-physics-and-3d", P2, "TUS-REC2024: A Challenge to Reconstruct 3D Freehand Ultrasound Without External Tracker", "", "2025", "arXiv", "https://arxiv.org/abs/2506.21765", "V", "Public benchmark and data."),
    ("09-ultrasound-physics-and-3d", P2, "Deformation-Aware Robotic 3D Ultrasound", "Jiang et al.", "2021", "IEEE journal (Xplore 9495243)", "https://arxiv.org/abs/2107.08411", "V", "Force-induced deformation correction."),
    ("09-ultrasound-physics-and-3d", P1, "DefCor-Net: Physics-Aware Ultrasound Deformation Correction", "", "2023", "arXiv", "https://arxiv.org/abs/2308.03865", "V", "Physics prior on deformation."),
    ("09-ultrasound-physics-and-3d", P1, "Reslicing Ultrasound Images for Data Augmentation and Vessel Reconstruction", "", "2023", "arXiv", "https://arxiv.org/abs/2301.07286", "V", "Vessel reconstruction from slices."),

    # 10 robotic ultrasound
    ("10-robotic-ultrasound", P3, "Robotic Ultrasound Imaging: State-of-the-Art and Future Perspectives", "Jiang, Salcudean, Navab", "2023", "arXiv", "https://arxiv.org/abs/2307.05545", "V", "Field map; start here."),
    ("10-robotic-ultrasound", P2, "Machine Learning in Robotic Ultrasound Imaging: Challenges and Perspectives", "Bi, Jiang, Duelmer, Huang, Navab", "2024", "arXiv", "https://arxiv.org/abs/2401.02376", "V", "Open learning problems in RUS."),
    ("10-robotic-ultrasound", P2, "Medical Robotics for Ultrasound Imaging: Current Systems and Future Trends", "", "", "Springer (PMC open access)", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7898497", "V", "Systems survey."),
    ("10-robotic-ultrasound", P1, "A Survey of Autonomous Robotic Ultrasound Scanning Systems", "", "", "", "https://pure.kfupm.edu.sa/en/publications/a-survey-of-autonomous-robotic-ultrasound-scanning-systems/", "V", "Second survey."),
    ("10-robotic-ultrasound", P2, "A Review and Perspective of Techniques for Autonomous Robotic Ultrasound Acquisitions", "Qin et al.", "2026", "Sensors 26:2081", "https://www.mdpi.com/1424-8220/26/7/2081", "V", "Lists the open problems (recovery, quality, force)."),
    ("10-robotic-ultrasound", P1, "Reinforcement Learning for Ultrasound Image Analysis: A Comprehensive Review", "", "2025", "arXiv", "https://arxiv.org/abs/2502.14995", "V", "RL in ultrasound."),
    ("10-robotic-ultrasound", P2, "Intensity-based ultrasound visual servoing: modeling and validation with 2D and 3D probes", "Nadeau, Krupa", "", "HAL", "https://hal.archives-ouvertes.fr/hal-00854100", "V", "Image-Jacobian ultrasound servoing; the classical baseline."),
    ("10-robotic-ultrasound", P1, "Intensity-based direct visual servoing of an ultrasound probe", "", "", "HAL", "https://hal.archives-ouvertes.fr/hal-00639689", "V", "Conference version of the above."),
    ("10-robotic-ultrasound", P2, "Optimization of ultrasound image quality via visual servoing", "Chatelain, Krupa, Navab", "2015", "ICRA 2015", "https://doi.org/10.1109/ICRA.2015.7140040", "V", "Image quality (confidence) as a visual-servoing objective. Verified on the FAU CRIS record, 8 Dec 2026. Journal version: Confidence-driven control of an ultrasound probe, IEEE T-RO 33(6):1410-1424, 2017, doi 10.1109/TRO.2017.2723618."),
    ("10-robotic-ultrasound", P1, "Ultrasound confidence maps using random walks", "Karamalis, Wein, Klein, Navab", "2012", "Medical Image Analysis 16(6):1101-1112", "https://arxiv.org/abs/2308.09433", "V", "Confidence-map algorithm. Citation verified from the reference list of arXiv 2308.09433 (link), not from the publisher page, which was not reachable."),
    ("10-robotic-ultrasound", P2, "Automatic Normal Positioning of Robotic Ultrasound Probe Based only on Confidence Map Optimization and Force Measurement", "Jiang, Grimm, Zhou, Esteban, Simson, Zahnd, Navab", "2020", "IEEE RA-L 5(2):1342-1349", "https://doi.org/10.1109/LRA.2020.2967682", "V", "Confidence map plus force for probe orientation. Verified on the FAU CRIS record, 8 Dec 2026."),
    ("10-robotic-ultrasound", P1, "Precise Repositioning of Robotic Ultrasound: Improving Registration-based Motion Compensation using Ultrasound Confidence Optimization", "", "2022", "arXiv", "https://arxiv.org/abs/2208.05383", "V", "Confidence optimization for repositioning."),
    ("10-robotic-ultrasound", P3, "Dual-Rate Force-Image Control with Model-Based Orientation Limits for Robotic Ultrasound", "", "2026", "arXiv", "https://arxiv.org/abs/2610.05839", "V", "Close to Project A's dual-rate structure. Read in full."),
    ("10-robotic-ultrasound", P2, "Visuotactile and Explicitly Force-Controlled Robotic Ultrasound for Abdominal Volumetric Reconstruction", "", "2026", "arXiv", "https://arxiv.org/abs/2606.05848", "V", "Recent force-controlled RUS."),
    ("10-robotic-ultrasound", P1, "RUSOpt: Robotic UltraSound Probe Normalization with Bayesian Optimization for In-plane and Out-plane Scanning", "Raina et al.", "2023", "arXiv", "https://arxiv.org/abs/2310.03406", "V", "Probe normalization."),
    ("10-robotic-ultrasound", P2, "Autonomous Navigation of an Ultrasound Probe Towards Standard Scan Planes with Deep Reinforcement Learning", "Li et al.", "2021", "arXiv", "https://arxiv.org/abs/2103.00718", "V", "RL navigation baseline."),
    ("10-robotic-ultrasound", P3, "VesNet-RL: Simulation-based Reinforcement Learning for Real-World US Probe Navigation", "Bi, Jiang, et al.", "2022", "arXiv", "https://arxiv.org/abs/2205.06676", "V", "Vessel-centred RL; a Project B baseline."),
    ("10-robotic-ultrasound", P1, "Image-Guided Navigation of a Robotic Ultrasound Probe for Autonomous Spinal Sonography Using a Shadow-aware Dual-Agent Framework", "Li et al.", "2021", "arXiv", "https://arxiv.org/abs/2111.02167", "V", "Acoustic shadow as an observability cue."),
    ("10-robotic-ultrasound", P1, "Ultrasound-Guided Robotic Navigation with Deep Reinforcement Learning", "Hase et al.", "2020", "arXiv", "https://arxiv.org/abs/2003.13321", "V", "Early deep-RL navigation."),
    ("10-robotic-ultrasound", P2, "Breaking the Latency Barrier: Synergistic Perception and Control for High-Frequency 3D Ultrasound Servoing", "Qian et al.", "2025", "arXiv", "https://arxiv.org/abs/2511.00983", "V", "62 Hz servoing on a UR3e; translation only."),
    ("10-robotic-ultrasound", P3, "Towards expert-level autonomous carotid ultrasonography with large-scale learning-based robotic system", "Haojun Jiang et al.", "2025", "Nature Communications 16:7893", "https://www.nature.com/articles/s41467-025-62865-w", "V", "UltraBot. Large-scale learned scanning; retries, not runtime recovery. Title verified on the article, 8 Dec 2026."),
    ("10-robotic-ultrasound", P2, "EmbodiedUS-FS: Fast Slow Intelligence for Ultrasound Robotics", "Zhang, Wang, Yang, Zhang", "2026", "arXiv", "https://arxiv.org/abs/2606.22319", "V", "Slow/fast brain with a safety shield."),
    ("10-robotic-ultrasound", P1, "Autonomous robotic ultrasound scanning system: a key to enhancing image analysis reproducibility and observer consistency in ultrasound imaging", "Xin-Xin Lin et al.", "2025", "Frontiers in Robotics and AI 12", "https://doi.org/10.3389/frobt.2025.1527686", "V", "Auto-RUSS. Neck (thyroid) scanning, 2.0 N target force with a Z-axis PD controller on a Franka Panda. Verified on the article, 8 Dec 2026."),
    ("10-robotic-ultrasound", P1, "Defining Robust Ultrasound Quality Metrics via an Ultrasound Foundation Model", "Huang et al.", "2026", "arXiv", "https://arxiv.org/abs/2604.19512", "V", "Why PSNR/SSIM are poor ultrasound quality metrics."),

    # 11 vascular access
    ("11-vascular-access", P3, "Deep learning robotic guidance for autonomous vascular access", "Chen et al.", "2020", "Nature Machine Intelligence 2:104–115", "https://www.nature.com/articles/s42256-020-0148-7", "V", "Landmark autonomous venipuncture system."),
    ("11-vascular-access", P2, "VeniBot: Towards Autonomous Venipuncture with Semi-supervised Vein Segmentation from Ultrasound Images", "", "2021", "arXiv", "https://arxiv.org/abs/2105.12945", "V", "Vein segmentation plus needling."),
    ("11-vascular-access", P3, "AURA-CVC: Autonomous Ultrasound-guided Robotic Assistance for Central Venous Catheterization", "Raina, Al-Zogbi, …, Bell, Pandian, Krieger", "2025", "IJCARS 2026", "https://arxiv.org/abs/2507.05979", "V", "Closest prior work to Project B."),
    ("11-vascular-access", P2, "Robotic Ultrasound-Guided Femoral Artery Reconstruction of Anatomically-Representative Phantoms", "Al-Zogbi, Raina, Pandian, Fleiter, Krieger", "2025", "arXiv", "https://arxiv.org/abs/2503.06795", "V", "Phantom protocol from the same group."),
    ("11-vascular-access", P2, "Automatic Cannulation of Femoral Vessels in a Porcine Shock Model", "", "2025", "arXiv", "https://arxiv.org/abs/2506.14467", "V", "In-vivo animal evidence."),
    ("11-vascular-access", P3, "Force Sensing Guided Artery-Vein Segmentation via Sequential Ultrasound Images", "Geng, Meng, Chen, Cao, Zhao, Zhao, Liu", "2024", "arXiv", "https://arxiv.org/abs/2407.21394", "V", "Passive use of compressibility; we must differentiate (Thm. 3)."),
    ("11-vascular-access", P3, "Simulating Vein Compressibility for Femoral Access", "Manicka et al.", "2026", "JMRR 2027", "https://arxiv.org/abs/2611.12818", "V", "Vein collapse versus artery patency model; check against Thm. 3's A_v(f)."),
    ("11-vascular-access", P1, "Mendaera Focalist FDA 510(k) clearance (news)", "", "2025", "industry news", "https://medicaleconomics.com/view/mendaera-receives-fda-clearance-for-handheld-robotic-system-for-ultrasound-guided-procedures", "V", "Regulatory context: handheld robotic needle guidance."),
    ("11-vascular-access", P1, "ROPCA ARTHUR and DIANA FDA clearance (news)", "", "2026", "industry news", "https://dieurope.com/ultrasound/fda-clears-ropcas-automated-ultrasound-robot-and-ai-software.html", "V", "Regulatory context: supervised automated ultrasound."),
]


# Textbooks: (area, title, authors, edition_or_year, access, url, direct_pdf, why)
# access: "Open access (CC BY 4.0)" may be committed with attribution; "Free from author/publisher"
# means free to read but NOT licensed for redistribution; "Buy / library" has no free copy.
TEXTBOOKS = [
    ("Robotics and manipulation", "A Mathematical Introduction to Robotic Manipulation", "Murray, Li, Sastry", "", "Open access (CC BY 4.0)", "https://library.oapen.org/handle/20.500.12657/112144", "", "Screw theory, grasp and contact models, hybrid force/position control. Rigorous, and the only CC BY book here."),
    ("Robotics and manipulation", "Modern Robotics: Mechanics, Planning, and Control", "Lynch, Park", "free preprint v2", "Free from author/publisher", "https://hades.mech.northwestern.edu/index.php/Modern_Robotics", "https://hades.mech.northwestern.edu/images/2/25/MR-v2.pdf", "Kinematics, dynamics and force control in product-of-exponentials form."),
    ("Robotics and manipulation", "Underactuated Robotics (online course notes)", "Tedrake", "living notes", "Free from author/publisher", "https://underactuated.mit.edu/", "", "Optimal control, Lyapunov analysis and trajectory optimization, with code."),
    ("Robotics and manipulation", "Robotics: Modelling, Planning and Control", "Siciliano, Sciavicco, Villani, Oriolo", "", "Buy / library", "", "", "The standard force/impedance control chapters for manipulators."),
    ("Control theory", "Feedback Systems: An Introduction for Scientists and Engineers", "Åström, Murray", "2nd ed.", "Free from author/publisher", "https://www.cds.caltech.edu/~murray/amwiki/Second_Edition.html", "http://www.cds.caltech.edu/~murray/books/AM08/pdf/fbs-public_24Jul2020.pdf", "Feedback, stability, robustness and delay; the control foundation. (Site now at fbsbook.org.)"),
    ("Control theory", "Model Predictive Control: Theory, Computation, and Design", "Rawlings et al.", "2nd ed.", "Free from author/publisher", "https://engineering.ucsb.edu/~jbraw/mpc/MPC-book-2nd-edition-4th-printing.pdf", "https://engineering.ucsb.edu/~jbraw/mpc/MPC-book-2nd-edition-4th-printing.pdf", "Constrained control and invariant sets; the QP shield is a one-step MPC."),
    ("Control theory", "Convex Optimization", "Boyd, Vandenberghe", "", "Free from author/publisher", "https://web.stanford.edu/~boyd/cvxbook/", "https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf", "QPs, duality and feasibility: everything the CBF-QP shield needs."),
    ("Control theory", "Nonlinear Systems", "Khalil", "", "Buy / library", "", "", "Lyapunov, invariance and comparison lemmas for the shield proofs."),
    ("Estimation and information", "Bayesian Filtering and Smoothing", "Särkkä et al.", "2nd ed. (2023 online version)", "Free from author/publisher", "https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf", "https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf", "Kalman and particle filters for the probe-to-vessel belief (Project B)."),
    ("Estimation and information", "Information Theory, Inference, and Learning Algorithms", "MacKay", "", "Buy / library", "https://www.cambridge.org/9780521642989", "", "KL divergence, Fisher information and sequential testing, explained intuitively. (A free online copy has long existed on the author's site; I did not verify the current link.)"),
    ("Estimation and information", "Elements of Information Theory", "Cover, Thomas", "", "Buy / library", "", "", "KL divergence and the data processing inequality (Prop. 1, Thm. 3)."),
    ("Estimation and information", "Fundamentals of Statistical Signal Processing, Vol. I: Estimation Theory", "Kay", "", "Buy / library", "", "", "Fisher information and the Cramér–Rao bound (Prop. 2)."),
    ("Estimation and information", "Sequential Analysis", "Wald", "", "Buy / library", "", "", "The SPRT and its expected sample size (Thm. 3)."),
    ("Learning and decision making", "Reinforcement Learning: An Introduction", "Sutton, Barto", "2nd ed.", "Buy / library", "https://mitpressbookstore.mit.edu/book/9780262039246", "", "The RL foundation. (The authors also host a free PDF on incompleteideas.net; I did not open it today.)"),
    ("Learning and decision making", "Algorithms for Decision Making", "Kochenderfer, Wheeler, Wray", "", "Free from author/publisher", "https://algorithmsbook.com", "", "POMDPs, belief-space planning and information gathering; the decision layer of Project B."),
    ("Learning and decision making", "Pattern Recognition and Machine Learning", "Bishop", "2006", "Free from author/publisher", "https://www.microsoft.com/en-us/research/people/cmbishop/prml-book/", "https://www.microsoft.com/en-us/research/wp-content/uploads/2006/01/Bishop-Pattern-Recognition-and-Machine-Learning-2006.pdf", "Probabilistic modelling and Gaussian processes."),
    ("Learning and decision making", "Probabilistic Machine Learning: An Introduction (Book 1) and Advanced Topics (Book 2)", "Murphy", "2022 / 2023", "Free from author/publisher", "https://probml.github.io/pml-book/book1.html", "", "Modern probabilistic ML, including diffusion, flows and world models (Book 2: https://probml.github.io/pml-book/book2.html)."),
    ("Learning and decision making", "Understanding Deep Learning", "Prince", "", "Free from author/publisher", "https://github.com/udlbook/udlbook", "", "Clear deep-learning foundations, including transformers and diffusion. Repo is CC BY-NC-ND 4.0."),
    ("Ultrasound", "Ultrasound imaging lecture notes (DTU course, 2024)", "Jensen", "2024", "Free from author/publisher", "https://home.healthtech.dtu.dk/jaj/aui_2024/reading_material/notes_aui_2024.pdf", "https://home.healthtech.dtu.dk/jaj/aui_2024/reading_material/notes_aui_2024.pdf", "Pulse-echo physics, beam profiles and the Field II simulator, from Field II's author."),
    ("Ultrasound", "Diagnostic Ultrasound Imaging: Inside Out", "Szabo", "", "Buy / library", "", "", "Beam point-spread function and speckle (Prop. 2)."),
]

READING_PATH = [
    ("Week 1 · The field", ["https://arxiv.org/abs/2307.05545", "https://www.nature.com/articles/s42256-020-0148-7", "https://arxiv.org/abs/2507.05979"]),
    ("Week 2 · Control foundations", ["https://scilit.com/publications/335aee0a2f3f59cf337fed2dd4afc238", "https://arxiv.org/abs/1903.11199", "https://arxiv.org/abs/2112.08445", "https://arxiv.org/abs/2411.17079"]),
    ("Week 3 · Calibrated safety", ["https://arxiv.org/abs/2107.07511", "https://arxiv.org/abs/2106.00170", "https://arxiv.org/abs/2407.03569", "https://arxiv.org/abs/2606.15366"]),
    ("Week 4 · Observability and physics", ["https://www.fs.isy.liu.se/Edu/Courses/ObserversPhD/CourseMaterial/Hermann_Krener_1977.pdf", "https://arxiv.org/abs/2109.09007", "https://mi.eng.cam.ac.uk/reports/abstracts/gee_tr510.html", "https://arxiv.org/abs/2407.21394"]),
    ("Week 5 · The policies we must make safe", ["https://arxiv.org/abs/2303.04137", "https://arxiv.org/abs/2410.24164", "https://arxiv.org/abs/2506.07339", "https://arxiv.org/abs/2511.06385"]),
    ("Week 6 · Closest competitors (read in full)", ["https://arxiv.org/abs/2405.04859", "https://arxiv.org/abs/2610.05839", "https://arxiv.org/abs/2610.06010", "https://arxiv.org/abs/2607.21918"]),
]


def ident(url):
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", url)
    if m:
        return f"arXiv:{m.group(1)}"
    m = re.search(r"nature\.com/articles/(s\d+-\d+-\d+-\w+)", url)
    if m:
        return f"10.1038/{m.group(1).replace('.pdf', '')}"
    m = re.search(r"(10\.\d{4,}/[^\s/]+(?:/[^\s]+)?)", url)
    if m and "frontiersin" in url:
        return m.group(1).replace("/full", "")
    return ""


def esc(s):
    return s.replace("|", "\\|")


def main():
    titles = {p[6]: p for p in PAPERS}
    assert len(titles) == len(PAPERS), "duplicate URL"
    for _, urls in READING_PATH:
        for u in urls:
            assert u in titles, u
    os.makedirs(os.path.join(ROOT, "zotero"), exist_ok=True)

    with open(os.path.join(ROOT, "library.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["folder", "priority", "title", "authors", "year", "venue", "url", "identifier", "tag", "why_it_matters"])
        for p in PAPERS:
            w.writerow([p[0], p[1], p[2], p[3], p[4], p[5], p[6], ident(p[6]), p[7], p[8]])

    order = {P3: 0, P2: 1, P1: 2}
    counts = {}
    for folder, (name, blurb) in FOLDERS.items():
        rows = sorted([p for p in PAPERS if p[0] == folder], key=lambda p: (order[p[1]], p[4] or "0000"))
        counts[folder] = (len(rows), sum(1 for r in rows if r[1] == P3))
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
        lines = [f"# {name}", "", blurb, "",
                 f"**{len(rows)} papers** · ★★★ must-read · ★★ core · ★ reference · tag **V** verified, **S** check before citing", "",
                 "| | Paper | Authors | Year · Venue | Why it matters to us | Tag |", "| :-: | --- | --- | --- | --- | :-: |"]
        for p in rows:
            venue = " · ".join(x for x in (p[4], p[5]) if x)
            lines.append(f"| {p[1]} | [{esc(p[2])}]({p[6]}) | {esc(p[3]) or '—'} | {esc(venue) or '—'} | {esc(p[8])} | {p[7]} |")
        lines += ["", f"Zotero import list: [`../zotero/{folder}.txt`](../zotero/{folder}.txt)", "",
                  '<p align="center"><a href="../README.md">← Library index</a> · <a href="../../README.md">Repository overview</a></p>', ""]
        with open(os.path.join(ROOT, folder, "README.md"), "w") as fh:
            fh.write("\n".join(lines))
        ids = [ident(p[6]) for p in rows if ident(p[6])]
        with open(os.path.join(ROOT, "zotero", f"{folder}.txt"), "w") as fh:
            fh.write("\n".join(ids) + "\n")

    os.makedirs(os.path.join(ROOT, "00-textbooks"), exist_ok=True)
    tl = ["# Textbooks", "",
          "The books behind the math in docs/09. **Access** tells you what you may do with the file:", "",
          "- **Open access (CC BY 4.0):** free, and you may store and share it with attribution.",
          "- **Free from author/publisher:** free to read and download for yourself, but not licensed for redistribution. Keep it out of the repo.",
          "- **Buy / library:** no free copy. Use your university library.", ""]
    with open(os.path.join(ROOT, "textbooks.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["area", "title", "authors", "edition", "access", "url", "direct_pdf", "why_it_matters"])
        for t in TEXTBOOKS:
            w.writerow(t)
    for area in dict.fromkeys(t[0] for t in TEXTBOOKS):
        tl += [f"## {area}", "", "| Book | Authors | Access | Why it matters to us |", "| --- | --- | --- | --- |"]
        for t in [t for t in TEXTBOOKS if t[0] == area]:
            name = f"[{esc(t[1])}]({t[5]})" if t[5] else esc(t[1])
            if t[3]:
                name += f" ({esc(t[3])})"
            acc = t[4] + (f" · [PDF]({t[6]})" if t[6] and t[6] != t[5] else "")
            tl.append(f"| {name} | {esc(t[2])} | {acc} | {esc(t[7])} |")
        tl.append("")
    tl += ['<p align="center"><a href="../README.md">← Library index</a> · <a href="../../README.md">Repository overview</a></p>', ""]
    with open(os.path.join(ROOT, "00-textbooks", "README.md"), "w") as fh:
        fh.write("\n".join(tl))

    total = len(PAPERS)
    n3 = sum(1 for p in PAPERS if p[1] == P3)
    nS = sum(1 for p in PAPERS if p[7] == "S")
    idx = [
        "# 📚 Research library", "",
        f"**{total} papers in {len(FOLDERS)} topic folders.** {n3} are marked ★★★ must-read. {total - nS} have titles verified against the paper page or a search result; {nS} are tagged **S** and need a check before you cite them.", "",
        "> [!NOTE]",
        "> **Only legitimate sources.** Every link was seen in a live search result or opened. Authors appear only where they were read from the page, otherwise the cell shows a dash. Nothing is invented. Several 2026 arXiv entries are recent preprints and not yet peer-reviewed. Check whether a published version exists before citing.", "",
        "## Folders", "",
        "| Folder | Topic | Papers | ★★★ |", "| --- | --- | :-: | :-: |",
        f"| [00-textbooks](00-textbooks/README.md) | Textbooks: free, open-access and library copies | {len(TEXTBOOKS)} books | — |",
    ]
    for folder, (name, blurb) in FOLDERS.items():
        idx.append(f"| [{folder}]({folder}/README.md) | {name} | {counts[folder][0]} | {counts[folder][1]} |")
    idx += ["", "## Six-week reading path", "", "Read in this order. Each week builds the tool the next one uses.", ""]
    for week, urls in READING_PATH:
        idx.append(f"**{week}**")
        idx.append("")
        for u in urls:
            p = titles[u]
            idx.append(f"- [{p[2]}]({u}) · *{p[8]}*")
        idx.append("")
    idx += [
        "## How to use it (recommended setup)", "",
        "1. **Zotero (free) as the reader and citation manager.** Make one Zotero collection per folder. Open the folder's list in [`zotero/`](zotero/), copy the identifiers, and paste them into Zotero's *Add Item by Identifier* (magic-wand) box. Zotero fetches the metadata and the arXiv PDF for you.",
        "2. **Better BibTeX for Zotero** to export a `.bib` for LaTeX. That way the BibTeX comes from the publisher metadata, not from hand-typed entries.",
        "3. **This repo stays the source of truth** for *why* each paper matters. To add a paper, add one line to `PAPERS` in [`scripts/build_library.py`](../scripts/build_library.py) and run it. The folder tables, the CSV and the Zotero lists all regenerate.",
        "4. **Do not commit PDFs.** They bloat the repo and many publisher PDFs cannot be redistributed. Links plus Zotero give you the same thing.", "",
        "Everything is also in one spreadsheet: [`library.csv`](library.csv). It opens in Excel or Google Sheets, and you can filter it by folder, priority or tag.", "",
        "Entries without an arXiv ID or DOI (technical reports, theses, HAL records, news) are not in the Zotero lists. Add those with Zotero's browser connector from the link.", "",
        "## PDFs on your own machine", "",
        "One command downloads every paper and free textbook it can get legally:\n\n```bash\npython3 scripts/fetch_pdfs.py                        # everything\npython3 scripts/fetch_pdfs.py --email you@uni.edu    # also ask Unpaywall, which finds more open copies\n```\n\nIt needs only Python 3, so it runs the same on a laptop and on the tablet (Termux: `pkg install python git`, then clone the repo and run the command). PDFs go into `library/pdfs/<folder>/`. Files you already have are skipped, so re-run it any time.\n\nIt tries arXiv first, then the paper's own PDF link, open repositories (Europe PMC, HAL, MDPI), and the open-access copies that OpenAlex and Unpaywall know for the DOI. It saves a file only when the server really returns a PDF. Papers it cannot get legally are listed in `library/pdfs/MISSING.md` with their links, so you can download them through your university library. Your email is sent only to Unpaywall, and only when you pass `--email`.\n\n`library/pdfs/` is in `.gitignore`, because most of these files are free to read but not licensed for redistribution, so they should not be pushed. The one exception is the CC BY 4.0 robotics book, which you may commit with attribution.", "",
        '<p align="center"><a href="../README.md">← Repository overview</a></p>', "",
    ]
    with open(os.path.join(ROOT, "README.md"), "w") as fh:
        fh.write("\n".join(idx))
    print(f"{total} papers, {n3} must-read, {nS} tagged S")


if __name__ == "__main__":
    main()
