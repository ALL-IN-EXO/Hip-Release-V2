# ICRA Reviewer #3 — Biomechanics & Human-Factors Lens

**Paper.** *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock and Positive-Power-Ratio Auto-Tuning.*

**Recommendation.** Weak accept, conditional on the revisions in Section "Required revisions" below. The paper is honest about its scope (offline algorithm cross-validation, not human-in-the-loop), the sensing-reduction claim is biomechanically defensible at the tested condition, and the S2 sign-invariance result is a real and well-framed operational finding. The two things that keep this from a stronger accept are (i) the biomechanical proxy figure (Fig. 3a) is described but not quantified in the text — there is no number for the motor-velocity-vs-hip-velocity phase lag on the actual data — and (ii) the discussion conflates "PPR-equivalent" with "mechanically beneficial" in two places in a way the rubric flags as a hard-fail candidate. Both are addressable without new experiments.

**Score summary (rubric §G).** A=3, B=3, C=3, D=4, E=2. Weighted: 0.40·3 + 0.15·3 + 0.20·3 + 0.15·4 + 0.10·2 = **3.05** before §F adjustment. §F is mostly clean (-0 to -0.25 — abstract/scope honest, limitations explicit; one overreach in conclusion noted below).

---

## A. Biomechanical plausibility of the sensing substitution — 3/5

**What is done well.**
- §III/Method states the kinematic interpretation clearly enough that motor velocity is treated as *velocity*, not integrated to angle. No drift bookkeeping is needed because phase is extracted from the velocity signal directly. This is the correct architectural choice and the rubric (§A1, bullet 3) is satisfied.
- §IV.B (`phase-derivation`) gives the analytical $T/4 = 281\,\text{ms}$ velocity-vs-angle phase relationship and budgets it against Samsung's $\Delta t = 225\,\text{ms}$. The predicted residual of $56\,\text{ms}$ landing inside the empirical $50$–$80\,\text{ms}$ band is exactly the right level of analysis for a biomechanics audience, and it is the strongest single argument in the paper. This is the soft-positive condition the rubric explicitly calls out (§G soft-positive: PPR-vs-phase landscape; this is the phase-budget analog).
- Sign / mirroring convention for motor velocity → hip frame is stated in §III.C, Eq. (8) and again in §IV.D for S2. The "per-leg direction calibration is applied post-output" sentence in §III.B and $s_L = \text{sgn}(\text{corr}(\dot q_L, \omega_L))$ in §IV.B-Metrics together pin the convention down. Rubric §A hard-fail (no sign convention) is avoided.

**What is missing.**

1. **The Fig. 3(a) overlay has no quantified phase lag in the text.** The caption asserts "in phase up to sign and gear-ratio." This is the load-bearing biomechanical figure of the paper and it is described qualitatively. The rubric §A3 explicitly asks for a stated correlation / phase lag on the overlay. The CSV in `cross_subject_v2.csv` already contains `corr_best_lag` and `best_lag_ms` per subject between IMU-free and Samsung *torque* — but the comparable quantity for the **direct sensor pair** $(\dot q_L, \omega_L)$ on the same stride is not reported anywhere. One number ("median per-subject phase lag between $\omega_L$ and $\dot q_L$ on a stride-locked overlay is $X \pm Y$ ms, equivalent to $Z^\circ$ at $\hat f = 0.89\,\text{Hz}$") in the caption or in §IV.A would convert this from asserted to shown.

2. **The kinematic chain is not laid out explicitly.** The reader has to infer from "joint motor's angular velocity, already available from the actuator's encoder" and the mirroring sentence in §III.C that there is a gearbox between hip and motor. The gear ratio is never stated. For a biomechanics reviewer this is a real gap because the velocity-to-hip-velocity gain — and any backlash dead-band — affects the SNR of the zero-crossing detector. One sentence in §III.A stating "the actuator is a QDD-style geared motor with ratio $N$, so $\omega_\text{motor} \approx N \dot\theta_\text{hip}$ in the absence of cuff slip and backlash, and we make no use of the gain magnitude — only the phase, which is gain-invariant," would satisfy rubric §A1.

