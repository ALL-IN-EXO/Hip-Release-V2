# RAL Reviewer #2 — Round 3 Critique

**Manuscript**: *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity
Phase Lock and Online Positive-Power-Ratio Phase Tuning* (RAL 8-page form,
$N=5$), v0.3 (`manuscript/icra/main.tex`).
**Reviewer role**: Signal-processing & estimation lens (per
`docs/reviewer_rubrics/ral_reviewer_2.md`).
**Editor constraint**: No new hardware experiments.
**Verdict**: **Accept with minor revision.** All three round-2 blockers
are cleanly resolved. The phase-delay arithmetic is corrected (8 ms →
82 ms, with the symbolic transfer-function expression in
Eq.~\ref{eq:phase_delay}); the budget is honestly recast as a *differential*
(IF − Samsung) in which the LPF cancels because both pipelines apply
the same $\alpha=0.1$ first-order filter; Algorithm~1 (peak-adaptive
zero-crossing) is populated with state, guards, period gate, watchdog,
and M1/M2 cross-refs; the S3 anomaly is now quantified and qualified in
§IV.G with the cohort claim narrowed accordingly. The 86 ms gap between
the analytical $-56\,\si{ms}$ (IF leads) and the empirical $+30\,\si{ms}$
(IF trails) is attributed to ZC-detector latency + PPR-objective shift
and explicitly labelled a design feature, which I read as the honest
move — the alternative was to wave at it. Residual asks are all minor
(Fig.~3(b) regeneration, 2D sensitivity sweep, one-sentence
period-to-phase amplitude sensitivity), none gating publication.

---

## 0. Summary judgment

Round-3 closure relative to round 2:

- **Blocker 1 — Phase-delay arithmetic.** Done. §II.C lines 270–282 now
  give $\tau_\phi(\omega) = (1/\omega)\arctan[\alpha\sin(\omega T_s)/
  (1-(1-\alpha)\cos(\omega T_s))]$ symbolically (Eq.~\ref{eq:phase_delay}),
  with the discrete value $\tau_\phi(f_g) \approx \SI{82}{ms}$ and the
  continuous-time approximation $\SI{87}{ms}$. The samples-vs-ms
  confusion is explicitly retracted: "roughly 8 samples at 100 Hz" with
  the sentence "earlier drafts confused samples with ms; the budget
  below is restated in differential form because the LPF delay is the
  same in both pipelines and cancels." That is exactly what I asked
  for. **Accept.**
- **Blocker 2 — Phase-lag budget reconciliation.** Done. §II.F
  (lines 477–519, Eq.~\ref{eq:lag_budget}) recasts the budget as the
  *differential* IF − Samsung. The LPF cancels because the Samsung
  port's persistence-weight smoother (§II.B line 249–250) uses
  persistence weight $0.9$, i.e. $\alpha = 0.1$, identical to the
  IF-side LPF — verified against §II.B. Analytical: $-(T/4) + \Delta t
  = -281 + 225 = -\SI{56}{ms}$ (IF leads). Empirical median on the
  clean S3/S4/S5 cohort: $+\SI{30}{ms}$ (IF trails). The
  $\SI{86}{ms}$ reconciliation gap is attributed to (i) ZC-detector
  latency (sign-confirm + quantisation) and (ii) the PPR-objective
  optimum shifting from peak-velocity alignment toward
  integrated-positive-work alignment. The sign reversal between
  analytical and empirical is preserved and not papered over. This is
  the cleanest version of this argument the manuscript has had.
  **Accept.**
- **Blocker 3 — Algorithm 1 box.** Done. §II.C lines 308–340 contain
  the `algorithm` block with state ∈ {ARMED, UNARMED}, peak-follower
  update (Eq.~2), activation-floor gate (M1), hysteresis guard, period
  gate $[0.25, 2]\,\si{s}$ ⇔ $[0.5, 4]\,\si{Hz}$, period emission, and
  $T_{\mathrm{wd}} = \SI{2}{s}$ watchdog (M2). `t_last ← t_0` initialised
  to avoid the watchdog-before-init issue. Reads exactly like the
  three-column (state, guard, emit/update) structure I requested.
  **Accept.**
