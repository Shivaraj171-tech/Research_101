# 📚 Research library

**131 papers in 11 topic folders.** 34 are marked ★★★ must-read. 131 have titles verified against the paper page or a search result; 0 are tagged **S** and need a check before you cite them.

> [!NOTE]
> **Only legitimate sources.** Every link was seen in a live search result or opened. Authors appear only where they were read from the page, otherwise the cell shows a dash. Nothing is invented. Several 2026 arXiv entries are recent preprints and not yet peer-reviewed. Check whether a published version exists before citing.

## Folders

| Folder | Topic | Papers | ★★★ |
| --- | --- | :-: | :-: |
| [00-textbooks](00-textbooks/README.md) | Textbooks: free, open-access and library copies | 20 books | — |
| [01-safety-critical-control](01-safety-critical-control/README.md) | Safety-critical control | 10 | 3 |
| [02-uncertainty-and-conformal](02-uncertainty-and-conformal/README.md) | Uncertainty and conformal prediction | 15 | 5 |
| [03-contact-force-and-compliance](03-contact-force-and-compliance/README.md) | Contact, force and compliance | 8 | 2 |
| [04-safe-and-real-world-rl](04-safe-and-real-world-rl/README.md) | Safe and real-world RL | 8 | 3 |
| [05-vla-and-generative-policies](05-vla-and-generative-policies/README.md) | VLA and generative policies | 19 | 4 |
| [06-world-models](06-world-models/README.md) | World models | 10 | 3 |
| [07-vision-encoders-and-optical-flow](07-vision-encoders-and-optical-flow/README.md) | Vision encoders and optical flow | 9 | 1 |
| [08-active-sensing-and-observability](08-active-sensing-and-observability/README.md) | Active sensing and observability | 8 | 3 |
| [09-ultrasound-physics-and-3d](09-ultrasound-physics-and-3d/README.md) | Ultrasound physics and 3D reconstruction | 11 | 2 |
| [10-robotic-ultrasound](10-robotic-ultrasound/README.md) | Robotic ultrasound | 24 | 4 |
| [11-vascular-access](11-vascular-access/README.md) | Vascular access | 9 | 4 |

## Six-week reading path

Read in this order. Each week builds the tool the next one uses.

**Week 1 · The field**