3. **Low-torque / swing fidelity not addressed.** Rubric §A2 asks whether motor velocity remains a faithful hip-phase proxy in swing (low load → backdriven motor, cuff compliance can dominate) and during push-off (motor is loaded → encoder velocity dominated by commanded motion). The paper sidesteps this because in the recording the actuator is driven by a third (NN) controller, so motor velocity is *partly* commanded throughout the cycle. This is actually a **stronger** form of the §A2 concern and deserves explicit treatment: motor velocity in the recorded data reflects a superposition of (a) human hip motion translated through the cuff, and (b) the third controller's own command. The fact that the IMU-free pipeline still recovers the gait fundamental is *evidence* that the human-locomotion component dominates the spectrum near $f_g$, but the paper does not argue this; it assumes it. One paragraph in §IV.F (`closedloop`) saying "the spectrum of $\bar\omega$ near $f_g$ is dominated by the locomotor pattern; the third controller's command is approximately a low-Q smoothing of the same fundamental and does not introduce spurious peaks within the $[0.5, 4]\,\text{Hz}$ gate" would close this hole. If a spectrum plot exists, please add it.

4. **Algorithmic vs biomechanical equivalence — partially conflated.** The rubric §A3 (last bullet) and §F hard-fail call out conflation. The paper does this *mostly* right: the abstract says "PPR-equivalent shaping," the scope-of-claims box (§I.A) is clean, the discussion §V.A is clean. But the conclusion's "PPR-equivalent sinusoidal assistance on $N=5$ healthy adults" is borderline — "on subjects" is the kind of phrase that invites a biomechanically-naive reader to hear "subjects benefited from PPR-equivalent assistance," which is not what the offline result supports. Suggested rewrite: "PPR-equivalent sinusoidal assistance *in offline replay on motor-velocity streams from* $N=5$ healthy adults."

**Score: 3/5** (threshold for "accept" met: kinematic chain implied, sign convention pinned, phase budget defended analytically — but proxy fidelity is asserted, not numerically shown, on the actual data).

---

## B. Gait-frequency estimation — 3/5

**What is stated.**
- Estimator class: peak-adaptive zero-crossing on the bilateral mean of motor RPM, with armed/unarmed state machine and hysteresis $h_k = 0.2\,p_k$. This is the rubric §B1 disclosure — explicit and adequate.
- Hysteresis stated, valid frequency window stated ($[0.5, 4]\,\text{Hz}$ gate; previous $\hat f$ held outside; zero output if no crossing in 2 s).
- Per-leg vs symmetric: the bilateral mean $\bar\omega = (\omega_L+\omega_R)/2$ is used. This is a **coupled** estimator, which is the right choice for symmetric gait. The rubric §B3 asymmetry consequence is not discussed but the rubric also says "the paper does not need to test this, but it needs to declare the architecture." The architecture is declared (Eq. 4), so this is met. A one-sentence acknowledgment in §V.F (limitations) that asymmetric gait may not be handled by a coupled estimator would be a free improvement.

**Where it is weak.**

1. **The S1 harmonic-lock failure is reported honestly, but the mitigation is not specified concretely enough.** §IV.E says "adaptive band-pass at $\hat f$, second-derivative gating" as future work. For ICRA this is acceptable — but the rubric §B1 zero-crossing failure-mode bullet asks specifically about double-zero events at heel-strike and mid-stance flat zones, which is exactly what the S1 narrative reads as. Saying "this is the classic ZC failure mode and the rubric-cited mitigations (band-pass at $\hat f$, refractory period stretching) are listed for future work" raises the diagnostic clarity at zero word cost.

2. **Cadence-range plausibility.** The estimator window of $[0.5, 4]\,\text{Hz}$ comfortably covers 1.25 m/s walking ($\hat f \approx 0.89\,\text{Hz}$ stride frequency observed; rubric §B2 expects $\sim 0.87$–$0.95\,\text{Hz}$ — matches well). The upper bound of 4 Hz is generous (running cadence is $\sim 1.5$–$2\,\text{Hz}$ stride) and the lower bound of 0.5 Hz covers slow walking. Good.

3. **Cold-start lock time.** S5 at 37 s is an outlier flagged in §IV.G and attributed to amplitude buildup at the start of the recorded window. The CSV confirms `t_lock_s = 37.35` for S5 vs 2.53–10.81 s for the others. The 5-s target is met by 4/5 subjects, as stated. This is fine.

**Score: 3/5.** Estimator class named, hysteresis stated, valid frequency window declared. The S1 failure mode is openly reported, which the rubric rewards.

---

