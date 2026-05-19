# RAL Reviewer #3 — Round 1 Review

**Manuscript**: An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock
and Positive-Power-Ratio Auto-Tuning
**Reviewer**: RAL Reviewer #3 (methodology critic)
**Round**: 1
**Recommendation**: **Major revision** — fixable without new hardware data, but the
pure-sinusoid null at r=0.97 and several methodology gaps must be addressed before
the paper is at RAL rigor.

---

## Executive Summary For The Editor

The paper makes a defensible 8-page contribution in principle: an offline algorithm
cross-validation on shared input data, with claims scoped to that design. The
authors deserve credit for being unusually open about the experimental design —
the "Scope of claims" subsection is explicit, the closed-loop caveat is named,
the pure-sinusoid null is reported and not buried. This is materially better than
the median RAL submission in my pile.

However, the paper is **not yet** at the rigor bar I demand for this design,
because the central evidentiary number — the post-lag-aligned IMU-Free vs
Samsung correlation, r* = 0.86 [0.60, 0.98] across N=5 — is **below** the
pure-sinusoid null on the same data (r = 0.97 [0.95, 0.99]). The paper
acknowledges this in §V.D but then re-scopes the claim ("the claim is the
*phase from motor velocity*, not the shape match"). That re-scoping is honest
but it leaves the headline shape-match number in the abstract doing rhetorical
work that the data does not support. Either the abstract needs to be rewritten
to lead with the PPR result (where the IMU-Free vs Samsung comparison is more
defensible), or the shape-match number needs an asterisk pointing to §V.D in
the abstract itself. Right now the casual reader will pull r* = 0.86 out of the
abstract as a positive result and miss that the null does ≥10 percentage points
better.

Several other items are fixable without new data and are detailed below.

---

## Section-by-Section Scoring (per rubric §1–§5)

| Section | Score | One-line |
|---|---|---|
| §1 Claim scoping | **Pass** | Explicit Claimed/Not-claimed lists in abstract + §II.A. Result-section wording is consistent. |
| §2 Correlation rigor | **Borderline → Reject-leaning** | Per-subject + bootstrap CIs present, but per-cycle distributions not actually shown, magnitude-vs-shape decomposition absent, Samsung-port faithfulness not validated against a published trace. |
| §3 Closed-loop bias | **Borderline** | §II.E states 3.3 verbatim. 3.1 (forward identifiability) hand-waved via a single-sentence magnitude assumption — no pendulum sim, no analytical bound. 3.2 (low-assist proxy) not attempted, not noted as not-possible. |
| §4 Pathological match | **Borderline** | The pure-sinusoid null at 0.97 IS the issue I flagged. It is reported, which is correct. It is then re-framed in a way that defends the paper without admitting how much it weakens the shape-match claim. Specific edits required below. |
| §5 Prior sensor-minimal work | **Pass** | Janna 2024 OAIC-GC cited in §IV.E and Table II, delta articulated (motor velocity vs joint position; sinusoidal vs impedance shaping). No "first sensor-minimal" overclaim. |

Per the rubric verdict mapping (§7): two Borderlines and one Borderline-leaning-
Reject in §2, but no hard Reject triggers in §1 or §3 ⇒ **Major revision**.

---

## §1 — Claim Scoping (Pass)

I went looking for the Reject triggers and did not find them. The abstract
contains the "We *do not* test the controller on hardware" sentence in line 41–42.
§II.A "Scope of claims" lists C1–C3 and the "Not claimed" set explicitly. Wording
in §IV (Results) and §V (Discussion) stays consistent — no result-section
sentence sneaks in a "Samsung-equivalent" claim without the offline/open-loop
qualifier.

Minor issues that I want fixed but are not Reject triggers:

- **Abstract reports N=5 (line 44) but earlier draft material may say N=6** —
  cross-check entire manuscript for the subject count. The cross_subject_v2.csv
  has 5 rows (S1–S5), so N=5 is correct; ensure consistency everywhere.
- **Abstract reports "comparable PPR to Samsung port"** — the cohort means are
  0.93 vs 0.77 (motor view) and 0.91 vs 0.98 (hip view). The motor-view
  comparison is favorable to IMU-Free *because S2's Samsung-port PPR collapses
  to 0.02 under the sign inversion* (one subject pulls the Samsung mean from
  ~0.94 to 0.77). The hip-view comparison, which corrects for the sign issue,
  is 0.91 vs 0.98 — slightly *unfavorable* to IMU-Free. The abstract should
  state both views and not let the motor-view number stand alone.

---

## §2 — Validation Rigor on the Correlation Metric (Borderline → Reject-leaning)

### 2.1 Statistical reporting

- ✓ Per-subject r reported in Table I.
- ✓ 95% bootstrap CIs reported (10 000 resamples per §III.C).
- ✗ **Per-cycle r distribution within each subject is claimed in §III.C but
  not actually shown in Results.** The data file `per_cycle_corr.json` exists
  in the repo but the manuscript shows no boxplot/violin. Either drop the
  claim or show the figure. This matters: if S4's r=0.99 is the average of
  cycles ranging from 0.6 to 1.0, that is a very different story than 200
  consecutive cycles at 0.99. Required for revision.
- ✗ **Shape metric beyond Pearson r is missing.** No NRMSE of amplitude-
  normalized waveform, no RMSE in Nm, no peak-to-peak lag. The Δt* column in
  Table I is the only timing metric and it is single-valued per subject (best
  lag); a peak-to-peak histogram of stride-level lag would be more honest.
  Required for revision.

### 2.2 Null-distribution sanity check

- ✓ Three nulls reported (pure sinusoid, shuffled-input, cross-subject).
  This is materially better than 90% of submissions in my pile.
- ✗ **The pure-sinusoid null result is reported but not properly framed in
  the abstract.** The Samsung-vs-pure-sin r is 0.97 [0.95, 0.99] (cohort
  mean from Table I last column). The IMU-Free vs Samsung post-lag r* is
  0.85 [0.60, 0.98]. **A controller that does literally nothing except
  output a phase-aligned sinusoid at the gait fundamental scores higher on
  the shape-match metric than the proposed controller does.** This must be
  said in plain English in the paper, not just implied via the CI overlap.
  See §4 below — this is the same issue from a different angle.
- ✓ Shuffled-input null at r = 0.03 ± 0.27 is a real null and works as
  intended; this is the strongest piece of evidence in the paper that the
  cycle-locked structure is being exploited.

### 2.3 Magnitude vs shape

- ✗ **No magnitude characterization.** PPR captures positive-power
  delivery ratio but not amplitude match. Two waveforms with identical
  shape but 50% amplitude have r = 1.0 and PPR identical. The paper needs
  to separately report peak torque ratio (IMU-Free peak / Samsung peak)
  and RMS torque match (Nm units, not normalized). The samsung_peak_Nm
  column in cross_subject_v2.csv ranges 5.92–9.83 Nm across subjects —
  is the IMU-Free amplitude A held constant or varied? The paper's §II.D
  says A is "the only user-tunable knob" but Table I does not report it.
  Add an amplitude column to Table I and report peak/RMS ratios.

### 2.4 Reproducibility / Samsung-port faithfulness

- ✓ Parameter table for Samsung (Δt = 225 ms, κ = 8 Nm, α = 0.1) is
  given in §II.B. IMU-free hyperparameters (hysteresis fraction 0.2,
  τ_p = 5 s, 24-candidate cold start at 15°, 11-candidate steady at 12°,
  PPR floor 0.55, 30%/2s frequency watchdog, T_s = 10 ms) are also given.
  Good.
- ✗ **Samsung port not cross-validated against a published Samsung
  trace.** This is the single most important reproducibility item I will
  not waive. The paper builds its entire validity on Samsung being a
  faithful comparator. If the Samsung port is subtly different from the
  reference (wrong LPF placement, wrong Δt-vs-T/4 convention, wrong sign
  on κ for the hardware mounting), the whole r* number is uncalibrated.
  Recommended: reproduce Lim 2019 RAL Fig 3 (canonical assistance torque
  shape on a single sinusoidal hip-angle input) with this Python port and
  show the two traces overlaid in supplementary. If the port can be made
  to reproduce a published trace within visual fit, the port is faithful.
  If not, the headline number changes meaning.
- ✓ Code release is implied by the project structure (the repo
  contains the experiment scripts), but the manuscript itself should
  cite the exact commit / DOI / Zenodo link to the released code.

**Verdict on §2**: 2.1 partial (per-cycle missing, scale metric missing),
2.2 done but with a missed framing point, 2.3 missing entirely, 2.4
hand-waved on port faithfulness. Per rubric this is between Borderline
and Reject. Fix per-cycle distribution display, add a magnitude metric,
and validate the Samsung port against a published trace, and this moves
to clear Pass.

---

## §3 — Closed-Loop Bias (Borderline)

### 3.1 Forward identifiability

The paper's argument (§II.E lines 286–289): "Under the approximation that the
hip's gait-cycle phase is dominated by the human's locomotor pattern and only
weakly perturbed by the assistive torque at the tested magnitudes (≤ 15 Nm,
~10% of the human's hip extension moment during walking), the open-loop
result is informative…"

This is one sentence carrying load that the rubric calls for a simulation to
support. The 10% RMS torque claim is plausible but not derived in the paper.
At minimum I want:

- A citation for "human's hip extension moment during walking" with a
  reasonable normative value (e.g., Winter biomechanics textbook).
- An explicit estimate of how much the hip kinematic phase would shift
  under a 15 Nm assistive torque on a swing-leg pendulum model. A
  back-of-envelope: leg moment of inertia ~ 0.25 kg·m², swing duration
  ~ 0.4 s; 15 Nm applied during the appropriate swing-phase quarter
  gives a phase delta in milliseconds that should be computed and stated.
- If the answer is "phase shift < 20 ms," that is a useful bound and
  strengthens the open-loop argument. If the answer is "we don't know
  without a sim," that should be admitted.

The Lim 2019 TRO swing-pendulum stability analysis (§II.C of that paper) is
the rubric-suggested template. A two-paragraph appendix using the same model
would resolve this item.

### 3.2 Empirical proxy

The paper does not discuss whether the recorded sessions include any
low-assist or zero-torque segments. If the DNN controller has a ramp-in or
a ramp-out window where assistive torque is < 5 Nm, repeating the cross-
validation on that segment would bound the closed-loop contamination
empirically. This is a five-line addition if the data exists; if not, the
paper should say "no low-assist segment is available in the recordings,
which is a limitation of using DNN-controlled trials" in §II.E or §V.B.

### 3.3 What does correlation actually mean here

§II.E lines 282–285 states the implication chain explicitly: "We do not, in
this paper, demonstrate that either controller would produce the same motor
velocity if deployed in closed loop on hardware. Our claim is restricted to
algorithmic equivalence in shape and PPR given identical input streams."
This is the verbatim sentence the rubric demands. ✓

**Verdict on §3**: 3.3 ✓, 3.1 hand-waved, 3.2 not addressed. Per rubric
this is a Borderline. Adding a swing-pendulum back-of-envelope and a
sentence on the low-assist-segment question moves this to Pass.

---

## §4 — The "Pathological Match" Problem (Borderline) — **THE CENTRAL ISSUE**

This is the section the rubric most prepared me to push on, and it is the
section the paper most needs to sharpen.

### 4.1 Phase-only coupling

**The pure-sinusoid null at r = 0.97 [0.95, 0.99] (cohort mean from
cross_subject_v2.csv column `null_pure_sin_corr`: 0.94, 0.99, 0.94, 0.99,
0.99) is the rubric's exact pre-flagged failure mode.** A "controller"
that synthesizes a single-frequency sinusoid at the gait fundamental,
optimized only over phase, matches Samsung's torque shape **better** than
the proposed IMU-Free controller does (which scores r* = 0.85 cohort mean
across the same N=5).

The paper does report this in §V.D "Pure-sinusoid null caveat" and partially
re-scopes the claim there:

> "The claim of this paper is therefore *not* that the proposed controller
> produces an arbitrary unique shape that matches Samsung — both controllers
> are approximately sinusoidal at the fundamental. The claim is that the
> phase from motor velocity alone is sufficient to obtain that fundamental,
> and that the PPR objective makes the phase sign-invariant."

This is the **right re-scoping** but it is buried in §V.D. The abstract
still leads with "matches Samsung's at Pearson r = 0.86 [0.61, 0.99]" without
mentioning that a null sinusoid scores 0.97 on the same metric. **Required
revision**:

1. In the abstract: state the pure-sin null comparison side-by-side with
   the IMU-Free vs Samsung number. Something like: "IMU-Free vs Samsung
   r* = 0.86 [0.61, 0.99]; a null-comparator pure sinusoid at the gait
   fundamental scores r = 0.97 [0.95, 0.99] on the same metric — the
   shape-fidelity claim is therefore not that IMU-Free reproduces a
   non-trivial Samsung shape, but that motor velocity provides phase
   information sufficient to lock to the gait fundamental."
2. In §IV.D (Null-distribution comparison): present the comparison as a
   side-by-side bar (IMU-Free, pure-sin, shuffled) and explicitly write
   "IMU-Free's r* is below the pure-sin null." Right now the text reads
   as if the high pure-sin null is an interesting aside; in fact it is
   the dominant fact of the comparison.
3. Reposition the headline PPR claim. The pure-sin null at 0.97
   matches Samsung's *shape* but a phase-randomized sinusoid would NOT
   match Samsung's *positive-power delivery*. The PPR result is therefore
   the load-bearing claim of the paper, not r*. Lead with PPR in the
   abstract.

### 4.2 Failure modes on transitions

S1 is addressed in §IV.C as a documented failure mode (2f_g harmonic lock
under high RPM variance). ✓. The acceleration/stop edges of recordings
are not discussed but §III.A states a 300 s steady-state window with
metrics on the last 30 s — so transitions are explicitly trimmed out. Say
this in §III.A in one extra sentence: "Acceleration/deceleration transitions
at recording start/end are excluded from the analyzed window; transient-
regime performance is out of scope of this paper."

### 4.3 Failure modes by construction

§V.C "Failure modes by construction" lists three explicit zero-torque
fallback conditions (peak below activation floor, no crossing for 2 s,
PPR floor 0.55) plus the S1 2f_g lock. ✓.

**Verdict on §4**: 4.2 ✓ (with a one-sentence addition), 4.3 ✓, 4.1 reported
but mis-framed. **Per rubric this is on the boundary between Borderline
and Reject — the rubric reject criterion is "paper presents the r=0.93
number as if it means IMU-Free is Samsung-equivalent." The paper does not
quite do that, but the abstract leans in that direction.** Fix the framing
per items 1–3 above and §4 moves to clear Pass.

### Specific data observations the authors should engage with

From cross_subject_v2.csv:

- S2 has `corr_zero_lag = −0.99` and `corr_best_lag = +0.97` at lag
  −590 ms. A 590 ms lag in a 1.21 s gait cycle (1/0.83 Hz) is a
  half-cycle, which is consistent with the documented sign inversion.
  This is fine, but Table I should annotate that S2's r* of 0.97 is
  obtained at a half-cycle shift (effectively a sign flip), not a
  small-Δt shape match. A reader who eyeballs Table I will incorrectly
  conclude S2 has the same kind of high-r* match as S3/S4/S5.
- S1's `null_shuffled_imu_corr = 0.124` and `null_pure_sin_corr = 0.94`
  show that S1's data is *less correlated with the pure-sin null* than
  the other 4 subjects (0.94 vs 0.99 for S2/S4/S5). This is consistent
  with the §IV.C finding that S1 has substantial 2f_g content (i.e., is
  less sinusoidal). Mention this — it actually strengthens the §V.C
  failure-mode discussion.
- `corr_post_lag_align` mean is 0.86 (median 0.97 of the 4 non-S1
  subjects, and the cohort mean is dragged down to 0.86 only because S1
  is at 0.36). Report median alongside mean for r and r*; with N=5
  the mean is heavily sensitive to single outliers and the CI bounds
  reflect that ([0.60, 0.98] is a 0.4-wide CI). Bootstrap median CI
  would also help.

---

## §5 — Comparison to Prior Sensor-Minimal Work (Pass)

§IV.E and Table II cite Janna 2024 OAIC-GC, position it correctly as the
closest sensor-minimal prior, and articulate the delta (motor velocity vs
joint position; sinusoidal vs impedance shaping; PPR auto-tune vs none).
No "first sensor-minimal exo controller" overclaim. ✓.

Minor nit: the paper could add one sentence in §IV.E acknowledging that
"motor velocity ≈ differentiated joint angle scaled by gear ratio," so the
sensor-minimal delta vs OAIC-GC is not "different sensor modality" but
"differentiation removes the need for absolute-angle calibration." This is
the actual practical advantage and the paper does not articulate it.

---

## RAL-Additions Section

Items the RAL bar adds on top of the rubric §1–§5 above:

### A1. Headline number consistency abstract ↔ table ↔ discussion

The abstract reports r = 0.86 [0.61, 0.99] (line 50). Table I reports
r* = 0.85 [0.60, 0.98]. Cross_subject_v2.csv computes mean = 0.86 (rounded).
The values are internally consistent at the appropriate rounding, but the
abstract says "0.86 [0.61, 0.99]" and the table says "0.85 [0.60, 0.98]" —
align these to a single set of digits, and explicitly note in the table
caption whether the CI is computed on r* values directly or on the
Fisher-z-transformed correlation (with N=5 this matters).

### A2. PPR metric needs a more careful definition statement

Eq. 6 defines PPR as Σ max(τω, 0) / Σ |τω|. This is a "positive-fraction
of mechanical work" measure that ranges [0, 1] where 1 = all
positive power and 0.5 = symmetric / no net assist. Add this verbal
gloss in §II.D after Eq. 6. Also state the implicit denominator-zero
guard (the paper does not say what happens if Σ|τω| = 0 in a window —
presumably the floor at PPR=0.55 handles it but it should be explicit).

### A3. The N=5 vs N=6 issue

The first message describing this paper (in my review brief) referenced
"N=6," and the rubric's §0 referenced "N=6 subjects." The manuscript and
the data file both show N=5. Confirm which is correct. If the original
plan was N=6 and one subject was dropped, the paper should report the
drop and the reason in §III.A (a recording was unusable, a subject did
not consent to data sharing, etc.). Dropped subjects that go unexplained
in a small-N study read as outlier exclusion.

### A4. Bootstrap procedure documentation

§III.C says "10 000 resamples." For an N=5 cohort, percentile-method
bootstrap CIs are known to be poorly calibrated. State whether
percentile, BCa, or bias-corrected was used. BCa is preferred at N=5
for skewed distributions. With percentile method on r-values close to
the [−1, +1] boundary, CIs can extend outside the valid range
(Table I row "95% CI" shows [−0.34, 0.97] for corr_zero_lag — wide
but valid; just note the bootstrap method).

### A5. Sign-invariance claim is over-stated for general case

The S2 result is genuinely interesting and is correctly the highlight
of the paper. However, the abstract says "the controller naturally
tolerates per-subject motor-mounting sign inversions that defeat the
angle-based baseline." The "defeats the angle-based baseline" framing
is slightly unfair to Samsung — Samsung in its original published form
also performs a per-subject sign calibration at deployment; the
**Python port** the authors used did not. State this distinction. The
honest claim is "IMU-Free does not require an explicit sign-calibration
step at deployment," not "Samsung fails on sign-inverted mounts."

### A6. Figure 1 (hero) interpretation

§IV.A describes Fig. 1(b) (S2 sign-inversion case) as showing IMU-Free
"sign-flipped vs Samsung" but mechanically correct. The hero figure
visually argues the central operational claim of the paper. Make sure
the figure caption explicitly states the PPR numbers (0.02 vs 0.97)
inline, and overlay the recorded motor velocity on the same time
axis so the reader can verify the phase relationship for themselves.

### A7. Discussion §V.B last sentence

> "These are not deficiencies of the result we do report — they are
> the boundaries of the result."

This is the right framing and it is rare in submitted papers. Keep it.
The whole §V.B subsection is the cleanest version of "what we are not
claiming" I have read in a sensor-minimal exo paper this year. The
abstract's "Not claimed" list should be a one-to-one reflection of this
subsection — at present it largely is, but the abstract omits the
patient-population caveat that §V.B mentions. Fix.

---

## Required Items For The Authors' Round 2 Response

Numbered, with rubric anchor:

1. **(§2.1)** Show per-cycle correlation distributions (the data is in
   per_cycle_corr.json). Boxplot or violin per subject.
2. **(§2.3)** Add peak-torque-ratio and RMS-torque-ratio columns to
   Table I. State the IMU-Free amplitude A used per subject.
3. **(§2.4)** Validate the Samsung port against Lim 2019 RAL Fig 3 or
   Lim 2019 TRO Fig 3 in supplementary. State the visual fit and link
   the released code commit.
4. **(§3.1)** Add a back-of-envelope swing-pendulum phase-shift estimate
   under 15 Nm assistive torque. Cite a normative hip extension moment.
5. **(§3.2)** State whether the recordings contain a low-assist segment
   suitable for sensitivity analysis; if yes, repeat the cross-validation
   on that segment.
6. **(§4.1)** Rewrite the abstract to lead with PPR (the load-bearing
   result) and to report the pure-sin null number alongside r*.
7. **(§4.1)** In §IV.D, present the IMU-Free vs Samsung r* and the
   pure-sin null r side-by-side and explicitly note that r* < pure-sin null.
8. **(§4.2)** One sentence in §III.A noting transitions are trimmed.
9. **(A3)** Confirm N=5 vs N=6 and report any subject drops.
10. **(A5)** Soften the "defeats the angle-based baseline" framing to
    "does not require an explicit per-subject sign-calibration step."

---

## One-Line Summary For The Editor

The paper has the right experimental design for an 8-page contribution and
is unusually honest about its scope, but the shape-match correlation result
is dominated by a pure-sinusoid null on the same data — this must be
foregrounded in the abstract, and three other methodology items
(per-cycle distribution display, magnitude metric, Samsung-port faithfulness
validation) must be addressed before the work is at RAL rigor. **Major
revision**, no new hardware required.
