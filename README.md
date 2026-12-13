<p align="center">
  <img src="assets/hero.svg" alt="Safe Active Observability: a probe compresses tissue, the vein collapses while the artery stays open, and contact force stays below the safety limit" width="100%">
</p>

<p align="center">
  <img src="assets/badge-status.svg" alt="status: proposal">
  <img src="assets/badge-access.svg" alt="access: private">
  <img src="assets/badge-robot.svg" alt="robot: UR7e">
  <img src="assets/badge-theory.svg" alt="results: 2 propositions, 2 theorems">
  <a href="library/README.md"><img src="assets/badge-refs.svg" alt="library: 131 papers"></a>
</p>

<p align="center">
  <b>A contact-imaging robot must press to see, and must not press too hard.</b><br>
  This program turns that tension into theorems, a controller, and falsifiable predictions.
</p>

<p align="center">
  <a href="#-the-idea-in-60-seconds">Idea</a> ·
  <a href="#-four-results">Results</a> ·
  <a href="#-system-architecture">Architecture</a> ·
  <a href="#-two-projects-one-thesis">Projects</a> ·
  <a href="#-falsifiable-predictions">Predictions</a> ·
  <a href="#-roadmap">Roadmap</a> ·
  <a href="#-repository-map">Docs</a> ·
  <a href="library/README.md">Library</a>
</p>

> [!WARNING]
> **Confidential. Keep this repository private.** It contains unfiled research ideas. Talk to your university technology-transfer office before any of it becomes public, including preprints, posters and talks.

---

## 🧭 The idea in 60 seconds

Some robots can only sense *through contact*: an ultrasound probe on the neck, a palpation finger, a tactile sensor. For these robots, many of the states that matter are **invisible to passive sensing**:

- which way the probe drifted out of plane;
- whether the vessel under the probe is a vein or an artery;
- whether acoustic coupling is still good.

They become observable only when the robot **excites** them: it tilts, dithers or presses. Every bit of excitation spends **safety margin**.

**Safe Active Observability** makes this trade-off exact.

| Question | Answer from this program |
| --- | --- |
| Can a bigger vision encoder, VLA or world model recover the hidden state? | **No.** Not if the state is unobservable from the input (Prop. 1). |
| How should the robot move to *make* it observable? | Speckle physics gives the optimal dither: **d\* = σₑ√u\*(c) ≤ σₑ**. It is set by the beam width σₑ and the frame-to-frame correlation at rest, c (Prop. 2, revised 8 Dec after a speckle simulation). |
| How much does safety cost? | Information is monotone in excitation, so the optimum sits on the safety boundary. **Every newton of margin raises the number of compressions needed** (Thm. 3). |
| How tight can the margin safely be? | A delay-aware conformal shield keeps chunked VLA or diffusion policies inside force limits, with a long-run violation bound (Thm. 4). |

---

## 📐 Four results

> Results marked **[I]** are our derivations. They are stated with their assumptions in [docs/09](docs/09-core-contribution-safe-active-observability.md), so they can be checked line by line. None is published yet.

<details open>
<summary><b>Proposition 1: Encoder invariance.</b> Capacity cannot create information that is not in the input.</summary>

<br>

If the current image $I_t$ is conditionally independent of the motion $(\dot T_t, a^\star)$ given the observable state $z_t$, then for **any** encoder $\varphi$

$$
I\big(\varphi(I_t);\ \dot T_t \,\big|\, z_t\big) = 0,
\qquad
\mathbb{E}\,\lVert \hat a - a^\star \rVert^2 \;\ge\; \mathbb{E}\,\operatorname{tr}\operatorname{Cov}\!\left(a^\star \mid I_t\right).
$$

Swapping DINOv2 for V-JEPA 2 or an ultrasound foundation model cannot beat this floor. A second frame or a known excitation can.
</details>

