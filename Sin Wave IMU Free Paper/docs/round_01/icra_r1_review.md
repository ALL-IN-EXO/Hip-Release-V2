# ICRA R1 — Round 1 Review (date: 2026-05-17)

## Overall verdict
Major revision — the scope is honest and the math is mostly tight, but the manuscript has internal inconsistencies (N=5 vs N=6, aggregate numbers that disagree with the per-subject table), a degraded hero figure, and several rubric items (PPR landscape, hyperparameter sweep, motor-vs-hip overlay annotation) that need to be closed before I can recommend Accept.

## Strengths
1. **Scope is honest and front-loaded.** The abstract states explicitly "We *do not* test the controller on hardware in this paper" and the Scope subsection (§I-A) enumerates Claimed / Not Claimed in plain language. This is exactly the framing I want at criterion 1. The "ground-truth caveat" (§II-E "Closed-loop bias caveat") explicitly states neither algorithm uses the recorded torque as ground truth — criterion 7 satisfied.
2. **Control law is given as equations with units.** §II-B Eqs. (1)–(2) re-state Samsung DOFC verbatim with Δt = 225 ms, κ = 8 Nm, α = 0.1 (rubric criterion 2). The proposed controller is decomposed into four labeled steps with the LPF coefficient, the peak follower time constant (τ_p = 5 s), and the hysteresis fraction (0.2·p_k) all named with numeric values.
3. **The phase-lag derivation is present and quantitatively correct.** §II-D walks from q(t) = A_q sin(2πft) to T/4 = 281 ms at f = 0.89 Hz, subtracts Samsung's Δt = 225 ms, and the residual 56 ms lands inside the empirical 50–80 ms window. Criterion 5 satisfied. Fig. 3(b) decomposes the budget; this is the kind of figure I asked for.
4. **The S2 sign-invariance result is a real, falsifiable, controller-distinguishing finding.** Samsung-port PPR = 0.02 vs. IMU-Free PPR = 0.97 on the same subject is the strongest single piece of evidence in the paper that PPR auto-tuning has operational value over a fixed delay.
5. **Null comparators are non-trivially designed.** Pure sinusoid (strong null), shuffled-input (weak null), and cross-subject Samsung-vs-Samsung — and the authors explicitly concede in §IV-D that the pure-sinusoid null is high (r ≈ 0.97), which reframes the claim correctly as "phase from motor velocity" rather than "unique waveform shape." This is intellectually honest in a way I rarely see.

## Required changes (must address for Accept)

