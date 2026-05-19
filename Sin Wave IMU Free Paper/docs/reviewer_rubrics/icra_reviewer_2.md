# ICRA Reviewer #2 — Evaluation Rubric

## Reviewer profile

Theory-and-controls reviewer. I judge a control paper on whether the control law is *derived* (not just *described*), whether the closed loop is *analyzed* (not just *demonstrated*), and whether every modeling assumption that makes the math work is *stated* (not silently invoked). Background: nonlinear dynamics, DDEs, phase-locked oscillators, online optimization. I gave Lim 2019 TRO an Accept because it spent four pages on a matrix Lambert-W stability characterization of the delayed-output-feedback loop and stated its simplifying assumptions item by item; I gave several adaptive-impedance hip papers Reject because they presented an adaptation law with no Lyapunov argument and no boundedness claim. I will hold this paper to a *6-page-conference-fair* version of that bar — not to a TRO-length proof — but the controller derivation, the PPR objective, and the closed-loop interpretation must be honest and self-consistent.

I am explicitly **not** the hardware/systems reviewer. Sensor placement, BLE/serial framing, deployment latency, drift-watchdog implementation, BOM, and clinical-style protocol details are Reviewer 1's lane and I will defer to them on those points. Where my concerns and Reviewer 1's overlap (e.g., the amp-ramp safety gate) I will judge it from the *closed-loop dynamical* angle (does ramping make the loop slower than the human pattern change?) and leave the wiring to R1.

## Critical pass/fail criteria for this paper

A submission can be rescued in revision on most items below, but the following four are pass/fail for me:

1. **The closed loop is named and bounded.** The controller observes motor angular velocity ω, infers gait frequency f, integrates phase φ, emits torque τ = A·sin(φ+φ_offset), which is applied to a motor whose ω the controller next reads. This is a feedback path. The paper must (a) draw the block diagram with every signal labeled, (b) state explicitly that PPR-driven φ_offset adaptation is an *outer loop* operating on a slower time scale than the inner phase loop, and (c) acknowledge that any closed-loop *stability* claim is bounded by the offline-replay scope of the validation (see item 4).

2. **The "velocity-90°-leads-angle" claim is qualified.** That identity holds *exactly* only for a pure sinusoid θ(t)=A sin(ωt). Real hip kinematics during walking are quasi-periodic with non-negligible 2nd and 3rd harmonics. The paper must state this as a modeling assumption, and the 50–80 ms phase-lag prediction must be presented as an *order-of-magnitude* consequence of the sinusoidal-projection assumption, not a derived constant.