<details open>
<summary><b>Proposition 2: Speckle is sign-blind; the optimal dither is set by the beam width and the noise.</b></summary>

<br>

With fully developed speckle and a Gaussian elevational profile, $\rho(\Delta)=\exp(-\Delta^2/2\sigma_e^2)$. Then:

$$
\rho(\Delta)=\rho(-\Delta),\qquad
\mathcal I(\Delta) = \frac{\Delta^2}{\sigma_e^4 s^2}\,e^{-\Delta^2/\sigma_e^2}\ \ (\mathcal I(0)=0),\qquad
\rho(e{+}d)-\rho(e{-}d) = -2\,e^{-\frac{e^2+d^2}{2\sigma_e^2}}\sinh\!\Big(\frac{ed}{\sigma_e^2}\Big).
$$

The difference is odd in $e$, so the **sign is recovered**. Its slope at $e=0$ is largest at $d=\sigma_e$. But the correlation noise shrinks as $\rho\to1$, so the *variance-optimal* dither is smaller: $d^\star=\sigma_e\sqrt{u^\star(c)}$, where $u^\star$ solves $u=\tanh(u/2-\ln c)$ and $c$ is the frame-to-frame correlation at rest. As $c\to1$, $d^\star\approx\sigma_e\sqrt{1-c^2}$. A speckle simulation confirmed the trend. The formula ran 1.2–1.5× high, so it seeds the P2 sweep rather than replacing it ([docs/09 §4a](docs/09-core-contribution-safe-active-observability.md)).

<p align="center"><img src="assets/prop2-speckle.svg" alt="Animated plots of the speckle correlation, its Fisher information, and the two-sided dither response" width="100%"></p>
</details>

<details open>
<summary><b>Theorem 3: Safety–information trade-off for vessel identification.</b></summary>

<br>

Model the artery as incompressible and the vein as $A_v(f)=A_v^0e^{-f/f_v}$, measured with noise $\sigma_A$. Take $n$ compression pairs at $f_0$ and $f_0+\Delta$ under the shield constraint $f_0+\Delta\le f_{\max}-m$. Then:

$$
\mathrm{KL}(\Delta)=\frac{\mu_v(\Delta)^2}{4\sigma_A^2}\ \uparrow\ \text{in }\Delta
\;\Rightarrow\;
\Delta^\star=f_{\max}-m-f_0,
\qquad
\mathbb E[n]\ \ge\ \frac{(1-2\epsilon)\ln\frac{1-\epsilon}{\epsilon}}{\mathrm{KL}(\Delta^\star)}\approx\frac{\ln(1/\epsilon)}{\mathrm{KL}(\Delta^\star)},
\qquad
\frac{\partial\,\mathrm{KL}}{\partial m}<0 .
$$

<p align="center"><img src="assets/thm3-tradeoff.svg" alt="Animated plot: expected number of compressions rises steeply with safety margin" width="100%"></p>
</details>

<details open>
<summary><b>Theorem 4: Delay-aware conformal force shield for chunked policies.</b></summary>

<br>

At each control step, a QP projects the policy's action onto

$$
\hat f_{k+1\mid k}(u) + r_k + L\,T\,\mathbb 1[\tau_k>\tau_0] \;\le\; f_{\max}-(1-\gamma)\,h_k ,
$$

where $r_k$ is an adaptive-conformal residual quantile and $\tau_k$ is the measured inference delay. When the conformal event holds, $h_{k+1}\ge(1-\gamma)h_k$. The long-run violation frequency is at most $R\,\big(\alpha + \frac{\max\{\alpha_1,1-\alpha_1\}+\eta}{\eta K}\big)$ with $R = 1+\lceil \bar r/\delta\rceil$ (ACI constant from Gibbs & Candès 2021, Prop. 4.1). This is a frequency bound, not a per-step probability.

<p align="center"><img src="assets/thm4-shield.svg" alt="Animated schematic: policy force spikes at chunk switches are clipped by the shield below a margin that shrinks over time" width="100%"></p>
</details>