## C. Sin-wave assist + PPR auto-tune: alignment with metabolic principles — 3/5

**What works.**
- PPR formula (Eq. 7) matches the rubric's expectation: $\sum_+ P / \sum |P|$ over a window, with $P = \tau \cdot \omega$. The window length $W = 4/\hat f$ s clipped to $[4, 12]$ s is reasonable for a steady-state objective.
- Two-stage grid search (cold-start coarse $15^\circ$ then steady-state $\pm 60^\circ$ at $12^\circ$ with 3 s dwell, 1 Hz update) is well-designed for a phase-search-on-a-1D-landscape problem. The rubric §G soft-positive expects a PPR-vs-phase landscape figure showing the auto-tune is well-conditioned. **This figure is absent**, and its absence is the single biggest "easy win" the authors are leaving on the table. A 1-panel addition to Fig. 4 showing $\text{PPR}(\phi_\text{off})$ on one subject's window — ideally S4 (a clean case) and S2 (the sign-inverted case, to show the landscape moved by $\pi$) — would directly support the §C claim and would also defuse rubric §H question 4 ("if the cuff slips, what failure mode?") by showing the landscape's broadness.

**Where the paper has a hard-fail risk and needs to fix it.**

1. **PPR is computed against the motor velocity $\omega_k$ used to derive $\tau_k$.** Eq. (7) defines $\tau_k(\phi_\text{off}) = A \sin(\phi_k + \phi_\text{off})$ where $\phi_k$ is the oscillator phase locked to $\bar\omega$ via zero-crossings, and $\omega_k$ in the PPR formula is "the corresponding motor velocity sample." The rubric §C1 and §G hard-fail #4 explicitly flag this: "PPR computed against the commanded torque's own $\omega$ rather than an independent kinematic estimate (circular)." This is the most serious technical concern in the review. The IMU-free "motor view" PPR is, by construction, vulnerable to inflation because $\tau$ and $\omega$ share their fundamental phase by design. The mean motor-view PPR of $0.93$ should therefore be read as an **internal consistency check** of the phase-lock loop, not as a biomechanical-benefit number.

   **What rescues this:** the paper *also* reports a hip-view PPR using the **IMU-derived** $\dot q_L$ as the independent kinematic estimate, exactly as the rubric requires (rubric §C1: "if IMU-free PPR is computed against a motor-velocity-derived power instead of true joint power…declare which $\omega$ is used"). Per-subject hip-view PPR is in Table I and the cross-subject mean is 0.91 [0.78, 0.98]. This is the **non-circular** number and the paper should foreground it. Required edit: in §IV.A and the abstract, the headline PPR figure should be the hip-view PPR (0.91) not the motor-view PPR (0.93). The abstract currently reports both, which is good, but the motor-view number appears first and is implicitly the headline. Swap them, or qualify motor-view explicitly as "internal-consistency PPR (algorithm self-evaluation)" and hip-view as "kinematically-independent PPR (the rubric-relevant number)." Without this fix, a strict reviewer can invoke rubric §G hard-fail #4 — and the §C score drops to 2.

2. **Phase placement vs literature beneficial window.** Rubric §C2 asks whether the tuned $\phi_\text{off}$ lands near the Lim 2019 / PositiveAssist $0.4$–$0.45\,T_i$ beneficial window. The paper does not report the tuned $\phi_\text{off}$ values per subject. The CSV has best-lag-ms between *torques* but not the absolute $\phi_\text{off}$ chosen. Adding the per-subject converged $\phi_\text{off}$ as a column in Table I, with one sentence interpreting it relative to the late-stance / early-swing window, is the rubric §C2 ask. Without it the reader cannot confirm that PPR-optimal phase ≈ literature-beneficial phase, which is the whole point of the metabolic-alignment argument.

3. **PPR-vs-magnitude caveat acknowledged?** Yes, partially. §V.D (`Pure-sinusoid null caveat`) handles a related point (a sinusoid at $\hat f$ also matches Samsung), but it does not state the rubric §C2 caveat ("PPR is silent on magnitude; a 0.5 N·m perfectly-phased assist has PPR ≈ 1 and zero benefit"). Suggested addition to §V.D or §V.F: "PPR is a necessary but not sufficient condition for metabolic benefit; an arbitrarily small assist with correct phase has PPR ≈ 1. The user-tunable amplitude $A$ is therefore a separate magnitude knob that this paper does not study." This is one sentence and it converts the C score from "acceptable" to "strong."

