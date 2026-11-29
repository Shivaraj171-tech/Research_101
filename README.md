# PhD research program: contact-safe execution and observable vascular ultrasound

**CONFIDENTIAL. Keep this repository private.** It contains unfiled research ideas. Talk to your university technology-transfer office before you make any of it public.

As of 29 November 2026. Owner: Shivaraj.

## What is here

| File | Content |
| --- | --- |
| [docs/01-gap-analysis.md](docs/01-gap-analysis.md) | **Main document.** Loopholes and drawbacks across 7 areas, each with evidence, severity and the opportunity it creates, plus issues to fix in the sonata-groot report before RSS |
| [docs/02-literature-matrix.md](docs/02-literature-matrix.md) | Every source used, with key numbers, limitations and verification status |
| [docs/03-project-a-contact-safe-execution.md](docs/03-project-a-contact-safe-execution.md) | Project A: formulation, target theorem, experiments, baselines |
| [docs/04-project-b-observable-vascular-ultrasound.md](docs/04-project-b-observable-vascular-ultrasound.md) | Project B: belief state, decision layer, loss-of-view benchmark, head-to-head claims |
| [docs/05-ur7e-platform.md](docs/05-ur7e-platform.md) | Verified UR7e, RTDE, URScript and ROS 2 facts |
| [docs/06-patent-prior-art.md](docs/06-patent-prior-art.md) | Preliminary prior-art scan (not legal advice) |
| [docs/07-venues-and-roadmap.md](docs/07-venues-and-roadmap.md) | Verified venue dates and a 40-week plan |
| [docs/08-risks.md](docs/08-risks.md) | Risks, mitigations and fallbacks |
| [docs/09-core-contribution-safe-active-observability.md](docs/09-core-contribution-safe-active-observability.md) | Core contribution: Safe Active Observability (Props 1–2, Thms 3–4) |
| [docs/10-verified-reading-list.md](docs/10-verified-reading-list.md) | Reading list: 92 linked papers (87 fully verified) and target journals/venues |
| [docs/appendix/A-original-candidate-scoring.md](docs/appendix/A-original-candidate-scoring.md) | First-pass scoring of 22 Project A directions |

The full narrative report is also kept as a Claude Doc: [PhD Research Investigation](https://claude.ai/artifact/3B3aB5WGT2664w5QmzFMAt).

## Verification legend

- **[V]**: verified on a primary page opened on 29 Nov 2026.
- **[S]**: title confirmed in search results only.
- **[R]**: recalled from training knowledge (cutoff around mid-2026). Check before citing.
- **[I]**: inference or proposal.
- **[?]**: uncertain.

No citation, patent number or statistic here was invented. Where something could not be verified, it is marked. This is a single-pass review, not a systematic review. "I found no work that does X" is not proof that none exists.

## The two projects in one line each

- **A.** A chunk-to-control interface that bounds contact force with probability ≥ 1−δ for any chunked policy (VLA, diffusion or RL) under unknown stiffness and inference delay.
- **B.** A calibrated probe-to-vessel belief, including out-of-plane offset, tilt, coupling and vein-versus-artery identity, used to hold and recover vascular views in closed loop, evaluated on a releasable loss-of-view benchmark.
