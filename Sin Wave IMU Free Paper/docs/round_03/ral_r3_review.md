# RAL Reviewer #3 — Round 3 Review

**Manuscript**: An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase
Lock with Online Positive-Power-Ratio Phase Tuning (v0.3)
**Reviewer**: RAL Reviewer #3 (methodology critic)
**Round**: 3
**Recommendation**: **Accept** — both R2 minor items resolved. Fig. 4(b) renders
the per-cycle distribution I asked for; the swing-pendulum algebra was honestly
retracted (the bound is comparable to or larger than the empirical residual lag,
which the defender now states in §II.G rather than burying it) and replaced with
a cite-and-defer to Lewis 2011 + Lim 2019 RAL. The central R1 concern
(pure-sinusoid null framing) remains intact and is, if anything, sharpened by
the §IV.B retraction of the "50–80 ms" lag claim in favour of the actual
empirical median of +30 ms on the clean subjects.

---

## Executive Summary For The Editor

I issued a Minor revision in R2 with exactly two blocking items:

1. **Verify Fig. 4(b) renders.** ✓ The compiled `fig04_ppr_corr.pdf` contains
   the three-panel layout I asked for: (a) hip-view PPR scatter with the
   diagonal and S1 callout, (b) per-cycle |r\*| strip plot per subject — S1's
   bimodal distribution is plainly visible with substantial mass below 0.5,
   exactly the picture R2 demanded to expose intermittent harmonic lock — and
   (c) nulls vs IF bar chart with sin-null at ≈0.97 and shuffled near zero.
   This is no longer "promised in the .tex"; it is in the PDF.

2. **Verify the swing-pendulum algebra in the response letter.** The defender
   did the right thing here. Rather than ship a hand-tuned numerical bound
   that would silently contradict the "small relative to 50–80 ms" claim, the
   v0.3 §II.G now explicitly states: *"the back-of-envelope quarter-cycle
   impulse τ·T\_swing²/(2I) is large enough that we do not claim it is small
   relative to the empirical lag band, and the rigorous bound cannot be
   re-derived in a conference-length paper without elision."* The paper then
   adopts \cite{lewis2011invariant}'s empirical invariance result + a working
   estimate, and defers the rigorous swing-pendulum derivation to future
   on-hardware work. This is methodologically the strongest move available
   given the algebra does not yield the originally-claimed sub-50-ms bound.
   It is also exactly the disposition I praised at the end of my R2 review
   ("If the algebra shows a 50–150 ms bound, the paper needs one honest
   sentence acknowledging that").

Both R2 minor blockers are closed. Per rubric §7, zero hard Rejects, all §1
triggers absent, no §2/3 blockers remaining: **Accept**.

The honesty traded in §II.G is real. The defender chose "we cannot make this
bound work at conference length, so we cite the empirical analogue and
acknowledge the limitation in plain English" over the more comfortable
"the bound is small (please don't check the arithmetic)." I would rather
referee the first paper than the second.

---

## Section-by-Section Scoring (per rubric §1–§5)

| Section | R1 | R2 | R3 | One-line |
|---|---|---|---|---|
| §1 Claim scoping | Pass | Pass | **Pass** | Abstract still leads with hip-view PPR (0.91 vs 0.98) and surfaces r=0.97 pure-sin null on the same sentence; §I.B "Wedge against Lim 2019 RAL" + §II.A "Scope of claims" both consistent; the new §IV.B retraction of "50–80 ms" → "+30 ms median on clean subjects" tightens the lag claim to actual data. |
| §2 Correlation rigor | Borderline | Borderline → Pass-leaning | **Pass** | Fig. 4(b) renders the per-cycle distribution; per-subject r in Table I; bootstrap BCa CI; RMS-ratio column present; nulls reported; Algorithm 1 box added (R2 cross-cut); consolidated hparam table (R1 S4) added. |
| §3 Closed-loop bias | Borderline | Borderline → Pass-leaning | **Pass** | Swing-pendulum bound honestly retracted in §II.G; replaced with Lewis 2011 invariant-hip-moment empirical anchor + cite-and-defer; the prose explicitly says "we do not claim it is small relative to the empirical lag band." This is the honest-disposition move I asked for. |
| §4 Pathological match | Borderline → Pass | Pass | **Pass** | r=0.97 pure-sin null in abstract; §IV.D writes "r\* < pure-sin null" verbatim; the load-bearing claim is on sign-invariance + how phase is recovered, not unique shape. No change from R2. |
| §5 Prior sensor-minimal work | Pass | Pass | **Pass** | OAIC-GC in Table II; Samsung family extended with lim2025ultralightweight; differentiation-removes-absolute-angle delta articulated. No regressions. |

Per rubric §7 (Verdict Mapping): zero Borderlines, zero Rejects, all §1
triggers absent. **Accept.**

---

## §1 — Claim Scoping (Pass)

The §1 lists are intact and now better than R2:

- The abstract still leads with hip-view PPR (0.91 vs 0.98) and surfaces the
  r=0.97 pure-sinusoid null on the same sentence as the shape claim. The
  motor-view PPR (0.93 vs 0.77) is still labelled "circular by construction"
  and demoted. No casual abstract-reader can extract "IMU-Free achieves
  Samsung-equivalent shape" without also reading that a null sinusoid does
  the same.
- The "Not claimed" list (abstract last sentence + §II.A) now reads
  *"metabolic / EMG outcomes; hardware-measured Samsung baseline (out of
  scope of this dataset); closed-loop behaviour under the proposed
  controller's own assistance; robustness to perturbations, ramps, stairs,
  or speeds other than 1.25 m/s; generalization to clinical / impaired-gait
  populations."* This is a verbatim match to the rubric §1 "Not claimed"
  list. ✓.
