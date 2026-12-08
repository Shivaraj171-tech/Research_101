# Numerical validation of the theory

Monte-Carlo and simulation checks of Proposition 2, Theorem 3 and Theorem 4 from
[docs/09](../docs/09-core-contribution-safe-active-observability.md). Write-up and findings:
[docs/11-numerical-validation.md](../docs/11-numerical-validation.md).

```bash
pip install numpy scipy matplotlib
python3 sim/prop2_dither.py     # ~10 s
python3 sim/prop2_speckle_sim.py   # simulated B-mode speckle, 3 scenarios (~3 min)
python3 sim/prop2_noise_floor.py   # speckle + electronic noise, revised Prop. 2 (~15 min; --replot redraws from JSON)
python3 sim/thm4_recovery.py       # Thm. 4 depth / recovery / frequency bounds
python3 sim/thm3_sprt.py        # ~30 s
python3 sim/thm4_shield.py      # ~2 min
```

Results (JSON + PNG) are written to `sim/results/`. All seeds are fixed, so the numbers reproduce exactly.
These checks test the *math under its stated assumptions*. They are not evidence that the assumptions hold on your rig. That is what predictions P1–P5 test.
