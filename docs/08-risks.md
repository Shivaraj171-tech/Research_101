# 08. Risks

Probability and impact are estimates [I].

| Risk | Probability | Impact | Mitigation | Fallback |
| --- | --- | --- | --- | --- |
| Self-overlap with the sonata-groot RSS paper | Medium | High | Keep the RSS text's outer-controller remark as a suggestion; cite it | Reframe Project A around delay and calibration only |
| Built-in F/T noise too large for a meaningful 1−δ force claim | Medium | High | Stage 0 measurement | External sensor via RTDE `external_force_torque` |
| Scooped: the field is moving fast (PaCo-VLA, PACS, DASF all in 2025–2026) | High | Medium | Weekly arXiv tracking; disclosure, then preprint early | Differentiate on hardware rigor, delay and calibration |
| Conformal guarantee fails under closed-loop shift | Medium | High | Online or adaptive calibration; measure realized δ | Report the empirical violation rate with exact intervals |
| PC-side jitter at 500 Hz | Medium | Medium | RT kernel; one process; measure jitter | Run the loop in URScript; stream references |
| Speckle-based elevational estimate unreliable on the phantoms | Medium | Medium | Validate against kinematic ground truth early | Drop e from the state; rely on kinematics plus vessel area |
| Phantom does not reproduce vein compressibility | Medium | Medium | Characterize first | Drop the compression-probe paper |
| Clinical collaborator and ethics delays | High | High for human work | Start contact in Semester 1 | Phantom plus blinded expert ratings |
| Too few trials to bound violation rates | Medium | Medium | Power planning; automate trials | Report upper bounds honestly |

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
