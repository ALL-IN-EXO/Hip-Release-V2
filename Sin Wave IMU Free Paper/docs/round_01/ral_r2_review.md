# RAL Reviewer #2 — Round 1 Critique

**Manuscript**: *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase
Lock and Positive-Power-Ratio Auto-Tuning* (ICRA-format, 8 pp, $N=5$).
**Reviewer role**: Signal processing & estimation lens (per
`docs/reviewer_rubrics/ral_reviewer_2.md`).
**Editor constraint**: No new hardware experiments. All requests must be
satisfiable from the existing recordings.
**Verdict**: **Major revision.** The estimator side of this paper is the
weakest part of an otherwise honestly scoped manuscript, and the gaps are
not fixable by rewording — they require offline analyses that have not yet
been performed on the existing dataset.

---

## 0. Summary judgment

The paper proposes a gait-frequency estimator built from (i) a first-order
LPF on the bilateral mean of motor angular velocity, (ii) a peak-adaptive
hysteretic zero-crossing detector with threshold $h_k = 0.2\,p_k$ and a
$\tau_p = \SI{5}{s}$ peak decay, (iii) a $[0.25, 2]\,\si{s}$ period gate,
(iv) a continuous-phase oscillator that integrates $\hat f$ at sample rate,
and (v) a two-stage PPR grid search for the phase offset. As a *signal
processing pipeline* the design is reasonable and broadly defensible. As a
*publication claim* in RAL, the estimator is under-characterized: the
filter has no explicitly reported cutoff or group delay in physical units,
the hysteresis hyperparameters are presented without a sensitivity sweep,
the false-zero-crossing rate under noise / dropout / outlier perturbations
is not reported, and most critically there is **no frequency-tracking
error against the IMU-derived ground-truth period** despite the IMU stream
being present in the dataset. The $\mathrm{PPR}^{\text{hip}}$ metric the
paper *does* report is a downstream torque-shape metric, not a
frequency-tracking metric — these are different quantities.

The S1 $2f_g$ harmonic lock is disclosed and treated as a failure mode,
which is the honest move. The disclosure stops short of (a) reporting on
which trials the harmonic lock occurs, (b) bounding the regime in which
the proposed mitigations would actually work, and (c) admitting the
chicken-and-egg problem with the proposed "adaptive band-pass at $\hat f$"
mitigation. See §5.

The same data that produced \cref{tab:results} can produce every analysis
demanded below. None of these requests exceeds the editor's constraint.

---

## 1. R2.1 — Filter design: cutoff, group delay, rate dependence

The paper specifies $s_k = 0.9\,s_{k-1} + 0.1\,\bar\omega_k$ at $\SI{100}{Hz}$
(§II.C, Step 1). The §II.E "Phase-lag analytics" mentions a "$\sim \SI{8}{ms}$"
group delay at $\SI{0.89}{Hz}$, but neither the cutoff $f_c$ nor the
sample-rate dependence is stated where the filter is *introduced*. By my
arithmetic:

- pole at $0.9 \Rightarrow$ time constant $\tau = -\Delta t / \ln(0.9)
  \approx \SI{94.9}{ms}$,
- $f_c = 1/(2\pi\tau) \approx \SI{1.68}{Hz}$,
- passband group delay $\tau_g \approx \tau \approx \SI{95}{ms}$ at low
  frequency (not $\SI{8}{ms}$ — the $\SI{8}{ms}$ figure in §II.E is the
  *phase delay* at $\SI{0.89}{Hz}$, $\Delta\phi/\omega$, not the
  group delay; please correct the terminology).

The paper must state these numbers in §II where the filter is defined, not
in §II.E. The cutoff justification — that $\SI{1.68}{Hz}$ sits above the
$[0.5, 4]\,\si{Hz}$ period gate and rejects half the energy at $\SI{4}{Hz}$
— is a one-sentence addition that converts the choice from "we picked
$\alpha = 0.1$ because it worked" to a designed parameter.

**Sample-rate dependence is not flagged anywhere.** If anyone re-implements
this controller at $\SI{50}{Hz}$ (a likely scenario on a different
embedded platform) with $\alpha = 0.1$, they get $f_c \approx \SI{0.84}{Hz}$,
which sits *inside* the gait-frequency band and would suppress the
fundamental. Either re-parameterise as $\tau$ in seconds, or add a
sentence: "$\alpha = 0.1$ is specified at the firmware's $\SI{100}{Hz}$
sample rate; re-implementations at other rates must preserve
$\tau \approx \SI{95}{ms}$, equivalent to $\alpha = 1 - \exp(-T_s/\tau)$."

