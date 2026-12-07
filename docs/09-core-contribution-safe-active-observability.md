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

**Proposition 2.**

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

**Why this matters [I].**

- It gives a *physics* reason for the "creep at rest" and "lift-off unpredictability" in your rig data. It also explains why optical-flow pose methods drift out of plane (UltrasODM: final drift rate 10.35% [V]).
- It prescribes a control action: dither at amplitude $\sigma_e$, a quantity you can *measure* on your probe. That is a falsifiable prediction.
- $\sigma_e$ is typically millimetric [R]. A dither of that size is safe and small.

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
- An adaptive conformal radius $r_k$ is updated online by adaptive conformal inference (ACI, Gibbs and Candès 2021 [R]). Over any $K$ steps, the empirical miscoverage frequency of the event $\{|f_{k+1} - \hat f_{k+1|k}| > r_k\}$ is within $\dfrac{C}{\eta K}$ of the target $\alpha$ [R: the ACI long-run coverage bound; check the constant]. This holds without exchangeability, which matters because the controller changes the data distribution (gap item 1.4).
- **Staleness term.** While the newest command is $\tau_k$ old, the force can drift by at most $L\,T$ per step beyond the prediction. $L$ is estimated from the rig's measured latency trace.
- **Retract feasibility.** There exists $u_{\text{ret}}$ such that $\hat f_{k+1|k}(u_{\text{ret}}) \le f_k - \kappa T$ for some $\kappa > 0$.

**Shield (QP at each step).**

$$u_k = \arg\min_u \|u - u_k^{\text{nom}}\|^2 \ \ \text{s.t.}\ \ \hat f_{k+1|k}(u) + r_k + L\,T\,\mathbb{1}[\tau_k > \tau_0] \ \le\ f_{\max} - (1-\gamma)\,h_k,\quad \gamma \in (0, 1].$$

**Theorem 4.**

1. **Feasibility.** *(Corrected 7 Dec 2026, see [docs/11](11-numerical-validation.md).)* The QP is feasible if and only if the retract input satisfies the constraint, which reduces to $\gamma h_k \ge r_k + LT\,\mathbb{1}[\tau_k>\tau_0] - \kappa T$. A sufficient condition that does not depend on $h_k$ is $\kappa T \ge r_k + LT$. The earlier statement "$(1-\gamma)h_k \le \kappa T - r_k - LT$" is sufficient only when $h_k \ge 0$. After a violation ($h_k<0$) you need the margin $\kappa T \ge r_k + LT + \gamma|h_k|$.
2. **One-step invariance.** *(Corrected 7 Dec 2026.)* At every step where the conformal event holds, $h_{k+1} \ge (1-\gamma) h_k \ge 0$ given $h_k \ge 0$. This is the standard discrete-time CBF decay condition, $h(x_{k+1}) \ge (1-\gamma)h(x_k)$ with $\gamma\in(0,1]$. The earlier "$\ge \gamma h_k$" was a typo, and simulation shows it fails for $\gamma > 1/2$ (it held in only 69% of steps at $\gamma=0.8$).
3. **Recovery.** If the event fails at step $k$, so that $h_{k+1} < 0$ is possible, then the retract input restores $h \ge 0$ within $R = \lceil |h_{\min}|/(\kappa T) \rceil$ steps, where $h_{\min}$ is bounded by the worst one-step prediction error $\bar r$.
4. **Long-run violation frequency.** Over $K$ steps,
$$\frac{1}{K}\#\{k : h_k < 0\} \ \le\ R\left(\alpha + \frac{C}{\eta K}\right).$$

**Proof sketch.**

1. Feasibility: substitute $u_{\text{ret}}$ into the constraint.
2. One-step invariance: $f_{k+1} \le \hat f_{k+1|k} + r_k + (\text{staleness drift}) \le f_{\max} - (1-\gamma)h_k$, hence $h_{k+1} = f_{\max} - f_{k+1} \ge (1-\gamma)h_k \ge 0$.
3. Recovery: each retract step lowers $f$ by at least $\kappa T$.
4. Long-run frequency: each miscoverage step causes at most $R$ violation steps, and ACI bounds the miscoverage frequency. ∎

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
[Active-observability planner]  picks dither d* = sigma_e (Prop. 2) and compression Delta* (Thm. 3),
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
| P2 | Fisher information of out-of-plane displacement peaks at a dither of σ_e | Measure ρ(Δ) on the phantom with robot-controlled Δ, fit σ_e, then measure estimator variance against d | Variance minimum is far from σ_e |
| P3 | Two-sided dither recovers the sign of e with error rate predicted by the noise s | Random e offsets; sign classification accuracy against the prediction | Accuracy well below the predicted value |
| P4 | Compression cycles to identify vein or artery scale as ln(1/ε)/KL(Δ*) | Neck and vascular phantoms; vary m; count SPRT cycles | Cycles do not decrease as predicted when m tightens |
| P5 | Violation frequency is at most R(α + C/(ηK)) under the measured delay trace | Three tasks × three policies × delay sweep | Realized frequency exceeds the bound |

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
