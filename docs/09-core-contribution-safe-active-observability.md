# 09. Core contribution: Safe Active Observability for contact-imaging robots

CONFIDENTIAL. This file contains unfiled research ideas. Disclose to your technology-transfer office before any preprint.

As of 29 November 2026.

Tags:

- **[V]**: verified source.
- **[R]**: recalled from training knowledge; check before citing.
- **[I]**: my derivation or proposal.
- **[?]**: uncertain.

Every result below marked **Proposition** or **Theorem** is my derivation [I]. Each is stated with its assumptions, so you and your advisor can check it line by line. None is published. Each must be checked rigorously, and the novelty searched systematically, before it goes into a paper.

---

## 0. The thesis in one paragraph

A contact-imaging robot is a robot whose sensor only works through contact: an ultrasound probe, or a palpation or tactile probe. Such a robot has to do two things that conflict:

1. **Stay safe**, by keeping contact force bounded.
2. **Make hidden physical states observable**: out-of-plane offset, motion direction, vessel identity, coupling quality.

Many of these states are *unobservable* from passive sensing. They become observable only when the robot deliberately excites them, by moving, tilting or pressing. Excitation costs safety margin.

We formalize this as **safe active observability**. We prove four things, under stated assumptions:

1. Learned perception (VLA, WAM, world models, bigger encoders) cannot recover an unobservable state, whatever its capacity.
2. Ultrasound speckle physics prescribes an optimal excitation amplitude.
3. Information-optimal excitation saturates the force constraint, which gives an explicit safety–information trade-off with sample-complexity bounds.
4. A delay- and calibration-robust force shield controls how much margin is lost.

The four results make falsifiable numerical predictions, which the experiments test.

This unifies Project A (the safety half) and Project B (the observability half). It is also physics and math first, with learning used only where it is provably useful.

---

## 1. Why this, after reading the literature