---

## 🏗️ System architecture

```mermaid
flowchart LR
    subgraph Perception["Perception (learned, bounded by Prop. 1)"]
        US["B-mode stream"] --> ENC["Encoder<br/>(2-frame + dither-aware)"]
        FT["F/T sensor<br/>(UR7e, 500 Hz RTDE)"] --> EST
        ENC --> EST["Belief<br/>offset · tilt · coupling · vein/artery"]
    end

    subgraph Decide["Active observability (Prop. 2, Thm. 3)"]
        EST --> INFO{"Information<br/>sufficient?"}
        INFO -- "no" --> EXC["Choose excitation<br/>dither d* = σₑ√u*(c) · compression Δ*"]
        INFO -- "yes" --> TASK["Task action<br/>(VLA / diffusion / RL chunk)"]
    end

    subgraph Safety["Safety layer (Thm. 4)"]
        EXC --> QP["Delay-aware conformal<br/>force shield (QP)"]
        TASK --> QP
        QP --> ADM["500 Hz admittance<br/>force_mode"]
    end

    ADM --> ROBOT(("UR7e + probe"))
    ROBOT --> US
    ROBOT --> FT
    QP -.->|"conformal residuals r_k"| QP
```

---

## 🧪 Two projects, one thesis

<table>
<tr>
<td width="50%" valign="top">

### Project A: Contact-safe execution
**The safety half.** A chunk-to-control interface that keeps contact force bounded for **any** chunked policy (VLA, diffusion or RL) under unknown stiffness and inference delay.

- Delay-aware conformal shield (Thm. 4)
- Tested on 3 tasks × 3 policies × a delay sweep, at least 2 tasks outside ultrasound
- Baselines: UR `force_mode`, energy tank, PACS-style slow-down, fixed-margin CBF, RTC without a shield, plus ablations

→ [docs/03](docs/03-project-a-contact-safe-execution.md)

</td>
<td width="50%" valign="top">

### Project B: Observable vascular ultrasound
**The observability half.** A calibrated probe-to-vessel belief that is driven *actively*, holding and recovering vascular views on a vascular phantom and a central-line neck phantom.

- Optimal speckle dither (Prop. 2)
- Compression-based vein/artery identification with sample-complexity guarantees (Thm. 3)
- Releasable loss-of-view benchmark

→ [docs/04](docs/04-project-b-observable-vascular-ultrasound.md)

</td>
</tr>
</table>

---

## 🎯 Falsifiable predictions

Each prediction is a number derived **before** the experiment.

| ID | Prediction | Falsified if |
| :-: | --- | --- |
| **P1** | Encoder swaps do not reduce stationary-phase error; a second frame or a known dither does | An encoder change beats the 0.524 mm noise floor in the holding phase |
| **P2** | The variance-optimal dither is d* = σₑ√u\*(c) < σₑ and grows as the at-rest correlation c falls | The minimum sits at or above σₑ at high SNR, or does not grow as c falls |
| **P3** | A two-sided dither recovers sign(e) at the rate predicted by speckle noise | Accuracy is well below the prediction |
| **P4** | Compressions to identify the vessel scale as ln(1/ε)/KL(Δ\*) | Cycles do not fall as the margin m tightens |
| **P5** | Violation frequency ≤ R(α + C/(ηK)), C = max(α₁, 1−α₁) + η under the measured delay trace | The realized frequency exceeds the bound |

---

## 🗺️ Roadmap

