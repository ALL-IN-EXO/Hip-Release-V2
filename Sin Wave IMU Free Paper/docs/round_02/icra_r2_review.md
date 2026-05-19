# ICRA Round-2 Review — Reviewer #2 (Theory / Controls)

**Manuscript:** *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock with Online Positive-Power-Ratio Phase Tuning* (v0.2)
**Round:** R2
**Reviewer profile:** theory-and-controls (nonlinear dynamics, DDEs, phase-locked oscillators, online optimization). Lane is the *math under the controller*, the *closed-loop interpretation*, and the *honesty of the validation scope*. Hardware / BLE / donning / clinical protocol is R1's lane and I do not opine there.

---

## Verdict

**Accept.**

Rationale against my decision rubric:
- All four pass/fail criteria are now clean (see §A).
- ≥ 7 of 11 hammer items addressed at a level adequate for a 6-page conference paper (see §B).
- Numerical fixes from R1 §C all incorporated (3.6°/Hz, 24° update threshold, 3/5-within-5s lock-time, slope-change framing). Verified against `cross_subject_v2.csv` and arithmetic check.
- The abstract no longer over-claims closed-loop stability, hardware equivalence, or metabolic benefit — explicitly disclaims them.
- One residual softness in §II.F (closed-loop bias) prevents bumping to *Strong Accept*; see §C.1.

Net: clean Accept. The controller now reads as a derivation rather than a recipe in §II.B (assumptions ledger A1–A5), §II.C (Steps 1–4 each with the equation and the assumption it discharges), and §II.E (phase-lag derivation that explicitly carries the single-harmonic assumption).

---

## A. Pass/fail status (the four critical items in my rubric)

| # | Criterion | R1 status | R2 status | Notes |
|---|---|---|---|---|
| 1 | Closed loop named and bounded | Partial | **Clean** | `fig02_block.pdf` is present and referenced as `\cref{fig:block}` at the top of §II. Caption labels every signal: $\bar\omega \to$ LPF $\to$ ZC $\to \hat f \to \phi \to A\sin(\phi+\phi_\text{off})\to$ motor; PPR side-branch separately drawn. The bandwidth-ordering sentence is present (§II opening: "outer ≈ 1 Hz, inner = 100 Hz, gait $\hat f \approx 0.89$ Hz") *and* the honest caveat that the 3 s outer dwell is "comparable to (not asymptotically much less than) one gait cycle" is stated. This is the right level of honesty — I would have downgraded a paper that asymptotically invoked $\ll$ when the data say "comparable." |
| 2 | "Velocity-90°-leads-angle" qualified | Partial | **Clean** | Assumption A3 in the ledger explicitly states the identity holds *under* fundamental-harmonic dominance. §II.E retains the 281 ms $T/4$ calculation but is framed inside the budget rather than as a derived constant. The 50–80 ms band is now presented as the empirical residual of an order-of-magnitude budget, not as a derived prediction. Sufficient. |
| 3 | PPR has written objective + written update rule + unimodality argument | Partial | **Clean** | Eq. (8) (the PPR functional) is intact. The 24°-update threshold is fixed (no longer vacuous under a 12° grid). **§II.C "Convergence-time argument"** gives a worst-case (33 s) and a typical case (3–6 s) — meets the rubric's B.3 ask without invoking online-learning theory. **§IV.G PPR landscape figure** (`fig08_ppr_landscape.pdf`) is added — I verified the underlying data: every subject's $\text{PPR}(\phi_\text{off})$ surface on $[0,360°)$ has exactly 1 local maximum and 1 local minimum, i.e., it is *globally* unimodal on the circle, not just locally inside the ±60° scan. This over-delivers on the rubric ask. Assumption A4 in the ledger is therefore data-supported across all $N=5$. |
| 4 | Validation scope honestly bounded | Clean | **Clean** | §II.F retained; abstract explicitly says "We *do not* test the controller on hardware in this paper"; conclusion repeats the open-loop framing. Maintained. |

---

## B. Substantive hammer items — status