- **New in v0.3 — lag retraction.** §IV.B now states *"this is the
  rubric-relevant lag for the controller, not the 50 ms–80 ms range stated
  in earlier drafts."* This is a published-paper retraction of an earlier
  claim and is the right level of honesty. The earlier "50–80 ms inherent
  lag" wording was load-bearing in R2's §3.1 discussion of the
  swing-pendulum bound; with that wording retracted to "+30 ms median on
  clean subjects (S3, S4, S5)," the closed-loop bias section no longer has
  to defend a tight band. Good.
- The §II.F differential phase budget is also honestly reported: analytical
  −56 ms (IF leads), empirical +30 ms (IF trails), 86 ms reconciliation gap
  attributed to ZC-detector latency + PPR-objective shift. This is the
  right framing — the paper now reports the gap rather than hand-waving it
  to zero.

No §1 Reject triggers present. ✓.

---

## §2 — Correlation Rigor (Pass)

### 2.1 Statistical reporting

- Per-subject r in Table I: ✓ (carried).
- 95% BCa bootstrap CI (10 000 resamples): ✓ (§III.C).
- **Per-cycle r distribution: ✓ (Fig. 4(b) renders).** This was the R2.1
  blocker. The compiled image shows:
  - S1: clearly bimodal, with substantial mass at high |r\*| but a long
    tail to near zero — exactly the "alternating high-/low-r\* cycles
    consistent with intermittent harmonic lock" claim in the caption. The
    bimodality is visible.
  - S2, S3, S4, S5: tight unimodal clusters near |r\*| = 0.95.
  - Black horizontal lines mark per-subject medians, which is the right
    summary statistic for a heavy-tailed distribution. S1's median sits at
    ≈0.65 (consistent with the table value), the others near 0.95.
  - This panel does precisely what R2 demanded: it stops the reader from
    interpreting per-subject mean r as a uniform-quality summary statistic.
    The S1 → bimodal → harmonic-lock story is now visible from the figure
    and not just from prose.
- Shape metric beyond Pearson r: RMS-ratio column in Table I (0.95–1.01,
  cohort mean 0.98 [0.95, 1.00]). ✓.
- Paired Wilcoxon p=0.44 + rank-biserial −0.47, framed as non-inferiority.
  ✓. The five differences $\{-0.34, +0.02, -0.02, -0.01, -0.02\}$ are now
  reported explicitly in §IV.B; one can see by eye that S1 dominates and
  the remaining four are within ±0.02.

### 2.2 Null-distribution sanity check

- Three nulls in §IV.D and Fig. 4(c): pure-sin r=0.97 ± 0.03, shuffled-input
  r=0.03 ± 0.27, cross-subject r=−0.10 ± 0.19. ✓.
- Pure-sin null is in the abstract on the same sentence as the shape
  similarity claim. ✓.
- §IV.D verbatim: *"The deliberately-strong pure-sinusoid null at r = 0.97
  is **higher than IF's r\* = 0.85**, which means: viewed solely through
  Pearson r on shape, the proposed controller's match to Samsung is not by
  itself strong evidence of the proposed algorithm's specific contribution…
  The load-bearing claim is therefore about how that fundamental and phase
  are obtained from motor velocity only, and about sign invariance, not
  about unique shape."* — This is the central R1 concern and it remains
  fully addressed.