A Bode magnitude+phase figure is desirable but not mandatory at 8 pages;
inline numbers suffice.

**Verdict on R2.1: Revise.** Numbers exist, the rate-dependence flag is
missing, the §II.E terminology mixes group delay and phase delay.

---

## 2. R2.2 — Peak-adaptive hysteresis: threshold = $0.2\,p_k$, $\tau_p = \SI{5}{s}$

The peak follower equation *is* present (§II.C Step 1, second display),
which I appreciate — it is more than the project plan promised. Two pieces
are still missing:

### 2.1  Sensitivity sweep on the hyperparameters
The manuscript text says "we report a sensitivity sweep in
\cref{sec:results}." I cannot find this sweep in §IV. Either it was cut
from a draft and the forward reference was not removed, or it exists in
the codebase but not the paper. Please add a 2D table or contour:

- Multiplier $m \in \{0.1, 0.15, 0.2, 0.3, 0.5\}$
- $\tau_p \in \{1, 2, 5, 10, 20\}\,\si{s}$
- Metric: false-positive rate (extra crossings/cycle) and missed-crossings
  rate vs. IMU-period ground truth (see R2.4 below), averaged over the 5
  recorded subjects.

The point of this sweep is to show that the operating point sits in the
*centre* of a plateau, not on a cliff. If the plateau is small, the
estimator is fragile and the paper has to say so.

### 2.2  Behaviour at gait *deceleration*
The $\tau_p = \SI{5}{s}$ peak follower has an asymmetric implication. On
ramp-up (e.g., from slow walk to fast walk) the threshold tracks within
one or two strides because the $\max(\cdot)$ branch dominates. On
**deceleration** (fast → slow, amplitude drop), the threshold remains
anchored to the *old* peak for $\sim \tau_p$, during which the new lower
peaks may not exceed $0.2 \cdot p_k^{\text{old}}$ and the detector simply
stops emitting crossings. The §V.C "failure modes by construction" lists
the $\bar\omega$ activation floor (mode i) and the no-crossing-for-2s
(mode ii) cases, but does not name the **deceleration ambiguity**: during
the $\sim\SI{5}{s}$ after a sudden cadence drop, the estimator is neither
"correctly locked" nor in the "stop" regime — it is in a degraded regime
that the controller has no special policy for.

In the data analysed, all subjects walked at $\SI{1.25}{m/s}$ steady-state,
so this regime is invisible. The paper should either (a) say "the recorded
trials do not exercise this regime, but the estimator's behaviour during
amplitude decay is that the threshold remains anchored to the previous
peak; controller behaviour is then governed by the $\SI{2}{s}$ no-crossing
watchdog" — that is honest and bounded — or (b) demonstrate by simulation
on the existing data with an artificial amplitude ramp-down that the
watchdog catches the transient within an acceptable window.

### 2.3  Why $0.2$ in particular?
A one-sentence comparison to the closest prior is missing. The
PositiveAssist / EGC reference \cite{positiveassist2026} uses a *fixed*
$h = 3^\circ$ on a hip-angle channel. Motor velocity has no fixed-degree
analog because amplitude scales with cadence and per-subject gear
behaviour, hence the need for adaptation. Say this explicitly — currently
the choice of $0.2$ is presented as a design freedom rather than as a
necessary departure from prior art.

**Verdict on R2.2: Revise.** Equation is present (good). Sensitivity sweep
is missing (the forward reference is broken). Deceleration regime is not
named. Defence of $0.2$ versus the fixed-$h$ prior is absent.

---

## 3. R2.3 — Lock-in time and gait-transition behaviour

### 3.1  The lock-time number reported is suspicious

