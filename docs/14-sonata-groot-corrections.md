# 14. Corrections for the sonata-groot report

This document lists every problem found in the sonata-groot report PDF, with the exact text, its location, and replacement wording you can paste in. Each quote was checked against a text extraction of your PDF on 8 December 2026. Page numbers come from that extraction and may be off by one.

The 11 issues from [docs/01, Area 7](01-gap-analysis.md) are items 1 to 11. A fresh read on 8 December found 3 more, items 12 to 14.

> **Timing.** The RSS Stage 1 deadline was 4 December 2026 ([CFP](https://roboticsconference.org/information/cfp/)). If the paper went in with this text, apply these fixes to the camera-ready or Stage 2 version. Check the CFP for which edits Stage 2 allows.

Tags: **[V]** checked against a source or the PDF itself. **[I]** my suggestion.

---

## A. Factual errors: fix these first

### 1. Bibliography [11] has the wrong arXiv id [V]

**Now:**
> [11] Zhongliang Jiang, Septimiu E. Salcudean, and Nassir Navab. Robotic ultrasound imaging: State-of-the-art and future perspectives. Medical Image Analysis, 2023. arXiv:2307.04080.

**Fix:** change `arXiv:2307.04080` to `arXiv:2307.05545`. That record has this title and these authors ([arXiv 2307.05545](https://arxiv.org/abs/2307.05545v2)).

### 2. §12.5 contradicts §7.13 on the noise floor [V]

**Now (§12.5, p. 70):**
> The noise floor has never been measured. The figure of "≈ 0.5% run-to-run" is inherited rather than observed; the seeded replicate profile exists and has not been run. Every significance claim here is judged against an unverified constant.

§1.1 and §7.13 report a measured floor: seeds 42 and 43 differ by 0.524 mm on average over 6 checkpoints.

**Replace with [I]:**
> The noise floor rests on one seed pair. §7.13 measures it from two runs that differ only in seed (42, 43): 0.524 mm mean absolute gap over six checkpoints, and 0.269 mm at the checkpoint both runs selected. One pair bounds the floor; it does not estimate its distribution. Every significance claim here is therefore judged against a single-pair estimate.

### 3. §1.4 item 3 and §1.1 point to the wrong chapter [V]

**Now (§1.4, item 3):**
> We give the verification protocol that would have caught each (Chapter 8).

**Now (§1.1, last paragraph):**
> Five further instrument failures are documented in Chapter 8 and §7.13

Chapter 8 is "Discussion". The audit is Chapter 12, "Auditing the instrument". Chapter 12 is not cross-referenced anywhere in the report.

**Fix:** change both references to "Chapter 12". In §1.1, change "Chapter 8 and §7.13" to "Chapter 12 and §7.13".

### 12. New: the failure count disagrees between sections [V]

| Where | Text |
| --- | --- |
| §1.1 | "Five further instrument failures" |
| §1.4 item 3 | "Six evaluation failures" |
| Chapter 12 introduction | "Four times in the course of this work … This chapter records all four together" |
| §12.1 heading | "The six failures" |
| §12.7 | "The two found after this chapter was first written" |

The likely history: the chapter was written with four failures, two were added, and the introduction was never updated. §1.1 may count the six minus the one already reported in §7.13; if so, say that.

**Fix [I]:** change the Chapter 12 introduction to "Six times in the course of this work… This chapter records all six together." In §1.1, either use "six" or write "five further, beyond the seed-floor issue in §7.13".

### 13. New: Chapter 13 and §12.6 disagree on the held-out-instruction split [V]

- **Chapter 13:** "Language conditioning has never been tested, because the held-out-instruction split is empty on both HKBU and the rig."
- **§12.6:** reports a held-out-instruction test split of 15 episodes and 2,556 chunks, with an 8–10% degradation against copy_last.

Both can be true if §12.6 is TUM data, but the reader cannot tell.

**Fix [I]:**
- In §12.6, name the dataset.
- In Chapter 13, write: "Language conditioning is untested on HKBU and the rig, where the held-out-instruction split is empty. On [dataset], the only split where it can be scored, held-out instructions degrade the policy by roughly 8–10% (§12.6), so language is not inert there."

---

## B. Claims that need softening or a stated limit

### 4. The noise floor comes from a single seed pair [V]

§7.13 itself says the floor "bounds the floor, it does not estimate its distribution."

**Fix [I]:**
- Best: run at least one more seed, which gives 3 pairwise gaps.
- Otherwise, wherever the text says "N× below the floor", add "(single seed pair, §7.13)". Avoid ratios more precise than one significant figure.

### 5. The deployment domain is 0.09% of the training data [V]

§1.2 and Figure 8.6 say this; the rig has 4 held-out episodes.

**Fix [I]:** in the abstract and §1, describe rig results as "a case study on four held-out rig episodes", not as rig performance.

### 6. Training and evaluation use different phantoms [V]

This is stated only in §12.5: "every number in this report describes arm-phantom performance of a multi-phantom model."

**Fix [I]:** move that sentence into the first results section and the caption of the main results table.

### 7. Rotation augmentation on B-mode [V]

§12.5 says the ablation "terminated at step 594 of 20,000 and was never scored."

**Fix [I]:**
- Best: run the ablation.
- Otherwise, add it to Chapter 13 as a threat to validity, with §12.5's own argument that it may penalise adaptation depth specifically.

### 8. "Language is inert" [V]

§12.6 says the held-out-instruction result is "contradicting a working assumption stated elsewhere in this report."

**Fix:**
- Search the source for "inert", "unexercised" and "language" in §6.2 and the abstract.
- Remove any claim that language does not matter. See item 13 for the replacement wording.

### 9. Checkpoints are stamped -dirty [V]

Chapter 13 says "the runs are not reproducible from the commit record alone."

**Fix [I]:**
- Commit and tag the exact training code.
- Record the tag and config hashes in an appendix table.
- Keep the source-archive sentence.

### 10. No closed-loop run on the target robot [V]

This is acknowledged in §15.1.

**Fix [I]:**
- Make sure the title, abstract and conclusion frame the contribution as offline and diagnostic.
- Avoid "deployable" and "real-time control" unless they are qualified.

### 11. Six references are marked NEEDS-CONFIRMATION [V]

The full status of each is below.

---

## C. Bibliography: resolved fields

| Ref | What is missing | Verified value | Source |
| --- | --- | --- | --- |
| [9] Jiang et al., RA-L 2020 | volume and pages | Full title: *Automatic Normal Positioning of Robotic Ultrasound Probe Based only on Confidence Map Optimization and Force Measurement*. Authors: Jiang, Grimm, Zhou, Esteban, Simson, Zahnd, Navab. IEEE RA-L **5(2):1342–1349**, 2020, doi [10.1109/LRA.2020.2967682](https://doi.org/10.1109/LRA.2020.2967682) | [FAU CRIS record](https://cris.fau.de/publications/290728631) [V] |
| [10] Jiang et al., T-IE 2022 | volume, issue, pages | Not resolved. I did not find a record I could verify today. | Look up on IEEE Xplore |
| [11] Jiang, Salcudean, Navab | wrong arXiv id | arXiv:2307.05545 | [arXiv](https://arxiv.org/abs/2307.05545v2) [V] |
| [4] SonATA dataset (TUM) | formal citation | Not resolved | Ask the dataset maintainers, or cite the Open-H release |
| [8] HKBU liver dataset | formal citation | Not resolved | As above |
| [14] GR00T-H-N1.7 | release note and Table S2 | Not resolved | Check the HuggingFace model card for nvidia/GR00T-H-N1.7 |

The report also says "Six references are marked NEEDS-CONFIRMATION". The extraction shows the marker on [4], [8], [9], [10] and [14], which is five. Either one more sits on a page the extraction lost, or the count is wrong. Count them in references.bib.

### 14. New: check the count of NEEDS-CONFIRMATION references [V]

See the paragraph above.

---

## Checklist

- [ ] 1 arXiv id
- [ ] 2 §12.5 noise floor text
- [ ] 3 Chapter 8 → 12 (§1.1, §1.4)
- [ ] 12 failure count
- [ ] 13 held-out split wording
- [ ] 4 to 10 softening edits
- [ ] 11 and 14 bibliography: [9] and [11] done; [4], [8], [10] and [14] need your lookup
