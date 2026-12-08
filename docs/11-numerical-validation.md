# 11. Numerical validation of the theory

Run on 7 December 2026. Code is in [`sim/`](../sim/), and the fixed seeds reproduce every number below.

**What this does and does not show.** These checks test whether each result is *mathematically correct under its own assumptions*. They are not evidence that the assumptions (Gaussian elevational profile, exponential vein collapse, a bounded staleness drift) hold on your UR7e and phantoms. Predictions P1–P5 test that on hardware.

## Summary

| Result | Verdict | What changed in docs/09 |
| --- | --- | --- |
| **Prop. 2** (speckle sign-blindness, optimal dither) | ✅ **Confirmed** on all four claims | Nothing |
| **Thm. 3** (safety–information trade-off) | ✅ **Confirmed, with the sample-complexity claim sharpened** | "n ≈ ln(1/ε)/KL" became a *lower bound* plus an achievability gap of about one compression |
| **Thm. 4** (conformal force shield) | ⚠️ **Two errors found and fixed**; the frequency bound holds | Invariance is $h_{k+1}\ge(1-\gamma)h_k$, not $\gamma h_k$; the feasibility condition is restated exactly |

Finding the Thm. 4 errors now, before a reviewer does, is the reason to run these checks.

---

## Proposition 2: speckle decorrelation

Script: [`sim/prop2_dither.py`](../sim/prop2_dither.py). Setup: σₑ = 1, correlation noise s = 0.02, 200,000 Monte-Carlo draws per point.

| Claim | Check | Result |
| --- | --- | --- |
| Fisher information is $\mathcal I(\Delta)=\frac{\Delta^2}{\sigma_e^4 s^2}e^{-\Delta^2/\sigma_e^2}$ | Numeric derivative vs closed form | Max relative error 8×10⁻⁶ |
| Peak at $\lvert\Delta\rvert=\sigma_e$, value $1/(e\sigma_e^2s^2)$ | argmax and peak value | argmax = 1.000 σₑ; 919.698 vs 919.699 |
| Two-sided dither variance $2s^2/g'(0)^2$ is minimised at $d=\sigma_e$ | Sweep d from 0.1 to 3 σₑ | Monte-Carlo argmin = closed-form argmin = 1.00 σₑ; MC/closed-form variance ratio 0.999 |
| Sign accuracy $\Phi(\lvert g(e)\rvert/\sqrt2 s)$ | 20 offsets | Max deviation 0.0025 |
| One-sided correlation carries no sign information | $\rho(e)-\rho(-e)$ | Exactly 0 |

![Prop. 2 check](../sim/results/prop2_check.png)

## Theorem 3: compressions needed to identify the vessel

Script: [`sim/thm3_sprt.py`](../sim/thm3_sprt.py). Setup: illustrative parameters (f_max = 10 N, f₀ = 1 N, f_v = 4 N, σ_A = 0.25, ε = 0.01), with a vectorised Wald SPRT and 20,000 runs per margin and hypothesis.

| Claim | Result |
| --- | --- |
| KL per pair $=\mu_v^2/4\sigma_A^2$ | Monte-Carlo within 1.0% at every margin |
| SPRT error rates ≤ ε | Largest observed 0.0080 (target 0.01) |
| Expected pairs increase with the margin m | Monotone over m = 0 to 8 N (3.2 → 40.6 pairs) |
| Expected pairs ≈ ln(1/ε)/KL | **Only approximately.** The SPRT used **1.05–1.36×** the headline value and **1.07–1.39×** Wald's (1−2ε)ln((1−ε)/ε)/KL |

**What we changed.** The gap comes from the overshoot of the last sample, which matters most when only 2–3 compressions are needed. The correct statement is the Wald–Wolfowitz *lower bound*, $\mathbb E[n]\ge(1-2\epsilon)\ln\frac{1-\epsilon}{\epsilon}/\mathrm{KL}$, which holds for *every* test with those error rates. The SPRT comes within about one compression of it. The conclusion of Thm. 3 is unchanged: the *bound* is monotone in the margin, so tighter valid margins mean fewer compressions. The lower-bound form is in fact stronger, because no other identification protocol can beat it.

![Thm. 3 check](../sim/results/thm3_check.png)

## Theorem 4: conformal force shield

Script: [`sim/thm4_shield.py`](../sim/thm4_shield.py). Setup: 1-D contact at 500 Hz, with a stiffness that drifts ±25% and a deliberately wrong stiffness guess in the predictor. The policy pushes towards 1.15 f_max and jumps at each chunk switch. Staleness is random at 0–14 ms, with 1% heavy-tailed noise bursts. Each α is run for 60,000 steps × 3 seeds.

| Claim | Result |
| --- | --- |
| ACI miscoverage → α | 0.0100 / 0.0200 / 0.0500 / 0.0999 / 0.1999 for α = 0.01 / 0.02 / 0.05 / 0.1 / 0.2 |
| Violation frequency ≤ R × miscoverage | Holds with a wide gap: violation frequencies were 0.0025–0.014, *below* the miscoverage itself |
| **Invariance as first written, $h_{k+1}\ge\gamma h_k$** | ❌ **Fails for γ > ½**: it held in 68.8% of steps at γ = 0.8 and 45.7% at γ = 1.0 |
| **Invariance as corrected, $h_{k+1}\ge(1-\gamma)h_k$** | ✅ Held in **100%** of conformal-event steps for γ = 0.3, 0.8 and 1.0 |
| Feasibility as first written | ⚠️ Held in 99.6–99.98% of the steps where the condition held. Every failure was a step with $h_k<0$, where the condition does not imply feasibility |