```mermaid
flowchart LR
    W0(["Wk 0<br/>RSS Stage 1 in"]) --> W4["Wk 1–4<br/>Formalize shield<br/>Stage-0 rig characterization"]
    W4 --> W8["Wk 5–8<br/>500 Hz admittance + shield<br/>baselines, delay harness"]
    W8 --> D1{{"Wk 9–12<br/>Decision 1:<br/>calibrated beats fixed margin?"}}
    D1 --> W18["Wk 13–18<br/>Hardware trials<br/>3 tasks × 3 policies"]
    W18 --> W20["Wk 19–20<br/>Invention disclosure<br/>then Paper A"]
    W8 --> B12["Wk 9–12<br/>Belief estimator v1"]
    B12 --> D2{{"Wk 13–18<br/>Decision 2:<br/>is the belief calibrated?"}}
    D2 --> B30["Wk 21–30<br/>Active decision layer<br/>dither + compression"]
    B30 --> B38["Wk 31–38<br/>Phantom main trials"]
    B38 --> B40(["Wk 39–40<br/>Paper B + benchmark"])
```

Venue targets and verified dates are in [docs/07](docs/07-venues-and-roadmap.md).

---

## 📚 Repository map

| | Document | What's inside |
| :-: | --- | --- |
| 📚 | [**Library**](library/README.md) | 131 papers in 11 topic folders, 20 textbooks, a 6-week reading path, a CSV, Zotero import lists and a PDF fetch script |
| ⭐ | [**09 · Core contribution**](docs/09-core-contribution-safe-active-observability.md) | Safe Active Observability: assumptions, Props 1–2, Thms 3–4, proofs, predictions |
| ✅ | [**11 · Numerical validation**](docs/11-numerical-validation.md) | Monte-Carlo checks: Thm 3 sharpened, Thm 4 errors fixed, Prop 2 revised after a speckle simulation ([`sim/`](sim/)) |
| 🆚 | [**12 · Novelty check**](docs/12-novelty-check.md) | Full-text comparison with AURA-CVC, ACP-CBF, MCA-CQR, Guarding Force, dual-rate control, Geng et al. |
| 🧪 | [**13 · Experiment protocol**](docs/13-experiment-protocol.md) | Stage-0 rig characterisation, logging schema, ROS 2 nodes, P1–P5 procedures and falsification criteria |
| 🔧 | [**Stage 0 analysis**](stage0/) | Scripts that turn rig recordings into σ_F, the delay trace, k̂, sync offset, σₑ and c, and the collapse curve; synthetic self-test included |
| 🔬 | [**15 · Paper post-mortems**](docs/15-paper-post-mortems.md) | Reviewer-grade teardown of the 8 closest competitors: claims vs evidence, hidden assumptions, flaws, fixes, and a self-audit of our own claims |
| 🔬 | [**16 · More post-mortems**](docs/16-post-mortems-must-read.md) | 25 more must-read papers audited the same way, plus 10 survey/news cards |
| 🎬 | [**17 · Walkthrough scripts + animations**](docs/17-walkthrough-scripts.md) | Whiteboard animations and step-by-step scripts for 33 papers: what they did, the flaw, the fix |
| 🧪 | [**Interactive explainers**](explainers/index.html) | Offline page: 12 concept lessons (confidence intervals → conformal → ACI → CBFs → our Thm 4), daily spaced-repetition review, a thesis map linking each paper to Prop 1/2 and Thm 3/4 with BibTeX, step-through story, 📐 step-by-step math (KaTeX; build needs `npm install katex` in `../tools`, check numbers with `python3 scripts/check_math.py`), sliders to try each idea, stats lab, quiz, glossary, progress (all 33 papers; the 25 must-read papers also get a flaw-by-flaw review). Download and open in a browser; rebuild with `python3 scripts/build_explainer_page.py` |
| 🎥 | [**Explainer videos**](assets/videos/) | 33 full videos (2–5 min) and 33 short ones in [`assets/videos/short/`](assets/videos/short/) (60–90 s). Math is revealed line by line, live figures sweep their main slider, and each MP4 has built-in English subtitles (also as `.srt`) and chapters (Goal, Method, Results, Math, Claims, Flaws, Fixes, What it means for us). Rebuild: `node scripts/record_videos.js [--short] <outdir> <slug>` |
| 🖼️ | [**Papers' own result figures**](scripts/figures_pipeline.sh) | Once the PDFs are here: up to three extractors find every figure and table (caption-anchored crops, embedded-image groups, and the Docling layout model via `scripts/layout_detect.py` on a computer that can download its weights), merge them, and flag tiny, blank, text-only or cut-off crops. A vision check by Claude reads a contact sheet per paper (`assets/figures/sheets/`) against our review's numbers and records verdicts in `assets/figures/vision.json` (checklist: `assets/figures/VISION_CHECK.md`); any number that differs is reported as a finding. Picks: `selection.json` (you) > vision verdicts > heuristic score. `sh scripts/figures_pipeline.sh <pdfs>` then `--render` adds "Their figure/table" scenes (wide tables shown full width) and re-renders the videos. Figures are the authors' copyright, kept here for private study. |
| 🩹 | [**14 · sonata-groot corrections**](docs/14-sonata-groot-corrections.md) | 14 fixes for the RSS report, with exact quotes and paste-in replacement text |
| 📝 | [**Paper skeleton**](paper/main.pdf) | LaTeX draft of the four results with proofs ([`paper/`](paper/)) |
| 🇮🇳 | [**IndiaAI proposal draft**](proposal/indiaai-research-section.md) | Research section with placeholders for the scheme's specifics |
| 🔍 | [01 · Gap analysis](docs/01-gap-analysis.md) | Loopholes in 2024–2026 work across 7 areas, plus 11 fixes for the sonata-groot report |
| 📖 | [10 · Verified reading list](docs/10-verified-reading-list.md) | 92 linked papers in 11 topics, plus target journals and venues |
| 🧾 | [02 · Literature matrix](docs/02-literature-matrix.md) | Key numbers, limitations and verification status for each source |
| 🛡️ | [03 · Project A](docs/03-project-a-contact-safe-execution.md) | Formulation, target theorem, experiments, baselines |
| 🩺 | [04 · Project B](docs/04-project-b-observable-vascular-ultrasound.md) | Belief state, decision layer, loss-of-view benchmark |
| 🤖 | [05 · UR7e platform](docs/05-ur7e-platform.md) | Verified RTDE, URScript and ROS 2 facts |
| ⚖️ | [06 · Patent prior art](docs/06-patent-prior-art.md) | Preliminary scan (not legal advice) |
| 🗓️ | [07 · Venues and roadmap](docs/07-venues-and-roadmap.md) | Verified deadlines and a 40-week plan |
| ⚠️ | [08 · Risks](docs/08-risks.md) | Risks, mitigations and fallbacks |
| 📊 | [Appendix A](docs/appendix/A-original-candidate-scoring.md) | First-pass scoring of 22 Project A directions |

The full narrative report is also kept as a Claude Doc: [PhD Research Investigation](https://claude.ai/artifact/3B3aB5WGT2664w5QmzFMAt).

---

## 🔬 Research integrity

Every factual claim in `docs/` carries a tag:

| Tag | Meaning |
| :-: | --- |
| **[V]** | Verified on a primary page |
| **[S]** | Link real; part of the bibliographic detail is from memory |
| **[R]** | Recalled from training knowledge; check before citing |
| **[I]** | Our inference, derivation or proposal |
| **[?]** | Uncertain |

No citation, patent number or statistic in this repository was invented. The figures are generated from the closed-form equations by [`scripts/make_figures.py`](scripts/make_figures.py). Theorem 3 uses illustrative parameters and Theorem 4 uses synthetic signals, and both figures say so. To regenerate them:

```bash
pip install numpy
python3 scripts/make_figures.py
```

This is a single-pass review, not a systematic review. "We found no work that does X" is not proof that none exists.

<p align="center"><sub>Last updated 7 December 2026 · Private research repository · All rights reserved</sub></p>