4. **Sin-wave shape disclaimer.** Rubric §C3 warns against claiming biomechanical fidelity for a sinusoid. The paper handles this correctly — the abstract, scope box, and conclusion all use "PPR-equivalent" rather than "biomechanically optimal." Good.

**Score: 3/5** — contingent on the headline number being the hip-view PPR (the non-circular one), not the motor-view PPR. As currently written this is borderline 2/3.

---

## D. Offline-simulation validity & framing — 4/5

**This is the strongest section of the paper.**

- §I.A `Scope of claims` is a textbook example of the rubric §D2 ask. Three explicit "claimed" bullets and a full paragraph of "not claimed" — metabolic, hardware-Samsung, closed-loop, perturbations, multi-speed, clinical. This is the rubric §G soft-positive condition "Honest limitations section."
- §IV.F `Closed-loop bias caveat` is exactly the rubric §D2 paragraph: "the commanded torque is never actually delivered to the leg." The "$\le 15\,\text{Nm}$, $\sim 10\%$ of hip extension moment" framing for why open-loop is informative is the right defense and is responsibly hedged.
- Subject count $N = 5$ — the rubric §D3 calls $N=6$ acceptable. $N=5$ is fine, especially given the per-subject reporting. The paper says "$N=5$" in body but the abstract initially says "$N=5$." Consistent. (Note: the body text occasionally writes "4/5 subjects" — please confirm S1 is included in the cohort and not excluded; the CSV has 5 rows including S1, which is consistent.)
- Per-subject reporting: Table I gives all 7 metrics × 5 subjects, plus mean and 95% bootstrap CI. Rubric §D3 ask satisfied. The bootstrap CI on $N=5$ is wide (e.g., $r^*$ CI is [0.60, 0.98]) but this is honest — wide CIs on small $N$ are expected and reporting them is correct.
- Null-distribution comparators (§IV.D) — pure-sinusoid null, shuffled-input null, cross-subject null. The pure-sinusoid null is a *deliberately strong* null and the paper handles its result honestly in §V.D: "viewed solely through Pearson $r$, the proposed controller's match to Samsung at the fundamental is not by itself strong evidence." This kind of self-criticism is unusual and raises the section score.

**Where it could be sharper.**

1. **Statistical test.** Rubric §D3 asks for paired statistics (paired $t$-test or Wilcoxon signed-rank). The paper reports bootstrap CIs but does not report a paired-difference test on IMU-free PPR vs Samsung PPR. With $N=5$, Wilcoxon signed-rank is the right test. Even an exact $p$-value or "the per-subject difference is not significantly different from zero by Wilcoxon ($p = X$, exact)" would be the rubric-compliant statement. The bootstrap CI on the difference (not on each PPR separately) would be even better. As is, the table reports independent CIs on each, which can be misleading because the same-subject pairing inflates apparent uncertainty.

2. **Cycles per subject.** Rubric §D4 asks for explicit cycle count. The paper says "last 30 s for the reported metrics" at $\hat f \approx 0.89\,\text{Hz}$, which is $\sim 27$ cycles. Stating "$\sim 27$ stride cycles per subject" in §III.A would close this rubric item directly.

**Score: 4/5** — the framing is genuinely good. Half a point off for missing paired-statistical test and explicit cycle count.

---

## E. Human-factors / deployment — 2/5

**This is the weakest section of the paper from this reviewer's lens.**

The deployment / wearer-impact argument is mostly absent. Rubric §E1–§E4 has four asks and the paper addresses one and a half.

1. **§E1 — real-world deployability of "IMU-free."** The intro states "IMUs add donning complexity, are vulnerable to detachment, drift, and saturation, and require per-session calibration that hinders rapid deployment." Adequate. But the rubric also expects a counter-question — *removing the IMU removes a sanity check* — to be addressed. §V.C `Failure modes by construction` lists three controller-internal failure modes (peak below floor, no crossing for 2 s, PPR below 0.55 floor) plus the S1 $2f_g$ lock. This is *some* fault detection — the PPR floor of 0.55 is actually the rubric-relevant gate ("define a deployment-time PPR threshold below which assist is suppressed"). Good. But there is no discussion of fault detection for the case the rubric specifically calls out: motor velocity desynchronizes from true hip motion because of cuff slip mid-trial, with the motor velocity still oscillating cleanly. In that case the controller continues happily; the PPR-floor gate triggers only if hip-view PPR drops, which the controller cannot see. State this explicitly: "the controller cannot detect cuff-slip-induced phase drift between $\omega_\text{motor}$ and $\dot\theta_\text{hip}$; an independent kinematic sanity check (a single low-cost IMU, foot switch, or vision marker) would be required for safety-critical deployment." Not a contradiction of the paper's claim — a deployment caveat that strengthens the trust.