**What we changed.**
1. **The invariance claim had a typo.** The constraint $f_{k+1}\le f_{\max}-(1-\gamma)h_k$ gives $h_{k+1}\ge(1-\gamma)h_k$, which is the standard discrete-time CBF form. MCA-CQR (arXiv 2609.23280) uses the same form.
2. **The feasibility condition is now exact.** The QP is feasible iff $\gamma h_k\ge r_k+LT\,\mathbb 1[\tau_k>\tau_0]-\kappa T$. Recovery after a violation needs $\kappa T\ge r_k+LT+\gamma\lvert h_k\rvert$, so the retract authority κ must be sized for the worst violation depth.

*(8 Dec: claims 3 and 4 did need changes. See the addendum below.)*

![Thm. 4 check](../sim/results/thm4_check.png)

---

## Addendum, 8 December 2026

### Thm. 4: recovery and the ACI constant

**The 7 Dec proof of claim 3 had a gap.**

- A retract step could still leave $h$ negative.
- The unclipped constraint $f_{\max}-(1-\gamma)h_k$ *loosens* when $h_k<0$, so the controller pushed harder while already in violation.

**Fix (docs/09 §6, paper §6).**

- Clip the barrier: $\max(h_k,0)$.
- Bound the input: $|u|\le u_{\max}$, with a retract fallback $u_{\rm ret}=-u_{\max}$.
- Add two assumptions:
  - **A4:** a one-sided upward error bound $\bar r$, with a contact-aware predictor $\hat f=\max(f_k+\hat k u,0)$.
  - **A5:** retract authority $\delta=\kappa T-\bar r-LT>0$.
- **Results:** depth $h_k\ge-\bar r$; recovery within $\lceil\bar r/\delta\rceil$ steps; $R=1+\lceil\bar r/\delta\rceil$.

**ACI constant.** From Gibbs and Candès (2021), Prop. 4.1, checked against the paper:
$$\Big|\frac1K\sum_k \mathrm{err}_k-\alpha\Big|\le\frac{\max\{\alpha_1,1-\alpha_1\}+\eta}{\eta K}\quad\text{with probability one.}$$

**Check ([`sim/thm4_recovery.py`](../sim/thm4_recovery.py)).** The setup was 60,000 steps, with α ∈ {0.01, 0.05, 0.1} and γ ∈ {0.3, 1}.

- All three bounds held in every cell. The frequency bound was loose by about 4–10× at γ = 1.
- At γ = 0.3, no violations occurred.
- Two problems in the first attempt are worth knowing, because they will occur on the rig too:
  - an unsaturated $u$ and probe lift-off made $\bar r$ huge;
  - a two-sided residual counted harmless over-prediction as error.

### Prop. 2 on simulated B-mode speckle: claim 3 was wrong as stated

**Simulation 1 ([`sim/prop2_speckle_sim.py`](../sim/prop2_speckle_sim.py)).**

- Model: linear-convolution speckle with a 3-D complex scatterer field, a Gaussian lateral/axial PSF, and Gaussian or sinc elevational beams.
- Scenarios: dense and sparse scatterers.
- **Evenness (claim 1) held** to within 0.004.
- **The variance-optimal dither sat at the smallest grid value** (0.2σₑ to 0.34σₑ), not at σₑ, in all three scenarios.

**Diagnosis.** Prop. 2 assumed correlation noise that does not depend on $\rho$. A sample correlation's spread falls as $(1-\rho^2)$, so in noiseless speckle the optimum collapses toward zero.

**Revised claim ([docs/09 §4a](09-core-contribution-safe-active-observability.md)).** $d^\star=\sigma_e\sqrt{u^\star(c)}$, where $u^\star$ solves $u=\tanh(u/2-\ln c)$ and $c$ is the frame-to-frame correlation at rest. The fixed-point equation was checked numerically to $10^{-7}$.

**Simulation 2 ([`sim/prop2_noise_floor.py`](../sim/prop2_noise_floor.py)).**

- Setup: 150 realisations per SNR, measured $c$, and a bootstrap 90% CI on the optimum.
- **Confirmed:** $d^\star<\sigma_e$, and it grows as $c$ falls.
- **Off by a factor:** the closed form overestimates by 1.2–1.5× for $0.4\le c\le0.98$ (at 10 dB, simulated 0.42 [0.36, 0.46] vs 0.62 predicted).
- **Status:** the formula is an empirical upper guide, not a theorem about speckle envelopes.

![Prop. 2 revised](../sim/results/prop2_noise_floor.png)

## What still needs proof, not simulation

- **Prop. 2 for Rayleigh envelopes.** Derive the correlation-estimator variance for envelope (not Gaussian) data, including the shared-reference covariance, and check whether it closes the 1.2–1.5× gap.
- **Thm. 4, $\bar r$ on the rig.** A4 needs a worst-case upward error. Report its empirical distribution from Stage 0. If it is heavy-tailed, state the bound with a high-probability $\bar r$ instead.
- **Thm. 3 with unequal variances.** If the vein-area noise differs from the artery-area noise on your phantoms, the two KL directions differ. Use the smaller one in the bound.

<p align="center"><a href="../README.md">← Back to overview</a></p>