- [Robotic Ultrasound Imaging: State-of-the-Art and Future Perspectives](https://arxiv.org/abs/2307.05545) · *Field map; start here.*
- [Deep learning robotic guidance for autonomous vascular access](https://www.nature.com/articles/s42256-020-0148-7) · *Landmark autonomous venipuncture system.*
- [AURA-CVC: Autonomous Ultrasound-guided Robotic Assistance for Central Venous Catheterization](https://arxiv.org/abs/2507.05979) · *Closest prior work to Project B.*

**Week 2 · Control foundations**

- [Impedance Control: An Approach to Manipulation (Parts I–III)](https://scilit.com/publications/335aee0a2f3f59cf337fed2dd4afc238) · *The foundation for admittance/impedance control on the UR7e.*
- [Control Barrier Functions: Theory and Applications](https://arxiv.org/abs/1903.11199) · *The standard CBF reference; definitions and QP safety filters used throughout.*
- [Safety-Critical Control with Input Delay](https://arxiv.org/abs/2112.08445) · *Predictor-based CBFs under input delay; the starting point for the delay term in Thm. 4.*
- [Zero-Order Control Barrier Functions for Sampled-Data Systems with State and Input Dependent Safety Constraints](https://arxiv.org/abs/2411.17079) · *Sampled-data safety: the gap between a continuous proof and a 500 Hz implementation.*

**Week 3 · Calibrated safety**

- [A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification](https://arxiv.org/abs/2107.07511) · *Read first for conformal prediction.*
- [Adaptive Conformal Inference Under Distribution Shift](https://arxiv.org/abs/2106.00170) · *The ACI update and its long-run coverage bound, the core of Thm. 4's frequency guarantee.*
- [Safety-Critical Control with Uncertainty Quantification using Adaptive Conformal Prediction](https://arxiv.org/abs/2407.03569) · *Closest prior work to Thm. 4 (ACI + CBF). Read in full.*
- [Robust Conformal CBF and CLF Controllers via Iterative Policy Updates](https://arxiv.org/abs/2606.15366) · *Handles the closed-loop distribution shift that breaks naive conformal guarantees.*

**Week 4 · Observability and physics**

- [Nonlinear Controllability and Observability](https://www.fs.isy.liu.se/Edu/Courses/ObserversPhD/CourseMaterial/Hermann_Krener_1977.pdf) · *The definition of nonlinear observability used in Prop. 1–2.*
- [Observability-Aware Trajectory Optimization: Theory, Viability, and State of the Art](https://arxiv.org/abs/2109.09007) · *Gramians and Fisher information for planning; names the open problem we address.*
- [Sensorless freehand 3D ultrasound in real tissue: speckle decorrelation without fully developed speckle (TR510)](https://mi.eng.cam.ac.uk/reports/abstracts/gee_tr510.html) · *Physics basis of Prop. 2 and its limits in real tissue.*
- [Force Sensing Guided Artery-Vein Segmentation via Sequential Ultrasound Images](https://arxiv.org/abs/2407.21394) · *Passive use of compressibility; we must differentiate (Thm. 3).*

**Week 5 · The policies we must make safe**

- [Diffusion Policy: Visuomotor Policy Learning via Action Diffusion](https://arxiv.org/abs/2303.04137) · *The diffusion-policy reference; a policy under test.*
- [π0: A Vision-Language-Action Flow Model for General Robot Control](https://arxiv.org/abs/2410.24164) · *Flow-matching VLA with action chunks: a policy under test.*
- [Real-Time Execution of Action Chunking Flow Policies (RTC)](https://arxiv.org/abs/2506.07339) · *Asynchronous chunk execution under delay; the execution baseline for Thm. 4.*
- [PACS: Path-Consistent Safety Filtering for Diffusion Policies](https://arxiv.org/abs/2511.06385) · *Strongest safety filter for diffusion policies; no force regulation.*

**Week 6 · Closest competitors (read in full)**

- [Guarding Force: Safety-Critical Compliant Control for Robot-Environment Interaction](https://arxiv.org/abs/2405.04859) · *Force CBF with unknown stiffness on a UR3e. The prior art that narrows Project A.*
- [Dual-Rate Force-Image Control with Model-Based Orientation Limits for Robotic Ultrasound](https://arxiv.org/abs/2610.05839) · *Close to Project A's dual-rate structure. Read in full.*
- [Recon2Servo: Robotic Ultrasound Visual Servoing via Learned Image-to-Motion Inference](https://arxiv.org/abs/2610.06010) · *DINOv3 encoder for pose from image pairs; a direct comparison for Project B.*
- [Action-Conditioned World Model for Goal Plane Guidance in Robotic Neck Ultrasound](https://arxiv.org/abs/2607.21918) · *Neck ultrasound, same anatomy as our central-line target.*

## How to use it (recommended setup)

1. **Zotero (free) as the reader and citation manager.** Make one Zotero collection per folder. Open the folder's list in [`zotero/`](zotero/), copy the identifiers, and paste them into Zotero's *Add Item by Identifier* (magic-wand) box. Zotero fetches the metadata and the arXiv PDF for you.
2. **Better BibTeX for Zotero** to export a `.bib` for LaTeX. That way the BibTeX comes from the publisher metadata, not from hand-typed entries.
3. **This repo stays the source of truth** for *why* each paper matters. To add a paper, add one line to `PAPERS` in [`scripts/build_library.py`](../scripts/build_library.py) and run it. The folder tables, the CSV and the Zotero lists all regenerate.
4. **Do not commit PDFs.** They bloat the repo and many publisher PDFs cannot be redistributed. Links plus Zotero give you the same thing.

Everything is also in one spreadsheet: [`library.csv`](library.csv). It opens in Excel or Google Sheets, and you can filter it by folder, priority or tag.

Entries without an arXiv ID or DOI (technical reports, theses, HAL records, news) are not in the Zotero lists. Add those with Zotero's browser connector from the link.

## PDFs on your own machine

One command downloads every paper and free textbook it can get legally:

```bash
python3 scripts/fetch_pdfs.py                        # everything
python3 scripts/fetch_pdfs.py --email you@uni.edu    # also ask Unpaywall, which finds more open copies
```

It needs only Python 3, so it runs the same on a laptop and on the tablet (Termux: `pkg install python git`, then clone the repo and run the command). PDFs go into `library/pdfs/<folder>/`. Files you already have are skipped, so re-run it any time.

It tries arXiv first, then the paper's own PDF link, open repositories (Europe PMC, HAL, MDPI), and the open-access copies that OpenAlex and Unpaywall know for the DOI. It saves a file only when the server really returns a PDF. Papers it cannot get legally are listed in `library/pdfs/MISSING.md` with their links, so you can download them through your university library. Your email is sent only to Unpaywall, and only when you pass `--email`.

`library/pdfs/` is in `.gitignore`, because most of these files are free to read but not licensed for redistribution, so they should not be pushed. The one exception is the CC BY 4.0 robotics book, which you may commit with attribution.

<p align="center"><a href="../README.md">← Repository overview</a></p>
