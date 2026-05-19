# RAL Reviewer #2 — Signal Processing & Estimation Lens

**Role**: IEEE RAL Reviewer #2, 8-page bar.
**Background**: Signal processing & estimation. I review the gait-frequency estimator
(zero-cross + peak-adaptive hysteresis), filter design, peak-tracking dynamics,
sample-rate effects, and noise robustness — not biomechanics, not control law
stability (those are R1 / R3 territory).

**Hard constraint (per editor)**: No request for new hardware experiments.
What I am allowed to demand: noise / drop-out / outlier robustness analysis,
statistics on lock time across subjects, frequency-tracking accuracy versus IMU
ground truth (re-using already-collected data, not new trials).

---

## 1. Reference Frame: What Comparable Papers Actually Did

I read the six references in `Paper Reference/` and the relevant pieces are:

- **Lim et al. 2019 TRO (Samsung DOFC)** — α = 0.05 first-order LPF on hip angle,
  cutoff ≈ 0.84 Hz, group delay ≈ 0.13 s; *no* gait-frequency estimator at all
  — fixed Δt = 0.25 s. The whole DOFC argument is that you avoid a frequency
  estimator.
- **Lim et al. 2019 RAL (DOFC assist/resist)** — same LPF (α = 0.04–0.05), same
  fixed Δt. No frequency estimator.
- **PositiveAssist / EGC (Zhou et al.)** — β = 0.1 LPF on IMU thigh angle (same
  pole as this paper's α = 0.1, just different time constant because the input
  is different); hysteretic zero-crossing on RL(t) = θ_R − θ_L with **fixed**
  threshold h = 3°; per-crossing interval T_i used for *scaling delay*, not as
  a frequency estimate fed to an oscillator.
- **SDU OAIC 2024** and **2025 Knee Stair** are not gait-frequency-estimation
  papers — orthogonal.

This frames the contribution: the paper claims a peak-adaptive (not fixed)
hysteresis on the (ω_L + ω_R)/2 channel — a stronger claim than any prior work
I have on file. The novelty exists, but the analysis bar is correspondingly
higher because the closest baseline (PositiveAssist) gets away with a fixed
threshold. The paper has to show why the adaptation is necessary AND show that
it does not make things worse during transients.

---

## 2. Rubric — Five Required Items

Each item has (a) the question, (b) what answers it, (c) what triggers
reject vs. accept-with-revision vs. accept.

### R2.1  Filter design — is α = 0.9 / 0.1 @ 100 Hz justified, and is the rate dependence acknowledged?

**Question.** y_k = 0.9 y_{k-1} + 0.1 x_k at 100 Hz is a first-order IIR with
pole at 0.9, time constant τ ≈ 9 samples = 90 ms, cutoff f_c = −ln(0.9) · 100 / (2π)
≈ 1.68 Hz, group delay ≈ 9 samples = 90 ms in the passband. At gait frequencies
0.8–1.4 Hz this gives 5–13° phase lag on the (ω_L + ω_R)/2 sinusoid.

**What I need to see.**
1. The cutoff and group delay computed explicitly in the manuscript, not
   hidden in code.
2. A statement that the filter coefficient is *not* dimensionless across sample
   rates — if anyone re-implements at 50 Hz with α = 0.1 they get half the
   cutoff and double the lag. Either say "α is rate-specific" or reparameterise
   as τ.
3. Frequency response figure (Bode magnitude + phase) or at minimum the cutoff
   and group delay numbers in §III.
4. Justification of *why* 1.68 Hz: it sits above the 0.5–4 Hz period gate (so
   the gait fundamental passes) and rejects roughly half the energy at 4 Hz
   (the top of the gate). Argue that explicitly — currently the choice looks
   like "we picked α = 0.1 because it worked," which is a reject-with-revision
   signal in RAL.

**Accept** if all four. **Revise** if 1, 3 present but 2 missing (rate
dependence not flagged). **Reject** if filter design is asserted without
characterisation.

---

### R2.2  Peak-adaptive hysteresis — rationale for 0.2× and τ = 5 s

**Question.** Threshold = 0.2 × decaying-peak with 5 s decay constant. Two
choices, both need defending.

- **Why 0.2?** Too small → false zero-crossings on noise / partial double-peaks
  (especially when the legs are nearly in-phase during initiation or stop).
  Too large → miss real crossings on shallow cycles. The PositiveAssist paper
  uses an *absolute* h = 3° — that paper sidesteps adaptation entirely. The
  motor-velocity channel here has no fixed-degree analog because the amplitude
  scales with cadence, hence the need for adaptation. Say this explicitly in
  the manuscript.