1. **Resolve the N=5 vs N=6 mismatch throughout the manuscript.** WHAT: the abstract, §I-A, §III-A, Table I, statistics block, and all figures say N=5; however the project task title (Task #29) and prior planning indicate 6 subjects were originally targeted, and Table I + cross_subject_v2.csv list only S1–S5. If the dataset is truly N=5, fine — but the abstract should not have been edited from a 6-subject draft without me knowing. WHERE: abstract line "$N=5$ healthy adults", §I-A, §III-A, Table I. WHY: 5 subjects is below my mental "ICRA defensible" floor of 6; if the 6th subject was excluded for cause, state the cause in §III-A. Otherwise add the 6th.

2. **Fix the Table I aggregate row arithmetic.** WHAT: the table says "mean PPR$^\text{motor}_\text{Sam}$ = 0.77" — but averaging the column (0.89 + 0.02 + 0.96 + 0.99 + 0.97)/5 = 0.766, OK that checks. However the "$r_0$ mean = 0.44" is dominated by S2's −0.99 outlier sign-flip; reporting a raw mean correlation across a sign-flipped subject is misleading. WHERE: Table I "mean" / "95% CI" rows, and abstract sentence "the IMU-free torque trace matches Samsung's at Pearson $r = 0.86$ [0.61, 0.99]" — I cannot reconstruct 0.86 from the table's $r^*$ column (mean of 0.34, 0.97, 0.97, 0.99, 0.98 = 0.85, OK that one works; but the abstract CI of [0.61, 0.99] needs to be sourced). WHY: a reviewer-replicable table is non-negotiable. Either report |$r_0$| for the aggregate, or sign-correct using $s_L$ before aggregation, with a footnote.

3. **Fix the hero figure (Fig. 1).** WHAT: the rendered PNG shows overlapping/clipped titles ("subjeS4 S2 mosign flipped"), no shared color legend across panels (a) and (c), and panel (c)'s "Per-subject PPR" has x-axis tick labels that overlap with the bar widths. WHERE: `manuscript/figures/fig01_hero.{pdf,png}`. WHY: rubric criterion 9 explicitly calls out "Screenshots of a Python plotting GUI with the default matplotlib legend in the corner = reject" — Fig. 1 is borderline at that bar. Re-render at higher dpi with proper title/legend layout, same color = same algorithm across all subpanels (Samsung = blue, IMU-Free = red, applied consistently).

4. **Add a hyperparameter sensitivity sweep (rubric criterion 8).** WHAT: at minimum, sweep the hysteresis fraction h/p ∈ {0.10, 0.15, 0.20, 0.25, 0.30} OR the PPR grid resolution (cold start 24/48/96 candidates), across all subjects, and report PPR / lock-time vs. parameter. WHERE: a new ~quarter-column figure or table at the end of §IV (Results). WHY: §II-C states "0.2" hysteresis is chosen and §II-C step 4 states 15° / 12° grid resolutions — none are justified empirically. Without a sweep, "auto-tune" is unfalsifiable and criterion 8 fails. The text already promises this: §II-C "we report a sensitivity sweep in §IV" — that sweep is not in §IV.

5. **Show the PPR landscape for at least one or two subjects.** WHAT: a plot of PPR vs. φ_off ∈ [0, 2π) for S3 or S4 (good cases) and S2 (sign-flipped case), showing that PPR has a clean maximum and isn't flat. WHERE: new subfigure in Fig. 4 or in §II-C step 4. WHY: rubric "hammer" item 3 — without this, "grid search" hides whether the objective surface is well-conditioned, and the S2 result becomes harder to defend ("did the search find a degenerate minimum?").

6. **State the gear ratio and address motor-velocity-vs-hip-velocity phase preservation explicitly.** WHAT: §II-A defines ω_L,R as "motor-shaft rpm" but nowhere is the gear ratio between motor and hip stated. Fig. 3(a) shows the overlay (and it is convincing — same shape, opposite sign on S4) but the y-axes are 600 deg/s vs. 10000 rpm with no ratio annotation. WHERE: §II-A (one sentence on gear ratio with reference to the hardware description in [positiveassist2026]), and Fig. 3(a) caption ("gear ratio N = … ; phase is preserved through the transmission within the measurement bandwidth"). WHY: rubric hammer item 4 — a hardware reviewer cannot accept "motor velocity preserves hip phase" without seeing the transmission acknowledged.

7. **Add the "why velocity-only and not integrate-to-angle" preemptive paragraph.** WHAT: one paragraph in §II (or in §I-A "Not claimed") explicitly addressing: "a reader might ask why we do not integrate ω to recover q and run vanilla DOFC. Answer: integrator drift, lack of absolute reference, and the additional 90° phase shift would re-introduce the very latency we eliminate." WHERE: end of §II-C or in §V-A discussion. WHY: rubric hammer item 5; this is a question every reviewer will ask, and the paper currently does not answer it.

## Suggestions (would strengthen but not gate)

1. **Add a subject demographics line table.** Right now §III-A says "ages 22–35, 170 ± 8 cm, 72 ± 9 kg" — but I'd like a 1-row table with sex, height, weight, walking experience, dominant leg per subject. Lim 2019 TRO does this. It costs you 4 lines of LaTeX and pre-empts the "all 6 men, all engineers from the lab" complaint.

2. **Report at least one Samsung-style RMS / peak metric in addition to PPR + correlation.** Rubric hammer item 2: τ_RMS and τ_peak ratio (IMU-Free / Samsung) per subject in Table I would directly address the "correlation is shape-only" complaint. The cross_subject_v2.csv already has `samsung_peak_Nm` — extending it to IMU-Free peak is one column.

3. **Tighten the §I-C "Contributions" sentence "(i) … locking in under 5 s on 4/5 of the tested subjects."** This already concedes the failure case (S5: 37 s). Move that admission to results and keep the contribution wording principled ("a motor-velocity-only gait-phase estimator with sub-5s lock time on 80% of tested subjects, with a characterized failure mode on slow amplitude ramps").

4. **Fig. 5(b) lock time chart: log-scale or break the y-axis for S5.** With S5 = 37 s and the others ≤ 11 s, the 5 s target line is visually irrelevant; you're showing one outlier in a 0–37 s range. A log y-axis or a y-axis break would let the 5 s target band actually read.

5. **In the §V-C "Failure modes" enumeration, label them M1–M4 explicitly** (currently parenthesized i–iv with the S1 lock-to-2f case dangling at the end). Cleaner for downstream citation.

6. **Cite the GEMS-line follow-up papers (Lim 2023 RAL is already in [tab:compare]; consider also Seo 2015 / Ronsse 2011 in the body of §II not just in [1]'s reference list).** Right now they're cited once in the intro as a block citation; tying them to specific design choices (e.g., "the choice of zero-crossing as a phase landmark follows Ronsse 2011's adaptive oscillator approach but replaces the oscillator with a simpler frequency-locked integrator") signals deeper engagement.

## Pass/fail on each rubric criterion

1. **Scope stated in abstract + contribution para** — PASS. Abstract literally says "We *do not* test the controller on hardware in this paper"; §I-A enumerates Claimed/Not Claimed.

2. **Control law as equations, not code** — PASS. Eqs. (1)–(2) for Samsung, Eqs. (3)–(6) for IMU-Free, every symbol defined, units present (Hz, ms, Nm, deg/s).

3. **Gait-frequency estimator as state machine with failure modes** — BORDERLINE. The armed/unarmed state machine and the 0.5–4 Hz gate are described; the 2 s no-crossing → output zero is named. But the failure modes for DC drift, double-zero-cross, and walk-stop transitions are only partially covered (zero crossing requires sign change so DC drift would silence it — say so).

4. **PPR auto-tuning defined precisely** — PASS. Eq. (6) gives the PPR formula with window W = 4/f̂ clipped to [4, 12] s, the saturation gate (97% of peak), the two-stage grid (24 × 15° cold / 11 × 12° steady), and convergence criterion (argmax differs by > 2°). Nothing is left to the reader.

5. **Phase-lag derivation shown** — PASS. §II-D derives T/4 = 281 ms at 0.89 Hz, subtracts Δt = 225 ms, residual 56 ms inside empirical 50–80 ms band. Decomposed budget figure (Fig. 3(b)) is exactly what I asked for.

6. **Per-subject AND aggregated comparison** — PASS (with a caveat). Table I has S1–S5 per-subject for PPR (motor + hip), $r_0$, $r^*$, $\Delta t^*$, null. Aggregate mean + 95% bootstrap CI is in the mean row. The caveat is the $r_0$ aggregate mixes signed and unsigned correlations across the S2 inversion — but this is fixable (Required change #2).

7. **Ground-truth caveat explicit** — PASS. §II-E "Closed-loop bias caveat" + §V-B "What this paper does not support" + abstract all state that the recorded torque is from a third controller and is not used as ground truth.

8. **Hyperparameter sensitivity sweep on ≥ 1 parameter** — FAIL. §II-C promises "we report a sensitivity sweep in §IV" but no such sweep appears in §IV. This is the single biggest gap. Required change #4.

9. **Publication-grade figures** — BORDERLINE → FAIL on Fig. 1 specifically. Fig. 3 and Fig. 5 are clean; Fig. 4 is acceptable. Fig. 1's title overlap and inconsistent color usage between panels (a, b are time-series Samsung-blue/IF-red but panel (c) puts Samsung in dark-red and IF in light-red, which contradicts the legend convention) need a re-render. Required change #3.

10. **Companion paper cited and disambiguated** — PASS. \cite{positiveassist2026} is cited in §I-A ("A companion paper reports the IMU-based controller (Energy-Gated Control) on the same hardware family; this paper concerns the sensor-reduction question"), in §III-A for hardware, and in Table II. Reader knows which paper does what.

**Tally:** 7 PASS, 1 BORDERLINE, 2 FAIL (criterion 8 sensitivity sweep, criterion 9 Fig. 1 quality).

Per my decision rubric: criteria 1, 2, 6, 7 are all PASS (the gating set), and exactly 2 of {3, 4, 5, 8, 9, 10} are violated (8 and 9). That lands in the **borderline-weak-accept-with-major-revision** zone — meaning, fixable in one revision pass, not a structural Reject.

## Reviewer's bottom line

The paper has the right scope, the right equations, and the right honesty about what was and was not tested. The S2 sign-invariance result is genuinely interesting and would be the strongest single argument for an Accept. But two rubric items are unambiguously not met (no hyperparameter sensitivity sweep, hero figure is below publication bar) and the manuscript has internal inconsistencies (N=5 vs the originally planned N=6, aggregate row arithmetic, missing gear-ratio annotation) that a careful reviewer will flag. Recommend Major Revision: address the seven required changes above and I will move to Accept in Round 2.
