# ICRA Reviewer #3 Rubric — Biomechanics & Human-Factors Lens

**Reviewer persona.** Biomechanics / human-factors oriented. I read exoskeleton papers asking: *does this controller respect how a human leg actually works, and would a wearer feel it as assistive rather than as a disturbance?* I do not gate-keep on hardware feasibility (Reviewer #1) or on control-theoretic stability proofs (Reviewer #2). I gate-keep on **biomechanical plausibility, gait-cycle interpretability, and what the assistance actually means for the human user**.

**Paper under review.** IMU-free hip exo control. Single motor-velocity signal per side; sin-wave assist parameterized by gait period; PPR (positive-power-ratio) used to auto-tune the phase offset. Validation is algorithm-vs-algorithm offline simulation (IMU-Free Python port vs Samsung DOFC Python port) on 6 subjects walking at 1.25 m/s.

**Hard constraints I will respect** (so I do not write a reject for the wrong reason):
- No multi-speed sweep. 1.25 m/s only.
- No perturbation / stop-and-go.
- No EMG, no metabolic data.
- No paired hardware Samsung baseline — comparison is software-vs-software on the same recorded motor-velocity stream.
- No alternative hardware platform.

These are scope decisions for a 6-page ICRA paper. I may ask about them as **limitations / future-work** items but I will not require new experiments.

What I *will* require: that the biomechanical reasoning behind the method is correctly stated and that the offline comparison is interpreted at the level it actually supports (an algorithmic-equivalence claim, not a clinical-benefit claim).

---

## A. Biomechanical plausibility of the sensing substitution (40%)

This is the load-bearing claim of the paper: that **motor velocity (post-gearbox, on the actuator side)** is a usable proxy for hip kinematics in place of a thigh-mounted IMU. I will press hard here because this is what differentiates the paper.

### A1. Is motor velocity actually a faithful hip-kinematics proxy?
- Does the manuscript explicitly state the **kinematic chain** from hip angle → cuff → output linkage → gear output → motor encoder, and the assumptions that make $\omega_{\text{motor}} \propto \dot{\theta}_{\text{hip}}$ hold (rigid coupling, no cuff slip, no backlash dead-band, no soft-tissue compliance dominating at low torque)?
- Is there a stated **gear ratio** and is the sign/direction convention pinned down (mechanical mirroring left vs right)? A reader from biomechanics should never have to guess which side flexes positive.
- Does the paper acknowledge that motor velocity is a **derived velocity signal**, not an absolute angle? You cannot integrate it for posture without drift. The phase-extraction strategy must work on the velocity signal directly. If they integrate to recover angle, I want drift handling discussed.
- **Sensor delay / phase distortion**: an encoder velocity is computed from finite-difference of position; what is the effective group delay vs an IMU thigh signal? In Samsung DOFC the timing constant $\Delta t$ is the entire control knob — if the IMU-free pipeline has a different latency budget, the same $\Delta t$ does not transfer.

### A2. Does this hold during low-torque / unloaded swing?
- Hip flexion in swing has small torque demand. With a quasi-direct-drive (QDD) actuator the motor can be backdriven by the limb — but is backdrivability quantified anywhere (reflected inertia, friction torque)? If not, motor velocity during swing may *lead* hip velocity by milliseconds (motor catches up) or *lag* (cuff compliance unwinds), and the phase estimate is biased.
- Conversely during stance push-off, the motor is loaded and the encoder velocity is dominated by commanded motion, not human motion. The proxy degrades exactly when assistance matters most. The paper must either show this is not a problem at 1.25 m/s or scope-limit the claim.

### A3. Gear-ratio and mechanical-mirroring sanity check
- I will look for at least one figure overlaying motor-velocity-derived "thigh angle proxy" against a ground-truth IMU thigh signal on the same wearer, on the same stride, with a stated correlation / phase lag. Without this, the IMU-free claim is asserted, not shown.
- If such a figure is impossible within the offline simulation framing, the paper must explicitly state that the IMU-free claim is **algorithmically equivalent** (same downstream phase produced from a different input), not **biomechanically equivalent** (the proxy is biomechanically valid). These are different claims and a biomechanics reviewer will reject conflation.

---

## B. Gait-frequency estimation: is the method biomechanically reasonable? (15%)

Single-speed validation is fine. The method, though, must be defensible across the cadence range a human actually walks.

### B1. Frequency estimator class
- Is it zero-crossing, peak-detection, FFT over a sliding window, adaptive frequency oscillator (AFO, Seo 2015 referenced in PositiveAssist), or auto-correlation? Each has biomechanical failure modes I will check:
  - **Zero-crossing** on motor velocity → vulnerable to double-zero events at heel-strike impact transients and to mid-stance flat zones.
  - **Peak-detection** → vulnerable to swing-phase secondary peaks (knee-strategy walking, short steps).
  - **FFT / windowed** → introduces a window-length delay of 1–2 strides. Acceptable for steady-state but flagged as a future-work issue for transitions (which are explicitly out of scope here, so this is a *limitation* note, not a reject).
- Is there hysteresis / refractory period stated to prevent double-triggering? PositiveAssist uses $h = 3°$ on the relative leg-phase signal; the IMU-free analog should be stated.

### B2. Plausibility of cadence range
- Adult walking cadence at 1.25 m/s is ~105–115 steps/min (~1.75–1.9 Hz step, ~0.87–0.95 Hz stride). Does the estimator's stated bandwidth cover this with margin? Does it degrade gracefully below 0.5 Hz (slow / hesitation gait) or get fooled above ~1.2 Hz (running cadence)?
- I do not require multi-speed data. I do require a one-sentence statement of the **valid frequency window** and what happens outside it.

### B3. Per-leg vs symmetric estimation
- Samsung DOFC uses $y = \sin q_R - \sin q_L$ — explicitly bilateral. PositiveAssist uses a relative leg-phase $\text{RL}(t) = \theta_R - \theta_L$ — also bilateral. If the IMU-free method estimates frequency **per leg independently** from motor velocity, asymmetric gait (limp, prosthesis user, post-stroke) will desynchronize and the sin-wave assist becomes anti-phase on the affected side. The paper does not need to test this, but it needs to declare the architecture (per-leg vs coupled) and to note the asymmetry consequence.

---

## C. Sin-wave assist + PPR auto-tune: alignment with metabolic-cost-reduction principles (20%)

PositiveAssist makes the right biomechanical argument: deliver **positive mechanical work** (clockwise torque–angle loop) and suppress negative work (CCW sub-loops). The PPR (positive-power-ratio) metric the proposed paper uses to tune phase is essentially the same biomechanical objective — assistance is only "good" when its instantaneous power into the joint is positive. I am favorable to this framing.

### C1. Is PPR computed correctly?
- PPR should be $\int_{P>0} P\,dt \;/\; \int |P|\,dt$ over a gait cycle (or an analogous duty-of-positive-power), with $P = \tau_{\text{assist}} \cdot \omega_{\text{hip}}$. The sign convention must be pinned to **hip flexion-positive** consistently. A sign flip anywhere in the pipeline inverts the PPR and the "optimal" phase shifts by $\pi$.
- The benchmark PPR values in PositiveAssist (97.8% walking at 1.25 m/s, 94.8% running) set my expectation. If IMU-free PPR is computed against a *motor-velocity-derived* power instead of true joint power, the numerator/denominator can both be biased — declare which $\omega$ is used.

### C2. Does maximizing PPR align with metabolic-cost reduction?
- **Mechanism**: positive mechanical work into the hip during late stance / early swing offloads iliopsoas concentric work and rectus femoris early-swing burst, both established metabolic-cost contributors (Donelan & Kram 2002 step-to-step transition work; cited in PositiveAssist ref [23]). So *in principle*, PPR-optimal phase ≈ metabolically beneficial phase.
- **Caveat**: PPR is silent on **magnitude**. A controller that delivers 0.5 N·m at perfect phase has PPR ≈ 1 and zero metabolic effect. The paper must acknowledge that PPR is a **necessary, not sufficient**, condition for benefit. A "great" version of this paper says this explicitly. An average version asserts PPR optimality as if it were metabolic optimality.
- **Phase placement vs known beneficial windows**: Lim et al. (TRO 2019) report ~0.3–0.5 s total delay maps to assistance in the late-stance / early-swing window — biomechanically the push-off/swing-initiation transition. PositiveAssist places extension at $0.45 T_i$ post-crossing. The proposed method's tuned phase should land in this neighborhood. If it lands *very* differently I want a biomechanical explanation, not just "PPR was higher."

### C3. Sin-wave shape is a simplification
- True hip moment in walking has a roughly biphasic shape (extensor moment in early stance, flexor moment near push-off → swing), not a clean sinusoid. A sin-wave is a known reasonable first-order approximation and is consistent with prior work (Lim 2019 self-excited oscillator → effectively a delayed sinusoid). I will not penalize the sin-wave choice. I *will* penalize the paper if it claims biomechanical fidelity rather than tractable approximation.

---

## D. Offline-simulation validity for a biomechanics audience (15%)

The validation is algorithm-vs-algorithm on recorded motor-velocity streams. This is the most fragile part of the paper for a reviewer like me and the authors must frame it correctly.

### D1. What the offline sim *can* show
- That, given the same input stream, the IMU-free pipeline produces a commanded torque profile whose phase / PPR / RMS is comparable to (or differs in a stated way from) what a Samsung-port pipeline would produce on the same data.
- This is an **algorithmic equivalence / non-inferiority** claim. It is legitimate. ICRA accepts this.

### D2. What the offline sim *cannot* show
- That the wearer's hip kinematics, EMG, or metabolic cost would be equivalent. The human is not in the loop. There is no closed-loop interaction — the commanded torque is never actually delivered to the leg in this validation. I will reject any sentence that implies physiological benefit from offline data.
- The paper should contain an explicit one-paragraph "what offline simulation does and does not establish" statement. Without it, the reader is invited to over-claim and a strict reviewer will reject on overreach.

### D3. Subject count and statistical framing
- $n = 6$ is consistent with prior work (Lim 2019 used $n = 6$; PositiveAssist used $n = 6$). Acceptable.
- Report **per-subject** outcomes, not only group mean. Inter-subject variability in motor-velocity vs IMU correspondence is the most likely failure mode, and an aggregate hides it. PositiveAssist Fig. 4(b) and Fig. 5 are good models — individual traces + group mean ± SD.
- Use paired statistics (paired $t$-test or Wilcoxon signed-rank for $n = 6$, since same subject is in both algorithm conditions). State the test, state the effect size, do not just give $p$.

### D4. Cycles per subject
- State number of analyzed cycles per subject. 30 cycles per subject (PositiveAssist) is a reasonable target. Fewer is OK if stated, but the variance bound needs to reflect it.

---

## E. What the assistance means for the human user (Human-Factors lens) (10%)

Even though the validation is offline, the paper is proposing a controller that will eventually be worn. A biomechanics/HF reviewer always asks the deployment question.

### E1. Real-world deployability of "IMU-free"
- The motivation — fewer sensors = simpler donning, fewer drift / re-zero issues, less skin-mount maintenance — is legitimate and HF-relevant. The paper should say this explicitly in the intro, not just as a technical claim. PositiveAssist explicitly motivates by deployment ("indicating potential for real-world deployment"). I want the IMU-free paper to do the same.
- Counter-question I will raise: removing the IMU also removes a sanity check. If motor velocity desynchronizes from true hip motion (cuff slip, donning misalignment), there is **no second sensor to catch the failure**. PositiveAssist has the IMU as the primary kinematic source; here the motor encoder is the *only* source. The paper should address fault detection, even briefly (e.g., "if estimated frequency leaves [0.5, 1.5] Hz, the assist is suppressed").

### E2. Negative-work / resistive-assistance risk
- A sin-wave assist that is phase-misaligned by 90° is anti-phase — it actively resists motion. PositiveAssist's whole motivation (Section II) is exactly this risk. The IMU-free paper relies on PPR-tuning to prevent it, but the closed-loop convergence properties of PPR-tuning on motor velocity are not validated against IMU truth here. At minimum the paper should report **worst-case PPR across the 6 subjects**, not just the mean, and define a deployment-time PPR threshold below which assist is suppressed.

### E3. Wearer-perceived smoothness
- Torque-rate (dτ/dt) and torque-rate spikes matter perceptually more than peak torque. PositiveAssist filters with first-order LPF + group delay $\Delta t^{\text{LPF}} \approx 90$ ms; this matters because users feel jerk. The IMU-free pipeline should report a torque-rate metric or smoothness measure (Janna et al. 2024 OAIC-GC reports smoothness explicitly). One sentence and a number is enough.

### E4. Donning variability
- Motor-encoder–based phase is not affected by IMU placement, but it *is* affected by **cuff position on the thigh**. A loose cuff one day, tight cuff the next, slides the effective lever arm and changes the velocity-to-hip-angle gain. Worth a one-sentence acknowledgment.

---

## F. Writing / framing checks (will not reject on these, but they shift my score) (-)

- **Title / abstract honesty.** If the abstract says "validated on 6 subjects" without qualifying *offline simulation*, I will flag it as misleading.
- **Comparison framing.** "IMU-free outperforms Samsung" is overreach if it is software-on-recorded-data. "IMU-free matches Samsung's tuned baseline using a single sensor" is correct and is publishable.
- **Limitations section.** Must explicitly include: single speed, single environment (treadmill, presumably), no human-in-the-loop validation, no fault-detection scheme, single hardware platform. Listing limitations honestly raises the score; hiding them lowers it.
- **Figures I expect to see**:
  1. Motor-velocity stream vs IMU-derived thigh velocity on the same stride (one subject) — establishes the proxy.
  2. Per-leg phase estimate trace over ~5 strides, marking detected events.
  3. PPR-vs-phase-shift curve showing the auto-tune landscape, with the chosen operating point.
  4. Torque–angle loops (a la PositiveAssist Fig. 5) for IMU-free vs Samsung-port. Clockwise traversal + minimal self-intersections is the biomechanical pass criterion.
  5. Per-subject bar/line plot of PPR for both algorithms (individual + group mean ± SD).

---

## G. Scoring rubric

For each of A–E, I score on a 5-point scale (1 = unacceptable for ICRA, 3 = acceptable as-is, 5 = strong contribution). Section F is binary (clean / not clean) and shifts overall by ±0.5.

| Section | Weight | Threshold for "accept" (≥3) |
|---|---|---|
| A. Biomechanical plausibility of sensing substitution | 40% | Kinematic chain stated; proxy fidelity addressed at least qualitatively; one figure or paragraph defending motor velocity as a phase proxy |
| B. Gait-frequency estimation reasonableness | 15% | Estimator class named, hysteresis stated, valid frequency window declared |
| C. Sin-wave + PPR alignment with metabolic principles | 20% | PPR defined with sign convention; phase outcome compared to literature-beneficial window; PPR-vs-magnitude caveat acknowledged |
| D. Offline-simulation validity & framing | 15% | Explicit "what offline sim does / doesn't show" paragraph; per-subject reporting; paired stats |
| E. Human-factors / deployment | 10% | Fault-detection mentioned; donning variability acknowledged; resistive-assist worst case reported |

**Hard-fail conditions** (any one → reject regardless of weighted score):
- Conflating algorithmic equivalence with physiological benefit anywhere in abstract / conclusion.
- No statement of sign / mirroring convention for motor velocity → hip angle.
- Claiming "outperforms Samsung" without that being a same-input software comparison and without effect-size statistics.
- PPR computed against the commanded torque's own $\omega$ rather than an independent kinematic estimate (circular).

**Soft-positive conditions** (any one → push toward accept even if a sub-section is weak):
- Per-subject motor-velocity-vs-IMU overlay figure with quantified phase lag.
- Honest limitations section that explicitly scopes the 1.25 m/s, treadmill, offline framing.
- PPR-vs-phase-shift landscape figure showing the auto-tune is well-conditioned (single broad maximum, not noisy).

---

## H. Questions I will raise in the review (constructive, not gate-keeping)

1. What is the measured phase lag between motor-encoder velocity and a thigh-IMU velocity on this hardware at 1.25 m/s? Even one subject's overlay would resolve the central biomechanical question.
2. How does the PPR-tuned phase offset compare numerically to the 0.4–0.45 $T_i$ range reported in Lim 2019 / PositiveAssist? Convergence to a literature-consistent value is itself evidence the proxy is sound.
3. What is the worst-case per-subject PPR? Mean PPR is not the safety-relevant number.
4. If a wearer's cuff slips during a session, what failure mode does the controller exhibit? Sin-wave continues at the wrong frequency? Sin-wave amplitude rolls off? Hard cutoff?
5. **Future-work-only**, not blocking: how would the method extend across 0.75–3.5 m/s (PositiveAssist's range)? The frequency-estimator bandwidth is the obvious sensitivity.
6. **Future-work-only**: would a paired walking trial (same subject, same day, same hardware, both algorithms in randomized order) be feasible in a follow-up? Offline is enough for ICRA; for journal-level the hardware-in-the-loop comparison will be the natural next step.
