# 06. Preliminary patent prior-art scan

CONFIDENTIAL.

This is not a freedom-to-operate opinion, and not a patentability assessment. It is a preliminary scan.

- **Source.** Google Patents only. WIPO PATENTSCOPE, Espacenet and USPTO full-text search were not searched.
- **Legal status.** Taken from Google Patents, which labels its own status field an assumption, not a legal conclusion.
- **Claims.** Several claim summaries below are marked [?] because the claims text was not read.

## Records

| Record | Applicant; inventors | Dates | Status | Mechanism | Overlap |
| --- | --- | --- | --- | --- | --- |
| [US6425865B1](https://patents.google.com/patent/US6425865B1/en), Robotically assisted medical ultrasound | Univ. of British Columbia; Salcudean, Bell, Lawrence, Marko, Jameson | Priority 1998-06-12; granted 2002-07-30 | Expired | F/T-sensed probe robot; shared and image-based control [?] | Foundational prior art |
| [US10335116B2](https://patents.google.com/patent/US10335116B2/en), Robot assisted ultrasound system | Johns Hopkins; Boctor, Iordachita, Guo, Cheng, Zhang, Aalamifar | Priority 2014-04-17; granted 2019-07-02 | Active, estimated expiry 2037-08-20 | Second probe positioned relative to a tracked first probe [?] | Low |
| [US20150065916A1](https://patents.google.com/patent/US20150065916), Fully automated vascular imaging and access system | Vasculogic LLC; Maguire, Chen | Filed 2013-08-29 | Abandoned | Imaging, 3D vessel model and robotic needle [?] | High for needle claims |
| [US20180153505A1](https://patents.google.com/patent/US20180153505A1/en), Guided navigation of an ultrasound probe | Bay Labs (now Caption Health); Cadieu, Hong, Koepsell, Mathe, Wojtczyk | Priority 2016-12-07 | US abandoned; EP3332712B1 and FR3059541B1 listed | Neural-network deviation from optimal pose guides a human | Medium |
| [DK202270235A1 / DK181662B1](https://patents.google.com/patent/DK202270235A1/en) | Ropca ApS; Jørgensen, Savarimuthu | Filed 2022-05-04; granted 2024-09-12 | Granted (DK) | Moves the body part to the probe | Low |
| [CN117058267B](https://patents.google.com/patent/CN117058267B/zh), RL-based autonomous ultrasound scanning | Beijing Zhiyuan AI Research Institute; Sun Zhenguo et al. | Filed 2023-10-12; granted 2024-02-06 | Active | RL with image state, arm-motion action and image-quality reward | High for RL scanning |
| [US20200156241A1](https://patents.google.com/patent/US20200156241A1/en), Uncertainty-driven learning and control | Ford Global Technologies; Soltani Bozchalooi | About 2018–2020 [?] | Abandoned | Variance-gated switch from a learned policy to optimal or robust control | High, conceptually, for "uncertainty-gated fallback" |

## Not opened

These still need to be read. WO2023167830A1 may be close to Project B.

- [WO2023167830A1](https://patents.google.com/patent/WO2023167830A1/en), Autonomous robotic point of care ultrasound imaging. The page failed to load.
- [US9456800B2](https://patents.google.com/patent/US9456800B2/en)
- [CN112151169A](https://patents.google.com/patent/CN112151169A/zh)
- [CN110488745B](https://patents.google.com/patent/CN110488745B/zh)

## Do not claim broadly

- Force-controlled robotic ultrasound.
- RL probe navigation with image rewards.
- Uncertainty-gated fallback.
- Image-guided robotic needle insertion.
- LLM-planned scanning with recovery.
- Passivity shields for VLA (PaCo-VLA).
- Path-consistent safety filters (PACS).

## Narrow candidates for counsel (unverified)

1. A force-invariance shield whose margin combines calibrated force-prediction uncertainty with command staleness (delay), applied to chunked generative policies.
2. Reinterpreting a chunk's contact-normal component as a force reference rather than a position command.
3. Compression as an information-seeking action for vein-versus-artery belief, constrained by the force shield.
4. Outcome-memory recovery selection with a no-repeat rule and belief-based verification.

**Action.** File an invention disclosure with your technology-transfer office before any preprint, poster or talk. Rules on public disclosure and grace periods differ by jurisdiction [R].

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
