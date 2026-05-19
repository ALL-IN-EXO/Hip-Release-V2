# ICRA Round-1 Review — Reviewer #2 (Theory / Controls)

**Manuscript:** *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock and Positive-Power-Ratio Auto-Tuning*
**Round:** R1
**Reviewer profile:** theory-and-controls (nonlinear dynamics, DDEs, phase-locked oscillators, online optimization). Lane is the *math under the controller*, the *closed-loop interpretation*, and the *honesty of the validation scope*. Hardware / BLE / donning / clinical protocol is R1's lane and I do not opine there.

---

## Verdict

**Weak Accept / Borderline.** Recoverable to **Accept** in R2 with the items in §A and §B.1–§B.4 below.

Rationale against my decision rubric (§Decision in the rubric file):
- All four pass/fail criteria are *partially* clean — none is unaddressed, but #1 (block diagram + outer/inner loop time-scale statement) and #3 (PPR unimodality argument + landscape figure) are not yet at the bar.
- The abstract does not overclaim closed-loop stability or metabolic benefit — no downward bias.
- The controller reads more as a recipe than as a derivation in places (Section II is a sequence of "Step 1 / Step 2 / ..."); legibility is borderline — no upward bias.
- Net: Borderline / Weak Accept. A clean revision that adds an assumptions ledger, a PPR(φ_off) landscape figure on one subject, a labeled block diagram, an explicit outer-vs-inner-loop bandwidth ordering, and the numerical fixes in §C below would move this to **Accept**.

---

## A. Pass/fail status (the four critical items in my rubric)