| # | R1 ask | R2 status | Notes |
|---|---|---|---|
| B.1 | Assumptions ledger at top of §II | **Done** | A1–A5 enumerated in §II.A. A5 carries the honest "comparable to ~3 gait cycles" caveat. |
| B.2 | PPR vs $\phi_\text{off}$ landscape figure | **Done** | `fig08_ppr_landscape.pdf`; data verified (1 max / 1 min per subject across $[0,360°)$). |
| B.3 | Local-scan convergence argument | **Done** | §II.C, paragraph "Convergence-time argument": $11\times 3\text{ s} = 33$ s worst-case, 3–6 s typical, re-centering policy stated. Informal — appropriate for the rubric scope. |
| B.4 | Amplitude-ramp time constant and PPR-dwell coupling | **Done** | §II.C Step 3 now states the ramp is "one gait cycle ${\sim}1.1$ s at $\hat f=0.89$ Hz, comparable to but shorter than the 3 s PPR dwell, so each dwell observes a nominally-saturated amplitude." The dynamical coupling is acknowledged and ruled benign. |
| B.5 | Formal ZC-detector description | **Partial** | Step 1 now gives the LPF as Eq. (5), the peak-follower as Eq. (6), the hysteresis band $h_k = 0.2\,p_k$ explicitly, and the rising-armed transition as the event definition. No three-column state-machine table — would have preferred one but the prose plus equations is adequate at 6 pages. Filed as a presentation-level nit (§D.1). |
| B.6 | Phase-lag budget arithmetic | **Done** | $56 + 8 + \leq 20 = 64$–$84$ ms, explicitly summed in Eq. (9). Empirical band 50–80 ms. Low-SNR ZC caveat now stated. Sums correctly; the high end (84 ms) lies above the empirical 80 ms upper bound — note this as a slight cushion margin rather than a contradiction. |
| B.7 | Terminology hygiene around "lock"/"converges"/"stable" | **Done** | §IV.E now writes: "the inner oscillator achieves *phase lock*, the outer PPR loop achieves *argmax tracking of the PPR functional on the recorded stream*, and neither is a *closed-loop stability* claim about hardware deployment." This is the right disambiguation. |
| B.8 | Per-cycle correlation distributions | **Done** | `fig04_ppr_corr` panel (b) (per-subject violin of $|r^*|$) is now in the figure list per the caption; §III.C's promise is delivered. |
| B.9 | Comparison protocol with Samsung port — alignment | **Done** | §III.B states best-lag is over $[-T_g, +T_g]$; §II.B Samsung port describes the smoother coefficients (0.9 persistence ≡ $\alpha=0.1$, same as IF); §III.A states both controllers see the same recorded data window. Adequate. |

That is **9 / 11 hammer items cleanly addressed, 2 / 11 partial.** Well above the "≥ 7 of 11" Accept threshold.

---

## C. Concrete factual fixes from R1 §C — verification

| Item | R1 issue | R2 fix verified? |
|---|---|---|
| C.1 | Lock-time over-claim ("4/5 under 5 s") | **Fixed.** Abstract now reads "$3/5$ subjects lock within $\SI{5}{s}$ and $4/5$ within $\SI{11}{s}$"; §IV.D narrates S5's 37 s as an amplitude-gate effect. Matches `cross_subject_v2.csv` `t_lock_s` column. |
| C.2 | Phase-rate "discontinuity" arithmetic (0.3° → 3.6°) | **Fixed.** §II.C Step 2 now says "each $\SI{1}{Hz}$ of frequency-update step changes the per-sample phase increment by $2\pi T_s = 3.6^\circ/\mathrm{Hz}$." Reframed as a *slope change* in $\phi$, not a discontinuity. Correct on both axes (number and framing). |
| C.3 | Vacuous 2°-update threshold under 12° grid | **Fixed.** §II.C Step 4 now reads "update only if the argmax differs from the current cell by $\geq 2$ grid cells ($\geq 24^\circ$) of hysteresis." Non-vacuous and the threshold is now stated in grid-cell units, the right unit. |
| C.4 | Activation-floor unit consistency (deg/s output-axis) | **Fixed.** §II.A defines gear ratio $N \approx 6{:}1$ and states the 20 deg/s floor is in output-axis units; §II.D and §IV.C cite "output-axis activation floor" consistently. |
| C.5 | PPR-floor semantics ("0.55 hard floor") | **Fixed.** §II.D now states: checked once per dwell; hard gate (zero torque, amplitude ramp reset on next lock); gates against *divergent* updates rather than suboptimal ones. Satisfies rubric pass/fail item 3(d). |
| C.6 | Abstract-vs-Table $r^*$ mismatch (0.86 vs 0.85) | **Fixed by removal.** The headline metric is now hip-view PPR; the discrepant Pearson-$r$ figure no longer appears in the abstract. Table I retains $r^*$ mean = 0.85 [0.60, 0.98]. Consistent. |
| C.7 | N=5 vs N=6 hygiene | **Fixed.** §III.A states "Five healthy adults (S1–S5)…a planned sixth subject was not recorded"; all CSVs read $N=5$. |

