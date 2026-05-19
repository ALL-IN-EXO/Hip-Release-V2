# RAL Reviewer #3 — Round 2 Review

**Manuscript**: An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase
Lock with Online Positive-Power-Ratio Phase Tuning (v0.2)
**Reviewer**: RAL Reviewer #3 (methodology critic)
**Round**: 2
**Recommendation**: **Minor revision** — the central R1 issues are resolved; the
remaining items are tightenings, not structural objections. With (a) the
Samsung-port faithfulness overlay and (b) the per-cycle distribution figure
actually rendered, this is ready for acceptance.

---

## Executive Summary For The Editor

The authors did the hard work between R1 and R2. The four items I flagged as
load-bearing in R1 have been addressed:

1. **Abstract reframing.** The headline is now the hip-view PPR (0.91 vs 0.98)
   with the paired Wilcoxon p=0.44 non-inferiority framing; the pure-sinusoid
   null at r=0.97 is surfaced in the abstract itself, on the same sentence as
   the shape-similarity claim; the motor-view PPR (0.93 vs 0.77) is now
   explicitly labeled "circular by construction" and demoted to an internal
   consistency check rather than a comparison number. This is exactly the
   reframe R1 demanded. The casual reader can no longer pull the wrong
   number out of the abstract.
2. **Closed-loop bias bound.** §II.G ("Closed-loop bias caveat") now anchors
   to Winter's normative ~140 Nm peak hip-extension moment at 1.25 m/s, names
   the 5%–10% assist ratio, and gestures at the swing-pendulum impulse
   integral. The numeric bound is gestured to rather than fully derived in
   the conference-length paper, with the explicit promise that the full
   derivation lives in the response letter — that is acceptable at an 8-page
   bar so long as the response letter actually contains it (verify).
3. **Pure-sinusoid null treatment.** §IV.D ("Null-distribution comparison")
   now writes the headline sentence I demanded in R1 in plain English:
   *"The deliberately-strong pure-sinusoid null at r = 0.97 is **higher than
   IF's r\* = 0.85**."* The interpretive sentence that follows correctly
   pivots the load-bearing claim onto sign-invariance and how the phase is
   obtained from motor velocity, not unique shape. Good.
4. **Sensor-minimal prior art.** Table II row for OAIC-GC is present, and
   §V's positioning paragraph (now embedded in §IV.K) articulates the
   "motor velocity vs joint position; sinusoidal vs impedance shaping; PPR
   auto-tune vs none" delta. The "first sensor-minimal" overclaim is absent.

The paper is now in the state I described in R1 as "the right experimental
design honestly scoped, with the abstract reflecting the data." The
remaining items are smaller — and most are about supplementary deliverables
or one-sentence clarifications — not about the central methodology argument.

---

## Section-by-Section Scoring (per rubric §1–§5)

| Section | R1 | R2 | One-line |
|---|---|---|---|
| §1 Claim scoping | Pass | **Pass** | Abstract surfaces the pure-sin null and reframes PPR as headline. §II.A C1–C3 + Not-claimed list updated. No result-section sentence overreaches. |
| §2 Correlation rigor | Borderline → Reject-leaning | **Borderline → Pass-leaning** | Paired Wilcoxon p=0.44 + rank-biserial added; RMS-ratio column added to Table I; per-cycle distributions promised in Fig. 4(b) but I cannot verify the rendered figure from the .tex alone; Samsung-port faithfulness deferred to RAL-supplementary. |
| §3 Closed-loop bias | Borderline | **Borderline → Pass-leaning** | Winter anchor present (140 Nm @ 1.25 m/s); swing-pendulum bound gestured but full derivation moved to response letter; low-assist segment honestly noted as unavailable in this dataset. |
| §4 Pathological match | Borderline (central issue) | **Pass** | r=0.97 pure-sin null in the abstract; §IV.D explicitly writes "r\* < pure-sin null"; load-bearing claim pivoted to sign-invariance + how the phase is recovered. The R1 mis-framing is gone. |
| §5 Prior sensor-minimal work | Pass | **Pass** | OAIC-GC in Table II; differentiation-removes-absolute-angle delta articulated. |

