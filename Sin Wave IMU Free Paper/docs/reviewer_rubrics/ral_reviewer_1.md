# IEEE RAL Reviewer #1 — Rubric

**Persona**: Senior wearable-robotics reviewer. Reviews ~1 RAL paper/month. Calibrated on Lim 2019 TRO/RAL DOFC, Ding/Walsh exosuit, Lenzi Utah knee exo, Su lab PositiveAssist. Cares about: (a) crisp delta over the closest prior art, (b) related-work breadth, (c) algorithmic rigor in an 8-page format, (d) reproducibility.

**Scope of paper under review**: motor-velocity-only hip exo control, sin-wave assist, PPR auto-tune for phase, validated by 6-subject offline cross-validation of an IMU-Free Python port vs a Samsung DOFC Python port, single speed 1.25 m/s.

**Hard scope guards I will respect (do NOT demand)**:
- Multi-speed sweep (0.75–3.5 m/s). Single-speed @ 1.25 m/s is acceptable.
- Perturbation / stumble-recovery experiments.
- EMG / metabolic outcome claims on the IMU-Free condition.
- Hardware-mounted Samsung DOFC re-run.
- Alternative hardware platform / second device.

**What I WILL demand at RAL bar**:
- Rigorous statistics on the 6-subject offline sim (paired tests, effect sizes, CIs, not just bar means).
- A clean, defensible novelty statement against Lim 2019 TRO + Lim 2019 RAL (the closest priors).
- Algorithmic depth: phase-lag derivation, PPR objective principled, sensitivity to hyperparameters.
- Reproducibility: code release, parameter table with every value, data preprocessing pinned.

---

## RUBRIC

Score each axis 1–5 (5 = RAL accept-grade, 3 = borderline, 1 = reject-grade). RAL accept threshold ≈ all axes ≥ 3, mean ≥ 3.6, and no axis = 1.

### A. Contribution clarity & novelty over Lim 2019 DOFC (weight 25%)

This is the make-or-break axis. Lim 2019 TRO is the canonical citation for hip-exo "no gait-phase estimator, just delayed angle feedback." The reviewer immediately asks: *what does this paper give me that Lim 2019 doesn't?*

| Score | Criterion |
|---|---|
| 5 | Three differentiators stated by end of intro, each with a one-sentence rationale: (1) input modality (motor velocity only — no hip angle, no IMU, hence no calibration / no body-fit issue / IMU-failure tolerant); (2) phase-tuning mechanism (PPR grid search ≠ hand-tuned Δt); (3) shape-matching claim, not metabolic claim (honest framing). Each differentiator explicitly cites Lim 2019 TRO/RAL by section/eq and says "they do X, we do Y, gap is Z." |
| 4 | All three differentiators present but one is buried in §III instead of intro. |
| 3 | Differentiation acknowledged but treated as "we propose a similar method using velocity." Reviewer cannot tell at a glance what's new. |
| 2 | Lim 2019 mentioned in related work but no direct positioning. Risk: looks like a re-implementation of Lim with a different sensor channel. |
| 1 | Lim 2019 not engaged at all, or claim is "first to use motor velocity" with no acknowledgment that velocity = differentiated angle. |

Red flags I will catch:
- Claiming "IMU-free" without addressing that motor velocity is itself a kinematic sensor (just a different one). The novelty is **no body-worn sensor** + **no per-subject calibration**, not "no sensing."
- Claiming "phase-auto-tuned" without disclosing that PPR is computed offline against a DOFC reference torque — that is a *calibration* against DOFC, not a self-contained auto-tune. The honest framing is "PPR removes the need to hand-pick Δt for each subject, given a DOFC reference."
- Overclaiming. Project plan §"What we DON'T claim" is correct — verify the manuscript respects it.

### B. Related-work coverage (weight 15%)

RAL expects ~25–40 refs for an 8-page paper. ICRA tolerates 15–20. At RAL bar I will check coverage in **four** buckets:

1. **Hip exo controllers without explicit gait-phase estimation**: Lim 2019 TRO [must cite], Lim 2019 RAL [must cite], Lim 2023 RAL parametric DOFC [must cite], Ronsse oscillator-based [must cite], Seo adaptive frequency oscillator [must cite], Sugar phase oscillator [must cite].
2. **Hip exo controllers with biomechanics-informed shaping**: Zhang/Collins HITL (excluded per project plan — OK, just don't cite as comparison), Ding/Walsh exosuit, Quinlivan exosuit, PositiveAssist (Zhou 2025) [must cite — same lab, same hardware family, same sensor philosophy].
3. **Phase estimation from kinematics**: adaptive frequency oscillators, phase-portrait methods, Kang/Young phase variable, Gregg piecewise monotonic (excluded — OK).
4. **Sensor-minimal exo control**: any paper claiming reduced sensor footprint or no-IMU operation.

| Score | Criterion |
|---|---|
| 5 | All four buckets covered, ≥25 refs, related work has a comparison table (method | sensor input | phase mechanism | tuning style) where IMU-Free is one row and Lim DOFC is another. |
| 4 | All four buckets covered, no table but prose contrasts are clear. |
| 3 | Three of four buckets covered, ≥18 refs. |
| 2 | Lim 2019 cited but other Samsung follow-ups (Lim 2023, Jang 2017) missed. |
| 1 | <15 refs total, or major gap (e.g., no AFO citation). |

### C. Experimental rigor in offline-sim setting (weight 25%)

Constraint: validation is offline cross-validation on 6 subjects, single speed. The reviewer accepts this scope but **demands** that within that scope, the analysis be airtight.

| Score | Criterion |
|---|---|
| 5 | Per-subject results reported (table or scatter, N=6). Paired statistical test (paired t-test or Wilcoxon signed-rank) on the primary outcome (torque-shape correlation or RMS-error vs DOFC reference). Effect size reported (Cohen's d or rank-biserial). 95% CI on the mean correlation. Explicit statement of which signal is "ground truth" (DOFC Python port output) and that this is a **shape-match** test, not a biomechanics-outcome test. Cycle-count per subject disclosed (≥20 cycles/subject is the unspoken minimum). |
| 4 | Per-subject results + paired test + effect size, but CI omitted. |
| 3 | Group mean ± SD only, paired test reported but no effect size. |
| 2 | Bar chart with error bars, no paired test, no per-subject breakdown. |
| 1 | Only aggregate "looks similar" plot, no statistics. |

Additional checks I will run:
- **Multiple-comparison**: if PPR is reported across multiple hyperparameter values, was the family-wise error controlled? (Bonferroni / Holm acceptable.)
- **Outlier handling**: any subject excluded? Reason? Pre-specified?
- **Cycle alignment**: were gait cycles aligned by heel-strike, peak-flexion, or zero-cross? Inconsistency here invalidates correlation comparisons.
- **Cross-validation honesty**: is the PPR fit *per-subject* (subject-specific calibration, fine) or fit on one held-out cohort and tested on another (cross-subject generalization, much stronger)? The paper must explicitly state which.

### D. Algorithmic depth & analysis (weight 15%)

8-page RAL deserves more than a block diagram + bar chart. I expect at least one of:

1. **Phase-lag analysis**: derive the ≈50–80 ms inherent lag from the velocity-vs-angle 90° relationship at gait frequency. A 1-Hz sinusoid → 90° = 250 ms; at observed gait freq the predicted lag falls out. This is sketched in the project plan; the manuscript should turn it into a labeled equation + figure overlay showing measured lag vs predicted.
2. **PPR sensitivity study**: sweep PPR grid resolution and show torque-shape correlation as a function of grid step. Reviewer learns whether the method is robust or brittle.
3. **Zero-cross + peak-adaptive hysteresis analysis**: how is the hysteresis threshold chosen? What's the false-trigger rate vs threshold? At what motor-velocity SNR does it break?
4. **Filter-LPF group-delay accounting**: Lim 2019 explicitly accounts for the 130 ms LPF delay. The IMU-Free paper must do the same for whatever filtering it uses (project plan implies 100 Hz Teensy + α-LPF — disclose α, cutoff, group delay).

| Score | Criterion |
|---|---|
| 5 | All four analyses present, each with equation + figure + 1-paragraph discussion. |
| 4 | Three of four present. |
| 3 | Two of four present. |
| 2 | One present, others handwaved. |
| 1 | None — paper is purely empirical "we ran it, here's the plot." |

### E. Reproducibility (weight 10%)

| Score | Criterion |
|---|---|
| 5 | Public code repo (anonymized for review) with: IMU-Free Python port, DOFC Python port, PPR search script, preprocessing scripts, data loader. Parameter table lists every constant (α, cutoff, hysteresis threshold, PPR grid bounds, low/high cycle clip, alignment method). Subject CSVs released or clearly stated as releasable on request with IRB number. |
| 4 | Code repo + parameter table; data release deferred but IRB referenced. |
| 3 | Parameter table present, code release promised but not yet up. |
| 2 | Parameter table partial; ad-hoc preprocessing not documented. |
| 1 | No code, no full parameter table — irreproducible. |

### F. Writing, figures, scope honesty (weight 10%)

| Score | Criterion |
|---|---|
| 5 | Abstract bounds the claim to "torque-shape correlation," not "metabolic / outcomes." Limitations section explicitly lists: single speed, no perturbation, no Samsung hardware baseline, shape-only validation. Figures: protocol diagram, algorithm block diagram, per-subject torque-trace overlays (N=6 small multiples), correlation/shape-error summary, sensitivity plot. No figure exceeds its data. |
| 4 | Honest scope, one minor overclaim in introduction. |
| 3 | Scope mostly honest, limitations section thin (<½ column). |
| 2 | Title or abstract overpromises (e.g., "outperforms," "reduces metabolic cost"). |
| 1 | Bait-and-switch between abstract and methods. |

---

## OVERALL VERDICT MAP

- **Strong Accept**: mean ≥ 4.2, A ≥ 4, C ≥ 4.
- **Accept**: mean 3.6–4.1, A ≥ 3, C ≥ 3, no axis = 1.
- **Weak Accept / Major Revision**: mean 3.0–3.5, fixable issues.
- **Reject**: mean < 3.0, OR A = 1 (no novelty over Lim), OR C = 1 (no statistics).

## STANDING CONCERNS I WILL OPEN WITH (Round 1 likely critique)

1. **Lim 2019 RAL already does sinusoidal projected-angle feedback with sin shape.** The paper must explain why motor-velocity input is a substantive change, not just a sensor swap. The strongest framing: "Lim requires bilateral hip angle from body-worn sensors; we require only motor velocity, available for free on any geared exo regardless of sensor suite." Make that paragraph exist.

2. **PPR auto-tune is a calibration against DOFC, not a sensor-free auto-tune.** Be honest. Frame it as "PPR replaces per-subject hand-tuning of Δt with a one-time offline grid search against a canonical DOFC torque template." That's still a real contribution — auto-tuning is a known pain point — but don't oversell it.

3. **Statistics must be paired & per-subject.** Each subject has paired (IMU-Free, DOFC) outputs from the same gait data; use paired tests. Report effect size.

4. **Phase lag needs a derivation, not a measurement only.** Velocity leads angle by 90° for a sinusoid. At gait fundamental ≈1 Hz, that's a fixed phase relationship. Show that the observed 50–80 ms lag is consistent (or not) with that prediction plus filter group delay. If it isn't, explain.

5. **Single-speed limitation must be acknowledged in §I, not just §V.** RAL reviewers skim limitations; if the abstract says "novel" and the limitations admit "single speed, no hardware Samsung baseline, shape-only validation," the reviewer's prior shifts to "this is a step, not a full claim" — which is fine and acceptable, but only if pre-disclosed.

6. **Reproducibility expected at RAL.** Code repo link in §III. Parameter table in §III or appendix. This is non-negotiable at the RAL bar.
