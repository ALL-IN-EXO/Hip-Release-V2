# RAL Reviewer #1 — Round 1 Critique

**Manuscript under review**: ICRA 6-page draft `manuscript/icra/main.tex`
("An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock
and Positive-Power-Ratio Auto-Tuning"), Round 1.

**Reviewer persona**: Senior wearable-robotics reviewer, novelty / related-work
/ rigor lens. Calibrated on Lim 2019 TRO/RAL DOFC family, Ding/Walsh exosuit,
Lenzi Utah exo, Su lab PositiveAssist.

**Hard scope guards respected** (not demanded): no multi-speed sweep, no
perturbation trials, no EMG/metabolic outcome, no hardware Samsung baseline,
no second device.

---

## Summary judgment

| Axis | Weight | Score | Comment |
|---|---|---|---|
| A. Contribution clarity & novelty over Lim 2019 | 25% | **3** | Differentiators are present but partially buried; the "IMU-free" framing is correctly hedged but the head-to-head positioning against Lim 2019 RAL (which already does sin-shape) is too soft. |
| B. Related-work coverage | 15% | **2** | 11 references total; all four required buckets are not covered. Missing: Jang 2017, Kang/Young phase variable, AFO follow-ups, exosuit (Ding/Walsh, Quinlivan). No comparison table populated with phase mechanism breakdown is sufficient. |
| C. Experimental rigor | 25% | **3** | Per-subject table is good, bootstrap CIs are present, null comparators are excellent. But: N=5 (not 6 as planned), no paired statistical test, no effect size, S1 is reported as a real failure mode but not pre-specified out, and the "30-second window" cycle-count is not disclosed per subject. |
| D. Algorithmic depth & analysis | 15% | **3** | Phase-lag derivation is strong (1 of 4). Filter group delay is mentioned in passing. PPR sensitivity sweep is *promised* in §II-C.1 but not delivered in §IV. Hysteresis-threshold sensitivity not analyzed. |
| E. Reproducibility | 10% | **2** | Parameter values are mostly inline but no consolidated parameter table; no code-repo link; no preprocessing pipeline pinned; no IRB number. |
| F. Writing, figures, scope honesty | 10% | **4** | Scope honesty is the manuscript's strongest feature: §I-A "Claimed / Not claimed" and §V-B are exemplary. Hero figure (S2 sign-invariance) is well-chosen. Minor overclaim in title ("Auto-Tuning"). |

**Weighted mean**: (3·0.25 + 2·0.15 + 3·0.25 + 3·0.15 + 2·0.10 + 4·0.10) = **2.85**.

**Verdict**: **Reject (in current form) / Major Revision** for RAL. Below RAL threshold (mean < 3.0; B = 2 and E = 2 are blocking). The manuscript is *close* — the work itself is defensible and the scope-honesty is unusually mature — but the RAL bar requires the rigor and breadth fixes listed below, and the page count must be expanded to 8 to accommodate them.

For an ICRA submission as drafted, this would be a Weak Accept / borderline. The gap between the ICRA draft and an RAL submission is real and itemized at the end of this critique.

---

## Standing concerns (in priority order)

### 1. Novelty positioning against Lim 2019 RAL is too soft (Axis A)

Lim 2019 RAL (`lim2019ral`) already produces sinusoidal assistance via `sin(q(t-Δt))` projected through a delay — i.e., the *shape* claim ("we deliver a sine at the gait fundamental") is not new. The manuscript correctly cites it but does not put a clean one-paragraph wedge between the proposed method and Lim 2019 RAL. The wedge that the rubric expects (and that the data actually supports) is:

> *Lim 2019 RAL requires bilateral hip angle from body-worn IMUs and a per-controller-version hand-picked Δt. We require only motor angular velocity, which is available for free on any geared electric-motor exoskeleton, and we replace hand-picked Δt with an online PPR grid search that is invariant to per-subject motor-mounting sign.*

This sentence must exist verbatim (or near-equivalent) by the second paragraph of §I. The current §I-B "Contributions" list buries it. As-is, a hostile reviewer will read "motor-velocity-only sinusoidal assist" and ask "isn't that Lim 2019 RAL with a different sensor channel?" The reviewer should not have to *infer* the gap.

**Action**: Move the three-axis differentiator (sensing modality / phase-tuning mechanism / shape-not-metabolic-claim framing) into the second paragraph of §I, each with a one-clause Lim-section citation.

### 2. The "IMU-free" framing must explicitly address that motor velocity is a kinematic sensor

Motor velocity = differentiated motor angle = (via gear ratio + transmission compliance) differentiated hip angle. It is a kinematic measurement. The novelty is not "no sensing" but **no body-worn sensor** and **no per-session calibration of body-worn-sensor mounting**. The manuscript does not say this. It should — once, in §I, in one sentence — to inoculate against the obvious reviewer pushback. This is the "honest framing" requirement in the rubric's red-flag list, currently unmet.

### 3. PPR is calibrated against DOFC torque shape — disclose this as calibration, not as autonomous tuning

PPR (Eq. 7) is computed from `τ(φ_off) · ω` where `ω` is the measured motor velocity. The proposed controller therefore does *not* need a DOFC reference at deployment — good. But the PPR grid search in §II-C step 4 is presented as if it were a self-contained online auto-tune. In fact:

- The PPR objective implicitly assumes the motor velocity is a faithful proxy for the hip's mechanical-power-relevant velocity (manuscript acknowledges this in §III-B "hip view" metric).
- The hysteresis threshold (`0.2·p_k`), peak-decay `τ_p = 5 s`, PPR floor (0.55), drift watchdog (30 % / 2 s), and PPR window (`4/f̂` clipped to `[4,12] s`) are all hand-picked constants. The manuscript needs to disclose how these were picked and whether they are subject-invariant.

The honest framing is: *PPR replaces per-subject hand-picking of Δt by a one-time offline grid against the data the controller is observing. It does not replace hand-picking of the hysteresis / window / floor hyperparameters.* That nuance is currently absent.

### 4. Statistics: missing paired test, missing effect size (Axis C, blocking)

The per-subject table (Tab. I) is the right format, and the bootstrap CIs are a real strength relative to typical exo manuscripts. However:

- The headline IMU-Free-vs-Samsung PPR comparison (0.93 vs 0.77, motor view; 0.91 vs 0.98, hip view) has no paired statistical test. Each subject provides matched (IMU-Free, Samsung) outputs from the *same* gait data; this is a textbook paired-test setting. Add a Wilcoxon signed-rank (N=5 is small; non-parametric is the right call) on the per-subject PPR_IF − PPR_Sam differences for both views, and report Cohen's d_z or rank-biserial.
- Bootstrap CI on the *mean difference* (paired bootstrap), not just on each algorithm's marginal mean, is what an RAL reviewer wants to see for "are they equivalent?" Reporting one-sample CIs on each algorithm is less informative.
- The S1 outlier (PPR_IF = 0.77) is reported as a known harmonic-lock failure mode — this is admirably honest — but the exclusion criterion was not pre-specified. State whether the headline mean is reported with or without S1, and report both.

### 5. N=5 vs N=6 (Axis C)

The R0 plan called for N=6 (`docs/00_project_plan.md` and the rubric both say 6). The data file `experiments/results/cross_subject_v2.csv` and the manuscript both report N=5. State *why* the 6th subject was dropped (or never recorded), and whether the dropping was pre-data or post-data inspection. Pre-data: fine, footnote it. Post-data on a quality criterion: state the criterion explicitly. Silent dropping is the worst option.

### 6. Cycle-alignment and per-subject cycle count not disclosed (Axis C)

The manuscript reports correlation `r` between IMU-Free and Samsung torque traces. Correlation magnitude depends on cycle-alignment: were the two torque traces compared sample-wise over a common time axis (i.e., no per-cycle alignment, just continuous time)? Or were cycles individually aligned by heel-strike / peak-flexion / zero-cross? Inconsistency invalidates the correlation. State alignment method explicitly. Also disclose: how many gait cycles per subject contributed to the 30-second analysis window?

### 7. Algorithmic depth: PPR-sensitivity and hysteresis-sensitivity studies are missing (Axis D)

The manuscript announces in §II-C.4 "we report a sensitivity sweep in §IV" for the hysteresis fraction (0.2), but §IV does not contain such a sweep. Either deliver it or remove the forward reference. At RAL bar (8 pages), one of the following sensitivity studies should be a figure on its own:

- Hysteresis-fraction sweep (0.05 → 0.5) vs lock failure rate and gait-frequency RMSE.
- PPR grid resolution (5° → 30° step) vs converged PPR.
- LPF α sweep (0.05 → 0.3) vs lock time and phase RMSE.

Pick one. Without it, axis D cannot exceed 3.

### 8. Filter group-delay accounting (Axis D)

Lim 2019 TRO accounts for the 130 ms LPF group delay in their delay-budget. The manuscript mentions an `α = 0.1` first-order LPF on Samsung-port hip angle and a `0.9 s_{k−1} + 0.1 \bar\omega_k` LPF on the IMU-Free side. The phase-lag derivation in §II-D includes the LPF term ("~8 ms at 0.89 Hz") — but the derivation should show the group-delay formula `τ_g(ω) = α·T_s / (1−(1−α)·cos(ωT_s))^{-1/2}` or equivalent, not just give a number. Reviewers want to verify the 8 ms.

### 9. Related-work bucket coverage is incomplete (Axis B, blocking)

The four required buckets and current state:

| Bucket | Refs present | Refs missing (RAL bar) |
|---|---|---|
| Hip-exo without explicit phase estimator | lim2019tro, lim2019ral, lim2023ral, ronsse2011oscillator, seo2015adaptive, sugar2016phase | Jang 2017 (Samsung follow-up); a recent (2022+) phase-oscillator hip exo |
| Hip-exo with biomechanics-informed shaping | positiveassist2026 | Ding/Walsh exosuit, Quinlivan exosuit; one Su-lab predecessor besides PositiveAssist |
| Phase estimation from kinematics | seo2015adaptive, ronsse2011tbme | Kang/Young phase variable (cite as excluded-comparator if project plan requires) — at minimum acknowledge |
| Sensor-minimal exo control | janna2024oaicgc | At least 1 more (e.g., GroundLink / IMU-on-foot / encoder-only Lenzi knee exo) |

Total: 11 refs. RAL expectation: ≥ 25 for an 8-page paper. ICRA tolerates 15–20. Either way, current count is below.

Action: Add a *populated* comparison table (columns: method | sensor input | phase mechanism | tuning style | speed range | validation modality) with at least 8 rows. The current Tab. II is the right idea but only 5 rows.

### 10. Reproducibility deficits (Axis E, blocking at RAL bar)

- No code-repo link (anonymized OK for review).
- No consolidated parameter table. The values are present inline (`α=0.1`, `τ_p=5 s`, hysteresis 0.2, PPR floor 0.55, grid 24×15°, etc.) but scattered across §II. Consolidate into one table in §II or appendix.
- No IRB / consent number for the human-subject data.
- No description of the preprocessing chain that produced the "300 s steady-state window after subject reached steady-state walking" — how was steady-state detected? By eye? By a numeric criterion?
- The Samsung-port `Δt = 225 ms` vs Lim 2019's `250 ms` is acknowledged as "within one grid step" — what grid is being referenced? Was 225 ms chosen because it maximized Samsung PPR on this data, or for another reason? Be explicit; otherwise this looks like reverse-engineered baseline tuning.

### 11. Closed-loop bias caveat is well-written but the magnitude bound is hand-waved (Axis F)

§II-E states the assistive torque is "≤15 Nm, ~10 % of the human's hip extension moment." Cite the source for the 150 Nm human reference (Winter 1987 is in the bib, but the relevant chapter/figure/equation should be referenced). Without the citation it reads as a guess.

### 12. Title overclaim on "Auto-Tuning" (Axis F)

PPR grid search at 1 Hz with 3 s dwell over 11 candidates ± 60° around the current `φ_off` is an *online tuner*, but calling it "auto-tuning" in the title invites the reviewer to expect a parameter-free system. It is not parameter-free (see standing concern #3). Either soften the title to "Online Phase Tuning" or add a parenthetical caveat to the abstract.

---

## Minor issues

- §III-A: "subjects S1–S5, ages 22–35, 170±8 cm, 72±9 kg" — gender/sex distribution should be stated (RAL audience cares).
- §III-B "Null comparators": the pure-sinusoid null at `r = 0.97` is a *strong* null and the manuscript correctly hedges against it in §V-D. This is good practice — keep it prominent. Consider moving the pure-sinusoid caveat sentence from §V-D up into §I-A "Claimed".
- Tab. I: σ_ω for S1 (3441 rpm) is stated to be larger than cohort median (3724 rpm). 3441 < 3724. The text in §IV-C says S1's σ_ω is the *largest* — but the numbers as given have it below median. Either the text or the numbers are wrong. Resolve.
- Eq. 7 (PPR): the saturation gate "samples with |ω_k| above 97 % of recent peak p_k are excluded" is stated. Justify the 97 % choice. Sensitivity?
- §IV-D "S5 takes 37 s to lock" is a five-fold violation of the §I-B "<5 s on 4/5 subjects" headline. The headline is technically true but reads as cherry-picked. Reframe as "median 2.8 s; S5 = 37 s due to slow amplitude ramp at start of analysis window."
- Cross-references via cleveref: `\Cref{fig:phase}(b)` is used; some others use lowercase `\cref`. Standardize.
- Figure 3 caption (`fig01_hero`): "no per-figure rescaling beyond the common amplitude match" — what is "common amplitude match"? Clarify.

---

## RAL-specific additions needed for 8-page version

When expanding the ICRA 6-page draft to the RAL 8-page version, the following must be added in addition to fixing the standing concerns above:

1. **Sensitivity-study figure (new ~½ page)**. One of: hysteresis-fraction sweep, PPR-grid-resolution sweep, or LPF-α sweep. Pick the most informative one; tabulate the others if space permits. This addresses Axis D (currently 3) and is the single largest novelty-credibility win available.

2. **Populated comparison table (expansion of Tab. II)**. Grow from 5 to ≥8 rows. Add columns: sensor count, phase mechanism, tuning style, validated speed range, validation modality (hardware/sim/offline), per-subject calibration required. This addresses Axis B.

3. **Consolidated parameter / hyperparameter table (new ~⅓ page, appendix-style)**. Every constant in §II in one place: `T_s=10 ms`, `α=0.1`, `τ_p=5 s`, hysteresis `0.2·p_k`, frequency gate `[0.5, 4] Hz`, no-crossing timeout 2 s, oscillator clip, PPR floor 0.55, PPR window `4/f̂ ∈ [4,12] s`, PPR saturation gate 97 %, grid stage-1 24×15°, grid stage-2 11×12° ±60°, dwell 3 s, update rate 1 Hz, drift watchdog 30 % / 2 s. Addresses Axis E.

4. **Code-repo link in §III (anonymized for review)**. The submitted bundle should include: IMU-Free Python port, Samsung-DOFC Python port, PPR search script, preprocessing scripts (steady-state detector, motor-sign detector, cycle aligner), data loader. Addresses Axis E.

5. **Paired statistical test section (new ~⅓ page in §IV)**. Wilcoxon signed-rank on per-subject PPR_IF − PPR_Sam for motor view and hip view. Cohen's d_z. Paired-bootstrap CI on the mean difference, not just per-algorithm marginal CIs. Addresses Axis C.

6. **Per-subject cycle-count and alignment-method paragraph (new ~¼ page in §III)**. Cycles-per-subject in the analysis window, alignment method (heel-strike / peak-flexion / zero-cross / continuous-time), how steady-state was detected. Addresses Axis C.

7. **Extended related-work prose (new ~½ page)**. Expand §I/§II related-work coverage to ≥25 refs. Add Jang 2017 (Samsung follow-up); a recent (2022+) phase-oscillator hip exo; Ding/Walsh and Quinlivan exosuit citations; Kang/Young phase variable (as excluded-comparator if project policy forbids comparison, but acknowledge); one or two encoder-only / IMU-minimal lower-limb references. Addresses Axis B.

8. **Phase-lag derivation expanded (new ~⅓ page)**. The current §II-D is good but compressed. RAL bar: write out the first-order LPF group-delay formula symbolically, plot the full lag budget vs gait frequency (Fig. 2(b) already does this; expand the legend and add the 3 component terms broken out numerically per subject from Tab. I `Δt*` column), and reconcile the predicted 56 ms with the empirical 10–40 ms median (Tab. I row-wise: +40, +10, +30 ms for S3/S4/S5). The 56 ms prediction is *higher* than the empirical median for the three clean subjects — explain (LPF group-delay overestimated? Samsung 225 ms is closer to the "right" delay than 250 ms? Both? Either is interesting.)

9. **Closed-loop bias quantitative bound (new ~¼ page)**. Replace the hand-waved "10 % of hip moment" with a numeric bound: cite Winter 1987 chapter/table for peak hip-extension moment during 1.25 m/s walking (typical ~140 Nm); compute the open-loop assumption's worst-case phase perturbation under a 15 Nm sinusoidal disturbance on a human-leg admittance model (one-line equation with assumed leg inertia and damping). Even a rough bound is much stronger than "weakly modulated."

10. **Failure-mode taxonomy (~¼ page, §V)**. Currently §V-C lists 4 failure modes. Add quantitative thresholds for each: at what SNR does the zero-cross detector start mis-locking? At what walking-speed reduction does the activation floor kick in? Below what frequency does the `[0.5, 4] Hz` gate suppress output? These can be derived analytically, not measured.

---

## Recommendation to authors

The work is real and the scope-honesty is unusually mature for a wearable-robotics manuscript at this stage. The path to RAL acceptance is:

1. **Tighten the Lim 2019 RAL wedge** (standing concerns 1–2). One paragraph, in §I, second-to-last paragraph of intro.
2. **Add paired statistics** (standing concern 4). One paragraph in §IV.
3. **Add one sensitivity study** (standing concern 7). One figure.
4. **Expand related work to 25+ refs with a populated comparison table** (standing concerns 9 and Axis B). Half a page.
5. **Consolidated parameter table + code-repo link** (standing concern 10). Quarter page.
6. **Resolve the σ_ω-S1 numerical inconsistency** (minor issue list).

Items 1–6 close the gap to RAL Weak Accept. The 8-page-version additions (1–10 above) close the gap to RAL Accept. The current draft would be a borderline ICRA submission; with items 1–6 fixed, ICRA Accept is straightforward.

---

**End of Round 1 critique. Reviewer #1 (RAL, wearable robotics).**