Per rubric §7 (Verdict Mapping): zero hard Rejects, all §1 triggers absent,
§2/3 still have "minor revision" items but no Reject triggers. **Minor
revision.**

---

## §1 — Claim Scoping (Pass)

The R1 nit about motor-view vs hip-view PPR is fully addressed. The abstract
now states *both* views with the motor-view circular-by-construction caveat,
and presents the hip-view (0.91 vs 0.98) as the rubric-relevant headline.
The "Not claimed" list at the end of the abstract is one-to-one with §II.A
and §V.B. I went looking for the Reject triggers and there are none.

Minor remaining items, none blocking:

- **N=5 explanation.** §III.A now states *"a planned sixth subject was not
  recorded due to scheduling / consent constraints. No subject was excluded
  post-hoc on any quality criterion."* This is exactly the disclosure I
  asked for in R1.A3. Good.
- **"IMU-free is not sensor-free" paragraph in §I.** This is a strong
  defensive addition. It pre-empts the natural reviewer reaction that
  motor velocity *is* sensing, and articulates the actual delta (no
  body-worn sensor, no per-session mounting calibration of a body-worn
  sensor). Keep.

---

## §2 — Correlation Rigor (Borderline → Pass-leaning)

### 2.1 Statistical reporting

- Per-subject r in Table I: ✓ (carried over from R1).
- 95% bootstrap BCa CI: ✓; §III.C now specifies BCa explicitly (addresses
  R1.A4 about percentile vs BCa at N=5).
- Per-cycle r distribution: §IV.D references Fig. 4(b) as
  "violin/strip from per_cycle_corr.json" with S1's bimodal cycle
  distribution called out. **I have not rendered the figure but the
  per_cycle_corr.json artifact exists in the repo** (verified) and the
  manuscript commits to displaying it. **If the figure is not present in
  the final PDF, this reverts to Borderline.** Authors must verify Fig.
  4(b) actually exists in the compiled output.
- Shape metric beyond Pearson r: RMS ratio column is now in Table I (range
  0.95–1.01 across subjects, cohort mean 0.98 [0.95, 1.00]); peak ratio is
  noted as ≈1.00 by amplitude-matching design and not shown. This is
  honest and the magnitude-vs-shape decomposition is now sufficient.
- Paired Wilcoxon p=0.44 with rank-biserial −0.47, framed as
  non-inferiority. ✓. The exact enumeration at N=5 (5!=120 permutations)
  is correctly cited as the right test for this sample size. Good.

### 2.2 Null-distribution sanity check

- Three nulls reported with cohort means and σ: pure-sin r=0.97 ± 0.03,
  shuffled-input r=0.03 ± 0.27, cross-subject r=−0.10 ± 0.19. ✓.
- The pure-sin null is now **in the abstract**, on the same sentence as
  the shape-similarity statement. This is the R1.4 ask and it is
  resolved.

### 2.3 Magnitude vs shape

- RMS ratio added to Table I and discussed in §IV.A. ✓.
- The amplitude A is noted as "matched to Samsung peak per subject" in
  the §III.B metrics text and the table caption; the IMU-free A is
  therefore implicitly per-subject. I would prefer an explicit "A_S1 =
  …Nm, A_S2 = …Nm" column or in-line list in Table I caption, but the
  current text is sufficient for reproducibility because Samsung peak
  per subject is reported.

### 2.4 Samsung-port faithfulness

- Parameter table for Samsung (Δt=225 ms, κ=8 Nm, α=0.1) present
  in §II.B; the explanation of the 25-ms grid rounding from Lim 2019's
  250 ms is new and welcome. ✓.
- IMU-free hyperparameters table: ✓.
- **Cross-validation of Samsung port against Lim 2019 RAL Fig 3 is
  promised as RAL-only supplementary** (commented-out block at
  bottom of main.tex). For the ICRA 8-page version this is acceptable
  — the parameter values are transparent enough that a careful reader
  can reproduce. For the RAL submission this supplementary overlay
  must actually be produced. **Flag for round 3 if the RAL version is
  the target.**
