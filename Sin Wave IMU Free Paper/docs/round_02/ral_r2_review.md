# RAL Reviewer #2 — Round 2 Critique

**Manuscript**: *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity
Phase Lock and Positive-Power-Ratio Auto-Tuning* (ICRA-format, 8 pp,
$N=5$), v0.2.
**Reviewer role**: Signal processing & estimation lens (per
`docs/reviewer_rubrics/ral_reviewer_2.md`).
**Editor constraint**: No new hardware experiments. All requests must be
satisfiable from the existing recordings.
**Verdict**: **Major revision.** The two largest R1 gating items —
frequency-tracking error against IMU ground truth (R2.4.0) and explicit
filter physical units (R2.1) — are addressed. The peak-follower equation,
warm-up policy, stop policy, deceleration regime, lock-time CSV
reconciliation, S1 harmonic-lock disclosure, and period-update / phase-
reset policy are all now stated. **However, an independent recomputation
of the LPF phase delay at $f_g = \SI{0.89}{Hz}$ contradicts the
$\SI{8}{ms}$ value in §II.C / §II.E, which in turn is what makes the
phase-lag budget appear to bracket the empirical $\SI{50}{-}\SI{80}{ms}$
band.** This is a signal-processing arithmetic error that I am obliged
to flag at this lens. Three smaller items (algorithm pseudocode still
TODO, S3 frequency-tracking anomaly not addressed, sensitivity sweep is
1D rather than 2D) push to major rather than minor.

---

## 0. Summary judgment

Round-2 progress relative to round 1 is substantial:

- **R2.1 (filter units)** — $\tau \approx \SI{95}{ms}$, $f_c \approx
  \SI{1.68}{Hz}$, sample-rate reparameterisation $\alpha' = 1 -
  e^{-T_s'/\tau}$, group-vs-phase-delay distinction are all in §II.C.
  Round-1 cross-cut "Fail" $\to$ now mostly addressed *terminologically*.
  **But the numerical value of the phase delay itself is wrong by an
  order of magnitude.** See §1 below.
- **R2.2 (hysteresis)** — Peak-follower equation present (Eq.~2). $0.2$
  vs.\ PositiveAssist's fixed $h = 3^\circ$ comparison: implicit via
  "amplitude scales with cadence." Deceleration regime named explicitly
  in §V.C (M5). Sensitivity sweep is 1D in three single axes with sparse
  grids and no $\tau_p$ sweep — partial, not the 2D grid asked for.
- **R2.3 (lock time)** — CSV/text reconciled: median $\SI{3.29}{s}$ (S2);
  $3/5$ under $\SI{5}{s}$; $4/5$ under $\SI{11}{s}$; S5 attributed to
  amplitude-floor gate not estimator. Warm-up policy declared. Stop
  policy retained. **Accepted on this axis.**
- **R2.4 (IMU ground truth)** — Bland-Altman now reported on $122$ paired
  cycles. Cohort bias $\approx 0$, RMS $0.016\,\si{Hz}$, LoA
  $\pm 0.06\,\si{Hz}$, median absolute period error $\SI{10}{ms}$.
  This is the round-1 gating item and it is satisfied at the cohort
  level. **One per-subject anomaly (S3) is not flagged in §IV.F.**
  Noise / dropout / outlier perturbation analyses still absent — revise,
  not block.
- **R2.5 (oscillator / period update)** — Single-sample $\hat f_k = 1/
  \Delta T_k$ (Eq.~3 + surrounding text), frequency-only sync (no phase
  reset), $\pm \SI{10}{ms}$ quantisation acknowledged. All three R1
  ambiguities resolved. **Accepted on this axis.**

The verdict trips on §1 (phase-delay arithmetic) and the unfilled
algorithm-box / S3 / 2D-sweep / pseudocode TODOs. None of these requires
new hardware data.

---

## 1. R2.1 — Filter design: cutoff, group delay, **and a phase-delay arithmetic error**

### 1.1  What v0.2 now correctly states

Lines 253–261 give $\tau \approx \SI{95}{ms}$, $f_c \approx \SI{1.68}{Hz}$,
the rate-dependent reparameterisation, and the
group-delay-vs-phase-delay distinction in words. The terminological R1
complaints are addressed.

### 1.2  The arithmetic error in the phase-delay number — blocking

Lines 257–261 assert

> "the quantity that enters the phase-lag budget is the *phase delay* at
> the gait fundamental, $\tau_\phi(f_g) \approx \SI{8}{ms}$ at $f_g =
> \SI{0.89}{Hz}$."

This number is wrong. Recomputing for both the continuous-time
approximation $H(s) = 1/(\tau s + 1)$ with $\tau = \SI{94.9}{ms}$ and
the actual discrete IIR $H(z) = \alpha/(1 - (1-\alpha)z^{-1})$ with
$\alpha = 0.1$, $T_s = \SI{10}{ms}$:

- $\omega = 2\pi f_g = 5.591\,\si{rad/s}$
- Continuous: $\omega\tau = 0.531$, $\angle H = -\arctan(\omega\tau)
  = -0.487\,\si{rad}$, $\tau_\phi = 0.487 / 5.591 \approx \SI{87}{ms}$.
- Discrete (exact): denominator $1 - 0.9 e^{-j\omega T_s} = 0.1014 +
  j\, 0.0503$, $\angle H = -\arctan(0.0503/0.1014) = -0.460\,\si{rad}$,
  $\tau_\phi = 0.460 / 5.591 \approx \SI{82}{ms}$.

The correct value is **$\tau_\phi \approx \SI{82}{-}\SI{87}{ms}$, i.e.\
about $\SI{8}{samples}$ at $\SI{100}{Hz}$, *not* $\SI{8}{ms}$**. The
"8" in the manuscript appears to be a samples-vs-ms unit confusion
(8 samples = $\SI{80}{ms}$ at $\SI{100}{Hz}$, very close to the correct
$\sim\SI{82}{ms}$). At this signal-processing-reviewer lens I am
obliged to flag it.

### 1.3  Why this matters — the §II.E phase-lag budget no longer balances

Line 391–397, the only quantitative reconciliation of phase lag in the
paper:

$$
\underbrace{56}_{T/4 - \Delta t} + \underbrace{8}_{\text{LPF phase delay}}
+ \underbrace{\le 20}_{\text{ZC quant./sign}} = 64\text{--}84\,\si{ms},
$$

which "brackets the empirical median $|\Delta t^*|$ of
$\SI{50}{-}\SI{80}{ms}$." With the correct LPF phase delay of
$\sim\SI{82}{ms}$ the budget becomes

$$
56 + 82 + \le 20 = 138\text{--}158\,\si{ms},
$$

which lies **well outside** the empirical $\SI{50}{-}\SI{80}{ms}$ band.
The "bracket" claim is therefore an artifact of the $\SI{8}{ms}$ typo.
This is the single most important correction for round 3.

Two possible reconciliations the authors should consider:

1. The empirical $\SI{50}{-}\SI{80}{ms}$ may itself be a *cross-correlation
   lag of the IF-vs-Samsung torque traces*, not a phase-lag accounting of
   IF alone. If so, the budget being compared is the wrong quantity, and
   §II.E should explain what cross-cancels (e.g., Samsung's own
   $\alpha = 0.05$ LPF contributes a comparable phase delay that
   partially subtracts when one differences the two pipelines).
2. The actual residual lag of the IF controller relative to the IMU
   reference is genuinely $\sim\SI{140}{-}\SI{160}{ms}$ and the
   "empirical" comparison number is the *IF-vs-Samsung delay*, not the
   *IF-vs-true-extension-onset delay*. The paper should disambiguate.

I have no quarrel with either resolution being correct in the end — but
the current text presents the wrong arithmetic and an apparent
agreement that the wrong arithmetic produces. Fix the number, then
re-derive what it should be compared against. This is a `\SI{30}{minutes}`
fix in LaTeX.

### 1.4  Line 393 and line 409 propagate the same error

Both the inline equation in §II.E and the caption of Fig.~3 use
"$\SI{8}{ms}$." Both must be updated together.

**Verdict on R2.1: Revise — and the revision is non-cosmetic because
the phase-budget agreement claim collapses without the correction.**

---

## 2. R2.2 — Peak-adaptive hysteresis

### 2.1  What v0.2 now correctly states

- Peak-follower equation **with explicit form** $p_k = \max(|s_k|,
  e^{-T_s/\tau_p} p_{k-1})$ (Eq.~2). Good.
- Period gate is now stated as $[0.5, 4]\,\si{Hz}$ on $\hat f$ (line 275)
  rather than $[0.25, 2]\,\si{s}$ on $\Delta T_k$. These are
  equivalent; one consistent representation is fine. Note that line 21
  of the v0.1 R1 review used the $[0.25, 2]\,\si{s}$ form — please pick
  one and use it everywhere (the table caption uses neither; the rubric
  uses both).
- Deceleration regime named in §V.C as "fifth concern" (lines 916–920):
  $\sim\tau_p = \SI{5}{s}$ memory, watchdog catches it. Acceptable.

### 2.2  Sensitivity sweep is 1D, not 2D — partial

\Cref{tab:sens} sweeps each of $h/p$, $N_\mathrm{cold}$, $\alpha$
independently with three points on each axis. R1 asked for a 2D
$(m, \tau_p)$ grid. The 2D was not done, and $\tau_p$ is not swept at
all. This is partial. Three concrete asks:

1. Add $\tau_p \in \{1, 2, 5, 10, 20\}\,\si{s}$ to \cref{tab:sens} as a
   fourth row group.
2. Include the missing $h/p \in \{0.15, 0.25\}$ and $\alpha = 0.20$
   points already present in the manuscript text but absent from the
   table.
3. *If* space allows, report the 2D $(h/p, \tau_p)$ slice as a single
   appendix figure rather than a table. The point is to show plateau
   *area*, not just plateau width on one axis at a time.

The "operating point sits inside the plateau" wording is slightly
aspirational on $h/p$: the table shows PPR $0.95$ at $h/p = 0.10$
versus $0.93$ at $h/p = 0.20^\star$. The chosen operating point is not
the cohort max; it is *near* the plateau but slightly off-peak. One
sentence acknowledging this would be honest: "The $0.20$ choice trades
$\sim 0.02$ cohort PPR for better resistance to harmonic-lock under
S1-like low-SNR cycles." That converts a slight tension into a
deliberate design margin.

### 2.3  Defence of $0.2$ vs.\ fixed-$h$ prior is still implicit

Lines 270–272: "trades off false-positive rate against missed crossings
under noise." Implicit reference to PositiveAssist's fixed $h = 3^\circ$
is in the related-work table (line 868: "EGC ... energy gate") and the
"Why velocity and not integrated angle" subsection (lines 356–366), but
the *direct* sentence "motor velocity has no fixed-degree analog because
amplitude scales with cadence, hence the need for adaptation" is still
missing. One sentence; revise.

### 2.4  S1 harmonic-lock detection — partial credit, see §6

**Verdict on R2.2: Revise.** Equation present, deceleration named,
warm-up declared (good). Sensitivity sweep 1D not 2D, $\tau_p$ unswept
(partial), $0.2$-vs-prior defence implicit (cosmetic).

---

## 3. R2.3 — Lock-in time and warm-up policy

### 3.1  Lock-time CSV reconciliation

Round-1's "median $\SI{2.8}{s}$" vs.\ CSV's $\SI{3.29}{s}$ mismatch is
fixed. Lines 65–66 and 675–678 now consistently report:

- Median $\SI{3.29}{s}$ (S2).
- $3/5$ subjects under $\SI{5}{s}$ (S2, S3, S4).
- $4/5$ under $\SI{11}{s}$ (adds S1 at $\SI{10.81}{s}$).
- S5 at $\SI{37.35}{s}$ attributed to amplitude-floor gate, not
  estimator failure.

This is a clean reconciliation against
`experiments/results/cross_subject_v2.csv`. **Accept.**

### 3.2  Warm-up policy declared

Lines 278–281: $p_0 = 0$, $\hat f_0 = 0$, $\phi_0 = 0$; first
armed-rising crossing initialises $p$, $\hat f$ remains zero until the
second armed-rising crossing, no torque during warm-up. This is the
exact policy R1 asked for. **Accept.**

### 3.3  Stop policy

Lines 276–277, 372–373, 910–911: $\SI{2}{s}$ no-crossing watchdog
$\Rightarrow$ $\hat f = 0$, torque zero. **Accept.**

### 3.4  Gait-start (standing $\to$ walking) policy

The activation floor (line 370–371: $p_k < \SI{20}{deg/s}$ keeps output
at zero) implicitly handles this. Naming it M1 in §V.C is sufficient.

**Verdict on R2.3: Accept.**

---

## 4. R2.4 — Robustness and IMU ground-truth tracking

### 4.1  The Bland-Altman is now present — round-1 gate cleared

\Cref{fig:bland} reports cohort BA on $122$ paired cycles
(`experiments/results/freq_track.csv` confirms the count: $20 + 23 + 25
+ 25 + 29 = 122$). Cohort bias $\approx 0$, RMS $\SI{0.016}{Hz}$, LoA
$\pm \SI{0.06}{Hz}$. The cohort summary numbers are consistent with
`freq_track_summary.csv` taken row-wise: subject biases
$\{+0.0007, +0.0003, -0.0018, +0.0006, +0.0002\}\,\si{Hz}$, all
near-zero, with subject RMS $\{0.0086, 0.0105, 0.0277, 0.0094,
0.0157\}\,\si{Hz}$. **This is the round-1 gating item. It is
satisfied.**

### 4.2  S3 is a per-subject anomaly that v0.2 does not name

S3's frequency-tracking error is materially larger than the cohort:

- S3 RMS: $\SI{0.028}{Hz}$ vs.\ cohort $\SI{0.016}{Hz}$ ($\sim 3 \times$
  the next-worst subject excluding S5).
- S3 LoA: $[-0.057, +0.053]\,\si{Hz}$ vs.\ cohort $\pm 0.06\,\si{Hz}$.
- S3 median absolute period error: $\SI{30}{ms}$ vs.\ cohort
  $\SI{10}{ms}$.
- Inspecting `freq_track.csv` directly, S3 has cycles with period
  errors of $\pm 50$, $\pm 70\,\si{ms}$ — five samples of error, not
  one-sample quantisation.

The §IV.F text claims "Motor-derived frequency is therefore unbiased and
quantization-limited; it is not the bottleneck of the controller."
**This is true cohort-wide but false for S3.** S3 is 3-sample-quantised
or has an estimator-genuine bias on some cycles. Two paths:

1. Add a per-subject row in a small inline table or a footnote on
   \cref{fig:bland}: "S3 absolute period error median is $\SI{30}{ms}$;
   the cohort summary in this section excludes S3 from the
   'quantization-limited' framing."
2. Investigate (offline, on existing data) whether S3's larger error is
   from missed crossings under low SNR, an IMU-reference-side issue, or
   genuine 3-sample-quantisation. The CSV is right there; this is a
   `<\SI{30}{min}` investigation.

Without this, the "quantization-limited" claim is overgeneralised. At
RAL bar, with $N = 5$ and one subject failing the cohort claim, that
subject must be flagged.

### 4.3  Noise / dropout / single-sample-spike perturbations still absent

Lower-priority R1 items (R2.4.1). Not blocking now that the BA is in
place, but expected. Revise: either lift these from the codebase as a
single appendix figure, or run the trio of one-line scripts on the
existing $\bar\omega(t)$ traces.

**Verdict on R2.4: Revise.** (4.0) cleared (was the blocker). (4.1)
perturbation analyses missing. **S3 anomaly must be flagged** — that
is the new blocking sub-item on this axis.

---

## 5. R2.5 — Continuous-phase oscillator and period-update policy

### 5.1  Single-sample update policy declared

Line 273 / 286: $\hat f_k = 1/\Delta T_k$ updated at each armed-rising
crossing, no smoothing. Line 286: $\phi_{k+1} = (\phi_k + 2\pi \hat f_k
T_s) \bmod 2\pi$. **Accept.**

### 5.2  Phase reset vs. open-loop — disambiguated

Lines 292–293: "The phase is not reset at crossings (frequency-only
sync)." This is the disambiguation R1 asked for. **Accept.**