| # | Criterion | Status | What is missing |
|---|---|---|---|
| 1 | Closed loop named and bounded | **Partial** | The text identifies the inner phase loop and the outer PPR loop and gives sample rates / dwell times, but there is no block diagram with labeled signals (ω → LPF → ZC → f̂ → φ-integrator → τ-synthesis → motor → ω). The required *explicit* statement that the outer (PPR) loop bandwidth ≪ inner (phase) loop bandwidth ≪ gait frequency f is not written down. Add one sentence stating the bandwidth ordering and one figure (block diagram). |
| 2 | "Velocity-90°-leads-angle" qualified | **Partial** | Section II.E correctly derives T/4 *under* a pure-sinusoid assumption, but Section II.E reads as if T/4 = 281 ms at f=0.89 Hz is a *derived constant* rather than an *order-of-magnitude consequence of the single-harmonic assumption*. State explicitly: "this prediction is exact only for a pure sinusoid; real hip kinematics carry non-negligible 2nd/3rd harmonic, so the 50–80 ms residual is an order-of-magnitude expectation, not a derived constant." This is one sentence — currently absent. |
| 3 | PPR has written objective + written update rule + unimodality argument | **Partial** | Eq. (8) gives the PPR functional cleanly — good. The two-stage grid search is enumerated — good. But **(a)** no one-sentence argument why PPR(φ_off) is expected to be unimodal in the local-scan window (or, if it isn't, why the local scan with 3 s dwell still converges), **(b)** no PPR-vs-φ_off plot from one subject to display the cost landscape, and **(c)** the "update if argmax differs by more than 2°" gate is *vacuous* under a 12° grid step (minimum non-zero difference is 12°) — see §C.3. Fix (c); add (a) as one sentence; add (b) as a small inset on fig. 4 or as a new fig. 6. |
| 4 | Validation scope honestly bounded | **Clean.** | §II.F ("Closed-loop bias caveat") and the abstract's "do not test the controller on hardware" + "open-loop on this stream" sentences satisfy this. This is the cleanest of the four. Keep the §II.F paragraph; if anything, surface its one-sentence headline ("both controllers run open-loop on a stream shaped by a third controller") earlier — currently it sits at the end of Section II. |

---

## B. Substantive hammer items (revisable; ranked by severity)

### B.1 Add an assumptions ledger near the top of Section II
The paper makes at least five modelling assumptions that license its math, and they are scattered through the prose. Collect them into a short bulleted list immediately after §II.A "Notation and signals":
1. Steady-state walking (no start/stop/turn within the averaging window).
2. Gait approximately periodic over the PPR averaging window W (= 4/f̂ s, clipped to [4, 12] s).
3. Hip kinematics dominated by the fundamental harmonic at f (legitimates the ω-leads-θ-by-90° identity).
4. PPR(φ_off) is locally unimodal in the ±60° local-scan window around the current operating point.
5. Outer (PPR) loop update rate (1 Hz, 3 s dwell) ≪ inner (phase-oscillator) bandwidth ≪ gait fundamental f ≈ 0.89 Hz — *but wait*: the outer-loop dwell (3 s) is in fact comparable to ≈3 gait cycles, so the bandwidth-separation claim needs an honest numerical justification, not just an asymptotic invocation. Discuss this explicitly.

Tying each assumption to a concrete figure or number elsewhere in the paper would make Section II read as a *derivation* rather than a recipe. This is the single highest-leverage edit.

### B.2 PPR-vs-φ_off landscape figure on one subject
The rubric flags this as the single most informative figure I can ask for. On S4 (the cleanest subject), sweep φ_off over [0, 2π) at the cold-start grid resolution and plot PPR(φ_off) against φ_off. If the curve is approximately ½(1 + cos(φ_off − φ*)) — i.e., smooth and unimodal — the cold-start sweep is well-posed and the ±60° local scan recovers gracefully from small drift. If it shows a secondary bump (the 2nd-harmonic distortion the rubric anticipates), then the cold-start *can* lock to the secondary lobe and the local ±60° scan *cannot* recover (60° < lobe separation). Add this plot. A one-sentence caption stating which regime the data shows is enough.

### B.3 Local-scan convergence argument
One paragraph after Step 4 in §II.C, informal — no regret bound demanded. State:
- (a) how the next scan center is chosen (best of 11? gradient sign? armgax with hysteresis?);
- (b) worst-case time to converge to within one grid step of the optimum, given 1 Hz update + 3 s dwell + 12° step (≈ 5–8 s? this should be a number);
- (c) what happens if the human's true optimal φ_off drifts slowly during the dwell (slow non-stationarity in gait) — does the tuner track or thrash?

### B.4 Amplitude ramp time constant and its coupling to the PPR dwell
The amp-ramp safety gate is, in control terms, a rate limit on the commanded amplitude — i.e., an outer-loop low-pass on the actuation. The ramp time constant is not stated anywhere in §II. State it. Then: if the ramp time constant is comparable to or slower than the 3 s PPR dwell, the PPR evaluation during ramp-up is contaminated by a non-equilibrated amplitude, and the cold-start argmax will be biased toward whatever φ_off happened to be paired with the largest A during the sweep. One sentence noting whether the ramp time constant is fast enough (≪ 3 s) to decouple from the PPR window — or, if not, what mitigates the coupling — is sufficient. This is the closed-loop coupling concern that R2 owns; R1 will speak to the wiring of the gate but not to this dynamical interaction.

### B.5 Zero-crossing detector: write the equation
§II.C Step 1 describes the hysteretic ZC with peak-adaptive band in prose. Replace with the explicit state-machine pseudo-code or a short formal description: the band is h_k = 0.2·p_k; the armed/unarmed transitions are conditional on s_k crossing ±h_k; a "rising armed crossing" is the event that increments the cycle counter. Two lines of pseudo-code or one centered equation block — currently the formal description is a paragraph of English.

### B.6 Phase-lag budget — make the arithmetic explicit and the worst-case honest
Section II.E gives 281 − 225 = 56 ms residual + ~8 ms LPF group delay + "≤20 ms" ZC detector latency. Two issues:
- The 20 ms ZC latency is presented as if it is the typical value, but the rubric correctly anticipates that ZC latency *under low SNR* is closer to T/4 (≈280 ms at 0.89 Hz). Either (i) argue that the operating SNR is high enough that the 20 ms figure is well-supported empirically (cite the data segment), or (ii) state the 20 ms as the empirical median with a worst-case bound.
- The budget should *sum* to the claimed 50–80 ms band: 56 + 8 + ≤20 = up to 84 ms, marginal at the high end. State this. Right now the reader has to add it.

### B.7 Outer-loop terminology hygiene around "lock" and "convergence"
Three different convergences are at play in the paper and the prose blurs them:
- phase-lock of the oscillator (a PLL question, characterized in §II.C Step 2);
- argmax-tracking of the PPR outer loop (an online-optimization question, characterized in §II.C Step 4);
- the would-be closed-loop stability of the coupled human–exo system (a DDE / coupled-oscillator question, *not* addressed by this paper).
Each instance of "lock", "converges", "stable" should be qualified to one of these three. The current prose mostly uses "lock" for the first and avoids "stable" — that is reasonable — but the §IV.E claim "the PPR-driven phase tuner converges" needs a one-sentence qualification: convergence to a *local* argmax of the PPR functional on the recorded stream, not to the closed-loop optimum.

### B.8 Per-cycle correlation distributions
§III.C ("Statistics") promises "per-cycle correlation distributions are reported within each subject to expose within-subject variability." Section IV does not deliver these. Either add them (a violin or per-subject histogram on fig. 4) or strike the §III.C sentence. The within-subject variability matters precisely because the bootstrap CI over N=5 subjects in Table I is wide ([-0.34, 0.97] at zero lag), and the per-cycle distribution within a subject is the only way to tell whether that width is *between-subject* or *between-cycle*.

### B.9 Comparison protocol with the Samsung port — define the alignment
§III.B reports r* "at the best lag in [-T_g, +T_g]". State explicitly: the alignment is done **per subject** (post-hoc, on the 30 s evaluation window). State that both controllers see identical input streams (motor velocity for IF, IMU angle for Sam), identical LPF coefficients (the 0.9/0.1 pair is mentioned in §II.B), and identical evaluation windows. A reader cannot replicate the protocol from the current text without inferring the alignment procedure. One sentence on this.

---

## C. Concrete factual fixes (these must change in R2)

### C.1 Lock-time overclaim (Contributions, §I.C)
The Contributions bullet (i) states the controller locks "in under 5 s on 4/5 of the tested subjects." `cross_subject_v2.csv` `t_lock_s` column: 10.81, 3.29, 2.53, 2.69, 37.35. Strictly under 5 s: 3/5 (S2, S3, S4). S1 = 10.81 s, S5 = 37.35 s. Correct to "under 5 s on 3/5, under 11 s on 4/5; S5's 37 s reflects a gradual amplitude buildup, not a lock failure." Either edit the bullet to match the data, or define "lock" with a tolerance the data actually meets. This is a binary-truth issue, not stylistic.

### C.2 Phase-rate "discontinuity" arithmetic (§II.C Step 2)
The manuscript writes the phase discontinuity per frequency update as "≤ 2π·Δf̂·T_s ≈ 0.3° per Hz of frequency update." With T_s = 10 ms and Δf̂ = 1 Hz, 2π · 1 · 0.01 = 0.0628 rad ≈ **3.6°**, not 0.3°. The number is off by roughly an order of magnitude.

The conceptual point is also slightly muddled: a sample-by-sample update of f̂ does not produce a *discontinuity* in φ at all — φ stays continuous, only its slope changes (a kink, not a step). The "≤ 2π·Δf̂·T_s" formula is the *integration error* per sample at the new rate vs. the old rate, not a discontinuity. Recast as: "φ is integrated at the sample rate; updates to f̂ produce a slope change (no φ discontinuity), with integration-step granularity 2π·f̂·T_s ≈ 0.032 rad ≈ 1.8° per sample at f̂ = 0.5 Hz." Then the integrator-coupling worry the rubric raises is resolved by construction. Fix both the formula and the framing.

### C.3 Vacuous update-threshold (§II.C Step 4, bullet "Steady state")
"update if the argmax differs by more than 2°" — under a 12° grid, the minimum non-zero difference between consecutive-step argmaxes is 12°. The 2° threshold therefore reduces to "update whenever the argmax index changes," which may or may not be the intended behaviour. Either (i) coarsen the threshold to a multiple of the grid (e.g., "update only if argmax differs by ≥ 2 grid cells = 24°") and explain the hysteresis, or (ii) interpolate the argmax sub-grid (parabolic fit on the three best PPR samples) and keep the 2° threshold — in which case the interpolation procedure must be stated. Currently the gate is vacuous.

### C.4 Activation-floor unit consistency (§IV.C "Failure modes by construction")
"$p_k < \SI{20}{deg/s}$ output-axis equivalent" — but the signal $\bar\omega$ is bilateral mean motor RPM, not deg/s output-axis. The "output-axis equivalent" qualifier implies a gear-ratio conversion; state the conversion factor (motor RPM → output-axis deg/s) once in §II.A and reuse it. Currently the reader has to infer it.

### C.5 "PPR floor of 0.55" — what triggers it, what resets it (§II.C Step 4 + §IV.C)
The PPR floor of 0.55 is mentioned as a safety gate, with "amplitude ramp reset on next lock" as the recovery. State (i) the integration window over which PPR is computed for the floor check (presumably the same W), (ii) whether the floor is checked once per dwell or continuously, (iii) whether the floor is a *hard* gate (zero output until next lock) or a *soft* gate (reduce amplitude). The rubric's pass/fail #3(d) requires the floor be characterized as gating against *divergent* updates rather than *suboptimal* ones — a sentence to that effect is sufficient.

### C.6 Discrepancy between abstract and table for r*
Abstract reports "Pearson r = 0.86 [0.61, 0.99]"; Table I mean = 0.85, CI [0.60, 0.98]. Minor but trivial to fix — reconcile to the table values or recompute.

### C.7 Self-consistency on N=5 vs N=6
The project plan and Table I both reference 6 subjects in earlier drafts of the data pipeline; the submitted manuscript reports N=5 with the CSV containing S1–S5. Make sure no stale "N=6" string survives in the body, captions, or figure callouts. (Quick `grep` flag — I did not exhaustively search.)

---

## D. Items I will explicitly **not** demand (rubric §"Things you'll explicitly NOT demand")

For the record, in case the defender / boss agent considers folding these in:

- **No multi-speed validation.** Single 1.25 m/s is the data; the paper does not claim speed generalization. I will not push on this.
- **No perturbation / disturbance-rejection trial.** Not claimed; not needed for this scope.
- **No EMG / metabolic outcome.** The abstract correctly does not claim metabolic benefit. I have checked: §V.B retains the restraint. Good — keep it that way.
- **No paired on-hardware Samsung baseline.** The Python port of a published controller (Lim 2019 TRO) is acceptable for a *shape-replication* claim at 6-page conference scope.
- **No DDE / Lambert-W stability proof of the closed loop.** Out of scope for this paper. The §II.F qualitative argument plus the future-work paragraph in §V.E is sufficient.
- **No formal regret bound on the PPR grid search.** An informal one-paragraph convergence argument (§B.3 above) is enough.
- **No alternative hardware platform.** This is a control-algorithm paper. R1 (hardware) owns the hardware-design axis.

---

## E. Summary of required edits for R2

**Tier 1 (required for Accept):**
- §B.1 — assumptions ledger near top of §II.
- §B.2 — PPR(φ_off) landscape figure on one subject.
- §A.1 — block diagram with labeled signals and explicit bandwidth-ordering sentence.
- §C.1 — fix lock-time claim ("4/5" → "3/5").
- §C.2 — fix the phase-rate arithmetic (3.6°, not 0.3°) and recast as "slope change, not discontinuity."
- §C.3 — fix the vacuous 2° update threshold under 12° grid.

**Tier 2 (strongly suggested):**
- §B.3 — one-paragraph local-scan convergence argument.
- §B.4 — state amp-ramp time constant and its coupling to the 3 s PPR dwell.
- §B.5 — formal ZC-detector description.
- §B.6 — phase-lag budget that sums and honestly handles low-SNR ZC latency.
- §B.7 — terminology hygiene around "lock"/"converges"/"stable".

**Tier 3 (presentation):**
- §B.8 — deliver the per-cycle correlation distributions §III.C promises, or strike the promise.
- §B.9 — define alignment procedure for r* explicitly.
- §C.4–§C.7 — unit consistency, PPR-floor semantics, abstract-vs-table reconciliation, N=5/N=6 hygiene.

---

**Disposition for round closure:** I will mark **Accept** when Tier 1 is fully addressed and at least 3 of 5 Tier 2 items are addressed, with no overclaim drift in the abstract or conclusion.