- Code release: still "to be released upon publication." Acceptable
  with the proviso that the camera-ready cite the exact commit/DOI.

**§2 verdict R2**: 2.1 ✓ (modulo verifying Fig. 4(b) renders), 2.2 ✓
(R1 mis-framing fully addressed), 2.3 ✓ (RMS-ratio column resolves the
gap), 2.4 acceptable for ICRA / flag for RAL. **Pass-leaning Borderline**.
Conditional on Fig. 4(b) actually existing, this is clear Pass.

---

## §3 — Closed-Loop Bias (Borderline → Pass-leaning)

### 3.1 Forward identifiability

§II.G now reads:

> "take Winter's reference hip-extension moment of ~140 Nm peak at 1.25 m/s
> [winter2009biomechanics]; our commanded assist at the tested A=8 Nm
> amplitude is 5%–10% of that, modulated in phase. On a swing-leg pendulum
> model (I ≈ 0.25 kg·m², swing duration ≈ 0.4 s), a sinusoidal 15 Nm
> disturbance applied during the swing quarter-cycle perturbs the
> swing-leg phase by an integrated impulse τ·T_swing²/(2I) · 1/(2π) rad,
> which converts to a sub-cycle timing shift that is small relative to
> the empirical 50–80 ms residual band — the rigorous bound follows the
> Lim 2019 TRO swing-pendulum template … restate the numerical bound in
> the response letter rather than re-deriving it in this conference-length
> paper."

This is the Winter anchor I demanded, and the impulse-integral formula is
written out, and the conclusion ("sub-cycle timing shift small relative
to the 50–80 ms empirical band") is stated. The full numeric bound is
deferred to the response letter — this is acceptable for the 8-page paper
**IF** the response letter actually contains the closed-form bound
(τ·T_swing²/(2I)·1/(2π) ≈ 15·0.16/(0.5)/6.28 ≈ 0.76 rad ≈ 12% of cycle ≈
135 ms at the f=0.89 Hz cycle period). That number is *bigger* than the
50–80 ms residual band the paper claims to be small relative to, so the
algebra needs to be checked. Either:

  (a) the numeric bound is smaller than I'm computing (the 15 Nm is
      sinusoidal and not held constant over T_swing, so the effective
      impulse is reduced by a factor of 2/π ≈ 0.64), or
  (b) the paper's "small relative to 50–80 ms" claim is too tight and
      the actual bound is on the order of 50–100 ms.

I am asking the authors to *verify the algebra in the response letter*.
If (b) is true, the paper should say so honestly: "the swing-pendulum bound
on closed-loop phase perturbation is comparable to the empirical residual
lag, which means the open-loop result can be relied upon for shape and
PPR but not for absolute lag." That is still publishable — it just needs
to be stated correctly.

### 3.2 Empirical proxy

§II.G now states *"The recordings do not contain a low-assist segment
suitable for empirical bias estimation; this is a limitation of using
DNN-controlled trials and is acknowledged in §V.B."* This is the R1
ask. ✓.

### 3.3 Plain-English implication chain

