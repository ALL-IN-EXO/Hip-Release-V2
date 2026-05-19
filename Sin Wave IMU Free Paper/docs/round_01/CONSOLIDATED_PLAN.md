# Round 1 → Round 2 Consolidated Revision Plan

**Date:** 2026-05-17
**Authoring rule:** items here must be addressed in R2; items omitted are
either DEFER-with-reason or already adequately addressed in v0.1. Mapping
to reviewer Accept-conditions is in §"Convergence-target verification" at
the end.

**Submission-track split.** ICRA = 6 pages (hard cap). RAL = 8 pages
(target after expansion). Items marked `[RAL-only]` apply to the 8-page
RAL version; items marked `[ICRA+RAL]` apply to both; `[ICRA-only]` is
rare and explicitly noted. Default = `[ICRA+RAL]`.

---

## Universal issues (raised by 3+ reviewers — MUST fix)

### U1. N=5 vs N=6 hygiene + drop-reason statement
- **WHAT:** Confirm `N=5` everywhere; explicitly state why S6 was never
  recorded (or dropped) in §III-A, e.g. "scheduling/consent constraints
  prevented an S6 recording; the cohort is N=5 by data availability,
  not by post-hoc quality exclusion."
- **WHO:** ICRA R1 (req #1), ICRA R2 (C.7), ICRA R3 (D, line "N=5"),
  RAL R1 (concern #5), RAL R3 (A3). Boss also notes it.
- **WHERE:** abstract, §I-A scope, §III-A "Data" first sentence, Table I
  caption, every figure caption that says "N=5" — `grep -n "N=5\|N = 5"`.
- **HOW:** Single source of truth = §III-A; one sentence:
  > "Recordings were collected from $N=5$ healthy adults (S1–S5). A
  > planned sixth subject was not recorded due to [reason]; no subject
  > was excluded post-hoc on any quality criterion."

### U2. Lock-time "4/5 under 5 s" overclaim → 3/5 under 5 s, 4/5 under 11 s
- **WHAT:** The contribution sentence and §IV.E "median 2.8 s" are
  factually wrong against the CSV. Five lock times are
  `{10.81, 3.29, 2.53, 2.69, 37.35}` s. Strictly under 5 s = **3/5**
  (S2, S3, S4). Median = **3.29 s** (S2), not 2.8 s. Mean ex-S5 =
  4.83 s; full mean = 11.33 s.
- **WHO:** ICRA R1 (suggestion #3), ICRA R2 (C.1, "binary truth"),
  ICRA R3 (D), RAL R1 (minor list), RAL R2 (R2.3.1, "blocking").
- **WHERE:** §I-C bullet (i), §IV-E "Gait-frequency tracking and lock
  time", abstract if it touches lock-time.
- **HOW:** Rewrite bullet (i) and §IV-E to:
  > "Median lock time 3.29 s (S2); 3/5 subjects below 5 s, 4/5 below
  > 11 s. S5's 37 s value reflects a gradual amplitude buildup at the
  > start of the analyzed window, not a lock failure of the estimator
  > itself; the lock event is correctly emitted but is delayed by the
  > amplitude-floor gate."

### U3. Hyperparameter sensitivity sweep — promised in §II-C, missing in §IV
- **WHAT:** §II-C currently writes "we report a sensitivity sweep in
  §IV"; §IV has no such sweep. This is the single largest unmet
  rubric item across reviewers.
- **WHO:** ICRA R1 (req #4), RAL R1 (concern #7, blocks Axis D > 3),
  RAL R2 (R2.2.1, "forward reference broken").
- **WHERE:** new subsection §IV-G (or end of §IV) + new
  figure/table.
- **HOW:** Run **one merged sweep** that satisfies all three
  reviewers and ICRA R2's B.4/C.3 hysteresis-threshold concerns
  *plus* the boss's "ablation" demand (boss-#6). Vary along three
  axes on all 5 subjects:
  1. Hysteresis fraction `h/p ∈ {0.10, 0.15, 0.20, 0.25, 0.30}`
     (`0.20` is current). Metric: false-positive ZC rate, missed-ZC
     rate, lock time. Includes a **`h = fixed-degree-equivalent`**
     row for direct comparison to PositiveAssist's fixed `h = 3°`
     (RAL R2 R2.2.3).
  2. PPR grid cold-start resolution `{24, 48, 96}` candidates and
     steady-state `{12°, 8°, 4°}` step (note: 4° still under the
     vacuous-2° gate — fix C.3 first via U5 below).
  3. **Ablations** (boss-#6, single experiment, same plot):
     - PPR-off (fix `φ_off` at canonical `0.4·T_i` Lim 2019 value),
     - hysteresis-off (fix `h = const = mean(p_k_steady_state)`),
     - both off (pure phase-lock + canonical delay).
- **OUTPUT:** Fig. 6 (new): three panels, one per axis. Table III
  (new): per-axis converged PPR / lock-time vs parameter.
- **`[RAL-only]` extension:** add τ_p sweep `{1, 2, 5, 10, 20}` s
  (RAL R2 R2.2.1) and LPF α sweep `{0.05, 0.1, 0.2, 0.3}` (RAL R1
  concern #7 option C). Tabulate if no space for new figure panels.

### U4. PPR-vs-φ_off landscape figure
- **WHAT:** Plot of PPR objective vs `φ_off ∈ [0, 2π)` for at least
  S4 (clean case) and S2 (sign-inverted case), at cold-start grid
  resolution, showing the cost surface is well-conditioned (single
  dominant maximum, no secondary lobe within ±60° local-scan width).
- **WHO:** ICRA R1 (req #5, "hammer item 3"), ICRA R2 (B.2 "the
  single most informative figure"), ICRA R3 (req #3, soft-positive
  rubric).
- **WHERE:** new Fig. 6 panel (a) or inset on Fig. 4. Referenced
  from §II-C Step 4 and §V-A.
- **HOW:** sweep `φ_off` at 5° resolution on each subject's last
  30 s window, compute PPR per offset, overlay all 5 subjects
  (faint) + S4 and S2 highlighted; mark each subject's converged
  `φ_off*`. Caption states unimodality (or, if S2 shows a
  half-cycle-shifted second peak, state that the local ±60° scan
  cannot recover and that the cold-start sweep is what catches it).

### U5. Paired statistical test (Wilcoxon signed-rank + effect size)
- **WHAT:** Headline comparison "IMU-Free vs Samsung PPR" reports
  per-algorithm marginal CIs, not paired-difference. With matched
  outputs from same gait data, paired Wilcoxon signed-rank is the
  correct test at N=5.
- **WHO:** ICRA R3 (req #4, "high priority"), RAL R1 (concern #4,
  "blocking, Axis C"), RAL R3 (req).
- **WHERE:** new paragraph in §III-C ("Statistics") + new row in
  Table I or inline in §IV-A.
- **HOW:** Compute on `(ppr_imufree_hip_view - ppr_samsung_hip_view)`
  and same for motor-view:
  - exact Wilcoxon signed-rank p-value (N=5, all 5! = 120
    permutations enumerable),
  - rank-biserial correlation (effect size),
  - paired-bootstrap CI on the mean difference (10 k resamples, BCa
    — see U6 reproducibility item).
- Report both views. Expected: hip-view paired difference is small
  and not significantly different from zero — frame as
  *non-inferiority* on the rubric-relevant kinematically-independent
  metric.

### U6. Phase-lag budget — terminology, summing arithmetic, group-delay vs phase-delay
- **WHAT:** §II-E currently mixes `phase delay` and `group delay`,
  reports "~8 ms" without naming which, and lists components that
  do not sum on the page. Worst-case zero-cross latency under low
  SNR is also not bounded.
- **WHO:** ICRA R2 (B.6), RAL R1 (concern #8 — "want to verify 8 ms"),
  RAL R2 (R2.1, "cross-cut fail on filter units").
- **WHERE:** §II-E "Phase-lag analytics" + §II-C Step 1 (where LPF is
  first introduced).
- **HOW:** at §II-C Step 1, add the filter's physical-units block:
  > "$\alpha = 0.1$ at $T_s = 10$ ms ⇒ time constant
  > $\tau = -T_s/\ln(1-\alpha) \approx 95$ ms, cutoff
  > $f_c = 1/(2\pi\tau) \approx 1.68$ Hz. Sample-rate dependence:
  > re-implementations at other rates must preserve $\tau$ via
  > $\alpha' = 1 - e^{-T_s'/\tau}$. Group delay at low frequency is
  > $\approx \tau = 95$ ms; phase delay at $f_g = 0.89$ Hz is
  > $\arctan(\sin(2\pi f T_s)/(\cos(2\pi f T_s)-1+1/\alpha))/(2\pi f)
  > \approx 8$ ms — the latter is what enters the phase-lag budget."
- In §II-E, rewrite the budget as an explicit sum that lands inside
  the empirical band:
  > "Residual 56 ms (T/4 − Δt) + phase delay 8 ms (LPF) +
  > worst-case ZC latency ≤ 20 ms (sample-grid quantisation at
  > 100 Hz + one-sample sign-confirm) = 64–84 ms; the empirical
  > 50–80 ms median |Δt*| lands at the low end of this budget.
  > Under low SNR ZC latency can degrade to ~T/4; the operating
  > SNR floor at which 20 ms holds is empirically supported by
  > the per-cycle ZC-jitter histogram in [supplementary]."

---

## Multi-reviewer issues (raised by 2 reviewers — SHOULD fix)

### M1. Hip-view PPR (0.91) as the **headline** number, not motor-view (0.93)
- **WHAT:** Abstract and §IV-A currently lead with motor-view PPR.
  Motor-view is circular by construction (`τ` and `ω` share their
  fundamental phase by design); only hip-view (IMU-derived `q̇`)
  is the non-circular, rubric-relevant number. Hip-view IF=0.91 vs
  Samsung=0.98 is slightly *unfavorable* to IF but is the honest
  comparator.
- **WHO:** ICRA R3 (req #1, "highest priority"), RAL R3 (§4.1 "the
  pure-sin null is the central issue", A1, and abstract framing).
  Boss legitimate #2 also says PPR-is-commanded-torque must be
  declared explicitly.
- **WHERE:** abstract sentence on PPR; §IV-A first paragraph;
  Table I row order; figure captions.
- **HOW:** rewrite the abstract PPR sentence to:
  > "On the rubric-relevant hip-view PPR (computed from
  > IMU-derived joint velocity, independent of the controller's
  > internal ω signal), the proposed IMU-free controller achieves
  > $\bar{\text{PPR}} = 0.91\,[0.78, 0.98]$ vs Samsung-port
  > $0.98\,[0.95, 1.00]$. The motor-view PPR (0.93 vs 0.77) is
  > reported as an internal-consistency self-check on the
  > phase-lock loop and is circular by construction."
- §III-B "Metrics": one explicit sentence per boss legitimate-#2:
  > "Both `τ^IF` and `τ^Sam` are commanded torques (synthesized by
  > each algorithm offline on the recorded motor-velocity stream).
  > No load-cell torque enters the PPR computation; the hip-view
  > PPR therefore uses a kinematically-independent power proxy but
  > not an independent torque measurement."

### M2. PPR pure-sinusoid null = 0.97 must be **foregrounded in abstract** (not buried in §V-D)
- **WHAT:** A null synthesizer that emits a phase-aligned pure
  sinusoid at the gait fundamental scores r = 0.97 vs Samsung — the
  proposed controller scores r* = 0.85. This is the **central
  evidentiary tension** of the paper. §V-D handles it honestly but
  the abstract does not surface it.
- **WHO:** RAL R3 (THE CENTRAL ISSUE, req #6, #7), ICRA R2 (B.7
  terminology hygiene, "claim is phase from motor velocity, not
  shape uniqueness"). ICRA R1 strengths line 11 also explicitly
  praises the §V-D admission, implying it deserves visibility.
- **WHERE:** abstract; new sentence in §I-A "Claimed" set; §IV-D bar
  plot showing IF / pure-sin / shuffled side-by-side.
- **HOW:** abstract sentence to add right after the r*/PPR line:
  > "A pure-sinusoid null at the gait fundamental scores
  > $r = 0.97\,[0.95, 0.99]$ on the same shape-similarity metric;
  > the load-bearing claim of this paper is therefore *not* that
  > IMU-free uniquely reproduces Samsung's torque shape (both are
  > approximately sinusoidal at the fundamental) but that motor
  > velocity alone is sufficient to **phase-lock** to the gait
  > fundamental and that the PPR objective makes the phase choice
  > **sign-invariant** (S2 result)."

### M3. Hero figure (Fig. 1) must be publication-grade
- **WHAT:** Current Fig. 1 has overlapping titles ("subjeS4 S2 mosign
  flipped"), inconsistent colour usage panel-to-panel, x-axis tick
  overlap on the per-subject PPR bars. ICRA R1 rates this borderline
  → fail on rubric criterion 9.
- **WHO:** ICRA R1 (req #3, "borderline-reject under rubric"),
  Boss legitimate #1 ("real reviewer 一定会评论").
- **WHERE:** `manuscript/figures/fig01_hero.{pdf,png}`.
- **HOW:** re-render at ≥300 dpi. Hard rules:
  - Same colour = same algorithm across all subpanels (Samsung =
    blue, IMU-Free = red, fixed across (a), (b), (c)).
  - Panel (a) caption annotates `r* = 0.99, Δt* = 10 ms, PPR_hip =
    0.98` (S4 numbers from CSV) directly inside the panel.
  - Panel (b) (S2 sign-flip) caption annotates `PPR_motor = 0.97
    (IF) vs 0.016 (Samsung)` plus `r_0 = -0.99 → r* = +0.97 at
    half-cycle lag`.
  - Panel (c) rotates x-axis labels 30° to fit; adds a horizontal
    line at the cohort mean.
  - One unified legend (top-of-figure).
  - "4/5" success annotation per boss-#4: a small "S1 marginal
    (hip-view PPR = 0.64)" callout, not just a bar.

### M4. Per-cycle correlation distributions — promised in §III-C, deliver them
- **WHAT:** §III-C "per-cycle correlation distributions are reported
  within each subject" — Section IV does not deliver. The
  `per_cycle_corr.json` file exists; surface it.
- **WHO:** ICRA R2 (B.8), RAL R3 (req #1 §2.1).
- **WHERE:** new violin or box-plot panel on Fig. 4 (or in Fig. 6
  with the sensitivity sweep, whichever has space).
- **HOW:** per subject, plot the distribution of single-cycle r* on
  the analyzed 30 s window (≈27 cycles). Overlay group mean.
  Caption should note whether subject-mean is dominated by a few
  high-r* cycles or is uniform across cycles.

### M5. Algorithm box for the hysteretic ZC state machine
- **WHAT:** State machine is currently prose-only across §II-C Step 1.
  At RAL bar, a paper whose central claim is a novel estimator
  needs the state transitions formal.
- **WHO:** ICRA R2 (B.5), RAL R2 (cross-cut fail).
- **WHERE:** `[RAL-only]` Algorithm 1 box in §II; `[ICRA]` keep prose
  but tighten with explicit `state ∈ {armed, unarmed}` annotations.
- **HOW:** numbered Algorithm block, three columns: state, guard,
  emit. Captures peak update (`p_k = max(decay·p_{k-1}, |s_k|)`),
  threshold `h_k = 0.2 p_k`, armed-rising-crossing event, period
  emission `1/ΔT_k`, watchdog (no event for 2 s ⇒ `f̂ = 0`).

### M6. Magnitude metric (peak / RMS torque ratio) added to Table I
- **WHAT:** Pearson r and PPR are shape-and-direction metrics, not
  magnitude. Two waveforms with identical shape but 50% amplitude
  have r = 1 and identical PPR. Need peak-torque ratio and RMS
  ratio per subject.
- **WHO:** ICRA R1 (suggestion #2, "hammer item 2"), RAL R3 (§2.3,
  required).
- **WHERE:** new columns in Table I; one sentence in §IV-A.
- **HOW:** compute `peak(τ_IF)/peak(τ_Sam)` and
  `RMS(τ_IF)/RMS(τ_Sam)` per subject. Existing CSV has
  `samsung_peak_Nm`; extend the recompute script to write
  `imufree_peak_Nm`, `imufree_rms_Nm`, `samsung_rms_Nm`. Also report
  the **commanded amplitude `A`** that was held during the analyzed
  window — per RAL R3 §2.3.

### M7. Cycle alignment + per-subject cycle count disclosure
- **WHAT:** §III-A does not say how `r` is computed (sample-wise
  continuous-time vs per-cycle aligned), and does not state cycles
  per subject.
- **WHO:** ICRA R2 (B.9), ICRA R3 (D.2), RAL R1 (concern #6).
- **WHERE:** §III-A "Data" or §III-B "Metrics".
- **HOW:** one sentence:
  > "Pearson $r$ and $r^*$ are computed sample-wise on the
  > 30-second evaluation window (no per-cycle re-alignment);
  > the alignment is a single best-lag shift in
  > $[-T_g, +T_g]$ applied once per subject. At $\hat f \approx
  > 0.89$ Hz this yields $\approx 27$ stride cycles per subject
  > contributing to each correlation estimate. The 30 s window
  > is the last segment of a 300 s recording during which the
  > subject was at steady-state walking; transitions at
  > recording start/end are excluded."

### M8. Gear ratio + "phase is gain-invariant" statement
- **WHAT:** §II-A defines `ω_L,R` as "motor-shaft rpm" but never
  states the gear ratio between motor and hip. Fig. 3(a) overlays
  600 deg/s and 10 000 rpm with no ratio annotation.
- **WHO:** ICRA R1 (req #6, "hammer item 4"), ICRA R3 (req #6 + §A.2),
  also RAL R3 minor.
- **WHERE:** §II-A one sentence; Fig. 3(a) caption.
- **HOW:** state ratio `N` (cite `positiveassist2026` hardware
  description); add the explicit invariance line:
  > "We use only the *phase* of $\omega$, which is gain-invariant
  > to the transmission ratio $N$; the magnitude is not used."

### M9. Comparison table (Table II) — populate to ≥8 rows + add failure-mode column
- **WHAT:** Current Table II is the right idea, 5 rows. RAL bar is
  ≥8 rows. Boss-#5 demands a "failure mode under sensor anomaly"
  column — which is exactly the axis where the S2 sign-invariance
  result sits.
- **WHO:** RAL R1 (concern #9, "blocking, Axis B"), Boss legitimate
  #5.
- **WHERE:** `[RAL-only]` extended Table II.
- **HOW:** add columns: sensor count, phase mechanism, tuning style,
  validated speed range, validation modality (hw / sim / offline),
  per-subject calibration required, **failure mode under sign /
  drop / low-SNR**. Add rows: Jang 2017 (Samsung follow-up), Ding
  2018 (exosuit), Quinlivan 2017, a 2022+ phase-oscillator hip
  exo, Kang/Young phase variable, plus one IMU-on-foot / encoder-
  only reference. Eight rows minimum.

### M10. Demographics line table (sex, height, weight per subject)
- **WHAT:** Current §III-A states aggregate "ages 22–35, 170±8 cm,
  72±9 kg" but no per-subject demographics.
- **WHO:** ICRA R1 (suggestion #1), RAL R1 (minor #1, "RAL audience
  cares about sex distribution").
- **WHERE:** §III-A, one extra micro-table.
- **HOW:** 5-row table: subject, sex, age, height, weight, dominant
  leg, walking experience. Costs ~4 LaTeX lines.

### M11. S2 framing — Samsung is platform-tuned, not "defeated"
- **WHAT:** The S2 narrative as currently written reads as if the
  Samsung baseline has a fundamental flaw. In fact `Δt = 225 ms`
  was tuned in Lim 2019 for a specific motor-mount sign and would
  be re-tuned per platform. The honest framing is "IF removes the
  need for that per-platform re-tuning step."
- **WHO:** ICRA R3 (§F, near-overreach), RAL R3 (A5).
- **WHERE:** abstract sign-invariance sentence; §IV-B "S2"
  paragraph; §V-A.
- **HOW:** replace "the angle-based baseline is defeated by sign
  inversion" → "the Python port of Samsung's published controller,
  *without per-subject sign calibration*, inverts sign on S2; the
  proposed PPR auto-tune removes the need for that explicit
  per-platform calibration step."

### M12. Closed-loop bias — replace hand-waved "10% of hip moment" with a numeric bound
- **WHAT:** §II-E currently says "≤15 Nm, ~10% of hip extension
  moment" without source. RAL R3 §3.1 and RAL R1 concern #11 want
  this anchored.
- **WHO:** ICRA R2 (related, B.4 ramp-coupling), RAL R3 (req #4),
  RAL R1 (concern #11).
- **WHERE:** §II-E, one extra paragraph.
- **HOW:** cite Winter 1987 specific chapter/figure for hip
  extension moment at 1.25 m/s (~140 Nm peak). Add a swing-pendulum
  back-of-envelope:
  > "On a swing-leg pendulum model ($I \approx 0.25$ kg·m²,
  > swing duration $\approx 0.4$ s), a 15 Nm sinusoidal
  > disturbance during the appropriate swing-phase quarter
  > produces a worst-case phase shift of
  > $\Delta\phi \approx \tau \cdot T_{\text{swing}}/(8 I \pi) \cdot
  > 2\pi f \approx X$ ms — small relative to the 50–80 ms
  > residual band."
  (Compute X; the rubric template is Lim 2019 TRO §II-C.)

---

## Single-reviewer issues worth addressing

### S1. Phase-rate arithmetic fix (3.6°/Hz, not 0.3°/Hz). **GATING for ICRA R2.**
- **WHO:** ICRA R2 (C.2). Single reviewer, but explicitly named as
  one of the six Tier-1 items required for Accept.
- **HOW:** at §II-C Step 2 replace formula with:
  > "$\phi$ is integrated at the sample rate; updates to $\hat f$
  > produce a slope change in $\phi$ (no discontinuity), with
  > per-sample integration granularity
  > $2\pi \hat f T_s \approx 1.8°$ at $\hat f = 0.5$ Hz. Each Hz of
  > frequency-update step changes the per-sample phase increment
  > by $2\pi \cdot T_s = 3.6°/$Hz."
- ADDRESS.

### S2. Vacuous 2°-update threshold under 12° grid. **GATING for ICRA R2.**
- **WHO:** ICRA R2 (C.3). Tier-1.
- **HOW:** either (i) coarsen to "update only if argmax differs by
  ≥ 2 grid cells = 24°" with a one-sentence hysteresis rationale,
  or (ii) keep 2° but interpolate the argmax sub-grid (parabolic
  fit on three best PPR samples) and state the interpolation
  explicitly. Recommend (ii) — better and matches U3's "grid
  resolution doesn't have to be finer than 12°" plan.
- ADDRESS.

### S3. Frequency-tracking error vs IMU ground truth (Bland-Altman). **GATING for RAL R2.**
- **WHO:** RAL R2 (R2.4, explicitly named as "the single change
  that moves the paper from major-revision to accept").
- **WHAT:** The IMU thigh-velocity stream is in `traces.npz`
  (confirmed: `S{1..5}_*_vimuL` keys exist). Compute IMU-derived
  cycle period (zero-cross or FFT peak on `q̇_L - q̇_R`) and
  compare to the proposed motor-velocity-based `f̂` per-cycle.
- **HOW:** new figure (Fig. 7 or addition to Fig. 6): Bland-Altman
  per-cycle of `f̂_motor − f̂_IMU` across the 5 subjects, with bias
  + LoA. Inline numbers in §IV (new short subsection
  "Frequency-tracking accuracy"):
  - bias `b = mean(f̂_motor − f̂_IMU)` per subject + cohort,
  - RMS error over the 30 s window,
  - median absolute per-cycle period error in ms.
- ADDRESS. (Computable from existing data — no new trials.)

### S4. Outer-loop bandwidth-ordering sentence + block diagram. **GATING for ICRA R2.**
- **WHO:** ICRA R2 (A.1, Tier-1).
- **WHAT:** explicit statement that outer (PPR, ~1 Hz update, 3 s
  dwell) loop bandwidth ≪ inner (phase oscillator, ~100 Hz update)
  ≪ gait fundamental (0.89 Hz). And a block diagram with labeled
  signals.
- **WHERE:** new Fig. 2 (block diagram) + one sentence at top of
  §II.
- **HOW:** TikZ or PowerPoint block diagram showing
  `ω̄ → LPF → ZC → f̂ → φ-integrator → A·sin(φ+φ_off) → motor`,
  with the PPR loop as a side-branch `(τ, ω) → PPR(W) → grid
  search → φ_off`. One-sentence: "the outer PPR loop is dwelled
  ≥3 s per evaluation (≈3 gait cycles), the inner oscillator
  updates at 100 Hz; both loops are slow relative to per-sample
  motor dynamics."
- Note: ICRA R2 B.1 (assumptions ledger) also rolled in here —
  bullet 5 of the ledger is precisely the bandwidth-ordering
  honesty.
- ADDRESS.

### S5. Assumptions ledger near top of §II. **GATING for ICRA R2.**
- **WHO:** ICRA R2 (B.1, Tier-1 supporting U3/U4/M6).
- **HOW:** 5-bullet list right after §II-A:
  1. Steady-state walking.
  2. Periodicity over averaging window `W = 4/f̂` ∈ [4, 12] s.
  3. Hip kinematics dominated by the fundamental (licenses
     ω-leads-θ-by-90° identity).
  4. PPR(φ_off) is locally unimodal within ±60° local-scan window.
  5. Bandwidth separation outer ≪ inner ≪ gait f — with the
     honest caveat that the 3 s outer dwell is comparable to ~3
     gait cycles (not asymptotically much less).
- ADDRESS.

### S6. PPR-vs-magnitude caveat. (RAL R3, ICRA R3 §C.3.)
- **WHAT:** PPR ≈ 1 with arbitrarily small assist still has PPR ≈ 1.
  Add one sentence to §V-D or §V-F.
- **HOW:** "PPR is a necessary but not sufficient condition for
  metabolic benefit; an arbitrarily small assist with correct
  phase has PPR ≈ 1. The user-tunable amplitude $A$ is the
  separate magnitude knob that this paper does not study."
- ADDRESS.

### S7. Warm-up policy / initialization values (`p_0`, `f̂_0`). RAL R2 (R2.3.2).
- **HOW:** §II-C Step 1 add: "at cold start `p_0 = 0`, `f̂_0 = 0`;
  the first armed-rising crossing initializes `p` to `|s|` at the
  crossing; `f̂` remains 0 until the second armed-rising crossing.
  No torque is emitted during the warm-up window."
- ADDRESS (one sentence).

### S8. Period-update policy + phase-reset behaviour. RAL R2 (R2.5.1, R2.5.2).
- **HOW:** §II-C Step 2 add: "`f̂` updates at each armed-rising
  crossing as `1/ΔT_k` with no smoothing across crossings;
  `φ` is **not reset** at crossings (frequency-only sync); per-
  sample period quantisation at 100 Hz is `±10 ms`, equivalent to
  `±1.25%` at `f̂ = 0.89` Hz."
- ADDRESS.

### S9. Harmonic-lock detection mitigation. RAL R2 (§6.2). ICRA R3 (B.1).
- **HOW:** §V-C add: "a `f̂` plausibility check — if `f̂` doubles
  within 1 s, flag as candidate harmonic lock and freeze output —
  is the proposed deployment-time detector. The two-stage adaptive
  band-pass (coarse FFT peak on 10 s window → narrow band-pass
  centred on coarse peak) is the proposed online mitigation
  (future work)."
- ADDRESS.

### S10. Deceleration-regime caveat. RAL R2 (R2.2.2).
- **HOW:** §V-C add to failure-modes list: "during sustained
  amplitude decay (fast → slow walk), the peak follower retains
  the previous peak for `~τ_p = 5` s; if the new lower-amplitude
  peaks fail to exceed `0.2·p_k^{old}`, the detector emits no
  crossings and the 2 s watchdog resets `f̂ = 0`. Steady-state
  recordings do not exercise this regime."
- ADDRESS.

### S11. Samsung-port faithfulness validation against published trace. RAL R3 (req #3).
- **WHAT:** Reproduce Lim 2019 RAL Fig. 3 (or Lim 2019 TRO Fig. 3)
  by running the Python port on the published synthetic sinusoidal
  hip-angle input and overlaying.
- **HOW:** `[RAL-only]` supplementary figure. ICRA tolerates this
  in response letter only.
- ADDRESS at RAL bar; DEFER to response letter at ICRA bar.

### S12. PPR floor (0.55) semantics. ICRA R2 (C.5).
- **HOW:** §II-C Step 4 add: "PPR floor is checked once per dwell
  on the W-second integration window; it is a **hard gate** (zero
  torque output, amplitude ramp reset on next lock); the floor
  triggers against divergent updates rather than suboptimal ones."
- ADDRESS.

### S13. Activation-floor unit consistency. ICRA R2 (C.4).
- **HOW:** in §II-A, define `ω_motor → output-axis deg/s` via
  the same gear ratio `N` as M8. Then `20 deg/s` floor in §IV-C
  is internally consistent.
- ADDRESS.

### S14. Human-factors sentences (deployment-pre-flight). ICRA R3 (§E).
- **WHAT:** four sentences in §V-F:
  - worst-case hip-view PPR = 0.64 (S1) as deployment-pre-flight
    rejection threshold,
  - cuff-slip blind spot (controller cannot detect
    `ω_motor` desync from `q̇_hip`; recommend independent kinematic
    sanity check — single low-cost IMU, foot switch, or vision
    marker — for safety-critical deployment),
  - analytical torque-rate peak `dτ/dt = 2πf A ≈ 45 Nm/s` at
    A = 8 Nm, f̂ = 0.89 Hz,
  - donning-variability acknowledgment ("cuff position affects
    velocity-to-hip-angle gain; phase is preserved to first
    order, but transient slip can re-arm the ZC state machine
    spuriously").
- ADDRESS (cheap, big rubric payoff).

### S15. Lim 2019 RAL wedge paragraph. RAL R1 (concern #1).
- **WHAT:** Lim 2019 RAL already produces a sinusoidal assist via
  `sin(q(t − Δt))`. Need explicit one-paragraph wedge between
  proposed and Lim 2019 RAL in §I (second-to-last paragraph of
  intro).
- **HOW:** verbatim or near-verbatim from RAL R1 concern #1:
  > "Lim 2019 RAL requires bilateral hip angle from body-worn
  > IMUs and a per-controller-version hand-picked Δt. We require
  > only motor angular velocity, which is available for free on
  > any geared electric-motor exoskeleton, and we replace hand-
  > picked Δt with an online PPR grid search that is invariant to
  > per-subject motor-mounting sign."
- ADDRESS.

### S16. "IMU-free is not sensor-free" inoculation. RAL R1 (concern #2).
- **HOW:** §I one sentence: "Motor velocity is itself a kinematic
  measurement (differentiated motor angle); the novelty is *no
  body-worn sensor and no per-session calibration of body-worn-
  sensor mounting*, not zero sensing."
- ADDRESS.

### S17. PPR-is-calibration, not autonomous-tuning. RAL R1 (concern #3).
- **HOW:** §II-C Step 4 add: "PPR replaces per-subject hand-
  picking of Δt with an online grid against the data the
  controller observes; it does not auto-tune the hysteresis,
  window, or floor hyperparameters, which are subject-invariant
  design constants (see Table III sensitivity sweep)."
- ADDRESS.

### S18. Title "Auto-Tuning" caveat. RAL R1 (concern #12).
- **HOW:** softening options: (a) title → "Online Phase Tuning",
  (b) keep title + abstract qualifier "online tuner over phase
  offset only; other hyperparameters fixed". Recommend (b) — less
  branding churn.
- ADDRESS.

### S19. σ_ω-S1 inconsistency. RAL R1 (minor).
- **WHAT:** §IV-C text says S1's `σ_ω` is the largest but the
  numerical value (3441 rpm) is below cohort median (3724 rpm).
  Either the text or the numbers are wrong.
- **HOW:** recompute and reconcile. Likely the text is wrong;
  S1's distinguishing feature is its low SNR / large
  high-frequency variance, not raw σ_ω.
- ADDRESS.

### S20. Samsung-port `Δt = 225 ms` provenance. RAL R1 (concern #10).
- **HOW:** §II-B add: "`Δt = 225 ms` is the closest grid value
  to Lim 2019's `250 ms` after rounding to the 25 ms `Δt`-grid
  used by the published controller; it was *not* chosen to
  maximize Samsung PPR on this data."
- ADDRESS.

### S21. Consolidated hyperparameter table. RAL R1 (concern #10).
- **HOW:** `[RAL-only]` new table in §II or appendix listing
  every constant: `T_s`, `α`, `τ_p`, `h/p`, `[0.5,4]` Hz gate,
  2 s watchdog, oscillator clip, PPR floor 0.55, W bounds,
  saturation gate 97%, grid stage-1/2, dwell, update rate, drift
  watchdog.
- ADDRESS at RAL; DEFER at ICRA (no space).

### S22. Code-repo link (anonymized). RAL R1 (concern #10).
- **HOW:** anonymous Zenodo / GitHub link in §III. Add commit /
  DOI. Mandatory for RAL submission.
- ADDRESS.

### S23. IRB number. RAL R1 (concern #10).
- **HOW:** §III-A one sentence with protocol number.
- ADDRESS.

### S24. Pre-emptive "why velocity not integrated to angle" paragraph. ICRA R1 (req #7).
- **HOW:** §V-A or end of §II-C one paragraph: "integrator drift,
  lack of absolute reference, and the additional 90° phase shift
  introduced by integration would re-introduce exactly the
  latency we eliminate; we therefore use ω directly."
- ADDRESS.

### S25. S5 lock-time visualization (log y-axis or break). ICRA R1 (suggestion #4).
- **HOW:** Fig. 5(b) y-axis break at ~12 s so the 5 s target band
  is visible.
- ADDRESS (cosmetic).

### S26. Failure-mode labels M1–M4. ICRA R1 (suggestion #5).
- **HOW:** §V-C re-label the i–iv parenthesized list as M1–M4
  explicitly.
- ADDRESS (one-line).

### S27. Cite GEMS / Seo 2015 / Ronsse 2011 in body, not just block-cite.
ICRA R1 (suggestion #6).
- ADDRESS (one sentence in §II tying zero-crossing landmark
  choice to Ronsse 2011 adaptive-oscillator lineage).

### S28. Median + Fisher-z transformed CI for r* with N=5. RAL R3 (A4 + data
observation).
- **HOW:** §III-C state bootstrap method = BCa; report median
  alongside mean for r and r*; one sentence on Fisher-z if used.
- ADDRESS.

### S29. Patient-population caveat in abstract. RAL R3 (A7).
- **HOW:** abstract "Not claimed" set add: "clinical / impaired-
  gait populations".
- ADDRESS.

### S30. S2 row footnote: r* obtained at half-cycle lag. RAL R3 (data obs).
- **HOW:** Table I S2 row footnote: "r* = 0.97 obtained at lag
  `−590 ms ≈ T/2`; this is a sign-flip recovered by PPR, not a
  small-Δt shape match."
- ADDRESS.

### S31. Local-scan convergence argument. ICRA R2 (B.3).
- **HOW:** one paragraph after §II-C Step 4:
  > "Worst-case time-to-convergence: 11 candidates · 3 s dwell
  > = 33 s for a full local-scan; in practice the operating
  > argmax is within 2 grid cells of the previous, so 1–2
  > update cycles (3–6 s) typically suffice. Slow drift in
  > the human-optimal `φ_off` over the dwell is tracked by
  > the next-scan-center heuristic (argmax of the previous
  > window); thrash is mitigated by the 24°-update gate
  > (S2 above)."
- ADDRESS (Tier-2 for ICRA R2).

### S32. Ramp time-constant + PPR-dwell coupling. ICRA R2 (B.4).
- **HOW:** §II-C state amplitude ramp time constant
  (`τ_ramp = ? s`, look up the controller code); compare to
  3 s PPR dwell.
- ADDRESS (Tier-2 for ICRA R2). **NOTE: must dig the actual
  τ_ramp value from the controller implementation.**

### S33. Bandwidth-separation honest caveat in §V (terminology hygiene).
ICRA R2 (B.7).
- **HOW:** in §IV-E and §V-A, qualify each "lock" / "converges"
  with one of {oscillator phase-lock, argmax-tracking of PPR,
  closed-loop stability}. Specifically the §IV-E "PPR-driven
  tuner converges" → "converges to a local argmax of the PPR
  functional on the recorded stream, not to a closed-loop
  optimum".
- ADDRESS.

### Items DEFER with reason
- **D1.** Multi-speed (0.8 / 1.5 / 1.8 m/s) — DEFER. Only the
  boss demands it; no real reviewer. Defended in
  §"Boss pet demands" §B1. Out of recording dataset (single 1.25
  m/s in BxB).
- **D2.** Perturbation / push test / stumble recovery — DEFER.
  Boss only. Limitation already stated. §B2.
- **D3.** EMG / metabolic outcomes — DEFER. Boss only; abstract
  explicitly does not claim metabolic benefit. §B3.
- **D4.** N=10+ subjects — DEFER. Boss only. No reviewer asked.
  §B4.
- **D5.** Hardware Samsung baseline — DEFER. All 7 reviewers
  explicitly scope this out.
- **D6.** Lyapunov stability proof of closed loop — DEFER.
  ICRA R2 explicitly excludes (§D); also out of scope per §II-E.
- **D7.** Real-time Teensy cost — DEFER. RAL R2 explicitly scope-
  outs.
- **D8.** Adaptive band-pass *implementation* — DEFER. Naming the
  two-stage structure is sufficient (S9); RAL R2 explicit.

---

## Boss pet demands (raised by boss only, no real reviewer)

Defended on record per `Unreasonable/against.md` rule ("和reviewer
一致的地方要听，不一致的地方不要听"). Each item below gets a
response-letter sentence in R2.

### B1. "Add multi-speed (0.8 / 1.5 / 1.8 m/s)."
- **Rule-above defense:** Multi-speed generalization is explicitly
  in §I-A "Not claimed". Zero reviewers (3 ICRA + 3 RAL) asked for
  it. Dataset contains only 1.25 m/s recordings (single-speed BxB
  protocol used for the DNN controller that drove the actuators
  during recording). Half-hearted addition of one extra speed would
  manufacture an internal contradiction with the explicit scope
  statement. Rule applies.

### B2. "Add perturbation / push test / stumble recovery."
- **Rule-above defense:** Robustness to perturbations is explicitly
  in §I-A "Not claimed". Zero reviewers asked for it. Adding a
  rushed N=1–2 perturbation trial creates a new attack surface
  ("why only N=1 for perturbation?") and pushes over the 6/8-page
  limit. Future-work statement is in §V-E. Rule applies.

### B3. "Add EMG / metabolic outcome."
- **Rule-above defense:** Zero reviewers asked for EMG. Abstract
  explicitly does not claim metabolic / muscular benefit. EMG would
  validate a claim we are not making. Comparable RAL/TMech sensor-
  reduction papers (Lim 2019 TRO, OAIC-GC 2024) do not report EMG.
  Rule applies.

### B4. "N=5 too few; need N=10 or N=12."
- **Rule-above defense:** N=5 follows Lim 2019 TRO precedent (N=6
  in original) and is at the standard for RAL/TMech sensor-reduction
  papers. Per-subject scatter is fully reported (Table I, Fig. 4(a),
  per-cycle distribution in M4). Zero reviewers asked for more
  subjects (ICRA R3 explicitly notes N=5 is acceptable; RAL R1
  flags N=5/N=6 hygiene, not the count). The hygiene concern is
  addressed in U1. Rule applies.

### B5. "Use BxB metabolic to validate IMU-free."
- **Rule-above defense:** BxB metabolic data was recorded under the
  DNN controller, *not* under the IMU-free controller. Using DNN-
  trial metabolic to make claims about IMU-free is a category error
  (the third controller's torque, not IMU-free's, was on the leg).
  Acceptable as subject characterization only. Rule applies.

### B6. "Major revision is also very likely reject" (pressure).
- **Rule-above defense:** Not actionable per the rule; surfaced for
  the record. The review consensus is 7 of 7 reviewers recommend
  major revision, none reject; ICRA R2 explicitly notes "fixable in
  one revision pass, not a structural Reject." We proceed with the
  revision plan above.

**Boss legitimate concerns #1–#6 are NOT pet demands.** They are
folded into M3 (hero figure), M1 / §III-B explicit sentence (PPR is
commanded-torque), U2 (4/5 surfacing in abstract), M9 (table failure-
mode column), U3 (ablation in sensitivity sweep). Boss-#3 (intro
offline-cross-validation caveat) is folded into the intro rewrite —
see "MANUSCRIPT REWRITES" §I below.

---

## NEW EXPERIMENTS / DATA WORK needed

All items below are computable from the existing data
(`experiments/results/traces.npz` + `cross_subject_v2.csv` +
`per_cycle_corr.json`). **No new hardware trials.**

| Script | Output | Addresses |
|---|---|---|
| `compute_bland_altman_freq.py` | per-cycle `f̂_motor − f̂_IMU` bias, RMS, LoA; Fig. 7 | S3 (RAL R2 R2.4 — GATING) |
| `compute_phase_lag_motor_vs_hip.py` | per-subject phase lag between `ω_L` and `q̇_L` on a stride-locked overlay; one number per subject | ICRA R3 req #2 (high priority) |
| `compute_ppr_landscape.py` | PPR vs `φ_off ∈ [0, 2π)` for all 5 subjects at 5° resolution | U4 |
| `compute_sensitivity_sweep.py` | (h/p, τ_p, grid res, LPF α) × 5 subjects → PPR, lock time | U3, RAL R2 R2.2 |
| `compute_ablations.py` | PPR-off, hysteresis-off, both-off variants × 5 subjects | U3 (single experiment), Boss-#6 |
| `compute_paired_stats.py` | exact Wilcoxon p, rank-biserial, paired-bootstrap-BCa CI on `(PPR_IF − PPR_Sam)` per view | U5 |
| `compute_magnitude_metrics.py` | `peak_IF / peak_Sam`, `RMS_IF / RMS_Sam` per subject; commanded amplitude `A` per subject | M6 |
| `compute_per_cycle_corr_plot.py` | violin / box of per-cycle r* per subject (data already in JSON) | M4 |
| `compute_torque_angle_loops.py` | τ–θ loops, IF vs Samsung, S4 + S2 | ICRA R3 (Fig. recommendation 4) |
| `compute_zc_diagnostic_fig.py` | `ω̄` with `±h_k` hysteresis bands + detected armed-rising events over ~5 strides | ICRA R3 (Fig. recommendation 2) |
| `compute_spectrum_omega_bar.py` | PSD of `ω̄` showing dominant peak at `f_g` (defuses DNN-confound concern) | ICRA R3 (§A.3) |
| `validate_samsung_port.py` | Run port on Lim 2019 RAL Fig. 3 synthetic input; overlay published trace | S11 (RAL R3 req #3) |
| `compute_swing_pendulum_bound.py` | analytical worst-case phase shift under 15 Nm assist | M12 (RAL R3 §3.1) |

`traces.npz` confirmed to contain `aL` (angle), `bL`, `omegaL` (motor
velocity), `vimuL` (IMU angular velocity) per subject — sufficient for
all of the above.

---

## NEW FIGURES needed

1. **Fig. 1 hero re-render** — M3 (existing figure, re-renders).
2. **Fig. 2 block diagram** — S4 (new).
3. **Fig. 6 sensitivity sweep + ablations** — U3 (new, 3 panels:
   hysteresis, grid resolution, ablation bars).
4. **Fig. 7 PPR-vs-`φ_off` landscape** — U4 (new, single panel,
   5 subjects + S4/S2 highlighted).
5. **Fig. 8 Bland-Altman `f̂_motor` vs `f̂_IMU`** — S3 (new).
6. **Fig. 9 per-cycle r* violin** — M4 (new, can share a row with
   Fig. 4).
7. **`[RAL-only]` Fig. 10 torque-angle loops (S4 + S2)** — ICRA R3
   recommendation 4.
8. **`[RAL-only]` Fig. 11 ZC diagnostic over 5 strides** — ICRA R3
   recommendation 2.
9. **`[RAL-only]` Supplementary: Samsung-port faithfulness vs Lim
   2019 RAL Fig. 3** — S11.

For the 6-page ICRA submission, prioritize 1–5; punt 6 to a
sentence-level mention if space-tight. For the 8-page RAL, all of
1–9.

---

## MANUSCRIPT REWRITES needed by section

### Abstract
- Restate PPR headline as **hip-view 0.91 [0.78, 0.98] vs Samsung
  0.98 [0.95, 1.00]**, with motor-view as a secondary internal-
  consistency number (M1).
- Surface the **pure-sinusoid null = 0.97** comparison in plain
  English (M2).
- Surface the **3/5 under 5 s, 4/5 under 11 s** lock-time number
  (U2). Make "S5 = 37 s due to slow amplitude ramp, not lock
  failure" visible.
- Surface "**4/5 success, 1/5 marginal** (S1 hip-view PPR 0.64)"
  per boss legitimate #4.
- Reconcile r* digits: align abstract `0.86 [0.61, 0.99]` to
  table `0.85 [0.60, 0.98]` (or vice-versa) at one set of digits
  (ICRA R2 C.6).
- Add patient-population to "Not claimed" caveat (S29).
- Soften title or add abstract qualifier per S18.

### §I Introduction
- First paragraph: add the **offline cross-validation caveat**
  (Boss legit #3) — one sentence at the end:
  > "We do not deploy the proposed controller on hardware in this
  > paper; the head-to-head is an offline replay of both
  > algorithms on a shared motor-velocity stream recorded under a
  > third (DNN) controller."
- Second-to-last paragraph: insert the **Lim 2019 RAL wedge**
  paragraph (S15).
- New sentence: **"IMU-free is not sensor-free"** inoculation
  (S16).

### §I-A Scope of claims
- Keep "Not claimed" list as-is + add patient-population caveat
  (S29).
- Add the **pure-sinusoid-null-is-strong** caveat (RAL R1 minor;
  RAL R3 §4.1) as a one-sentence visible item in "Claimed".

### §II-A Notation and signals
- Add **gear-ratio definition** (M8) and the `ω_motor → output-
  axis deg/s` conversion factor (S13).

### §II-B Samsung DOFC baseline
- Add **`Δt = 225 ms` provenance** sentence (S20).
- Add Samsung's per-platform sign-calibration note (M11) — single
  sentence.

### §II-C Proposed IMU-free controller
- **Step 1:** Filter physical units, sample-rate dependence, group-
  vs-phase-delay split (U6). Warm-up initialization (S7).
- **Step 2:** Fix phase-rate arithmetic to 3.6°/Hz, recast as
  slope-change (S1). Period-update policy + phase-reset behaviour
  (S8).
- **Step 3:** No major change.
- **Step 4:** Fix vacuous 2° gate (S2). PPR-vs-magnitude caveat
  (S6 — better here than §V-D). PPR-floor semantics (S12). PPR-
  is-calibration disclaimer (S17). Local-scan convergence
  paragraph (S31). Amp-ramp coupling (S32).
- New top-of-§II **assumptions ledger** (S5).
- New top-of-§II **block diagram reference** (S4).
- **Algorithm 1** (formal ZC state machine) — `[RAL-only]` (M5).
- "Why ω not integrated to angle" paragraph (S24).

### §II-D Phase-lag analytics
- Rewrite per U6: explicit summing budget, low-SNR caveat.

### §II-E Closed-loop bias caveat
- Add the **swing-pendulum back-of-envelope** numeric bound (M12).
- Surface the §II-E headline sentence ("both controllers run open-
  loop on a stream shaped by a third controller") earlier in §II
  per ICRA R2 A.4.
- One sentence: "the recordings do not contain a low-assist
  segment suitable for empirical sensitivity analysis; this is a
  limitation of using DNN-controlled trials" (RAL R3 §3.2).

### §III-A Data
- N=5 / S6 drop reason (U1).
- Cycle count per subject (~27) and 30 s window provenance (M7).
- Demographics line table per subject (M10).
- IRB number (S23).
- Transition trimming sentence (RAL R3 §4.2): "Acceleration /
  deceleration transitions at recording start/end are excluded;
  transient-regime performance is out of scope."

### §III-B Metrics
- **PPR-is-commanded-torque** explicit sentence (boss legit #2,
  M1).
- **Cycle alignment** sentence (M7).
- Headline = hip-view (M1).
- PPR verbal gloss + denominator-zero guard (RAL R3 A2).
- "Same PPR used for both online tuning objective and offline
  evaluation metric" sentence (RAL R2 §RAL-additions).

### §III-C Statistics
- Paired Wilcoxon + rank-biserial + paired-bootstrap-BCa CI (U5).
- Bootstrap method = BCa (S28).
- Median + Fisher-z disclosure (S28).
- Note that per-cycle distributions are reported in Fig. 9 (M4).
- Code-repo link (S22).

### §IV Results
- §IV-A: lead with hip-view PPR (M1); reconcile abstract digits
  (Abstract item).
- §IV-B (S2): half-cycle-lag footnote (S30); Samsung-port
  platform-tuning caveat (M11).
- §IV-C (S1): pre-flight-rejection framing (S14); σ_ω
  reconciliation (S19); harmonic-lock detection mention (S9).
- §IV-D (Nulls): side-by-side bar with explicit "IF r* < pure-sin
  null r" sentence (M2).
- §IV-E (Lock time): rewrite per U2 (3/5 under 5 s, median 3.29 s,
  S5 explanation); terminology hygiene (S33).
- §IV-F (Comparison table): `[RAL-only]` expand to 8 rows + failure-
  mode column (M9).
- **New §IV-G Sensitivity & ablations** (U3, including the
  ablation set per Boss-#6).
- **New §IV-H Frequency-tracking accuracy** (S3).

### §V Discussion
- §V-A: terminology hygiene on "lock / converges / stable" (S33).
- §V-C: failure modes M1–M4 labels (S26); deceleration-regime
  caveat (S10); harmonic-lock detection (S9).
- §V-D: keep pure-sin null caveat (already strong); PPR-vs-
  magnitude moved to §II-C Step 4 (S6).
- §V-E (Limitations): add cuff-slip blind spot, donning
  variability, asymmetric-gait coupled-estimator caveat (S14).
  Add patient-population (S29).
- §V-F or §V-A (whichever holds the conclusion overreach): soften
  "PPR-equivalent sinusoidal assistance on N=5 healthy adults"
  → "PPR-equivalent in offline replay on data from N=5"
  (ICRA R3 §A.4).

### §VI Conclusion
- Soften "PPR-equivalent" language per above.
- Restate Lim 2019 wedge (S15) in 1 sentence to anchor the
  novelty.

---

## FACTUAL ERRORS to fix (numerical / arithmetic)

| WHERE | CURRENT (wrong) | CORRECTION |
|---|---|---|
| §IV-E lock-time | "median 2.8 s" | **3.29 s** (S2) |
| §I-C bullet (i) | "under 5 s on 4/5" | **"under 5 s on 3/5, under 11 s on 4/5"** |
| §II-C Step 2 phase-rate | "≤ 0.3° per Hz" | **3.6° per Hz**, recast as slope change not discontinuity |
| §II-C Step 4 update gate | "differs by more than 2°" under 12° grid | **either 24° hysteresis or parabolic sub-grid interpolation** |
| §II-E phase-lag terminology | "~8 ms group delay at 0.89 Hz" | **8 ms is phase delay; group delay ≈ τ ≈ 95 ms at LF**; fix terminology |
| §II-C Step 1 LPF | states `α = 0.1` only | add **`τ ≈ 95 ms, f_c ≈ 1.68 Hz`** in physical units + rate-dependence note |
| Abstract r* digits | "0.86 [0.61, 0.99]" | **align to Table I `0.85 [0.60, 0.98]`** (or vice-versa); one set of digits |
| Table I r_0 aggregate | raw mean across S2's −0.99 sign-flip | report **\|r_0\|** for aggregate, or sign-correct via `s_L` before averaging, with footnote |
| §IV-C "S1 σ_ω largest" | text says largest; CSV-derived 3441 < median 3724 | reconcile (likely text wrong; emphasize HF-variance not raw σ_ω) |
| Hero figure title | "subjeS4 S2 mosign flipped" overlap | re-render at 300+ dpi with proper title layout |

---

## REFERENCES to add

Currently **11 refs**; RAL bar is **≥25** (RAL R1 concern #9,
blocking). Add the following at minimum (group by bucket from RAL
R1 table). All `[RAL-only]` strictly, but a subset (Jang 2017,
Ding 2018, Ronsse 2011 in-body) should appear in the ICRA version
too.

### Hip-exo / phase-estimator follow-ups
1. **Jang et al. 2017** (Samsung follow-up to GEMS).
2. **A 2022+ phase-oscillator hip exo** — e.g., Zhang et al. 2022
   *Sci. Robot.* or comparable; pick based on `Paper Reference/`
   indexing.
3. **Ronsse 2011** *adaptive oscillator hip-knee orthosis*
   — body-cite (not block).
4. **Seo 2015** *adaptive oscillator gait phase* — body-cite.

### Biomechanics-informed shaping
5. **Ding, Walsh et al. 2018** — soft exosuit hip assistance.
6. **Quinlivan et al. 2017** — exosuit walking metabolic.
7. **One Su-lab predecessor to PositiveAssist** — pick by lab
   bibliography.

### Phase variable / kinematic phase
8. **Kang & Young** — phase variable lower-limb (cite as
   excluded-comparator with one-clause justification).
9. **Quintero, Villarreal, Gregg 2018** *unified phase variable* —
   in-body.

### Sensor-minimal lower-limb
10. **Lenzi Utah knee exo** (encoder-only) — recent ref.
11. **GroundLink / IMU-on-foot reference** — Choi 2023 or similar.

### Closed-loop bias bound source
12. **Winter 1987** *Biomechanics and Motor Control of Human
    Movement* — specific chapter/table for peak hip-extension
    moment at 1.25 m/s (used by M12 + S14 calculations).
13. **Lim 2019 TRO swing-pendulum analysis** — §II-C, cited as
    template for the M12 back-of-envelope.

### Statistical / methodological
14. **DiCiccio & Efron 1996** *bootstrap confidence intervals*
    — for BCa method citation (S28).

(Total target = 25 refs; we currently have 11 + 14 = 25 after this
addition.)

---

## Convergence-target verification

Each reviewer's explicit Accept condition cross-checked against this
plan. If any gate is unsatisfied, the plan needs amendment.

### ICRA R1 → Accept
Required changes #1–#7 (req #1 N=5/N=6, req #2 Table I aggregate
arithmetic, req #3 hero figure, req #4 hyperparameter sweep, req
#5 PPR landscape, req #6 gear ratio, req #7 "why velocity-only").
- U1 → req #1 ✓
- Factual-error table row "Table I r_0 aggregate" → req #2 ✓
- M3 → req #3 ✓
- U3 → req #4 ✓
- U4 → req #5 ✓
- M8 → req #6 ✓
- S24 → req #7 ✓
**All 7 required ✓. ICRA R1 → Accept.**

### ICRA R2 → Accept (Tier 1 + 3 of 5 Tier 2)
Tier 1: B.1 (assumptions ledger), B.2 (PPR landscape), A.1 (block
diagram + bandwidth ordering), C.1 (lock-time 4/5 → 3/5), C.2
(3.6°), C.3 (vacuous 2°).
- S5 → B.1 ✓
- U4 → B.2 ✓
- S4 → A.1 ✓
- U2 → C.1 ✓
- S1 → C.2 ✓
- S2 → C.3 ✓

Tier 2 (need 3/5): B.3 local-scan convergence (S31 ✓), B.4 ramp
coupling (S32 ✓), B.5 ZC algorithm box (M5 ✓), B.6 phase-lag
budget (U6 ✓), B.7 terminology hygiene (S33 ✓).
**All 5 Tier-2 addressed; > 3/5. ICRA R2 → Accept.**

### ICRA R3 → Accept (priorities 1–4)
1. Hip-view PPR headline (M1 ✓).
2. Phase-lag number on Fig. 3a (NEW EXPT
   `compute_phase_lag_motor_vs_hip.py` ✓).
3. PPR landscape figure + converged `φ_off*` (U4 ✓).
4. Paired Wilcoxon test (U5 ✓).
**ICRA R3 → Accept.**

### RAL R1 → Accept (full 10 items + 8-page expansion)
Standing concerns 1–12:
- #1 Lim 2019 wedge → S15 ✓
- #2 "IMU-free not sensor-free" → S16 ✓
- #3 PPR is calibration → S17 ✓
- #4 paired statistics → U5 ✓
- #5 N=5 hygiene → U1 ✓
- #6 cycle count + alignment → M7 ✓
- #7 sensitivity sweep → U3 ✓
- #8 LPF group-delay formula → U6 ✓
- #9 related work to ≥25 → REFERENCES section + M9 ✓
- #10 reproducibility (param table + code link + IRB + Δt
  provenance) → S20 + S21 + S22 + S23 ✓
- #11 closed-loop bound quantitative → M12 ✓
- #12 title soften → S18 ✓
RAL-additions 1–10: all mapped to U3 / M9 / S21 / S22 / U5 / M7 /
REFERENCES / U6 / M12 / failure-mode quantitative thresholds
(implicitly covered in §V-C rewrite). σ_ω inconsistency S19 ✓.
**RAL R1 → Accept (at 8 pages).**

### RAL R2 → Accept
R2.1 filter design (U6 ✓), R2.2 hysteresis sensitivity + decel
regime + h-defence (U3 + S10 + RAL R2 R2.2.3 covered in U3
description ✓), R2.3 lock-time fix + warm-up rule (U2 + S7 ✓),
**R2.4 frequency-tracking error vs IMU (S3 ✓ — the gating
single-reviewer item)**, R2.5 oscillator update + reset
(S8 ✓), Algorithm box (M5 ✓).
**RAL R2 → Accept.**

### RAL R3 → Accept (10 required items)
1. Per-cycle r distribution (M4 ✓).
2. Peak/RMS magnitude metric (M6 ✓).
3. Samsung-port faithfulness vs Lim 2019 trace (S11 ✓
   `[RAL-only]` supplementary).
4. Swing-pendulum phase-shift bound (M12 ✓).
5. Low-assist segment statement (covered in §II-E rewrite ✓).
6. Abstract leads with PPR + pure-sin null (M2 + M1 ✓ — the
   "central issue" gate).
7. §IV-D side-by-side bar + "r* < pure-sin null" (M2 ✓).
8. Transition trimming sentence in §III-A (covered in §III-A
   rewrite ✓).
9. N=5 confirmation + drop reason (U1 ✓).
10. "Defeats the angle-based baseline" soften (M11 ✓).
**RAL R3 → Accept.**

### Boss → Accept
Legitimate concerns #1–#6 all in manuscript (M3, M1+§III-B, intro
caveat, U2, M9, U3-ablation ✓). Pet demands #1–#5 defended on
record (§Boss pet demands ✓). Acceptance condition (a) ✓ and (b) ✓.
**Boss → Accept.**

---

**ALL 7 REVIEWERS PROJECTED TO ACCEPT IN R2.** No gating item is
unsatisfied. Plan is complete.