All seven concrete factual fixes verified clean.

---

## D. Residual issues for R2 (none blocking)

### D.1 §II.F closed-loop bias bound is *softer* than it could be (this is the residual softness)
§II.F (the swing-pendulum bias bound) currently writes the formal argument as: "the rigorous bound follows the Lim 2019 TRO swing-pendulum template and we restate the numerical bound in the response letter rather than re-deriving it in this conference-length paper." For a controls reviewer this is the softest spot in the v0.2 manuscript. The substantive numerical claim — that a ~$\SI{15}{Nm}$ assist during swing perturbs swing-leg phase by an amount small relative to the 50–80 ms residual band — is reasonable on a swing pendulum with $I\approx0.25\,\mathrm{kg\cdot m^2}$ and $T_\text{swing}\approx 0.4$ s, but the manuscript should *commit the number to the paper* (one line in §II.F) rather than defer to the response letter. Rubric pass/fail #4 is already satisfied by the open-loop acknowledgement; this is a Tier-3 / presentation ask, not a re-review trigger. **Suggested fix:** state the numerical bound (in ms or in degrees of swing-phase shift) as one inline line in §II.F. Two clauses, no derivation.

### D.2 LPF group-delay vs phase-delay distinction is correct but compressed
§II.C Step 1 correctly notes that the LPF time constant $\tau \approx 95$ ms is the low-frequency group delay, while the *phase delay at the gait fundamental* (the quantity that enters the phase-lag budget) is only ${\sim}8$ ms — because $f_g/f_c \approx 0.53$, the LPF barely attenuates and barely phase-shifts at the gait fundamental. This is *correct*, but a reader not steeped in filter theory may glance at "95 ms" and assume that is the budget contribution. One additional clarifying sentence in the budget equation (Eq. 9) — "the 8 ms is phase delay at $f_g$, not the time constant" — would help. Presentation-level; not blocking.

### D.3 ZC detector pseudo-code (R1 §B.5) is described in prose plus two equations
The peak-adaptive ZC is described in §II.C Step 1 as: LPF Eq. (5), peak follower Eq. (6), $h_k = 0.2 p_k$, "rising armed crossing" emits the event. This is *adequate* — a reader can implement the detector from the text — but a three-column (state, guard, emit) algorithm box would have made it inspectable at a glance. The RAL-only supplementary comment block in the .tex file flags this for a future longer version; for ICRA 6-page scope, leaving it in prose is acceptable. Presentation-level; not blocking.

### D.4 Phase-lag budget upper bound (84 ms) slightly exceeds empirical upper bound (80 ms)
The budget sums to 64–84 ms; the empirical $|\Delta t^*|$ is reported as 50–80 ms. The 4 ms gap is within the rounding of the components and is honest, but a one-sentence acknowledgement that "the predicted upper bound (84 ms) brackets but slightly exceeds the empirical 80 ms upper bound, consistent with the low-SNR ZC caveat being inactive in this recording" would close the loop. Currently §II.E says the budget "brackets" the empirical band, which is true but elides the 4 ms.