### 5.3  Sample-rate quantisation acknowledged

Lines 293–295: $\pm \SI{10}{ms}$ period quantisation $\Leftrightarrow$
$\pm 1.25\%$ at $\hat f = \SI{0.89}{Hz}$. **Accept.**

### 5.4  Sensitivity of phase to period error — one sentence missing

R1's R2.5(3) "$\pm 10\%$ period error $\to \pm X^\circ$ phase error at
end of cycle $\to \pm Y\%$ torque-amplitude error via PPR" remains
unstated. Order-of-magnitude: $\pm 10\%$ period over one cycle integrates
to $\pm 36^\circ$ phase by end-of-cycle, which on a $\sin(\phi +
\phi_\mathrm{off})$ torque profile is $\pm \sin(36^\circ) \approx
\pm 59\%$ peak-amplitude error. One sentence in §II.C Step 2 makes the
case that the empirical $\sim 1\%$ period error of \cref{fig:bland}
maps to $\sim 6\%$ amplitude error — well inside the operating margin.

**Verdict on R2.5: Accept with a one-sentence add.**

---

## 6. The S1 $2f_g$ harmonic-lock disclosure

Round-2 v0.2 expanded this:

- **Detection mechanism added** — line 377–379 / 632: "$30\%/\SI{2}{s}$
  gait-frequency drift watchdog … if $\hat f$ jumps by more than $30\%$
  within $\SI{2}{s}$, output freezes pending re-lock." This is the
  $\hat f$-doubling detector R1 asked for. **Accept.**