| Line of work | What it shows | What it cannot do (evidence) |
| --- | --- | --- |
| VLA for ultrasound (your sonata-groot report) | Perception beats momentum (0.694× copy_last on real ultrasound) [V, PDF] | Capacity changes of 0.1–0.4× the noise floor; a camera gives 33.7×. This is an *observability* limit, measured empirically [V, PDF] |
| World Action Models, e.g. [DreamZero, arXiv 2602.15922](https://arxiv.org/html/2602.15922) | Jointly denoise video and actions; better than 2× generalization over VLAs | No contact or force handling; most failures come from video-generation errors [V] |
| Ultrasound world models: [SonoWorld, arXiv 2610.19327](https://arxiv.org/html/2610.19327), [action-conditioned neck world model, arXiv 2607.21918](https://arxiv.org/abs/2607.21918), [SonoGraph-WM, arXiv 2609.32837](https://arxiv.org/abs/2609.32837v1) | Pose-controllable image prediction (PSNR 16.09 dB); neck goal-plane guidance at 70.0% (carotid) and 65.0% (thyroid); 73.7% target view in a robot-phantom test | SonoWorld: force, deformation and scanner settings are unobserved, so "probe pose does not fully determine appearance"; no physics guarantee. The others report no uncertainty [V] |
| Vision encoders, e.g. DINOv3 in [Recon2Servo, arXiv 2610.06010](https://arxiv.org/pdf/2610.06010) | 6-DoF relative pose from image pairs; 75.87% virtual-servoing success in-house | No force; real-robot results are qualitative only; about 24% failure [V] |
| Optical-flow pose estimation, e.g. [UltrasODM, arXiv 2512.07756](https://arxiv.org/pdf/2512.07756) | 6-DoF freehand pose; 1.99° mean angular error | Final drift rate 10.35%; "optical-flow-based variants still fail under abrupt probe movements" [V] |
| Force CBF with unknown stiffness: [Guarding Force, Wang et al., RA-L 2025](https://discovery.ucl.ac.uk/id/eprint/10216915/1/Final_RA_L_25_2475_Paper_Guarding_Force_Safety_Critical_Compliant_Control_for_Robot_Environment_Interaction.pdf) | Force barrier with an uncertainty observer, on a UR3e | Needs a bound β₁ on the second derivative of the uncertainty, which the authors say is "hard to determine in practice"; no delay analysis; no learned policy; static tests [V] |
| Conformal CBFs: [ACP-CBF, Zhou et al., arXiv 2407.03569](https://arxiv.org/pdf/2407.03569), [MCA-CQR, arXiv 2609.23280](https://arxiv.org/html/2609.23280), [robust conformal CBF, Mirzaeedodangeh, Shekhtman, Matni, Lindemann, arXiv 2606.15366](https://arxiv.org/pdf/2606.15366) | Distribution-free, time-averaged or episodic guarantees | Simulation only; non-contact systems; episodic or asymptotic [V] |
| Delay CBFs: [Molnar, Kiss, Ames, Orosz, arXiv 2112.08445](https://arxiv.org/abs/2112.08445v2) | Predictor-based safety under input delay | Known-model predictor; not contact force [V for existence; details R] |
| Force-guided artery and vein segmentation: [Geng et al., arXiv 2407.21394](https://arxiv.org/pdf/2407.21394) | Uses recorded force to weight key frames; +1.2 to 2.8% mIoU | *Passive* use of force; no control or choice of excitation [V] |
| Observability-aware trajectory optimization ([Grebe, Wise, Kelly, arXiv 2109.09007](https://arxiv.org/pdf/2109.09007)) | Observability Gramians, empirical Gramians, Fisher information | Open problem: measurement uncertainty and noise are not accounted for in key methods [V] |

**Consequence [I].** The individual pieces exist: force CBFs, conformal CBFs, delay CBFs, active sensing, and force-aware vessel segmentation. What I did not find is a theory and controller that:

- (a) proves which physical states are unobservable under passive ultrasound sensing,
- (b) derives the optimal safe excitation from imaging physics, and
- (c) couples the excitation to a calibrated, delay-robust force-safety margin, with sample-complexity consequences.

That combination is the core contribution. It explains *why* the 2024–2026 learned systems plateau, and it says *what to do instead*.

---

## 2. Setting and notation

- Probe pose $T_t \in SE(3)$, commanded by the robot. Its kinematics are known to about 0.03 mm (the UR7e datasheet repeatability [V]).
- Hidden physical state $s_t$:
    - elevational (out-of-plane) offset $e_t$ relative to a reference plane, for example the last good view;
    - in-plane vessel position $(u_t, d_t)$;
    - vessel identity $\iota \in \{\text{vein}, \text{artery}\}$;
    - coupling $c_t$;
    - surface stiffness $k_e$.
- Normal contact force $f_t$, measured as $\tilde f_t = f_t + \nu_t$. The UR7e datasheet gives accuracy ±4.0 N [V], so $\sigma_F$ must be measured.
- Image $I_t = \mathcal{H}(T_t, s_t, f_t) + \text{speckle and noise}$.

---

## 3. Proposition 1: Encoder invariance under non-identifiability

*(Formalizes the observability limit in your RSS report. See the overlap note below.)*

**Assumption A1.** Conditional on the pose-relative state $z_t = (T_t, s_t, f_t)$, the image $I_t$ is independent of the probe velocity $\dot T_t$ and of the next command's intent $a_t^\star$:

$$I_t \perp (\dot T_t, a_t^\star) \mid z_t .$$

Physically, a single B-mode frame is formed by one acquisition at one pose. Motion blur at 18 Hz and mm/s speeds is negligible; check this on your rig.

**Proposition 1.** For any measurable encoder $\phi$ and any predictor $g$ taking the single frame as input:

1. **No information.** $I(\phi(I_t); \dot T_t \mid z_t) = 0$.
2. **Error floor.** $\mathbb{E}\,\|g(\phi(I_t)) - a_t^\star\|^2 \ \ge\ \mathbb{E}\,\operatorname{tr}\operatorname{Cov}(a_t^\star \mid I_t) \ \ge\ \mathbb{E}\,\operatorname{tr}\operatorname{Cov}(a_t^\star \mid z_t)$.

**Proof.**

1. By A1, $I(I_t; \dot T_t \mid z_t) = 0$. The data-processing inequality for the Markov chain $\dot T_t \to (z_t, I_t) \to \phi(I_t)$, conditioned on $z_t$, gives the first claim.
2. The conditional mean minimizes squared error, and its error equals the expected conditional variance. Since $\sigma(I_t) \subseteq \sigma(z_t, I_t)$ and $I_t$ adds nothing about $a_t^\star$ beyond $z_t$, conditioning on less information can only increase the expected conditional variance. ∎

**Consequence [I].** Changing or unfreezing a vision encoder (DINOv3, a larger ViT, an ultrasound foundation model) cannot reduce the floor. Only a new measurement can: a second frame, a camera, force, or a deliberate action. This is exactly the ordering your report measured: camera 33.7× the noise floor, encoder depth 0.1–0.4×.

The same argument applies to WAMs and world models conditioned on the current frame. Their predicted futures can only be the conditional distribution given the frame, so they "hallucinate the average motion".

**Overlap note.** Your RSS report argues this empirically. Proposition 1 is the formal version, and you have two choices:

- **(a)** Add it to the RSS paper now. It strengthens that paper, and the PhD contribution then starts at Proposition 2.
- **(b)** Keep it for the PhD paper.

I recommend (a). It is a one-paragraph proof, and it would make the RSS paper's central claim rigorous [I].

---

## 4. Proposition 2: Speckle decorrelation is sign-blind, and the optimal dither equals the elevational beam width

**Assumption A2 (fully developed speckle; Gaussian elevational beam profile [R]).** This is the standard model in the sensorless freehand 3D ultrasound literature, for example [Housden et al.'s technical report](http://mi.eng.cam.ac.uk/reports/svr-ftp/housden_tr553.pdf) [S]. Verify the exact model and constants for your probe before relying on them.

Under A2, the expected correlation coefficient between two frames whose planes are separated by elevational distance $\Delta$ is

$$\rho(\Delta) = \exp\!\left(-\frac{\Delta^2}{2\sigma_e^2}\right),$$

where $\sigma_e$ is set by the elevational beam width at the depth of interest. Measured correlation: $\hat\rho = \rho(\Delta) + \varepsilon$, with $\varepsilon \sim \mathcal{N}(0, s^2)$. The value of $s$ depends on the patch size and the number of independent speckle cells.

**Proposition 2.** *(Claims 2–4 were revised on 8 Dec 2026 after a speckle simulation; see §4a. Claim 1 stands.)*

1. **Sign-blindness.** $\rho(\Delta) = \rho(-\Delta)$. The map $\Delta \mapsto \rho$ is not injective, so the *direction* of out-of-plane displacement is unidentifiable from speckle correlation alone.
2. **Local unobservability at rest.** The Fisher information about $\Delta$ carried by $\hat\rho$ is
$$\mathcal{I}(\Delta) = \frac{\rho'(\Delta)^2}{s^2} = \frac{\Delta^2}{\sigma_e^4 s^2}\exp\!\left(-\frac{\Delta^2}{\sigma_e^2}\right).$$
It is zero at $\Delta = 0$. Small out-of-plane motions about a stationary pose are locally unobservable: the Cramér–Rao bound $\operatorname{Var}(\hat\Delta) \ge 1/\mathcal{I}(\Delta)$ diverges as $\Delta \to 0$.
3. **Optimal excitation amplitude.** $\mathcal{I}(\Delta)$ is maximized at $|\Delta^\star| = \sigma_e$, with $\mathcal{I}^\star = \dfrac{1}{e\,\sigma_e^2 s^2}$.
4. **Sign recovery by known two-sided dither.** Suppose the robot executes known elevational offsets $\pm d$ ($d > 0$) about the current plane, whose unknown offset from the reference is $e$. Then
$$\rho(e+d) - \rho(e-d) = -2\exp\!\left(-\frac{e^2+d^2}{2\sigma_e^2}\right)\sinh\!\left(\frac{e\,d}{\sigma_e^2}\right),$$
whose sign is $-\operatorname{sign}(e)$. So $\operatorname{sign}(e)$ becomes identifiable, and $|e|$ follows from either correlation. The derivative of the difference with respect to $e$ at $e = 0$ is $-\dfrac{2d}{\sigma_e^2}e^{-d^2/2\sigma_e^2}$, maximized in magnitude at $d^\star = \sigma_e$.

**Proof.**

1. Immediate from the evenness of $\rho$.
2. Gaussian-noise Fisher information is $(\partial_\Delta \rho)^2/s^2$, with $\rho'(\Delta) = -(\Delta/\sigma_e^2)\rho(\Delta)$.
3. Differentiate $\Delta^2 e^{-\Delta^2/\sigma_e^2}$: $2\Delta e^{-\Delta^2/\sigma_e^2}(1 - \Delta^2/\sigma_e^2) = 0$ gives $\Delta^2 = \sigma_e^2$.
4. Algebra: $\rho(e \pm d) = e^{-(e^2+d^2)/2\sigma_e^2} e^{\mp ed/\sigma_e^2}$. Subtract, then differentiate the result in $e$ at $0$; maximizing $d\,e^{-d^2/2\sigma_e^2}$ gives $d = \sigma_e$. ∎

### 4a. Revision, 8 Dec 2026: the optimal dither is smaller than σₑ

**What went wrong.** Claims 2–4 above assume the correlation noise $s$ is the same at every $\rho$. A sample correlation does not behave that way: its spread shrinks as $\rho \to 1$. On simulated B-mode speckle ([`sim/prop2_speckle_sim.py`](../sim/prop2_speckle_sim.py)), the estimator variance was smallest at the *smallest* dither tested, not at $\sigma_e$. Claim 1 (sign-blindness) held: the correlation curve was even to within 0.004.

**Revised noise model (A2′).**

- Let $c \in (0,1]$ be the correlation between two frames taken at the *same* pose. Electronic noise, jitter and tissue motion all lower it, and it is measured directly in Stage 0.
- The mean measured correlation is $c\,\rho(\Delta)$.
- Its standard deviation is $\operatorname{sd}(\hat\rho) \approx (1 - c^2\rho^2)/\sqrt{N_{\text{eff}}}$.

This is the standard large-sample spread of a sample correlation over $N_{\text{eff}}$ independent pairs. It is exact only for Gaussian pairs, and speckle envelopes are not Gaussian [R; verify in a statistics text before citing].

**Proposition 2, revised claims 2–4.** Under A2 and A2′, write $u = \Delta^2/\sigma_e^2$.

2′. **Unobservable at rest iff $c<1$.** $\mathcal I(\Delta) = N_{\text{eff}}\,c^2\rho'(\Delta)^2 / (1-c^2\rho^2)^2$, so $\mathcal I(0) = 0$ whenever $c<1$.

   - With $c = 1$ (no noise at all), $\mathcal I \to N_{\text{eff}}/\Delta^2$ as $\Delta \to 0$: the noiseless case is degenerate.
   - Every real system has $c<1$, so the claim stands, but it needs that condition.

3′. **Optimal amplitude.** $\mathcal I$ is maximised at $u^\star(c)$, the unique solution of
$$u = \tanh\!\left(\tfrac{u}{2} - \ln c\right), \qquad d^\star = \sigma_e\sqrt{u^\star(c)} .$$
Three properties follow:

   - $u^\star \in (0, 1]$, so $d^\star \le \sigma_e$, with equality only in the noise-dominated limit $c \to 0$. That limit is the original claim 3.
   - As $c \to 1$, $u^\star \approx 1 - c^2$, so $d^\star \approx \sigma_e\sqrt{1-c^2}$. Numerically, $\sqrt{1-c^2}$ is never more than 5.2% below $\sqrt{u^\star}$ for any $c \in (0,1)$; the worst case is near $c = 0.77$.
   - $N_{\text{eff}}$ cancels: the optimum depends on $c$, not on patch size.

4′. **Two-sided dither.** Ignoring the covariance that the shared reference frame introduces, the estimator variance of $\hat e$ at $e=0$ is proportional to $\varphi_c(u) = (1-c^2e^{-u})^2e^{u}/u$, which is $1/\mathcal I$ up to constants. So the same $u^\star(c)$ applies.

**Proof of 3′.**

1. Up to constants, $\mathcal I \propto u e^{-u}/(1-c^2e^{-u})^2 = 1/\varphi_c(u)$.
2. Then $\frac{d}{du}\ln\varphi_c = \frac{2c^2e^{-u}}{1-c^2e^{-u}} + 1 - \frac1u$. Setting it to zero gives $u = \frac{1-c^2e^{-u}}{1+c^2e^{-u}}$.
3. With $y = c^2e^{-u} = e^{-(u-2\ln c)}$, we have $\frac{1-y}{1+y} = \tanh\frac{u-2\ln c}{2}$.
4. The right-hand side is increasing in $u$ with slope at most $\tfrac12$. It lies in $[0,1)$ and equals $(1-c^2)/(1+c^2) \ge 0$ at $u=0$. So there is exactly one fixed point, and it lies in $[0,1)$; the limit $c\to0$ gives $u=1$.
5. For $c \to 1$ and small $u$: $1-c^2e^{-u} \approx (1-c^2) + u$, so $\varphi_c \approx ((1-c^2)+u)^2/u$, which is minimised at $u = 1-c^2$. ∎

**Simulation check ([`sim/prop2_noise_floor.py`](../sim/prop2_noise_floor.py)).**

- Setup: 150 speckle realisations per condition, a dense-scatterer Gaussian beam, and independent complex electronic noise per frame.
- The optimum was located on a 0.05σₑ grid, with a bootstrap 90% CI.

| SNR | measured c | simulated d*/σₑ (90% CI) | revised theory √u*(c) | original claim |
| --- | --- | --- | --- | --- |
| no noise | 1.000 | 0.05 (grid edge) | → 0 | 1 |
| 30 dB | 0.998 | 0.05 [0.05, 0.10] | 0.07 | 1 |
| 20 dB | 0.977 | 0.17 [0.10, 0.26] | 0.22 | 1 |
| 10 dB | 0.808 | 0.42 [0.36, 0.46] | 0.62 | 1 |
| 3 dB | 0.419 | 0.62 [0.60, 0.90] | 0.93 | 1 |
| 0 dB | 0.231 | 0.84 [0.60, 1.01] | 0.98 | 1 |

**What this shows, honestly.**

- **Confirmed:** $d^\star < \sigma_e$; $d^\star$ grows as the noise grows; $d^\star \to 0$ without noise; and $d^\star \to \sigma_e$ only when noise dominates.
- **The formula overestimates.** It is 1.2–1.5× too large for $0.4 \le c \le 0.98$, and at 10 dB the CI excludes it.
  - Adding the shared-reference covariance (Pearson–Filon formula for correlations sharing one variable [R: verify before citing]) narrows the gap only partly: 0.50 instead of 0.62 at c = 0.81.
  - The rest is most likely the non-Gaussian envelope statistics.
  - In all six conditions, the simulated point lay at or below the theory curve. Treat $\sigma_e\sqrt{u^\star(c)}$ as an **empirical upper guide, not a proven bound**.
- **Practical rule:** measure $c$ and $\sigma_e$ in Stage 0 ([`stage0/analysis.py elevational`](../stage0/analysis.py)), start the P2 sweep at $\sigma_e\sqrt{u^\star(c)}$, and let the measured variance minimum decide.

**Why this matters [I].**

- It gives a *physics* reason for the "creep at rest" and "lift-off unpredictability" in your rig data. It also explains why optical-flow pose methods drift out of plane (UltrasODM: final drift rate 10.35% [V]).
- It prescribes a control action: dither at an amplitude set by two quantities you can *measure* on your probe, $\sigma_e$ and $c$. That is a falsifiable prediction.
- $\sigma_e$ is typically millimetric [R]. With a good SNR, $d^\star$ is a fraction of that, so the dither is smaller and safer than the first draft implied.

**Caveats.**

- A2 fails in partially developed speckle, near specular reflectors and in vessel lumens, which are anechoic. Use speckle patches in the surrounding tissue.
- Tilt and elevational translation both decorrelate speckle and must be separated. Use kinematics: the robot knows its own tilt.

---

## 5. Theorem 3: Safety–information trade-off for vessel identification by compression

**Assumption A3 (lumen area–force model).** Lumen area under probe normal force $f$ (relative to contact onset):

| Vessel | Model | Notes |
| --- | --- | --- |
| Artery | $A_a(f) = A_a^0$ | Approximately constant over the safe force range; [Manicka et al.](https://arxiv.org/pdf/2611.12818) report the artery keeping 99.7% of its area at 11 mm indentation in their leg model [V] |
| Vein | $A_v(f) = A_v^0 \exp(-f/f_v)$ | Collapse scale $f_v$ |

Measured area: $\hat A = A(f) + \eta$, with $\eta \sim \mathcal{N}(0, \sigma_A^2)$.

The exponential form is a modeling choice [I]. Fit it, or replace it, from phantom data. The theorem's structure holds for any monotone $A_v$.

**Measurement design.** At baseline force $f_0$, the robot takes $n$ pairs of measurements at $f_0$ and $f_0 + \Delta$. The safety shield requires

$$f_0 + \Delta \le f_{\max} - m,$$

where $m$ is the margin from Theorem 4. The statistic is the paired area difference $D_i = \hat A(f_0) - \hat A(f_0+\Delta)$:

- Under "artery": $D_i \sim \mathcal{N}(0,\ 2\sigma_A^2)$.
- Under "vein": $D_i \sim \mathcal{N}(\mu_v(\Delta),\ 2\sigma_A^2)$, with $\mu_v(\Delta) = A_v^0 e^{-f_0/f_v}(1 - e^{-\Delta/f_v})$.

**Theorem 3.**

1. **No excitation, no identification from deformation.** If $\Delta = 0$, the two hypotheses induce the same distribution of $D_i$. Identity must then come from appearance priors alone, which a single passive frame may not resolve.
2. **Information per pair.** The KL divergence per pair is
$$\mathrm{KL}(\Delta) = \frac{\mu_v(\Delta)^2}{4\sigma_A^2},$$
which is strictly increasing in $\Delta$. The information-optimal excitation is therefore at the safety boundary:
$$\Delta^\star = f_{\max} - m - f_0 .$$
3. **Sample complexity.** *(Revised 7 Dec 2026 after the numerical check in [docs/11](11-numerical-validation.md).)* Any sequential test whose two error probabilities are both at most $\epsilon$ needs, in expectation under either hypothesis,
$$\mathbb{E}[n] \ \ge\ \frac{(1-2\epsilon)\,\ln\frac{1-\epsilon}{\epsilon}}{\mathrm{KL}(\Delta^\star)} \ \approx\ \frac{\ln(1/\epsilon)}{\mathrm{KL}(\Delta^\star)}$$
compression pairs. This is the Wald–Wolfowitz lower bound [R]; the KL is symmetric here because the variances are equal. Wald's SPRT attains it up to the overshoot of the last sample. In simulation, the SPRT used 1.07–1.39 times the bound, and the ratio was largest when KL is large and only 2–3 pairs are needed. State the result as a **lower bound plus an achievability gap of about one compression**, not as an equality.
4. **Margin cost.** Write $\mathrm{KL}$ as a function of $m$. Then
$$\frac{\partial\, \mathrm{KL}}{\partial m} = -\frac{\mu_v\,\mu_v'}{2\sigma_A^2} < 0,$$
so every newton of safety margin costs identification information at the rate $\dfrac{\mu_v\, A_v^0 e^{-(f_0+\Delta^\star)/f_v}}{2\sigma_A^2 f_v}$. A *tighter but still valid* margin (Theorem 4) directly reduces the number of compressions needed.

**Proof.**

1. With $\Delta = 0$, $D_i$ has mean 0 under both hypotheses.
2. Two Gaussians with equal variance $2\sigma_A^2$ and means differing by $\mu_v$ have KL divergence $\mu_v^2/(2 \cdot 2\sigma_A^2)$. Also $\mu_v'(\Delta) = (A_v^0/f_v)e^{-(f_0+\Delta)/f_v} > 0$.
3. Wald's expected sample size for the SPRT is approximately $\ln(1/\epsilon)$ divided by the per-sample KL [R].
4. Chain rule with $\Delta^\star = f_{\max} - m - f_0$, so $\partial\Delta^\star/\partial m = -1$. ∎

**Why this is the core link between A and B [I].** It turns "safety versus performance" from a slogan into an equation. The safety margin $m$ produced by Project A's shield enters the information rate of Project B's identification. Calibrated, delay-aware margins (Theorem 4) are not just "less conservative". They buy a quantifiable reduction in compression cycles, which is a measurable endpoint.

**Caveats.**

- Real internal jugular vein collapse depends on venous pressure, respiration and posture. Your phantoms likely have no venous pressure (Manicka et al.'s gel phantom had none [V]).
- Phantom results test the theorem's structure, not clinical numbers.
- Force here is the probe's normal force. Area responds to local pressure, which depends on contact area.

---

## 6. Theorem 4: Delay- and calibration-robust force invariance (Project A)

**Setting.**

- Discrete time step $T$ (2 ms at 500 Hz [V]).
- Barrier $h_k = f_{\max} - f_k$.
- The policy's chunk arrives with staleness $\tau_k \le \tau_{\max}$.
- A one-step force predictor $\hat f_{k+1|k}(u)$ is control-affine in the admittance correction $u$.
- An adaptive conformal radius $r_k$ is updated online by adaptive conformal inference (ACI, Gibbs and Candès 2021 [R]). Over any $K$ steps, the empirical miscoverage frequency of the event $\{|f_{k+1} - \hat f_{k+1|k}| > r_k\}$ is within $\dfrac{\max\{\alpha_1,1-\alpha_1\}+\eta}{\eta K}$ of the target $\alpha$, with probability one, where $\eta$ is the ACI step size and $\alpha_1$ its initial level [V: Gibbs and Candès 2021, Prop. 4.1, checked 8 Dec 2026]. This holds without exchangeability, which matters because the controller changes the data distribution (gap item 1.4).
- **Staleness term.** While the newest command is $\tau_k$ old, the force can drift by at most $L\,T$ per step beyond the prediction. $L$ is estimated from the rig's measured latency trace.
- **Retract feasibility.** There exists $u_{\text{ret}}$ such that $\hat f_{k+1|k}(u_{\text{ret}}) \le f_k - \kappa T$ for some $\kappa > 0$.

**Shield (QP at each step).** *(Revised 8 Dec 2026: the barrier is clipped at zero, and there is an explicit retract fallback. Both are needed for the recovery proof.)*

$$u_k = \arg\min_{|u|\le u_{\max}} \|u - u_k^{\text{nom}}\|^2 \ \ \text{s.t.}\ \ \hat f_{k+1|k}(u) + r_k + L\,T\,\mathbb{1}[\tau_k > \tau_0] \ \le\ f_{\max} - (1-\gamma)\,\max(h_k,0),\quad \gamma \in (0, 1].$$

If the QP is infeasible, or $r_k=\infty$ (ACI can push $\alpha_t<0$), apply $u_{\text{ret}}=-u_{\max}$.

**Additional assumptions for claims 3–4.**

- **A4 (bounded upward error).** $f_{k+1} - \hat f_{k+1|k}(u_k) - d_k \le \bar r$ for all $k$, where $d_k \le LT\,\mathbb 1[\tau_k>\tau_0]$ is the staleness drift. Only the *upward* error matters, so lift-off and over-prediction do not count. Use a contact-aware predictor, $\hat f = \max(f_k + \hat k u, 0)$.
- **A5 (retract authority).** $\delta := \kappa T - \bar r - LT > 0$, where $\hat f_{k+1|k}(u_{\text{ret}}) \le f_k - \kappa T$. The retract must beat the worst one-step disturbance.

**Theorem 4.**

1. **Feasibility.** The QP is feasible iff $\gamma \max(h_k,0) + \min(h_k,0) \ge r_k + LT\,\mathbb{1}[\tau_k>\tau_0] - \kappa T$ (after a violation, $\kappa T \ge r_k + LT + |h_k|$). In particular, if $h_k\ge0$ it is feasible iff $\gamma h_k \ge r_k + LT\,\mathbb 1[\cdot] - \kappa T$, and a sufficient condition is $\kappa T \ge r_k + LT$. *(Corrected 7 Dec; the first draft's condition was only sufficient, and only for $h_k\ge0$.)*
2. **One-step invariance.** If $h_k \ge 0$ and the conformal event $f_{k+1}-\hat f_{k+1|k}-d_k \le r_k$ holds at a feasible step, then $h_{k+1} \ge (1-\gamma)h_k \ge 0$. *(Corrected 7 Dec: the first draft said $\gamma h_k$, which simulation showed fails for $\gamma>1/2$.)*
3. **Bounded depth and recovery** (A4–A5). If $h_0\ge0$, then $h_k \ge -\bar r$ for all $k$: a violation is never deeper than $\bar r$. Once violated, $h$ returns to $\ge 0$ within $\lceil \bar r/\delta\rceil$ steps unless another miscoverage occurs.
4. **Long-run violation frequency** (A4–A5). For every $K$, with probability one,
$$\frac{1}{K}\#\{k : h_k < 0\} \ \le\ R\left(\alpha + \frac{\max\{\alpha_1, 1-\alpha_1\} + \eta}{\eta K}\right),\qquad R = 1 + \left\lceil \frac{\bar r}{\delta}\right\rceil .$$
The ACI constant is from Gibbs and Candès (2021), Prop. 4.1, checked against the paper on 8 Dec 2026. That bound needs no distributional assumption on the data sequence.

**Proof.** Write $V_k=\max(0,-h_k)$ for the violation depth.

1. The constraint is affine in $u$ and loosest at $u_{\text{ret}}$. Substitute $\hat f(u_{\text{ret}})\le f_k-\kappa T$ and $f_k = f_{\max}-h_k$, then rearrange.
2. $f_{k+1} \le \hat f_{k+1|k}(u_k) + r_k + d_k \le f_{\max} - (1-\gamma)h_k$, so $h_{k+1} \ge (1-\gamma)h_k$.
3. There are three cases.
   - (a) Feasible step: $f_{k+1} \le \hat f(u_k) + \bar r + d_k \le f_{\max} - (1-\gamma)\max(h_k,0) - r_k + \bar r \le f_{\max} + \bar r$, so $V_{k+1}\le\bar r$. If the conformal event also holds, then $V_{k+1}=0$.
   - (b) Retract step: $f_{k+1} \le f_k - \kappa T + \bar r + LT = f_k - \delta$, so $V_{k+1} \le \max(0, V_k-\delta)$, and $h$ cannot cross from $\ge0$ to $<0$.
   - Hence $V$ never exceeds $\bar r$, and it can become positive only at a miscoverage step. After that, each step either ends the violation (a) or shrinks it by at least $\delta$ (b).
4. Each violating step is either a miscoverage step or one of at most $\lceil\bar r/\delta\rceil$ steps following one. So $\#\{h_k<0\} \le R\cdot\#\{\text{miscoverage}\}$. Then apply Gibbs–Candès Prop. 4.1. ∎

**Numerical check (8 Dec 2026, [`sim/thm4_recovery.py`](../sim/thm4_recovery.py)).** Over 60,000 steps at α ∈ {0.01, 0.05, 0.1} and γ ∈ {0.3, 1}, the depth bound, the recovery bound and the frequency bound all held. The frequency bound was loose by about 4–10× at γ = 1. With γ = 0.3, no violations occurred at all.

**What is new relative to prior work [I].**

- **Guarding Force** needs a known bound on the second derivative of the uncertainty, which its authors call hard to determine; it has no delay analysis and no learned policy. Theorem 4 replaces that bound with online calibration and adds staleness.
- **ACP-CBF and MCA-CQR** give time-averaged guarantees, in simulation, for non-contact systems (single integrator, unicycle, quadrotor), with no delay, chunking or learned policy. Read in full on 7 Dec 2026; see [docs/12](12-novelty-check.md).
- **Mirzaeedodangeh, Shekhtman, Matni and Lindemann** are episodic, with a shift constant that grows exponentially with the horizon (re-read before citing).
- **Molnar et al.** use a known-model predictor for delay.
- **PACS** stops the robot; **PaCo-VLA** bounds energy.

Theorem 4 is an online, contact-force, staleness-aware guarantee for *any* chunked policy, including VLA, WAM and diffusion policies.

**Honesty notes.**

- This guarantee is on the long-run *frequency* of violations, not a per-step probability. State it that way; reviewers will check.
- $L$ and $\kappa$ must be estimated with their own confidence.
- RTDE may skip packets [V], which must be included in $\tau_k$.

---

## 7. How the pieces become one system

```
[Policy: VLA / WAM / diffusion / scripted]  -- proposes in-plane motion chunks (5-20 Hz)
                  |
[Chunk-to-control interface]  tangential: intended path; normal: force reference (never position)
                  |
[Active-observability planner]  picks dither d* = sigma_e*sqrt(u*(c)) (Prop. 2 rev.) and compression Delta* (Thm. 3),
                  |              only when the belief needs that information (expected KL > threshold)
[Force shield, Thm. 4]  500 Hz QP; margin = conformal radius + staleness term
                  |
[UR7e]  RTDE 500 Hz, robot safety configuration as last layer
```

Learned components stay where Proposition 1 says they help: in-plane perception and task-level proposals. Physics-structured estimation handles what learning cannot observe.

---

## 8. Falsifiable predictions (the experiments)

| # | Prediction from the theory | How to test on your rig | What would falsify it |
| --- | --- | --- | --- |
| P1 | Encoder swaps do not reduce stationary-phase error; adding a second frame or a known dither does | Your existing GR00T-H setup plus a two-frame input | Encoder change gives an effect clearly above the 0.524 mm noise floor in the holding phase |
| P2 | Estimator variance is minimised at d* = σ_e√u*(c) < σ_e, and d* grows as frame-to-frame correlation c falls | Measure ρ(Δ) and c on the phantom with robot-controlled Δ, fit σ_e, then measure estimator variance against d, at two gain/SNR settings | Minimum at or above σ_e at high SNR, or d* does not grow as c falls |
| P3 | Two-sided dither recovers the sign of e with error rate predicted by the noise s | Random e offsets; sign classification accuracy against the prediction | Accuracy well below the predicted value |
| P4 | Compression cycles to identify vein or artery scale as ln(1/ε)/KL(Δ*) | Neck and vascular phantoms; vary m; count SPRT cycles | Cycles do not decrease as predicted when m tightens |
| P5 | Violation frequency is at most R(α + C/(ηK)), C = max(α₁, 1−α₁) + η under the measured delay trace | Three tasks × three policies × delay sweep | Realized frequency exceeds the bound |

Each prediction is a number derived before the experiment. This is the opposite of "try a bigger model and report the aggregate", and it uses the measurement discipline from your RSS report.

---

## 9. What to read to make this work (foundations)

All entries below are [R] unless noted. Verify each before citing.

- **Information and estimation.** Cover and Thomas, *Elements of Information Theory* (data processing; KL); Kay, *Fundamentals of Statistical Signal Processing: Estimation Theory* (Fisher information, Cramér–Rao); Wald, *Sequential Analysis* (SPRT).
- **Observability.** Hermann and Krener (1977), nonlinear observability; [Grebe, Wise, Kelly survey](https://arxiv.org/pdf/2109.09007) [V].
- **Ultrasound physics.** Speckle statistics (Wagner et al. 1983); speckle decorrelation for elevational motion (Tuthill et al. 1998; Prager, Gee and Housden's sensorless freehand work, e.g. [the Cambridge technical report](http://mi.eng.cam.ac.uk/reports/svr-ftp/housden_tr553.pdf) [S]); robotic speckle-based out-of-plane servoing (Krupa et al., around 2009, IJRR).
- **CBFs.** Ames et al. 2019 ([arXiv 1903.11199](https://arxiv.org/pdf/1903.11199)) [S]; discrete-time CBFs; sampled-data CBFs ([arXiv 2411.17079](https://arxiv.org/html/2411.17079v2)) [S]; delay CBFs ([arXiv 2112.08445](https://arxiv.org/abs/2112.08445v2)) [V].
- **Conformal.** Gibbs and Candès 2021, adaptive conformal inference; [Mirzaeedodangeh et al. 2026](https://arxiv.org/pdf/2606.15366) [V].
- **Contact.** Hogan 1985, impedance control; [Guarding Force, RA-L 2025](https://discovery.ucl.ac.uk/id/eprint/10216915/1/Final_RA_L_25_2475_Paper_Guarding_Force_Safety_Critical_Compliant_Control_for_Robot_Environment_Interaction.pdf) [V].

---

## 10. Risks specific to this direction

| Risk | Mitigation |
| --- | --- |
| A2 (Gaussian elevational profile) is a poor fit for your probe | Fit an empirical ρ(Δ); Proposition 2's structure (evenness, zero slope at 0, interior maximum) holds for any smooth, even, unimodal ρ [I] |
| The phantom vein does not collapse realistically | Characterize first; if needed, use the vascular phantom for P4 and treat the neck phantom as a qualitative demonstration |
| Someone publishes "active compression for vessel identification" first | Search monthly; Theorem 3's safety–information coupling and sample-complexity analysis remain distinct even if the heuristic appears |
| A reviewer says Proposition 1 is "obvious" | It is meant to be simple. Its value is in making encoder and world-model capacity claims testable. Keep it short, or put it in the RSS paper |

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