- **Why τ = 5 s?** This is the slow time constant of the peak follower.
  Implication: after a sudden gait-amplitude drop (e.g. user slows from 1.5
  m/s to 0.5 m/s), the threshold remains anchored to the old peak for ~5 s,
  during which the estimator can drop crossings entirely (threshold > new
  peak). Conversely, on amplitude ramp-up, τ = 5 s is fast enough that the
  threshold tracks within ~one to two strides.

**What I need to see.**
1. A sensitivity sweep: detection rate vs. (multiplier ∈ {0.1, 0.2, 0.3, 0.5},
   τ ∈ {1, 2, 5, 10, 20 s}) on the recorded 6-subject data. This is an
   *offline* analysis on existing data — fully compatible with the
   "no new hardware" constraint.
2. An explicit statement of the failure mode: at gait *deceleration*
   (amplitude drop), the slow peak follower will hold the threshold high for
   ~τ seconds. Either show this does not happen in the dataset, or accept it
   and say "estimator is paused during the deceleration transient" with a
   policy.
3. A peak-follower equation. "Decaying peak" is informal. Spell out: p_k =
   max(α_p · p_{k-1}, |y_k|) with α_p = exp(−Δt / τ), or whatever form is
   actually used. (Looking at the project plan, this is not yet pinned in the
   manuscript — it must be.)

**Accept** if (1) + (2) + (3). **Revise** for (3) alone (cosmetic) or missing
sensitivity sweep range. **Reject** if the threshold-multiplier is given as
0.2 with no defence and no sweep.

---

### R2.3  Lock-in time and behaviour at gait transitions

**Question.** Period from successive armed-rising crossings, gated [0.25, 2] s.
Three regimes need a number:

- **Cold start** (controller turns on mid-walk): how many crossings until the
  reported period is within ±10 % of steady state? Floor = 2 crossings
  mathematically (you need two to define one interval). Practical = depends on
  how the peak follower is initialised — if p_0 = 0 the first crossing is
  effectively unarmed.
- **Gait start** (user begins walking from standing): amplitude ramps from 0,
  threshold ramps with it. What happens in the first 2–3 strides? Likely
  multiple false crossings until amplitude clears the noise floor. Show this.
- **Gait stop** (user stops walking): legs come to rest near θ_R ≈ θ_L ≈ 0,
  ω → 0, so |y| → 0, so |y| < 0.2 · p_decay for many seconds while p_decay
  still reflects walking-amplitude memory. Estimator correctly *stops*
  emitting crossings, but if the controller is naively reading the last
  period it will keep injecting torque. This is a controller/estimator
  interface concern — the manuscript must say what the controller does when
  no crossing has occurred in > 2 s. (The 2 s upper bound of the period gate
  is the natural answer; confirm it.)

**What I need to see.**
1. Statistics on lock time across the 6 subjects: median, IQR, max in samples
   or seconds. From the existing dataset. No new trial needed.
2. A "warm-up rule" — first N crossings are reported but flagged unreliable,
   OR the controller blends in over a window. State the policy.
3. A "stop rule" — what the period estimator outputs when no crossing has
   occurred for > T_max = 2 s. Either "freeze last value", "report NaN", or
   "decay toward neutral." The choice ties into the controller, but the
   estimator must declare it.

**Accept** if (1), (2), (3). **Revise** if (1) alone present. **Reject** if
none — frequency estimators that don't say what they do at transients are not
publishable in RAL.

---

### R2.4  False-zero-crossing rate under noise / drop-out / outlier

**Question.** This is the empirical heart of the estimator claim. (ω_L + ω_R)/2
at the motor-velocity level is *cleaner* than raw IMU but it carries motor
encoder quantisation, occasional dropout, and high-frequency torque-control
chatter. The hysteresis is supposed to absorb this.

**What I need to see (all on existing data, no new trials).**
1. **False-positive rate vs. additive noise.** Inject Gaussian noise of σ ∈
   {0, 1, 2, 5, 10} % of the per-stride amplitude into the recorded (ω_L +
   ω_R)/2 signal. Report extra crossings per stride. Curve must be flat-ish
   up to a reasonable σ then break — that break point is the operating margin.