2. **§E2 — resistive-assistance / worst-case PPR.** The rubric explicitly asks: *report worst-case PPR across the 6 subjects, not just the mean.* Per Table I and the CSV: worst-case hip-view PPR is S1 = 0.64. This is mentioned in §IV.C in the context of S1 being an outlier but is not framed as a deployment-safety number. Rubric §E2 wants: "in deployment, a per-subject pre-flight check rejecting subjects with PPR below $0.X$ would have excluded S1, who exhibits a known $2f_g$-lock pathology." One sentence in §V.F.

3. **§E3 — wearer-perceived smoothness / torque-rate.** Not addressed anywhere. Rubric: "one sentence and a number is enough." Even something like "peak $d\tau/dt$ at $A = 8\,\text{Nm}$, $\hat f = 0.89\,\text{Hz}$ is $2\pi \hat f A \approx 45\,\text{Nm/s}$ analytically; comparable to Samsung's $\sim 36\,\text{Nm/s}$ for the same amplitude," would satisfy this completely. The analytical estimate is free.

4. **§E4 — donning / cuff variability.** Not acknowledged. One sentence: "Motor-encoder-based phase is unaffected by IMU mount placement, but is affected by cuff position on the thigh: a looser cuff alters the velocity-to-hip-angle gain (phase is preserved at first order but transient slip events can re-arm the zero-crossing state machine spuriously)." Free.

**Score: 2/5.** Below the threshold for "accept" (rubric §G says "Fault-detection mentioned; donning variability acknowledged; resistive-assist worst case reported"). The PPR-floor gate is fault detection of a sort, but the cuff-slip blind-spot, the worst-case-PPR framing, and the donning sentence are all rubric-required and all currently absent. This is one of the easiest sections in the paper to fix — four sentences total, no new experiments — and doing so would lift the overall score appreciably.

---

## F. Writing / framing — clean with one near-overreach (-0.25 score shift)

- **Title / abstract honesty.** Abstract says "we *do not* test the controller on hardware in this paper; we *do* cross-validate it against a Python port…" Clean.
- **Comparison framing.** §V.A ("4 of 5 subjects, motor velocity alone is sufficient") and §VI ("offline algorithm cross-validation, not hardware-Samsung-baseline") are honest. The S2 framing ("Samsung's hardcoded delay produces negative-power assistance") is *technically correct but rhetorically uncharitable* — Samsung's $\Delta t = 225\,\text{ms}$ was tuned in Lim 2019 for a specific motor-mount sign and would obviously be re-tuned per platform. A one-clause acknowledgment ("Samsung's fixed delay is platform-tuned in the original work; the point of the S2 result is that PPR-auto-tune removes the need for per-platform re-tuning") would be fairer. Not a reject, but it reads slightly editorial.
- **Conclusion overreach.** "PPR-equivalent sinusoidal assistance on $N=5$ healthy adults" — see §A.4 above. Fix: "PPR-equivalent sinusoidal assistance *in offline replay on data from* $N=5$ healthy adults."
- **Limitations section** (§V.E + §V.F): explicitly covers single speed, single environment, no human-in-the-loop, no clinical population, S1 failure mode. Soft-positive condition met.
- **Figures.** Of the rubric §F.5 expected figures:
  - (1) Motor-vel vs IMU-derived thigh velocity overlay — present in Fig. 3(a), but the quantification is missing (see §A.1).
  - (2) Per-leg phase estimate trace with detected events — *not present*. Add one panel showing $\bar\omega$, $h_k$ hysteresis bands, and detected armed-rising events over 5 strides. This directly supports §III.B and is the rubric-required diagnostic figure.
  - (3) PPR-vs-phase-shift landscape — *not present*. See §C.1.
  - (4) Torque–angle loops (clockwise traversal = positive work) — *not present*. Rubric §F.4 lists this as the biomechanical pass criterion. One panel comparing IMU-free vs Samsung torque-angle loops for one subject (e.g. S4 clean, S2 sign-flipped) would be a single figure with high biomechanical-credibility yield.
  - (5) Per-subject PPR with individual + group mean — partially in Fig. 4(a) for hip-view; explicit per-subject bar plot for motor-view is in Fig. 1(c). OK.

  Adding figures (2), (3), and (4) is the highest-yield revision the authors can make. None require new experiments.