- **Two-stage adaptive band-pass** — lines 633–635: explicitly named as
  "coarse FFT peak on $\SI{10}{s}$ window $\to$ narrow band-pass
  centered on the coarse peak." The chicken-and-egg of R1's complaint
  is resolved. **Accept.**
- **Deployment pre-flight** — line 627–630: hip-view PPR $\ge 0.7$ floor
  on a $\SI{30}{s}$ characterisation walk. Good operational discipline.
- **Segment provenance** — \cref{tab:results} caption does not yet say
  "S1 row is the recording in which the detector locks to the
  fundamental; an alternate recording locks to $2f_g$." This belongs in
  the table caption. Revise.

**Verdict on §6: Revise — only the table-caption provenance is missing.**

---

## 7. Cross-cutting checks

| Check | R1 status | R2 status |
|---|---|---|
| Filter values in physical units | Fail | **Pass** ($\tau$, $f_c$ given) — but see §1.2 arithmetic error |
| Sample-rate dependence of $\alpha$ flagged | Fail | **Pass** (line 256–257) |
| No "robustness" claim without a breaking perturbation | Fail | **Partial** — S1 harmonic lock and S5 amplitude-floor delay are now disclosed; synthetic noise/dropout/outlier still absent |
| Algorithm box / pseudocode for the state machine | Fail | **Fail** — line 966 still reads `% [RAL-only] Algorithm 1: hysteretic ZC state machine, three-column (state, guard, emit) box.` as a TODO comment. The `algorithm` and `algorithmic` LaTeX packages are loaded (lines 4–5) but no `\begin{algorithm}` block exists. At RAL 8-page bar with a novel-estimator claim this is not optional |