2. **Drop-out robustness.** Zero out random 10–100 ms windows (simulating
   serial-link or CAN drops). Report missed-crossings per dropout duration.
3. **Outlier robustness.** Inject single-sample spikes of magnitude 5× the
   stride amplitude. The LPF will smear these into a 90-ms hump; show whether
   they cross the adaptive threshold and trigger a spurious crossing.
4. **Comparison with the IMU ground truth.** The dataset has IMU thigh-angle
   data from the DNN-controlled trials. Compute the IMU-based period
   (the project plan flags this as the reference). Report frequency-tracking
   RMS error and median absolute error per subject, and bias as a function of
   instantaneous gait frequency.

**Accept** if (1), (2), (3), (4). **Revise** if (4) alone — that is the single
most important number; without it the paper has no estimator-accuracy
statement at all. **Reject** if (4) absent. (1)–(3) can be relegated to a
supplement if space is tight; (4) cannot.

---

### R2.5  Continuous-phase oscillator and PPR-based phase optimiser — the estimator side

R1 and R3 will dig into PPR torque shape correlation. My remit is upstream:
once the period T̂_k is handed to the oscillator, what does the oscillator do
with it, and how do *estimator* errors propagate?

**Questions.**
1. Is the oscillator phase-locked to crossings (phase reset every crossing) or
   integrated open-loop between crossings (φ̇ = 2π / T̂_k)? The former bounds
   phase error by 1 / N · max(ΔT̂); the latter accumulates.
2. What is the period-update policy? Single-sample (T̂_k = T_k), exponential
   smoothing (T̂_k = (1−λ) T̂_{k-1} + λ T_k), or median over last M? The paper
   must declare λ or M.
3. Sensitivity: ±10 % period error → ±X ° phase error at end of cycle → ±Y %
   torque amplitude error via the PPR profile. A one-line back-of-envelope is
   enough; it shows you have thought about it.
4. Sample-rate / quantisation of the period itself. Period is measured in
   samples at 100 Hz, so quantisation = 10 ms = 10 / 800 = 1.25 % at 1.25 Hz
   walking. Acknowledge this.

**Accept** if (1), (2), (3) explicit; (4) optional. **Revise** if (1), (2)
present but (3) missing. **Reject** if oscillator-period interface is not
specified — at 8 pages there is no excuse.

---

## 3. Cross-Cutting Checks (Pass/Fail, Not Scored Individually)

- **All filter pole values and time constants reported in physical units (Hz,
  s), not just as dimensionless α / β.** Hard requirement.
- **Sample rate consistency.** 100 Hz must be stated where the filter is
  introduced; if any block runs at a different rate (e.g. BLE at 20 Hz to GUI)
  it must be noted that the *estimator* itself is at 100 Hz.
- **No claim of "robustness" without a perturbation that breaks the
  estimator.** I want to see the failure mode demonstrated and bounded, not
  hidden.
- **Algorithm box / pseudocode.** Hysteresis state machine (armed / unarmed,
  threshold update, period emission) must appear as a numbered algorithm. Prose
  description is not sufficient for an 8-page RAL paper claiming a novel
  estimator.

---

## 4. Verdict Mapping

| Items satisfied | Verdict |
|---|---|
| R2.1–R2.5 all "Accept", cross-cuts pass | **Accept** |
| ≥ 3 "Accept", remainder "Revise", cross-cuts pass | **Accept with minor revision** |
| Mix of "Revise" with cross-cuts gaps | **Major revision** |
| Any "Reject" item OR cross-cuts fail on filter characterisation OR no IMU-ground-truth comparison | **Reject** |

The most likely failure mode for the current paper, given the project plan
language, is **R2.1 partial** (cutoff/group-delay numbers missing) + **R2.2
partial** (no sensitivity sweep on 0.2 and 5 s) + **R2.4 partial** (no IMU
ground-truth frequency-tracking error). Those are all fixable from existing
data — a major-revision verdict is the realistic landing zone for round 1
unless the manuscript already contains these analyses.

---

## 5. Items I Explicitly Do Not Demand

(So the defender does not over-scope.)

- New hardware trials, new subjects, new speeds.
- Perturbation / push-recovery experiments.
- Real-time computation cost on Teensy — that is R3 (systems).
- Metabolic / EMG outcomes — out of project scope per `00_project_plan.md`.
- Theoretical convergence proofs of the peak follower — empirical
  characterisation is sufficient at RAL length.

---

*— Reviewer #2, signal processing & estimation*