### 2.3 Magnitude vs shape

- RMS ratio in Table I; peak ratio ≈1.00 by amplitude-matching design.
  ✓.

### 2.4 Samsung-port faithfulness

- Parameter table for Samsung: Δt=225 ms, κ=8 Nm, α=0.1, with the 25-ms grid
  rounding from Lim 2019's 250 ms explained in §II.B. ✓.
- Consolidated IMU-free hparam table (Tab. tab:hparam) with 17 rows now in
  body (§II.C Step 4). ✓ — this addresses R1's standing S4 ask and
  rubric §2.4 in one go.
- Cross-validation overlay against Lim 2019 RAL Fig. 3 is still flagged in
  the supplementary block as RAL-only / future. For the 8-page conference
  bar this is acceptable; for the eventual RAL camera-ready it remains
  flagged. Not a blocker at this review round.
- Algorithm 1 (peak-adaptive ZC) added (§II.C, label `alg:zc`). ✓ — this
  was an R2 cross-cut ask; the inner-loop state machine is now formalised
  with the activation floor + watchdog tagged M1/M2 to tie back to §V.C
  failure modes. The init-line `t_last ← t_0` (advisor catch in the v0.3
  summary) is present.

**§2 verdict R3**: **Pass**. The R2 Borderline status came entirely from
"verify Fig. 4(b) renders" and "Samsung-port faithfulness overlay deferred
to RAL." The former is now verified; the latter is acceptable at the
8-page bar and remains an explicit RAL-supplementary item.

---

## §3 — Closed-Loop Bias (Pass)

This is where the defender did the most interesting work in R3. The R2
review flagged that my own algebraic estimate of the swing-pendulum bound
(τ·T\_swing²/(2I) at τ=15 Nm, T=0.4 s, I=0.25 kg·m²) gave ~135 ms, which
was bigger than the "50–80 ms residual band" claim in v0.2. I left it as a
**verify-in-response-letter** item: either the bound shrinks via the 2/π
sinusoidal factor, or the paper needs to honestly say the bound is
comparable to the empirical band.

The defender chose option (b) and went further: they retracted the "50–80
ms" empirical band itself, recomputed the empirical median on the clean
subjects as +30 ms (S3/S4/S5: {+40, +10, +30}), and rewrote §II.G to
explicitly state:

> *"the back-of-envelope quarter-cycle impulse τ·T\_swing²/(2I) is large
> enough that we do not claim it is small relative to the empirical lag
> band, and the rigorous bound cannot be re-derived in a conference-length
> paper without elision. We therefore adopt as a working estimate that a
> comparable closed-loop perturbation magnitude is consistent with the
> invariant-hip-moment result of [Lewis 2011] under similar assist
> fractions, and defer the rigorous swing-pendulum bound and the
> on-hardware closed-loop verification to future work."*

Three things to note here:

1. **The retraction is explicit, not silent.** The v0.3 prose names the
   earlier claim ("the 50 ms–80 ms range stated in earlier drafts" in
   §IV.B) and replaces it with the +30 ms median on clean subjects. This
   is exactly the right level of intellectual honesty — better than
   amending the number in silence.

2. **The Lewis 2011 anchor is the right substitution.** Lewis &
   Ferris 2011 is a published empirical result that hip-moment patterns
   under assistance are invariant to assistance at modest assist fractions.
   Combined with the Winter ≈140 Nm reference and the 5%–10% assist ratio,
   this gives an empirical (not theoretical) bound on closed-loop
   perturbation, which is what the rubric §3 actually asked for. The
   theoretical swing-pendulum bound was the original aspiration; the
   empirical-invariance-at-similar-assist-fractions cite is a reasonable
   substitute and is published-source-checkable.

3. **The deferred-to-future framing is rubric-acceptable.** Rubric §3.1
   asks for "an argument — preferably with a simple leg-pendulum-with-
   feedback simulation — that the velocity phase relative to gait cycle is
   approximately invariant to which controller is applying assistive
   torque." The paper now gestures at the impulse integral, names its
   magnitude problem, and falls back on Lewis 2011's empirical invariance.
   This is not as strong as a full pendulum-sim bound, but it is honest
   about what is and isn't established. Rubric §3.1 says "the paper needs
   an argument — preferably with a simple leg-pendulum-with-feedback
   simulation, … or the Lim 2019 TRO swing-pendulum template" — the v0.3
   text cites both Lewis 2011 and Lim 2019 TRO and explicitly defers the
   simulation. This is the borderline-Pass disposition.