The closed-loop caveat in §II.G + §V.A states the implication chain ("IF
the motor velocity under our deployed system is sufficiently similar to
that under DNN assistance, THEN IMU-Free would produce a torque…"). ✓.

**§3 verdict R2**: Pass-leaning Borderline. The Winter anchor is present
and the algebra is written; the only remaining ask is **verify the
numerical bound in the response letter**. If the algebra confirms the
sub-50-ms claim, this is clear Pass. If it shows a 50–150 ms bound, the
paper needs one honest sentence acknowledging that.

---

## §4 — Pathological Match (Pass)

This was the R1 central issue. It is **resolved**.

### 4.1 Phase-only coupling

The abstract now reads:

> "A pure-sinusoid null at the gait fundamental scores r = 0.97 [0.95, 0.99]
> vs Samsung on shape similarity, so the load-bearing claim of this paper
> is *not* that motor velocity uniquely reproduces Samsung's torque shape
> (both are approximately sinusoidal at the fundamental); the load-bearing
> claim is that motor velocity alone is sufficient to phase-lock to the
> gait fundamental and that the PPR objective makes the phase choice
> *sign-invariant*."

This is precisely the reframing R1 demanded (items 1–3). The pure-sin
null is on the same sentence as the shape claim; the load-bearing claim
is now PPR + sign-invariance, not r\*; the casual abstract-reader cannot
extract "IMU-Free achieves Samsung-equivalent shape" without also reading
that a null sinusoid does the same.

§IV.D now writes: *"The deliberately-strong pure-sinusoid null at
r = 0.97 is **higher than IF's r\* = 0.85**, which means: viewed solely
through Pearson r on shape, the proposed controller's match to Samsung
is not by itself strong evidence of the proposed algorithm's specific
contribution …"* This is the verbatim "r\* < pure-sin null" sentence I
asked for in R1.

### 4.2 Failure modes on transitions

§III.A now states the 300 s / last-30 s window explicitly and notes that
"acceleration and deceleration transitions at recording start/end are
excluded." ✓ (R1 item 8).

### 4.3 Failure modes by construction

§V.C ("Failure modes by construction") retains the three zero-torque
fallback conditions plus S1's 2f_g harmonic lock; the sustained-
deceleration mode (M-fifth) is now explicitly added. ✓.

### Specific data observations from R1

- S2 dagger annotation in Table I caption: ✓ (footnote: "S2: r\* = 0.97
  obtained at Δt\* = −590 ms ≈ −T_g/2; this is a sign flip recovered by
  PPR, not a small-Δt shape match.")
- Median alongside mean: §III.C now says "we report per-subject values
  plus the cohort mean and median with a 95% BCa bootstrap CI." Table I
  shows mean + 95% CI for the cohort row but does not list a separate
  median row. This is a one-row addition; do it.

**§4 verdict R2**: **Pass**. The R1 central issue is closed.

---

## §5 — Prior Sensor-Minimal Work (Pass)

Table II row for OAIC-GC: ✓. The "differentiation removes the need for
absolute-angle calibration" framing is implicitly in the new §I.B
"Wedge against Lim 2019 RAL" paragraph and in §V.A's "Samsung DOFC is
platform-tuned, not defeated" pivot. The R1 nit (one sentence
articulating the practical delta) is essentially covered. ✓.

---

## RAL-Additions Section

### A1. Headline number consistency abstract ↔ table ↔ discussion

R1 flagged a 0.86 vs 0.85 rounding inconsistency. v0.2 abstract reports
the hip-view PPR (0.91/0.98) as the headline and r\* = 0.85 only in
§IV.D — the rounding consistency issue is moot under the new framing.
✓.

### A2. PPR metric verbal gloss

§II.D (post Eq. 6) now reads "PPR captures positive-fraction of
mechanical work" implicitly via the formula but does not write the
verbal definition I asked for in R1 ("PPR=1 ⇒ all positive power,
PPR=0.5 ⇒ symmetric / no net assist"). **Minor addition for R3**:
insert one sentence after Eq. 6 along the lines of: *"PPR ∈ [0, 1];
PPR = 1 corresponds to all-positive-power delivery, PPR = 0.5 to
symmetric / no-net-assist, and the ε guard handles
denominator-zero windows (which then trigger the activation floor)."*

### A3. N=5 vs N=6

§III.A now explicitly states the planned-sixth-subject drop reason and
"No subject was excluded post-hoc on any quality criterion." ✓.

### A4. Bootstrap procedure documentation

§III.C now says "95% BCa bootstrap CI (10 000 resamples)" — the BCa
specification addresses the R1 ask. ✓.

### A5. Sign-invariance framing

The R1 ask was to soften "defeats the angle-based baseline" to "does
not require an explicit per-subject sign-calibration step." §V.A
(Discussion) now reads:

> "*Samsung DOFC is platform-tuned, not defeated*: Δt would be re-tuned
> per platform in deployment. The PPR auto-tuner removes the explicit
> per-platform calibration step."

This is the exact reframing I asked for. Excellent. ✓.

### A6. Hero figure caption

Fig. 1 (b) caption now reads "PPR\_motor\_Sam = 0.02 … PPR\_motor\_IF =
0.97 … r\* = +0.97 at −590 ms half-cycle lag." The PPR numbers are
inline in the caption as requested. ✓.

### A7. Patient-population caveat in abstract

R1 asked that the abstract's "Not claimed" list reflect §V.B's
patient-population caveat. The v0.2 abstract now explicitly says "or
transfer to clinical / impaired-gait populations." ✓.

### A8. NEW for R2 — Lock-time outlier honesty

§IV.F now contains the sentence *"S5's 37.35 s value reflects a slow
amplitude buildup at the start of the analysed window during which the
activation gate keeps output at zero; the lock event is emitted
correctly, but is delayed by the amplitude-floor gate, not by an
estimator failure."* This is the right level of honesty about the
outlier and pre-empts the natural reviewer reaction. Good.

### A9. NEW for R2 — Pi/conference-length deferral pattern

The paper now uses a "we defer the rigorous bound to the response
letter" deferral pattern in §II.G. This is acceptable for an 8-page
conference paper provided the response letter contains the deferred
content. **Flag for the editor**: please verify the response letter
actually carries the deferred swing-pendulum algebra. If it does not,
the paper does not meet rubric §3.

### A10. NEW for R2 — Ablation result is genuinely informative

The new Table V (ablation) shows PPR-off collapses cohort PPR from 0.91
to 0.42 and HYST-off changes it by less than 0.02. The HYST-off result
is *unexpected* and the manuscript honestly admits the recording
doesn't stress the low-SNR regime where hysteresis would matter. This
honesty is exactly the right disposition — better than the paper that
finds every ablation hurts.

### A11. NEW for R2 — Two-stage grid motivation in §IV.J

The PPR-vs-phi-off landscape figure (Fig. 8) is a strong addition. The
observation that S2's argmax sits 30° from S4's (not 180° as I would
have guessed from a pure sign-flip) is interesting and motivates the
cold-start full-circle sweep concretely. This is a publishable
empirical finding on its own.

---

## Required Items For The Authors' Round 3 Response

Numbered, with rubric anchor; all are tightenings, not structural objections:

1. **(§2.1, blocking)** Verify Fig. 4(b) renders the per-cycle |r\*|
   violin/strip plot in the final PDF. If the figure file is not in
   experiments/figures/, this reverts §2 to Borderline.
2. **(§3.1, blocking)** Verify the swing-pendulum bound algebra in the
   response letter. Either the bound is sub-50 ms (current claim) or
   it is 50–150 ms (which is still publishable with one honest
   sentence). Do not let the deferred algebra silently contradict the
   "small relative to 50–80 ms" claim in §II.G.
3. **(§2.3, minor)** Add the per-subject IMU-free amplitude A as a
   one-line note in Table I caption (the Samsung peak per subject is
   already there).
4. **(A2, minor)** One sentence after Eq. 6 verbally glossing PPR's
   [0, 1] range and what 0.5 / 1.0 mean.
5. **(R1.A1 followup, minor)** Add a median row alongside the mean row
   in Table I cohort statistics (the §III.C text claims median is
   reported but the table shows only mean).
6. **(§2.4, future / RAL only)** For the RAL version: produce the
   Samsung-port faithfulness overlay against Lim 2019 RAL Fig. 3 in
   supplementary. Not required for the ICRA 8-page build.
7. **(general)** Confirm the code release URL / commit hash in the
   camera-ready.

---

## One-Line Summary For The Editor

The four R1 central issues are resolved: the abstract leads with the
hip-view PPR (0.91 vs 0.98) and surfaces the r=0.97 pure-sinusoid null on
the same sentence; the paired Wilcoxon p=0.44 reframes the comparison as
non-inferiority; the closed-loop bias bound is anchored to Winter's
~140 Nm with the swing-pendulum impulse algebra in §II.G (numeric verification
deferred to the response letter); the pure-sinusoid null treatment in §IV.D
explicitly writes "r\* < pure-sin null" and pivots the load-bearing claim
to sign-invariance + how the phase is recovered from motor velocity.
**Minor revision**, no new hardware required; verify Fig. 4(b) renders and
the response letter carries the swing-pendulum algebra and this is ready
for accept.