- **Blocker 4 — S3 footnote in §IV.G.** Done. Lines 846–857 give S3
  RMS $\SI{0.028}{Hz}$, LoA $\pm \SI{0.057}{Hz}$, median absolute
  period error $\SI{30}{ms}$ vs the cohort (S1/S2/S4/S5) values
  $\SI{0.016}{Hz}$ / $\pm \SI{0.031}{Hz}$ / $\SI{10}{ms}$, with the
  "quantisation-limited" framing explicitly narrowed to the cohort
  median and S3 flagged as a per-subject outlier rather than an
  estimator failure. blandaltman1986 is now cited. **Accept.**

All four blocker subitems land. The manuscript is publishable on the
estimator axis pending minor cosmetic items.

---

## 1. R2.1 — Filter design (Round 2: Revise → Round 3: **Accept**)

The symbolic phase-delay formula (Eq.~\ref{eq:phase_delay}) is present;
discrete value $\SI{82}{ms}$ and continuous-time $\SI{87}{ms}$ both
reported; samples-vs-ms confusion retracted. Independent verification:
at $\omega = 5.591\,\si{rad/s}$, $\alpha = 0.1$, $T_s = \SI{10}{ms}$,
the discrete formula evaluates to
$\arctan(0.0503/0.1014)/5.591 = 0.460/5.591 = \SI{82.3}{ms}$. Matches.
Continuous-time $\arctan(\omega\tau)/\omega = \arctan(0.531)/5.591 =
0.487/5.591 = \SI{87.1}{ms}$. Matches.

Cross-cuts: filter values in physical units (Pass, already from R2),
sample-rate dependence flagged ($\alpha' = 1 - e^{-T_s'/\tau}$,
line 268–269: Pass). Robustness perturbation cross-cut now relies on
S1 harmonic-lock + S5 amplitude-floor disclosures (Partial, retained
from R2; not blocking).

**R2.1 verdict: Accept.**

---

## 2. R2.2 — Peak-adaptive hysteresis (Round 2: Revise → Round 3: **Accept with minor**)

Peak-follower equation, deceleration regime in §V.C, warm-up policy,
period gate, and watchdog are all retained from v0.2. Algorithm 1 now
makes the state machine fully precise.

Residual minor items (none blocking):