§3.2 (empirical proxy): §II.G + §V.A still state honestly that "the
recordings do not contain a low-assist segment suitable for empirical
bias estimation; this is a limitation of using DNN-controlled trials." ✓.

§3.3 (plain-English implication chain): §V.B states *"Cross-validation is
offline and open-loop. Closed-loop hardware behaviour is bounded only by
Winter's reference moment together with the invariant-hip-moment result
of Lewis 2011; the rigorous swing-pendulum derivation is deferred to a
future on-hardware study."* The implication chain is stated; the bridge
assumption is named (similar-assist-fractions invariance); the deferral
is explicit. ✓.

**§3 verdict R3**: **Pass**. The R2 Borderline was conditional on
"verify the algebra"; the defender verified the algebra, found it did
not support the original claim, and reported that honestly. This is the
correct methodological move.

---

## §4 — Pathological Match (Pass)

No change from R2. The pure-sin null framing is in the abstract; §IV.D
states "r\* < pure-sin null"; the load-bearing claim pivot to
sign-invariance + how phase is recovered is intact; §V.C "Failure modes
by construction" retains all four/five modes including the M4 harmonic-
lock and M5 sustained-deceleration modes.

The new lag-retraction in §IV.B is consistent with §4: it does not
overclaim shape match, and the retracted "50–80 ms" wording is gone.

✓.

---

## §5 — Prior Sensor-Minimal Work (Pass)

Table II row for OAIC-GC: ✓. Samsung family in §IV.G prose now extended
with lim2025ultralightweight ("continued to evolve as recently as 2025").
Soft-exosuit hip controllers \cite{tricomi2024soft} also cited as a
different sensing modality with a similar bilateral-hip phase requirement.
Adaptive-oscillator antecedents (ronsse 2011, seo 2015, yan 2016, sugar
2016 HeSA) cited. No "first sensor-minimal" overclaim. ✓.

---

## RAL-Additions Section — R3 Status

### A1. Headline number consistency abstract ↔ table ↔ discussion. ✓

Hip-view 0.91 vs 0.98 in abstract; r\* = 0.85 cohort in §IV.D; per-subject
r\* values in Table I. No rounding drift.

### A2. PPR metric verbal gloss. Partial

§II.C Step 4 still describes PPR via the formula. The R2 ask was a one-
sentence gloss after Eq. 6 along the lines of "PPR ∈ [0, 1]; PPR = 1
corresponds to all-positive-power delivery, PPR = 0.5 to symmetric / no-
net-assist." This was not added to v0.3. It is a one-sentence ask and not
blocking; I'll mention it once more as a "nice-to-have at camera-ready."

### A3. N=5 explanation. ✓

§III.A states the planned-sixth-subject reason and "No subject was
excluded post-hoc on any quality criterion." ✓.

### A4. Bootstrap procedure. ✓

§III.C "95% BCa bootstrap CI (10 000 resamples) [efron1979bootstrap]". ✓.

### A5. Sign-invariance framing. ✓

§V.A "Samsung DOFC is platform-tuned, not defeated…" ✓.

### A6. Hero figure caption. ✓

Fig. 1 caption inlines PPR\_motor\_Sam=0.02, PPR\_motor\_IF=0.97,
r\*=+0.97 at −590 ms. ✓.

### A7. Patient-population caveat. ✓

Abstract: "or transfer to clinical / impaired-gait populations." ✓.

### A8. Lock-time outlier honesty (R2). ✓

§IV.F sentence on S5's 37.35 s = activation-gate effect, not estimator
failure. ✓.

### A9. Pi/conference-length deferral pattern (R2). ✓ (improved)

The deferred swing-pendulum bound is no longer "deferred to the response
letter"; it is honestly retracted in the body with the empirical-anchor
substitution. This is stronger than the R2 deferral pattern. ✓.

### A10. Ablation result (R2). ✓

Table V: PPR-off 0.42, HYST-off +0.02, both-off 0.07. PPR is load-bearing,
hysteresis is honestly admitted as not stressed by this DNN-driven
recording. ✓.

### A11. PPR-vs-phi-off landscape (R2). ✓

Fig. 8 + §IV.J. ✓.

### A12. NEW for R3 — Algorithm box.

Algorithm 1 in §II.C Step 1 (`alg:zc`). This was on the R1/R2
cross-cut TODO list; it is now in the body with state-machine primitives,
period gate, watchdog. The activation floor (M1) and watchdog (M2) tags
back to §V.C failure modes is a nice touch. The advisor-flagged
`t_last ← t_0` init line is present. ✓.

