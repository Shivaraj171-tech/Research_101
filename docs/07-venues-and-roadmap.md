# 07. Venues and roadmap

Dates were checked on 29 November 2026. Confirm them again before acting.

## Venues

| Venue | Verified facts | Use |
| --- | --- | --- |
| [RSS 2027](https://roboticsconference.org/information/cfp/) | Athens, 6–11 July 2027; Stage 1 extended abstract due 4 Dec 2026; final paper due 16 Apr 2027 | Your sonata-groot paper. Aim new Project A work at RSS 2028 |
| [ICRA 2027](https://2027.ieee-icra.org/announcements/call-for-technical-papers/) | Submissions closed 16 Sep 2026 | ICRA 2028 (deadline expected around Sep 2027 [?]) |
| IROS 2027 and CASE 2027 | Deadline 1 Mar 2027, per the [IEEE RAS deadlines list](https://www.ieee-ras.org/events/category/deadlines/) | Only if results are ready |
| [ISMR 2027](https://ismr.gatech.edu/sites/default/files/pdfs/2027%20ISMR%20and%20SSMR%20CfP.pdf) | Nashville, 27–29 Apr 2027; closed 10 Nov 2026 | ISMR 2028 for Project B |
| [IPCAI 2027](https://sites.google.com/view/ipcai2027) | Berlin, 28–30 Jun 2027; regular papers closed 30 Oct 2026; long abstracts due 15 Jan 2027; papers published in IJCARS | Project B: IPCAI 2028 |
| [MICCAI 2027](https://miccai.org/upcoming-conferences/) | Auckland, 26 Sep–1 Oct 2027; deadline TBA | Only for a perception-heavy contribution |
| RA-L, T-MRB, T-RO, IJCARS, T-ASE | Rolling submissions [R] | Journal versions |
| CoRL 2027 | Not verified [?] | Possible target for Project A |

## Roadmap

Week 0 is the week after your RSS Stage 1 submission.

| Weeks | Project A | Project B |
| --- | --- | --- |
| 1–4 | Formalize the shield; prove the invariance result for the simple model; instrument the rig to log contact-axis excursions in closed loop; Stage 0 characterization (σ_F, drift, latency trace) | Literature protocol for the systematic review |
| 5–8 | Implement the 500 Hz admittance plus shield; re-implement baselines B1–B5; delay-sweep harness | Define clinical views with a clinician; ground-truth protocol for both phantoms |
| 9–12 | **Decision 1:** does the delay-aware calibrated margin beat the fixed margin in sim and on the bench? | Estimator v1 (kinematics plus speckle plus segmentation) |
| 13–18 | Hardware trials on three tasks × three policies × the delay sweep; seed replicates | Calibration study of the belief (**Decision 2:** is it calibrated?) |
| 19–20 | Paper draft; invention disclosure **before** any preprint | Loss-of-view protocol pilot |
| 21–30 | Journal extension; theory tightening | Decision layer; info-seeking; compression probe; baselines BB1–BB4 |
| 31–38 | (support) | Vascular phantom main trials; neck phantom Tasks 2 and 4 |
| 39–40 | n/a | Paper draft; benchmark release plan |

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