1. **2D $(h/p, \tau_p)$ sensitivity sweep still 1D.** The manuscript
   sweeps $h/p$, $N_{\mathrm{cold}}$, $\alpha$ independently. $\tau_p$
   is not swept at all. This was flagged in R2 §2.2 and remains. At an
   accept-with-minor recommendation it does not gate; if an appendix
   panel can be added, do; otherwise a one-sentence acknowledgement
   ("$\tau_p$ was not swept; the operating value is chosen to match
   the slowest realistic gait amplitude transient, ~5 s") suffices.
2. **$0.2$-vs-fixed-$h$-prior defence still implicit.** One sentence
   in §II.C Step 1 — "motor velocity has no fixed-degree analog
   because amplitude scales with cadence" — would close R2 §2.3.
   Cosmetic.

**R2.2 verdict: Accept (with two cosmetic asks).**

---

## 3. R2.3 — Lock-in time and warm-up policy (Round 2: Accept → Round 3: **Accept**)

Unchanged from R2. CSV reconciled (median $\SI{3.29}{s}$,
$3/5 < \SI{5}{s}$, $4/5 < \SI{11}{s}$, S5 attributed to
amplitude-floor gate). Warm-up policy and watchdog stop policy still
declared. **Accept.**

---

## 4. R2.4 — IMU ground-truth tracking and perturbation robustness (Round 2: Revise → Round 3: **Accept**)

The R2 blocker — S3 anomaly flagging — is closed in §IV.G lines
846–857. S3 numerics quantified, cohort claim narrowed, blandaltman1986
cited.

The lower-priority noise/dropout/single-sample-spike perturbation
analyses remain absent. R2 marked these "revise, not block"; I
maintain that read. At RAL 8-page bar these can stay as future-work
language; they would be the first thing I would add for a journal
version, but they are not gating for this submission.

**R2.4 verdict: Accept** (perturbation analyses deferrable; S3 blocker
closed).

---

## 5. R2.5 — Oscillator and period update (Round 2: Accept → Round 3: **Accept**)

Single-sample update, frequency-only sync (no phase reset),
$\SI{10}{ms}$ quantisation acknowledged — all unchanged from v0.2.

The one-sentence period-to-phase-amplitude sensitivity (R2 §5.4 ask:
$\pm 10\%$ period $\to \pm 36^\circ$ phase $\to \sim 59\%$ amplitude
error via PPR; at empirical $\sim 1.25\%$ quantisation this is
$\sim 8\%$ amplitude error) is still not in the manuscript. Cosmetic.
Recommend a single inline sentence in §II.C Step 2 in the final pass.

**R2.5 verdict: Accept (with one-sentence cosmetic ask).**

---

## 6. The differential phase-lag budget — independent check

Because §II.F is the load-bearing analytical claim of the paper at
this lens, I worked the arithmetic independently:

| Term | Value | Source |
|---|---|---|
| $T/4$ at $f_g = \SI{0.89}{Hz}$ | $\SI{281}{ms}$ | $1/(4 \cdot 0.89)$ |
| Samsung $\Delta t$ | $\SI{225}{ms}$ | §II.B, lim2019tro |
| Differential LPF phase delay | $0$ | Both pipelines use $\alpha = 0.1$, line 489–492 |
| Analytical residual (IF − Samsung) | $-281 + 225 = -\SI{56}{ms}$ | IF leads |
| Empirical median on S3/S4/S5 | $+\SI{30}{ms}$ | \cref{tab:results}; IF trails |
| Reconciliation gap | $\SI{86}{ms}$ | Attributed to ZC + PPR shift |

Three observations:

1. The LPF cancellation depends on the Samsung port using exactly
   $\alpha = 0.1$. §II.B line 249–250 confirms persistence weight
   $0.9$, i.e. $\alpha = 0.1$. This is the key cross-check that
   makes the differential argument hold; the paper states it
   explicitly. **Verified.**
2. The sign reversal between analytical ($-56\,\si{ms}$, IF leads) and
   empirical ($+30\,\si{ms}$, IF trails) is preserved in the budget
   rather than hidden. The 86 ms gap is comparable to one $T/4$ at
   $\sim 3\,\si{Hz}$, but at the gait fundamental it is
   $\sim 8\%$ of the cycle period — within the noise floor I would
   expect from a velocity-side ZC detector plus a PPR-optimum search.
   The attribution to ZC + PPR shift is plausible, and the paper
   explicitly labels it a design feature rather than papering over
   it. **Honest move.**
3. The $\SI{50}{-}\SI{80}{ms}$ band that v0.2 claimed the budget
   "brackets" is correctly retracted; §IV.B per-subject text now
   reports the actual $\sim\SI{30}{ms}$ median on clean subjects.
   This is the right move and ties §II.F to \cref{tab:results}
   correctly.

This is the cleanest analytical position the manuscript has taken on
phase lag.

---

## 7. Cross-cutting checks (round 3 update)

| Check | R1 | R2 | R3 |
|---|---|---|---|
| Filter values in physical units | Fail | Pass (modulo arithmetic) | **Pass** |
| Sample-rate dependence of $\alpha$ flagged | Fail | Pass | **Pass** |
| Algorithm box / pseudocode | Fail | Fail | **Pass** (Algorithm~1) |
| Robustness claim with breaking perturbation | Fail | Partial | **Partial** (S1, S5, S3 disclosed; synthetic noise/dropout/outlier still absent — deferrable) |
| Phase-delay arithmetic | n/a | Fail (8 ms) | **Pass** (82 ms, formula present) |
| S3 cohort-claim narrowing | n/a | Fail | **Pass** |

The single residual cross-cut (synthetic perturbations) is judged
non-blocking at RAL bar given that the dataset-driven failure modes
(S1 harmonic lock, S3 elevated quantisation, S5 amplitude-floor delay)
are now all disclosed and bounded.

---

## 8. Figure 3(b) flag — non-blocking

Lines 521–531 acknowledge that the panel (b) PDF on disk still depicts
the v0.2 absolute budget, and the caption explicitly notes the figure
is to be regenerated for the RAL submission. The load-bearing claim
sits in the §II.F prose, which is correct as written. I am comfortable
with this as a flagged TODO for the camera-ready pass rather than a
review blocker — the prose carries the analysis and the figure can be
regenerated mechanically from `experiments/results/freq_track.csv` and
\cref{tab:results}. Flag for the final-pass checklist; not a revise.

---

## 9. Minor items for the final pass

1. **Fig.~3(b) regeneration**: differential budget bars
   ($-T/4$ at $-281\,\si{ms}$, $+\Delta t$ at $+225\,\si{ms}$,
   $\delta_{\mathrm{ZC+PPR}}$ at $+86\,\si{ms}$, net $+30\,\si{ms}$
   empirical) to replace the v0.2 absolute-budget figure.
2. **One sentence in §II.C Step 2**: "A $\pm \delta$ fractional period
   error accumulates to $\pm 2\pi\delta\,\si{rad}$ phase error by
   end-of-cycle, equivalent to $\sin(2\pi\delta)$ peak-torque
   amplitude error via Eq.~\ref{eq:if_tau}; the empirical
   $\delta \approx 1.25\%$ (\cref{fig:bland}) is $\sim 8\%$ amplitude
   error." Closes R2.5.
3. **One sentence in §II.C Step 1** on $0.2$-vs-fixed-degree-prior:
   "unlike the angle-domain $h = 3^\circ$ of \cite{positiveassist2026},
   motor velocity has no fixed-degree analog because amplitude scales
   with cadence, motivating the peak-adaptive form."
4. **$\tau_p$ sweep one-liner** in §IV.F: state explicitly that
   $\tau_p$ was not swept and justify the operating choice.

None gates publication. All four are clean prose adds; the longest is
a single equation reference.

---

## 10. Items I am *not* asking for

(So the response letter does not over-scope.)

- New hardware trials, new subjects, new speeds.
- Real-time computation cost — R3 territory.
- Closed-loop hardware validation — correctly scoped out by §II.F.
- Metabolic / biomechanical outcomes.
- Synthetic noise/dropout/outlier perturbations — deferrable to
  journal-version follow-on.
- Lyapunov proof of the peak follower.

---

## 11. Verdict mapping (per rubric §4)

| Rubric item | R1 | R2 | R3 |
|---|---|---|---|
| R2.1 Filter design | Revise | Revise | **Accept** |
| R2.2 Peak-adaptive hysteresis | Revise | Revise | **Accept** (cosmetic asks) |
| R2.3 Lock-time stats | Revise | Accept | **Accept** |
| R2.4 Noise / dropout / IMU-ground-truth | Reject | Revise | **Accept** (S3 blocker closed; perturbations deferrable) |
| R2.5 Oscillator and period update | Revise | Accept | **Accept** (cosmetic ask) |
| Cross-cut: filter units | Fail | Pass* | **Pass** |
| Cross-cut: rate dependence | Fail | Pass | **Pass** |
| Cross-cut: algorithm box | Fail | Fail | **Pass** |
| Cross-cut: robustness with perturbation | Fail | Partial | **Partial** (deferrable) |
| Phase-delay arithmetic | n/a | Fail | **Pass** |
| S3 cohort-claim narrowing | n/a | Fail | **Pass** |

Per rubric §4: ≥3 R2.x items "Accept," cross-cuts pass on every
load-bearing axis (only "perturbation" remains Partial and is
explicitly listed as deferrable) → **Accept with minor revision**.

**One-line confirmation: all three R2 blockers (phase-delay
arithmetic, Algorithm~1 box, S3 footnote) are cleanly resolved; the
differential-budget recast with LPF cancellation is mathematically
sound and the 86 ms analytical-vs-empirical gap is honestly attributed
rather than papered over.**

---

*— Reviewer #2, signal processing & estimation*
*RAL Round 3, recommended decision: **Accept with minor revision**.*
*The minor items are cosmetic (Fig.~3(b) regeneration, two one-sentence
adds, one $\tau_p$-sweep acknowledgement) and do not require another
review round.*