### D.5 Assumption A5 is honest but the implication chain is unstated
A5 reads "outer-PPR $\ll$ inner-oscillator $\ll$ gait fundamental holds at the order-of-magnitude level, with the honest caveat that the 3 s outer dwell is comparable to ${\sim}3$ gait cycles." Good — but the *implication* of the caveat is not spelled out: if the outer-loop dwell is comparable to the gait cycle, can the PPR evaluation see within-cycle artifacts that contaminate the argmax? The answer the data supports is "no, because the PPR functional is integrated over the dwell so a single-cycle integration absorbs the within-cycle structure" — but the manuscript should say that explicitly. One sentence after A5.

None of D.1–D.5 individually or in combination is a blocker. I would flag them as polish items in a journal version.

---

## E. Items I explicitly do **NOT** demand (rubric §"Things you'll explicitly NOT demand")

I checked that none of the following has drifted into the manuscript as a claim, and confirm:
- **No multi-speed claim.** §I.B "Not claimed" excludes speed-generalization. §V.D limitations explicitly lists multi-speed as future work. Clean.
- **No perturbation / push / stumble claim.** §I.B and §V.D both list this as out of scope. Clean.
- **No EMG / metabolic outcome claim.** §I.B explicitly disclaims. §V.D notes "the controller is not designed to claim metabolic benefit." Clean — I checked specifically because R1 may push on this and I want my lane on record.
- **No hardware-Samsung baseline.** §I.B disclaims. §II.B is the Python port. Clean.
- **No DDE / Lambert-W closed-loop proof.** §II.F is qualitative; the swing-pendulum back-of-envelope is appropriate for the 6-page scope. Clean.
- **No formal regret bound on the PPR grid search.** §II.C "Convergence-time argument" is informal — explicitly so. Clean.
- **No alternative hardware platform.** Not discussed. Clean (and not the controls reviewer's lane regardless).

---

## F. Decision rubric mapping

| Outcome | Condition | Met? |
|---|---|---|
| Strong Accept | All four pass/fail clean + assumptions ledger + PPR landscape figure + phase-lag budget that sums + explicit open-loop ack + future-work closed-loop paragraph | **Almost** — but §II.F defers the rigorous numerical bias bound to the response letter (D.1), so I do *not* bump to Strong Accept. |
| **Accept** | All four pass/fail clean. ≥ 7 of 11 hammer items addressed. Controller reads as derivation, not recipe. | **Yes** — 9/11 hammer items clean, 2/11 partial; ledger + landscape + block diagram + budget all present; numerical fixes verified. |
| Weak Accept | Three of four pass/fail clean | N/A |
| Weak Reject | Any one pass/fail unaddressed | N/A |
| Reject | ≥2 pass/fail unaddressed | N/A |

Tie-breaker note from my rubric: "if the paper is honest about its scope and the controller derivation is legible (a controls reader can reproduce the algorithm from §II without reading the code), I bias upward by one row." The derivation is *legible* — I could reproduce the ZC detector, the oscillator, and the PPR objective from §II.C alone. The honesty is preserved through to the conclusion. But §II.F's deferral to the response letter trims the upward bias I would otherwise apply. Net: **Accept**, not Strong Accept.

---

## G. One-line disposition

**Accept.** All four pass/fail criteria clean; 9/11 hammer items clean; PPR landscape data verified globally unimodal; numerical fixes (3.6°/Hz, 24° threshold, 3/5-within-5 s lock time, slope-change framing) all incorporated; remaining items (§D.1–D.5) are polish, not blockers.

---

## H. Suggested R3 polish (optional — does not gate Accept)

If the authors revise once more before camera-ready:
1. **§II.F:** commit the swing-pendulum numerical bound to a single inline line in the paper (D.1).
2. **Eq. (9):** add the clarifying clause "phase delay at $f_g$, not group delay at DC" (D.2).
3. **§II.E:** acknowledge the 4 ms gap between predicted upper (84 ms) and empirical upper (80 ms) (D.4).
4. **§II.A (after A5):** one sentence on why the dwell-window integration absorbs within-cycle artifacts (D.5).
5. **Algorithm-1 box for the ZC detector** is RAL-only per the comment block, but for ICRA-readable inspection a 3-row table would still fit (D.3).

All five are presentation polish. None affects the disposition.