---

## Required revisions (in priority order)

1. **Re-foreground the hip-view PPR (0.91) as the headline number** in the abstract and §IV.A; explicitly label the motor-view PPR (0.93) as an internal-consistency / phase-lock self-check (not the rubric-relevant benefit number). This addresses the rubric §G hard-fail-#4 risk. *Highest priority.*
2. **Add the numerical phase lag between $\omega_L$ and $\dot q_L$** on the Fig. 3(a) overlay, per subject and as a cohort summary. This is the single piece of data that converts "asserted proxy" into "shown proxy." *Highest priority.*
3. **Add a PPR-vs-$\phi_\text{off}$ landscape figure** (one panel, two subjects: a clean one and S2) and report the per-subject converged $\phi_\text{off}$ values plus their relation to the literature-beneficial $0.4$–$0.45\,T_i$ window. *High priority.*
4. **Add a paired-difference statistical test** (Wilcoxon signed-rank, exact, $N=5$) on IMU-free vs Samsung hip-view PPR. State the $p$-value and the effect size. *High priority.*
5. **Add the four §E human-factors sentences:** worst-case PPR as a deployment-pre-flight number; cuff-slip blind spot in fault detection; analytical torque-rate $d\tau/dt$ peak; donning variability acknowledgment. *Medium priority, low cost.*
6. **State gear ratio and the "phase is gain-invariant" argument** in §III.A. *Low priority, one sentence.*
7. **Add per-leg phase-estimator diagnostic figure** ($\bar\omega$ with hysteresis bands and detected events over $\sim 5$ strides). *Medium priority.*
8. **Add torque–angle loop figure** for IMU-free vs Samsung (one subject, clockwise = positive work). *Medium priority.*
9. **Soften the conclusion's "PPR-equivalent on $N=5$ healthy adults"** to "PPR-equivalent in offline replay on data from $N=5$ healthy adults." *Low priority, one word change.*
10. **State the analyzed cycle count per subject** ($\sim 27$ cycles at 30 s × 0.89 Hz). *Low priority.*

## Questions to the authors (rubric §H, non-blocking)

1. **Phase lag between $\omega_\text{motor}$ and $\dot q_\text{IMU}$** measured on the actual data — one number per subject, please. Even one subject in the rebuttal would resolve the central biomechanical question.
2. **Converged $\phi_\text{off}$** per subject — how does it map to the $0.4$–$0.45\,T_i$ Lim 2019 / PositiveAssist beneficial window?
3. **What spectrum does $\bar\omega$ show near $f_g$?** Specifically, is there a clean dominant peak that confirms the human locomotor pattern dominates over the third (NN) controller's command, or is it more mixed? A simple PSD plot for one subject would help defuse the open-loop-on-NN-controlled-data concern.
4. **If the cuff slips mid-session and $\omega_\text{motor}$ stays oscillatory at the wrong gain, what is the failure mode of your controller** — and is there any path to detection without re-adding an IMU? (This is the deployment question, future-work-only.)
5. **What is the per-cycle PPR distribution within a subject?** The rubric §D3 expects "individual traces + group mean ± SD." A box plot of per-cycle PPR per subject would show whether 0.93 is a tight value or a wide one with a high mean.

---

## Bottom line

This is a careful, scoped paper that respects what offline data can and cannot prove and frames its contribution narrowly enough to be defensible. The biomechanical reasoning is mostly sound but is *asserted* in places where it should be *shown* with one or two extra numbers / one or two extra figure panels — none of which require new experiments. The S2 sign-invariance result is real, novel, and reportable. The single most important fix is to make the hip-view PPR (the non-circular, kinematically-independent number) the headline metric; the second most important is to put a phase-lag number on the motor-vel-vs-hip-vel overlay. Both are addressable in a revision. With those, this paper clears my bar for ICRA acceptance.

**Recommendation: Weak Accept (3.0–3.25 weighted), conditional on revisions 1–4 above being incorporated.**
