# Where robotic eFAST and AI fit into this workflow

With the clinical picture in place, the design problem becomes clear: detect bleeding earlier than blood pressure does, make eFAST independent of operator skill, and repeat it without tying up a doctor.

**By the end you can**

- Map each clinical gap from Lessons 1–8 to a system module
- Explain why serial scanning plus physiological reserve beats a single snapshot
- Outline how such a system would be validated clinically

## Three modules and a fused output

## A. Robotic eFAST

Force-controlled probe placement at the standard windows, registered to the body surface from RGB-D imaging, avoiding wounds. Repeatable every few minutes.

## B. AI interpretation

View-quality check, landmark localisation (liver, kidney, spleen, bladder, pericardium, pleura), free-fluid detection and segmentation.

## C. Physiological reserve

Waveform-based compensatory reserve, trended with HR, SBP, shock index and lactate.

## Fused triage output

Bleeding probability and likely compartment, prompts for CT, theatre, MTP and TXA. Supports the team leader; does not decide.

| Clinical gap | Lesson | Module | Expected effect |
|---|---|---|---|
| SBP is a late sign | 2, 3 | C | Warning during compensated shock |
| Operator-dependent eFAST | 5, 6 | A + B | Standardised acquisition and reading |
| Small or early bleeds missed on a single scan | 6 | Serial A + B | Fluid trend over time |
| Retroperitoneal bleeding invisible to FAST | 1, 6 | C | Falling reserve with negative FAST prompts pelvic assessment and CT |
| Time-critical therapy (TXA, MTP) | 7 | Fusion | Earlier activation; ABC score auto-filled |
| Delayed imaging, protocol variance in Indian hospitals | 1 | All | Faster, more consistent disposition |

### Usual care vs augmented care: minutes after arrival

## Usual care vs augmented care (conceptual timeline, not measured times)
- **Usual care:** Primary survey (0-5 min); eFAST (1 snapshot) (4-9 min); CT / theatre decision (9-30 min)
- **Module C:** Continuous reserve monitoring from arrival (0-30 min)
- **Modules A + B:** Robotic eFAST + AI (3-8 min); Repeat (13-16 min); Repeat (23-26 min)
- **Fusion output:** Triage alert, ABC auto-score, MTP / TXA prompts (5-30 min)

0102030 min

*Figure: Conceptual timeline showing where each module acts; not measured times.*

## Simulation: a robotic eFAST cycle while the patient bleeds

Left: the robot moves the probe through the six windows with a controlled contact force. Right: the simulated image, AI read-out, results table, reserve trend and alert. **All volumes, rates and probabilities are illustrative.** Try "Poor probe contact", and watch how the slow splenic bleed is negative on the first pass and positive on a later one.

t = 0 minForce 0.0 N

| Window | Last scan | AI read-out | Fluid (model) |
|---|---|---|---|

Reserve

**100%**

No free fluid detected

### Recorded walkthrough

*Video: robotic-efast-sim.mp4 - About 30 simulated minutes of a slow splenic bleed in 20 seconds. Generated from this page's model, not a real patient or device. (not included)*

## What the evidence says so far

AI free-fluid detection

Validation accuracy**94.1%**

Test accuracy**91.4%**

*Figure: Morison's pouch, ResNet50-V2; Cheng et al., Front Med 2021; single centre, RUQ only. A 2026 scoping review found 21 studies, mostly retrospective.*

Robotic FAST

A semi-autonomous system computed FAST probe positions on patient-specific phantoms and localised wounds to avoid, at about 0.94 ± 0.18 cm (IEEE BIBE 2019, Krieger group). Learning-from-demonstration control has achieved autonomous eFAST scanning. Evidence is still preclinical.

No integrated robotic eFAST plus physiological reserve system validated in trauma patients was found in this review. Confirm with a formal systematic search before claiming novelty.

## How it would be validated

**Bench and phantom**Force limits; positioning repeatability.

**Healthy volunteers**View adequacy, tolerance, contact force.

**Retrospective data**Archived clips and waveforms vs CT or surgery.

**Prospective silent mode**Runs beside usual care; output hidden from the team.

**Interventional**Clinician-facing; time to hemorrhage control.

**Reference standard:** CT-confirmed hemorrhage, operative findings, angioembolization, or transfusion within a fixed window, defined before data collection. **Endpoints:** sensitivity, specificity, NPV, AUROC, and lead time over SBP-based recognition. **Approvals to verify locally:** Institutional Ethics Committee under ICMR guidelines, CTRI registration, DPDP Act 2023, and CDSCO device classification.

### In depth: the language of evaluating a diagnostic system

*Figure: illustration*