### A13. NEW for R3 — Consolidated hyperparameter table.

`tab:hparam` (17 rows) in §II.C Step 4 with the rate-dependent vs
rate-invariant note in the caption. ✓ — this addresses R1 standing
concern S4 and §2.4 reproducibility in one place.

### A14. NEW for R3 — Symbolic LPF phase-delay formula.

Eq. `eq:phase_delay` in §II.C Step 1:
$\tau_\phi(\omega) = -\frac{1}{\omega}\arctan\!\frac{\alpha\sin(\omega T_s)}{1-(1-\alpha)\cos(\omega T_s)}$,
evaluating to ~82 ms at $f_g=0.89$ Hz. The samples-vs-ms confusion in
earlier drafts is explicitly retracted. ✓.

### A15. NEW for R3 — Differential lag budget.

§II.F recast as differential (IF − Samsung); LPF cancels; analytical
−56 ms (IF leads); empirical +30 ms on clean subjects (IF trails);
86 ms reconciliation gap attributed to ZC-detector latency +
PPR-objective shift. ✓ — this is the right framing because both
pipelines share the same first-order LPF on different signals and the
phase delay at f\_g is identical on both sides.

### A16. NEW for R3 — Fig. 3(b) caption qualifier.

Fig. 3 caption: *"Panel (b) (legacy lag-budget bar chart) is to be
regenerated for the RAL submission to show the differential budget of
Eq. eq:lag_budget; the figure on disk still depicts the absolute budget
of v0.2 and is not the load-bearing claim — the quantitative
reconciliation is in the prose of §II.F."* This is a transparency
disclosure rather than a content fix; it is acceptable at the ICRA
8-page build because the load-bearing reconciliation is in §II.F prose.
**Recommend regenerating Fig. 3(b) for camera-ready** so the figure
matches the prose; not a blocker at this review.

### A17. NEW for R3 — S3 BA per-subject footnote.

§IV.G now includes the S3-specific BA note (RMS 0.028 Hz, LoA ±0.057 Hz,
median 30 ms) and qualifies the cohort "quantisation-limited" claim to
exclude S3. ✓ — addresses R2 §4.2 honestly.

### A18. NEW for R3 — Citation completeness audit.

V0.3 summary reports 25/25 bib entries cited (up from 11/25 in v0.2).
The new cites distribute across §I intro (biomechanics-shaping lineage:
ding 2018, ding 2016, quinlivan 2017, kim 2019, walsh exosuit; soft hip
continuations: tricomi 2024, lim 2025), §II.A gear ratio (yu 2020), §II.C
adaptive-oscillator lineage (sugar 2016 HeSA), §II.G closed-loop (Lewis
2011), §V.A discussion (donelan 2002 step-to-step), §V.D limitations
(qian 2024 terrain, schache 2002 trunk-thigh). This is the R1 standing
S2 concern, now fully closed.

---

## Remaining Camera-Ready Items (none blocking)

1. **(A2, minor)** One-sentence verbal gloss of PPR's [0, 1] range
   after Eq. 6. Carried over from R2; one sentence, nice-to-have.
2. **(A16, minor)** Regenerate Fig. 3(b) to depict the differential lag
   budget (Eq. `eq:lag_budget`) rather than the v0.2 absolute budget.
   The prose is the load-bearing reconciliation; the figure should
   match it at camera-ready.
3. **(§2.4, RAL only)** Produce the Samsung-port faithfulness overlay
   against Lim 2019 RAL Fig. 3 in RAL supplementary. Still flagged.
4. **(general)** Confirm code release URL / commit hash in camera-ready.

None of these block acceptance.

---

## One-Line Summary For The Editor

Both R2 minor blockers closed: Fig. 4(b) renders the per-cycle correlation
distribution (S1's bimodal cycle distribution is visible from the figure,
not just from prose), and the swing-pendulum bound has been honestly
retracted in §II.G and replaced with a Lewis 2011 empirical-invariance
anchor + a cite-and-defer to future on-hardware work — exactly the
disposition I asked for when the R2 algebra check showed the original
sub-50-ms claim was unsupported. Central R1 concern (pure-sin null
framing, abstract leads with hip-view PPR + r=0.97 null on the same
sentence) intact. The §IV.B retraction of "50–80 ms" → "+30 ms median on
clean subjects" tightens the lag claim to actual data. Algorithm 1 box,
consolidated hparam table, symbolic LPF phase-delay formula, and the
differential phase budget recast all close R1 / R2 cross-cut asks.
**Accept.**