The paper claims (§IV.E) "median \SI{2.8}{s}, max \SI{37}{s} for S5." From
`cross_subject_v2.csv` the five lock times are
$\{10.81, 3.29, 2.53, 2.69, 37.35\}\,\si{s}$. The **median** is in fact
$\SI{3.29}{s}$ (S2's value), not $\SI{2.8}{s}$. The **mean** excluding S5
is $\SI{4.83}{s}$; including S5 it is $\SI{11.33}{s}$. Please reconcile
the manuscript number with the CSV — either there is a different lock
definition being used in text vs. data, or the median is reported in error.

The headline claim "locks in under \SI{5}{s} on 4/5 subjects" is correct
against the CSV (S1=10.81, S2=3.29, S3=2.53, S4=2.69, S5=37.35; four are
$\le \SI{5}{s}$ if we accept S1 = 10.81 as the failure case rather than
the slow case, but the paper attributes the "longer" subject to S5 only).
The 4/5 statement is therefore *also* fragile — depending on how S1's
$2f_g$-lock segment is bookkept, the "4/5 under 5 s" claim flips. I expect
the response letter to clarify which subject is the 1/5 failure and to
fix the median.

### 3.2  Warm-up policy is undeclared
After the first armed-rising crossing, the period estimate is, by
construction, undefined (you need two crossings). The paper does not say
what is reported in the first $1$–$2$ strides — is $\hat f$ held at $0$,
held at a default, or is the first measured $\Delta T$ trusted? At cold
start the peak follower also has to climb from $p_0$ (initial value
unspecified) to the true stride peak — during this climb the threshold is
below its eventual steady-state value and the detector is over-sensitive.
State the initialisation: $p_0 = ?$, $\hat f_0 = ?$, and the warm-up
window during which $\hat f$ is flagged as unreliable.

### 3.3  Stop policy *is* declared — credit where due
§II.C Step 1 says: "if no crossing has occurred for \SI{2}{s}, $\hat f$
is set to $0$ and torque output is held at zero." Good. This is the
controller/estimator interface piece I flag in the rubric. Keep it.

### 3.4  Gait-start (standing → walking) policy
Not addressed. Amplitude ramps from zero, the detector emits no crossings
until amplitude clears $h_k$, $\hat f$ remains zero, torque remains zero,
and then the first cycle worth of crossings produces $\hat f$ near a real
value. This is fine but should be named in §V.C.

**Verdict on R2.3: Revise.** Number-of-record mismatch must be fixed
(blocking), warm-up rule must be declared (revisable), stop rule already
present (kept).

---

## 4. R2.4 — Robustness and IMU ground-truth tracking (the critical gap)

**This is the most important comment in this review.**

The paper conflates two distinct claims:

1. *Phase-shape similarity* between the IMU-free torque trace and the
   Samsung-port torque trace (the $r^*$, $\Delta t^*$ columns of
   \cref{tab:results}, and the $\mathrm{PPR}^{\text{hip}}$ column).
2. *Frequency-tracking accuracy* of the proposed estimator against the
   true gait-cycle period.

Claim 1 is reported. Claim 2 is **not reported**, and it is the only one
that bears on whether the estimator itself works. The IMU thigh-angle
stream is in the dataset (it is used to compute Samsung's $\tau^{\text{Sam}}$
and $\mathrm{PPR}^{\text{hip}}$). It is therefore trivial to compute an
IMU-based reference period — either by the same hysteretic detector
applied to $q_R - q_L$, or by an FFT/Welch peak on the same window — and
report:

- **Bias**: $\hat f_{\text{motor}} - \hat f_{\text{IMU}}$ per subject,
- **RMS error** of $\hat f_{\text{motor}}$ vs. $\hat f_{\text{IMU}}$ over
  the analysed $\SI{30}{s}$ window,
- **Median absolute error** in milliseconds per cycle.

Without this number, the paper has no quantitative statement that the
estimator tracks the gait *frequency*. The PPR-hip-view metric is
downstream of *both* frequency-tracking error *and* phase-offset
optimisation, and the PPR objective will absorb a frequency-tracking
error by selecting a different $\phi_{\text{off}}$ — so a high
$\mathrm{PPR}^{\text{hip}}$ is **compatible with a biased frequency
estimate**. The reviewer cannot tell from the current table whether the
gait frequency reported in \cref{tab:results} column 2 is accurate.

This is the single change that moves the paper from major-revision to
accept-with-minor on my axis. The analysis is offline, on data already in
hand, and consistent with the editor's "no new trials" rule.

### 4.1  Noise / dropout / outlier robustness

Lower priority than 4.0 but still expected at RAL bar. All three can be
done by re-running the estimator on perturbed copies of the recorded
$\bar\omega(t)$:

- **Additive noise**: $\sigma \in \{1, 2, 5, 10\}\,\%$ of per-stride
  amplitude. Report extra-crossings/cycle.
- **Dropout**: zero out $10$–$100\,\si{ms}$ windows at random. Report
  missed-crossings vs. dropout duration.
- **Single-sample spikes**: inject $5\times$ amplitude spikes; verify the
  LPF smears them and that the smear does not trigger a spurious crossing.

If these analyses already exist as figures in the codebase, lift them
into the supplement or an appendix figure. If they do not exist, run
them — they are short scripts on the existing CSV.

**Verdict on R2.4: Reject component, blocking on (4.0).** No
frequency-tracking error against IMU ground truth = no estimator-accuracy
claim. (4.1) is a "revise" component on top.

---

## 5. R2.5 — Continuous-phase oscillator and period-update policy

The oscillator is specified (§II.C Step 2): $\phi_{k+1} = (\phi_k + 2\pi
\hat f_k T_s) \bmod 2\pi$, $T_s = \SI{10}{ms}$. The paper bounds the
per-update phase discontinuity at $\le 2\pi \Delta\hat f \cdot T_s
\approx \SI{0.3}{deg}$ per Hz of frequency update, which is fine.

What is missing:

### 5.1  The period-update policy itself
Is $\hat f_k$ updated at every armed-rising crossing as $1 / \Delta T_k$
(single-sample), or smoothed over the last $M$ crossings (median /
mean / exponential), or only at the $\phi = 2\pi$ wrap-around? The §II
text is ambiguous. State whether $\hat f$ updates immediately at the
crossing or at the next wrap, and if smoothed, give $\lambda$ or $M$.

In the absence of smoothing the period estimate inherits the
crossing-detector's $\pm 1$-sample jitter directly: at $\SI{100}{Hz}$ that
is $\pm\SI{10}{ms}$, which on a $\SI{1.12}{s}$ stride is $\pm 0.89\,\%$,
giving roughly $\pm 3.2^\circ$ of phase error per cycle (and accumulating
between updates if the integrator is open-loop). Spell this out.

### 5.2  Phase reset vs. open-loop integration
The reviewer cannot tell from §II.C whether $\phi$ is *reset* to a
fixed value at each crossing (closed-loop phase lock) or whether the
integrator is purely open between crossings (frequency-only sync). The
former bounds phase error by one update interval; the latter accumulates
$\Delta\phi = 2\pi (\hat f - f_{\text{true}}) \cdot t$. State which.

### 5.3  Period quantisation
$\Delta T_k$ is measured in integer samples at $\SI{100}{Hz}$, hence
quantised to $\SI{10}{ms}$. At $\hat f = \SI{1.25}{Hz}$ this is
$\approx 1.25\,\%$ frequency quantisation. Acknowledge this — it is
small but real, and a reader who has been worried about the $\pm$ on
the $\hat f$ column should be able to read $\pm 0.01\,\si{Hz}$ off the
sample-rate quantisation alone.

**Verdict on R2.5: Revise.** Discontinuity bound is present (good).
Update policy ambiguous (revise). Phase-reset vs. open-loop ambiguous
(revise). Quantisation acknowledgment desirable.

---

## 6. The S1 $2f_g$ harmonic-lock disclosure

The manuscript handles this with notable honesty (§IV.D, also called out
in §V.C as a "fourth failure mode"). I want to commend the explicit
disclosure that *the segment reported in \cref{tab:results} is not the
$2f_g$-locked segment*, and that on an alternate recording the detector
locks to $2f_g = \SI{1.6}{Hz}$ for extended periods. That is the right
move and exactly the level of honesty I expect at RAL.

The disclosure is incomplete on three counts and I will list them as
**required additions, not optional**:

### 6.1  Segment provenance
Say in the table caption (or a footnote on the S1 row) that the S1 row
is computed on the recording in which the detector locks to the
fundamental, and that on the alternate recording the same algorithm
locks to $2f_g$. Currently the reader has to read §IV.D to discover
this. A table row whose provenance is "the working recording from this
subject" needs a flag.

### 6.2  How is harmonic lock *detected*?
The disclosed mitigation list — "adaptive band-pass at $\hat f$" and
"second-derivative gating" — is left for future work. That is acceptable
*if and only if* the current pipeline has a way to **detect** that it
has locked to a harmonic, so that the safety system can refuse to
output torque under that condition. A controller that silently runs at
$2\times$ gait frequency commands torque at the wrong times and could
actively destabilise the human. Add either (a) a $\hat f$ plausibility
check against an independent slow estimate (e.g., a $\SI{10}{s}$
windowed FFT peak of $\bar\omega$), (b) a $\hat f$ jump-detector
(if $\hat f$ doubles in $<\SI{1}{s}$, flag and freeze), or (c) a PPR
floor that empirically traps harmonic-lock conditions (the existing
PPR floor of $0.55$ may do this — show it empirically on the S1
alternate recording).

### 6.3  The mitigation has a chicken-and-egg problem
"Adaptive band-pass at $\hat f$" requires knowing $\hat f$ to set the
band, but $\hat f$ is what the band-pass is supposed to produce. The
standard fix is a slow coarse estimate (FFT peak on a multi-second
window) feeding the centre frequency of a narrower band-pass that
provides the fine estimate. The paper should at least name this two-stage
structure as the intended mitigation, rather than implying that a
single adaptive band-pass solves the problem. The reviewer will read
the future-work paragraph and ask "how, exactly?"

These three additions can all be written into the existing §IV.D and
§V.C; they do not require new analysis beyond §6.2(c) which can be done
on the S1 alternate recording.

---

## 7. Cross-cutting checks

| Check | Status |
|---|---|
| Filter pole values reported in physical units (Hz, s), not just $\alpha$ | **Fail.** $\alpha=0.1$ only; $f_c$ and $\tau$ not given in §II. |
| Sample-rate consistency stated at filter | **Partial.** "Sampled at $\SI{100}{Hz}$" given; rate-dependence of $\alpha$ not flagged. |
| No "robustness" claim without a perturbation breaking the estimator | **Fail.** No perturbation analysis. Robustness implied by 4/5 lock rate, but the failure mode (S1 $2f_g$) is the *only* perturbation that breaks anything and it is empirical, not designed. |
| Pseudocode / algorithm box for the hysteresis state machine | **Fail.** The state machine ("armed / unarmed") is prose-only. At an 8-page RAL submission claiming a novel estimator, please put it in an `algorithm` block with explicit state-transition logic. |

---

## 8. Items I am *not* asking for (so the response letter does not over-scope)

- New hardware trials, new subjects, new speeds — explicitly out of bounds.
- A Lyapunov-style convergence proof of the peak follower — empirical
  characterisation is fine at RAL length.
- An adaptive band-pass implementation — naming the two-stage structure
  in §V.D is enough at this round.
- A real-time computation cost on Teensy — that is the systems reviewer.
- Closed-loop hardware validation — already correctly scoped out by §II.F.
- Metabolic / biomechanical outcomes — already correctly scoped out by §I.A.

---

## 9. Verdict mapping (per rubric §4)

| Rubric item | Status |
|---|---|
| R2.1 Filter design | Revise — cutoff/group-delay terminology and rate dependence |
| R2.2 Peak-adaptive hysteresis | Revise — sensitivity sweep missing, broken forward reference, deceleration regime unnamed |
| R2.3 Lock-time stats | Revise — median number disagrees with CSV; warm-up rule undeclared; stop rule OK |
| R2.4 Noise / dropout / IMU-ground-truth | **Reject component on (4.0)** — no frequency-tracking error vs. IMU |
| R2.5 Oscillator and period update | Revise — update policy and phase-reset behaviour ambiguous |
| Cross-cut: filter units | Fail |
| Cross-cut: algorithm box | Fail |

The presence of one rejected component (R2.4 frequency-tracking error
absent) combined with two cross-cut fails maps to **Major revision** in
the rubric. None of the requests requires new trials. The frequency-
tracking error against IMU is the single biggest deliverable; the
hysteresis sensitivity sweep is second; algorithm pseudocode and filter
unit corrections are short prose fixes.

---

## RAL-additions section

These items are RAL-specific (8-page bar, expected analytical depth)
beyond the rubric:

- **Algorithm 1: Hysteretic zero-crossing detector** — please add as a
  numbered algorithm box, with explicit `state ∈ {armed, unarmed}`,
  threshold update, peak update, and period emission. Prose description
  in §II.C is insufficient at RAL bar for a controller whose central
  claim is a novel estimator.

- **PPR is presented twice with different roles** (metric in §III.B,
  tuning objective in §II.C Step 4) — RAL reviewers commonly flag this.
  Add one sentence in §III.B: "The same PPR functional defined in
  Eq.~\ref{eq:ppr} is used both as the online tuning objective for
  $\phi_{\mathrm{off}}$ and, evaluated post-hoc on the recorded data, as
  the offline evaluation metric reported here." This makes the
  evaluator-vs-controller relationship explicit and addresses an
  inevitable question.

- **Frequency-tracking error vs. IMU** (R2.4 above) — strongly recommend
  adding a one-panel figure: per-cycle $\hat f_{\text{motor}} -
  \hat f_{\text{IMU}}$ as a Bland-Altman or scatter, $N=5$ subjects.
  This single figure addresses both the estimator-accuracy gap and the
  "is the frequency in column 2 of Table I correct?" question. At RAL
  bar, a paper proposing a frequency estimator that does not show
  estimator error against an available ground truth will not pass.

- **Detector formal description** — current text mixes the LPF, peak
  follower, hysteresis, period gate, and watchdog in three paragraphs
  with one equation each. Consider a single subsection "Estimator" with
  the algorithm block, followed by short prose on each component, rather
  than the current step-1/step-2/step-3/step-4 structure that splits
  estimator (steps 1–2) from controller (steps 3–4). This is an
  organisational, not technical, suggestion.

---

*— Reviewer #2, signal processing & estimation*
*RAL Round 1, recommended decision: **Major revision**.*