3. **PPR has a written objective and a written update rule.** Right now PPR (positive power ratio) appears as an evaluation metric *and* as the tuning objective for φ_offset, with two different search strategies (24-point cold-start sweep, ±60°/1 Hz/3 s dwell local scan). I require: (a) PPR(φ_offset) written as a scalar functional of the measured signals, (b) a one-sentence argument for why PPR(·) on real gait data is expected to be unimodal in φ_offset over the local-scan window (or, if it isn't, why the local scan with this dwell still converges), (c) the discretization error of the grid (15° cold-start, scan step in local) discussed against the achievable resolution given the 3 s averaging window and step-to-step variability, and (d) a clear statement of what PPR-floor and drift-watchdog gate against — *divergent* updates, not *suboptimal* ones.

4. **Validation scope is honestly bounded.** The 6-subject comparison is an *offline* Python-vs-Python replay on IMU+motor data recorded under DNN-driven walking. In that replay, the IMU-Free torque output does **not** perturb the motor velocity that the algorithm reads in the next step — the closed loop is broken by construction. The paper must say this in one sentence and must scope the comparison claim accordingly: this is a *torque-shape-replication* result vs. Samsung DOFC, not a closed-loop-stability or biomechanical-outcome result. Without that sentence the paper overclaims and I cannot recommend Accept.

If 1–4 are clean, the paper can be Accept-with-revision even if some of the "hammer" items below are imperfect.

## Things you'll hammer the authors on

These are the items I will write substantive review comments on. They are revisable, not pass/fail.

- **Control-law derivation, not description.** Section II currently (per the abstract) reads like a recipe. Give me the chain: (i) modeling assumption (gait ≈ sinusoidal at frequency f, single dominant harmonic); (ii) consequence (ω leads θ by π/2); (iii) design choice (drive torque at frequency f, phase offset φ_offset to align with the biomechanically desirable timing window); (iv) tuning mechanism (PPR maximization closes the loop on (iii)). Each arrow should be a sentence, not an implication.

- **Zero-crossing + peak-adaptive hysteresis: state the detector formally.** A hysteretic zero-crossing detector on a noisy signal is a thresholded comparator with memory — its false-trigger rate depends on the hysteresis band relative to noise σ and on the dominant-harmonic SNR. "Peak-adaptive" must be defined precisely: is the band a fraction of the running peak? Over what window? What happens when peak amplitude drops (stop-to-walk)? I want one equation, not "we adapt the threshold to the peak."

- **Continuous-phase oscillator: integrator wind-up and frequency-update coupling.** φ += 2π·f·dt with f updated at each detected crossing is fine in steady state but creates a phase discontinuity at each f-update if the integrator is not corrected. Either state that f is updated *only* at φ=2π wrap-around (so phase remains continuous) or analyze the size of the induced jump and argue it is below a stated tolerance.

- **PPR objective formulation.** Write PPR(φ_offset) = E_window[ max(τω, 0) ] / E_window[ |τω| ] (or whichever exact form is used) as a single equation. State the averaging window (presumably the 3 s dwell) and the relationship between window length and gait-cycle count at 1.25 m/s. State whether PPR is computed per-leg or bilaterally. State the lower-bound floor numerically and what triggers it. The current narrative (\"PPR floor\") is not enough.

- **Cost landscape and grid resolution.** A 24-point sweep over 360° = 15° resolution. For a quasi-sinusoidal hip torque profile, the PPR-vs-φ_offset curve is approximately ½(1+cos(φ_offset−φ*)) with subject-dependent harmonics distorting the cosine — expected to be smooth and roughly unimodal. Show one plot of PPR vs φ_offset on one subject. If it is not unimodal, the cold-start sweep can lock to a local optimum and the ±60° local scan cannot recover. This is the single most informative figure you can add for a controls reviewer.

- **Local-scan convergence argument.** ±60° at 1 Hz with 3 s dwell = 3 evaluations spanning 120° per "epoch", roughly. State (a) how the next center is chosen (best of three? gradient sign?), (b) the worst-case time to converge to within one grid step of the optimum, and (c) what happens when the human's *true* optimal φ_offset drifts during the dwell (slow non-stationarity in gait). A one-paragraph informal convergence argument is sufficient — I am not asking for a regret bound.

- **Amplitude ramp as a low-pass on the outer loop.** The amp-ramp safety gate is, in control terms, a rate-limit on the commanded amplitude. State the ramp time constant. State the relationship between the ramp constant and the dwell time of the PPR scan — if the ramp is slower than the dwell, the PPR evaluation is contaminated by a non-equilibrated amplitude. This is a real coupling and I will look for the authors to have noticed it.

- **Open-loop-by-construction validation.** Even if item 4 in the pass/fail list is stated, I will press in the discussion for the authors to explain what *would* be required to validate the closed-loop case: a minimal coupled human-exo dynamical sim (even a single-DoF pendulum like Lim 2019 TRO §II.C used), or live hardware trials. A one-paragraph "future work, closed-loop validation" section is the minimum.

- **Comparison to Samsung DOFC: state the comparison protocol.** Both controllers are run on the *same* recorded motor velocity / IMU stream. Samsung DOFC requires both q_r and q_l (bilateral hip angle). Confirm both controllers see identical inputs, identical filter front-ends where possible, and identical evaluation windows. Shape correlation > 0.93 is a meaningful number only if computed on time-aligned signals with a defined alignment procedure — define it.

- **Phase-lag accounting.** The 50–80 ms inherent lag claim needs a budget: zero-crossing detector latency (≈ ¼ cycle worst case at low SNR? — argue otherwise), low-pass filter group delay, ω-to-θ 90° phase relation contribution, integrator startup. Add the numbers; they should sum to the claimed 50–80 ms.

- **Assumptions ledger.** I want a short table or bulleted list near the top of Section II: (i) steady-state walking, (ii) gait approximately periodic over the averaging window, (iii) hip kinematics dominated by the fundamental harmonic, (iv) PPR landscape locally unimodal around the operating optimum, (v) outer (PPR) loop bandwidth ≪ inner (phase) loop bandwidth ≪ gait frequency f. Each assumption should be acknowledged as a limit on the claim and tied to a figure or number in the experimental section.

- **Terminology hygiene around "stability".** Do not use "stable" colloquially. The paper has at least three different stabilities at play: (a) phase-lock stability of the oscillator (a PLL question), (b) convergence of the PPR outer loop (an online-optimization question), (c) closed-loop stability of the coupled human-exo system (a DDE / coupled-oscillator question, *not* addressed by this work). Each instance of "stable" should be qualified to one of these.

## Things you'll explicitly NOT demand

I will reject co-reviewer asks for the following, and I will state so in my review:

- Multi-speed validation. Single 1.25 m/s steady-state is the dataset; the paper does not and should not claim speed-generalization. R1 may push on this for systems-completeness — I will not.
- Perturbation / disturbance-rejection trials. No such data exists; the paper does not claim robustness to perturbations.
- EMG / metabolic-cost outcome claims for IMU-Free. The CPET data is from DNN trials and the paper correctly does not claim metabolic benefit. I will *check* that this restraint is maintained and will hammer it if the abstract or conclusions drift, but I will not demand new biomechanical outcomes.
- A paired on-hardware Samsung DOFC trial. The Samsung baseline is a published, formally-described controller (Lim 2019 TRO); a faithful Python port running on the same recorded data is an acceptable comparison for a shape-replication claim at the 6-page conference scope.
- A full DDE / Lambert-W stability proof of the closed loop. This is not a delayed-self-feedback controller; the Lim 2019 framework does not directly apply, and proving DDE stability for an outer-loop-tuned sinusoid driving a coupled human-exo plant is a stand-alone paper. A one-paragraph qualitative closed-loop argument plus the open-loop-by-construction acknowledgement (pass/fail item 4) is sufficient for a 6-page conference.
- Alternative hardware platforms or hardware-design contributions. This is a control-algorithm paper. R1 owns hardware.
- A formal regret or convergence-rate bound on the PPR grid search. An informal argument that the local scan tracks the optimum within one grid step over the dwell window is sufficient. I will not demand online-learning-theory bounds.

## Your decision rubric

| Outcome | Condition |
|---|---|
| **Strong Accept** | All four pass/fail items clean; assumptions ledger present; one PPR-vs-φ_offset plot showing the cost landscape; phase-lag budget adds up; explicit open-loop-by-construction acknowledgement with future-work closed-loop validation paragraph. |
| **Accept** | All four pass/fail items clean. At least 7 of the 11 "hammer" items addressed. Remaining issues are presentation-level and the controller derivation reads as derivation, not recipe. |
| **Weak Accept / Borderline** | Three of four pass/fail items clean; item 4 (validation scope) acknowledged at least in the discussion if not the abstract. PPR objective written formally even if cost-landscape figure is missing. The paper is honest about what it does and does not show. |
| **Weak Reject** | Any one pass/fail item unaddressed *or* the abstract/conclusion overclaims closed-loop stability or biomechanical benefit. Recoverable in a major revision. |
| **Reject** | Two or more pass/fail items unaddressed; PPR presented without an objective equation; "stable" used colloquially throughout; offline-replay scope not acknowledged. The work may be valuable but the writeup is not at conference-acceptance quality on the controls axis. |

Tie-breaker between adjacent rows: if the paper is honest about its scope and the controller derivation is *legible* (a controls reader can reproduce the algorithm from Section II without reading the code), I bias upward by one row. If the paper overclaims even once in the abstract, I bias downward by one row regardless of body-text quality — controls reviewers read abstracts adversarially.