The algorithm-box cross-cut is the single most-visible R1 fail still
unaddressed in v0.2. Even the comment on line 966 marks it as
"[RAL-only]" — but **this is an RAL review**. Add the block.

---

## 8. Items I am *not* asking for (so the response letter does not over-scope)

- New hardware trials, new subjects, new speeds — explicitly out of bounds.
- A Lyapunov proof of the peak follower.
- An implemented adaptive band-pass — naming the two-stage structure
  in §V.D is sufficient at RAL bar.
- Real-time computation cost — that is the systems reviewer.
- Closed-loop hardware validation — correctly scoped out by §II.F.
- Metabolic / biomechanical outcomes — correctly scoped out by §I.A.

---

## 9. Verdict mapping (per rubric §4)

| Rubric item | R1 | R2 |
|---|---|---|
| R2.1 Filter design | Revise | **Revise** — terminology fixed, phase-delay number wrong (§1.2 above), phase-budget agreement claim collapses without the correction |
| R2.2 Peak-adaptive hysteresis | Revise | **Revise** — equation present, deceleration named, sweep is 1D not 2D, $\tau_p$ unswept, $0.2$-vs-prior defence still implicit |
| R2.3 Lock-time stats | Revise | **Accept** — CSV reconciled, warm-up/stop policies declared |
| R2.4 Noise / dropout / IMU-ground-truth | Reject (4.0) | **Revise** — BA cleared, perturbation analyses still absent, **S3 anomaly not flagged** |
| R2.5 Oscillator and period update | Revise | **Accept** (with one-sentence period-to-phase-error add) |
| Cross-cut: filter units | Fail | **Pass** modulo §1 arithmetic |
| Cross-cut: rate dependence | Fail | **Pass** |
| Cross-cut: algorithm box | Fail | **Fail** (still TODO) |
| Cross-cut: robustness claim with perturbation | Fail | Partial |

Per rubric §4, "Mix of 'Revise' with cross-cuts gaps" maps to **Major
revision**. The substantive blocking items, in order of importance:

1. **Phase-delay arithmetic**: $\SI{8}{ms}$ $\to$ $\sim\SI{82}{ms}$, then
   re-derive the §II.E budget — and decide whether the $\SI{50}{-}\SI{80}{ms}$
   empirical band is the right comparison quantity, or whether what
   is being compared is the *differential* lag of IF vs.\ Samsung
   (in which case Samsung's own $\alpha = 0.05$ LPF cancels part of it).
2. **Algorithm box for the hysteretic ZC state machine.** The `algorithm`
   environment is already loaded; this is purely a writing task. Three
   columns: `state`, `guard`, `emit/update`.
3. **S3 per-subject footnote** on \cref{fig:bland} or §IV.F: S3's RMS
   $\SI{0.028}{Hz}$ and median absolute period error $\SI{30}{ms}$ are
   not "quantization-limited" — the cohort claim must be qualified.

The non-blocking revise items: 2D sensitivity sweep, $\tau_p$ row in
\cref{tab:sens}, table-caption provenance for the S1 row, noise/dropout/
outlier synthetic perturbations (lift from codebase or run on existing
$\bar\omega(t)$), one-sentence period-to-phase sensitivity in §II.C.

If the three blocking items are addressed in round 3, I will move to
**Accept with minor revision** without requiring another round.

---

## RAL-additions section

These items are RAL-specific (8-page bar, expected analytical depth)
beyond the rubric:

- **Algorithm 1: hysteretic zero-crossing state machine** — *still* a
  TODO comment on line 966. The `algorithm` and `algorithmic` packages
  are loaded; please populate the block. Required content: `state ∈
  {ARMED, UNARMED}`, update rule for $p_k$ (Eq.~2), guard for state
  transition (`if state = UNARMED and s_k < -h_k then state ← ARMED`;
  `if state = ARMED and s_k > +h_k then emit crossing at sample $k$,
  state ← UNARMED`), period emission with $[0.5, 4]\,\si{Hz}$ gate,
  watchdog `if no crossing for $T_\mathrm{wd} = \SI{2}{s}$ then
  $\hat f \leftarrow 0$`. At RAL bar this replaces the §II.C Step 1
  prose for the actual algorithm and lets the prose carry rationale
  instead of mechanics.

- **One inline equation for period-to-phase-amplitude sensitivity** in
  §II.C Step 2 (R2.5.4). "A $\pm \delta$ fractional period error
  accumulates to $\pm 2\pi\delta\,\si{rad}$ of phase error by end-of-
  cycle, equivalent to $\sin(2\pi\delta)$ peak-torque-amplitude error
  via Eq.~\ref{eq:if_tau}. At the empirical $\delta \approx 1.25\%$
  (Fig.~\ref{fig:bland}) this is $\sim 8\%$ amplitude error." One
  sentence, closes R2.5.

- **Cross-correlation lag vs.\ phase-budget lag — disambiguate in §II.E.**
  The reviewer's first reading of the $\SI{50}{-}\SI{80}{ms}$ "empirical
  median $|\Delta t^*|$" is that it is the cross-correlation lag between
  IF and Samsung torque traces (i.e., $\Delta t^*$ in
  \cref{tab:results}). If so, what §II.E is reconciling is the
  *differential* lag $\tau_\phi^{\mathrm{IF}}(f) - \tau_\phi^{\mathrm{Sam}}(f)$,
  not $\tau_\phi^{\mathrm{IF}}(f)$ alone. Samsung's own LPF
  ($\alpha = 0.05$, $\tau \approx \SI{195}{ms}$, $\tau_\phi(f_g) \approx
  \SI{144}{ms}$) contributes a comparable phase delay on its own
  pipeline, so the *difference* is plausibly $\le \SI{80}{ms}$. If this
  interpretation is correct, the §II.E budget needs an explicit Samsung-
  LPF subtraction term. If not, the $\sim\SI{82}{ms}$ IF LPF delay is
  genuinely present and the empirical $\SI{50}{-}\SI{80}{ms}$ band is
  inconsistent with it. Either way, this needs one paragraph of
  reconciliation.

- **Frequency-tracking error per subject** — extend \cref{fig:bland}(b)
  to colour-code points by subject, or add a small companion panel
  with the per-subject RMS bar chart from `freq_track_summary.csv`.
  Reader cannot currently see that S3 carries most of the cohort error.

- **Detector-formal-description suggestion** from R1 — partially
  addressed by the cleaner Step-1/Step-2/Step-3/Step-4 organisation in
  v0.2 §II.C. Once the algorithm block is in, the "Estimator" subsection
  refactor is no longer needed; the current step structure is fine.

---

*— Reviewer #2, signal processing & estimation*
*RAL Round 2, recommended decision: **Major revision**.*
*Round-3 ask is small: phase-delay arithmetic correction, algorithm
block, S3 footnote.*
