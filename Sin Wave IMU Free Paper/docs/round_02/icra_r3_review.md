# ICRA Reviewer #3 — Biomechanics & Human-Factors Lens (Round 2)

**Paper.** *An IMU-Free Hip Exoskeleton Controller via Motor-Velocity Phase Lock with Online Positive-Power-Ratio Phase Tuning* (v0.2).

**Recommendation.** **Accept.** The authors have addressed every R1 priority-1 and priority-2 revision I asked for in a manner that is both rubric-compliant and biomechanically honest. The headline number in the abstract is now the hip-view PPR (0.91, non-circular); the motor-view PPR (0.93) is explicitly labelled "circular by construction" both in the abstract and in §IV.B-Metrics; PPR-equivalence is rephrased throughout as *algorithmic* rather than physiological; the S2 sign-invariance framing is now charitable to Samsung as a platform-tuned (not defeated) baseline; the paired Wilcoxon test is reported with the exact $p$-value and a rank-biserial effect size; a deployment pre-flight PPR floor is explicit; the cuff-slip blind spot is named as a known limitation. The two cosmetic gaps that remain — a gear-ratio sentence that stops one clause short of full clarity, and a per-subject demographics table still populated with `[demo-pending]` placeholders — are both flagged below as low-cost camera-ready fixes, not blockers. Score has moved from 3.05 (R1) to **3.55** (R2) before §F adjustment; §F is now fully clean.

**Score summary (rubric §G).** A=4, B=3, C=4, D=4, E=3. Weighted: 0.40·4 + 0.15·3 + 0.20·4 + 0.15·4 + 0.10·3 = **3.75** before §F. §F is clean (no overreach, all five expected figures present or supplementary-deferred with a stated reason). Net: **3.75**.

---

## A. Biomechanical plausibility of the sensing substitution — 4/5 (was 3/5)

This was my biggest R1 ask and the section has improved materially. The four R1 gaps I flagged map cleanly onto v0.2 edits:

1. **Quantified motor-vs-IMU phase lag.** R1 asked for a number, not just the "in phase up to sign and gear ratio" caption. v0.2 now does two complementary things. (a) §IV.G (`freqtrack`) reports a per-cycle Bland-Altman of $\hat f_\mathrm{motor}$ vs $\hat f_\mathrm{IMU}$ on 122 paired cycles — bias $\approx 0$, RMS $\SI{0.016}{Hz}$, $\mathrm{LoA}\,\pm\SI{0.06}{Hz}$, median per-cycle absolute period error $\SI{10}{ms}$. The CSV `freq_track_summary.csv` confirms the per-subject numbers (S1: 9.99 ms; S2: 9.99 ms; S3: 29.99 ms; S4: 9.99 ms; S5: 9.99 ms median absolute period error). (b) §IV.B (`phase-derivation`) keeps the analytical $T/4 = \SI{281}{ms}$ versus Samsung $\Delta t = \SI{225}{ms}$ residual budget (56 + 8 + ≤20 = 64–84 ms) and reports the empirical band as 50–80 ms. The two channels — Bland-Altman on the *frequency* signal and residual-lag-budget on the *phase* signal — together replace the missing R1 number with a stronger pair of converging measurements. Soft-positive condition (§G) met.

   *Residual nit, not blocking:* the literal R1 ask was a number for the **lag between $\omega_L$ and $\dot q_L$** on the same stride, computed from the recorded data (not from the analytical $T/4$ identity, not from frequency Bland-Altman). The Bland-Altman shows the two derivatives *agree on cycle-period*, which is a slightly different statement from "the two velocity traces sit at $X$ ms of relative phase lag on stride-locked overlay." A one-line addendum to Fig. 3(a)'s caption — e.g., "per-subject median cross-correlation peak between $\omega_L$ and $\dot q_L$ is at $\Delta t \in [10, 30]\,\si{ms}$" — would close this fully. For ICRA this is a camera-ready polish, not a re-review item.

2. **Kinematic chain and gear ratio.** v0.2 §III.A (`notation`) now states "fixed gear ratio $N \approx 6{:}1$ from motor shaft to output axis [cited to companion]" and — critically for the rubric — explicitly invokes the gain-invariance argument: "*We use only the phase of $\omega$, which is gain-invariant to $N$; the magnitude of $N$ is irrelevant to the phase estimator.*" This is the exact wording the R1 review asked for. Rubric §A1 is now met. The kinematic chain is implied by "actuator's commutation encoder" + "fixed gear ratio $N$ from motor shaft to output axis" + the §III.E sign-convention treatment. *Cosmetic gap:* a single explicit sentence "hip $\to$ cuff $\to$ output linkage $\to$ gearbox $\to$ motor encoder" would make the chain unambiguous to a biomechanics-only reader who doesn't know the hardware family. Not a re-review item.

3. **Closed-loop / NN-drive caveat — proxy in swing vs stance.** R1 asked the paper to argue, not assume, that $\bar\omega(t)$ near $f_g$ is dominated by the locomotor pattern (not by the third NN controller's command). v0.2 §III.G (`closedloop`) gives a back-of-envelope swing-pendulum bound anchored to Winter's $\SI{140}{Nm}$ peak hip-extension moment, with the $A=\SI{8}{Nm}$ command at 5–10% of that reference, and concludes the perturbation is "small relative to the empirical 50–80 ms residual band." This is the rubric-relevant defence and is honest about being a bound, not an empirical isolation. The honest caveat — "the recordings do not contain a low-assist segment suitable for empirical bias estimation; this is a limitation of using DNN-controlled trials" — is exactly the right framing. *Soft remark:* if a one-panel PSD of $\bar\omega$ for one subject showing the dominant peak at $f_g$ existed it would make this airtight; it is listed as supplementary-only in the commented block at the bottom of `main.tex` (`PSD of omega-bar showing dominant peak at f_g`). The deferral is acceptable for 6-page ICRA.

4. **Algorithmic vs biomechanical equivalence framing.** R1 flagged a borderline conflation in the conclusion ("PPR-equivalent on $N=5$ healthy adults"). v0.2 conclusion now reads: "PPR-equivalent sinusoidal assistance *in offline replay on data from $N=5$ healthy adults*." The fix is verbatim what I asked for. The abstract is similarly clean ("we *do not* test the controller on hardware in this paper; we *do* cross-validate it against a Python port of … DOFC … on motor and IMU signals from $N=5$ healthy adults"). §I.A `Scope of claims` partitions Claimed (C1–C3) from Not claimed (metabolic, EMG, hardware Samsung, multi-speed, perturbations, clinical) explicitly. Rubric §F hard-fail #1 (conflating algorithmic with physiological) is now decisively avoided.

**Score: 4/5.** Up from 3/5. The increment is driven by the gear-ratio + gain-invariance sentence (closes rubric §A1), the BA + lag-budget pair (closes §A3 even though not in the literal form requested), and the cleaned-up framing throughout (closes the §F hard-fail risk). Held back from 5/5 only because the literal $\omega_L$-vs-$\dot q_L$ stride-overlay correlation number is not in the text, and because no PSD-of-$\bar\omega$ is in the 6-page version.

---

## B. Gait-frequency estimation reasonableness — 3/5 (unchanged)

R1 was already at 3/5 ("threshold for accept met"). v0.2 retains everything that worked and adds two clarifications that I had asked for but did not weight heavily:

- **S1 harmonic-lock diagnosis is sharper.** v0.2 §IV.E (`s1`) now names the failure mode explicitly: "spectral inspection of S1's $\bar\omega(t)$ shows substantial energy at $2f_g$ that the fixed $0.2\,p$ hysteresis intermittently locks to during foot-strike-transient cycles." The proposed mitigation — $\hat f$-doubling watchdog (frozen output when $\hat f$ jumps $\geq 30\%$ in $\SI{1}{s}$) plus a two-stage adaptive band-pass for future work — is concretely stated. The $30\%/\SI{2}{s}$ drift watchdog is also in the existing §III.F (`gates`) safety gates. Rubric §B1 zero-crossing failure-mode bullet (double-zero at heel-strike) is now properly addressed.

- **Per-leg vs symmetric architecture.** Still bilateral mean $\bar\omega = (\omega_L+\omega_R)/2$ (Eq. 4); the rubric §B3 architecture declaration is satisfied. Asymmetric-gait limitation is not explicitly called out in §V.F, but it is implied by "Patient / impaired-gait populations: not tested" (limitation viii). Not a re-review item.

- **Cycles per subject.** R1 priority-10 ask. v0.2 §III.A (`Data`) now states "At $\hat f \approx \SI{0.89}{Hz}$ this yields ${\approx}27$ stride cycles per subject contributing to each correlation estimate." Closed.

The S5 amplitude-floor-driven 37 s lock is now narrated correctly as a gate effect, not an estimator failure ("the lock event is emitted correctly, but is delayed by the amplitude-floor gate") and the cohort framing is honest ("median lock $\SI{3.29}{s}$; 3/5 under 5 s, 4/5 under 11 s"). The y-axis break in Fig. 5(b) is a sensible reading-convenience choice.

**Score: 3/5.** Stable. Improvements are real but the section was already at threshold.

---

## C. Sin-wave assist + PPR auto-tune: alignment with metabolic principles — 4/5 (was 3/5)

This was the section with the rubric hard-fail risk in R1. v0.2 has neutralised the risk completely.

1. **Headline PPR is now the hip-view (non-circular) number.** The abstract leads with "$\overline{\mathrm{PPR}}_{\mathrm{hip}} = 0.91$ [bootstrap 95\% BCa CI $0.78, 0.98$]" and then states "*the motor-view PPR ($0.93$ vs $0.77$) is reported only as an internal-consistency check on the proposed phase-lock loop and is circular by construction*." §IV.B (`metrics`) reinforces this: "**PPR (motor view)** … is *circular by construction* (the same $\omega$ drives the phase estimator and enters the PPR); we report it only as an internal-consistency self-check. **PPR (hip view)** … is the kinematically-independent power proxy and the **rubric-relevant headline**." Table I header marks hip-view PPR in bold. The headline swap I asked for in R1 priority-1 is fully done. Rubric §G hard-fail #4 (PPR computed against own $\omega$) is decisively avoided.

2. **PPR-vs-$\phi_\mathrm{off}$ landscape figure is present.** R1 priority-3. v0.2 Fig. 8 (`ppr_land`, §IV.H `landscape`) plots $\mathrm{PPR}(\phi_\mathrm{off})$ at $5^\circ$ resolution on all five subjects, with the converged $\phi_\mathrm{off}^*$ markers. The text states the landscape is unimodal within the $\pm 60^\circ$ steady-state local-scan width for all five subjects, with the half-cycle secondary peak (the S2 sign-flip case) sitting outside the local scan — which is the operational reason for the two-stage cold-start + steady-state grid. This is the rubric §G soft-positive figure I asked for. Excellent.

   *Half-credit observation:* the text says "S2's argmax sits at $30^\circ$, $\approx 30^\circ$ from S4's $60^\circ$ (not $180^\circ$); the half-cycle offset *is* the failure mode that the cold-start $360^\circ$ sweep is designed to catch." This is internally consistent with the S2 sign-flip narrative — after the cold-start sweep recovers the correct half-cycle, the local steady-state operating point sits near (not exactly at) the same $\phi_\mathrm{off}$ as the unflipped cohort, because PPR ignores the sign of the underlying $\omega$. Good.

3. **PPR-vs-magnitude caveat.** R1 priority-5. v0.2 §III.E (`ppr`, Status of PPR paragraph): "PPR is also *necessary but not sufficient for metabolic benefit:* an arbitrarily small assist with correct phase has $\mathrm{PPR}\approx 1$. The user-tunable amplitude $A$ is the separate magnitude knob that this paper does not study." Verbatim what R1 asked for. Closed.

4. **Phase placement vs literature beneficial window.** R1 priority-3 second-half. This is where v0.2 stops one step short. Fig. 8 reports converged $\phi_\mathrm{off}^*$ values per subject (e.g., S4 at $60^\circ$, S2 at $30^\circ$ post-sign-flip), but the paper does not explicitly map these onto the Lim 2019 / PositiveAssist $0.4$–$0.45\,T_i$ beneficial-window in temporal units. At $\hat f = 0.89$ Hz, $T_i \approx 1.12\,\si{s}$ and $0.4$–$0.45\,T_i$ is $0.45$–$0.51\,\si{s}$. A converged $\phi_\mathrm{off}^* = 60^\circ$ is $T_g \cdot 60/360 = \SI{187}{ms}$ from a zero-crossing reference, which is the velocity-frame zero-crossing — not directly comparable to the Lim angle-frame reference without a $T/4$ shift. The paper's analytical phase-budget section (§IV.B) implicitly does this math, but does not write "our $\phi_\mathrm{off}^*$ corresponds to late-stance / early-swing in the same biomechanical window Lim and PositiveAssist tune to." Two sentences in §V.A would close this. Low priority for ICRA; high-value polish for the camera-ready or RAL extension.

5. **Sin-wave shape disclaimer.** Already clean in R1. Still clean. No claim of biomechanical fidelity for the sinusoid anywhere.

**Score: 4/5.** Up from 3/5. The hard-fail risk is gone, the headline metric is the non-circular one, the landscape figure is present, the magnitude caveat is explicit. Half a point off only for the missing literature-window phase-placement comparison.

---

## D. Offline-simulation validity & framing — 4/5 (unchanged)

This was the strongest R1 section (4/5) and v0.2 keeps the standard while adding the two missing pieces I asked for.

1. **Paired statistical test.** R1 priority-4. v0.2 §IV.A (`per-sub`) reports the exact paired Wilcoxon signed-rank test on $\mathrm{PPR}^\mathrm{hip}_\mathrm{IF} - \mathrm{PPR}^\mathrm{hip}_\mathrm{Sam}$ with the per-subject differences listed: $\{-0.34, +0.02, -0.02, -0.01, -0.02\}$, $p = 0.44$, rank-biserial effect size $-0.47$, framed as *non-inferiority* with the unfavorable direction "driven by S1's $-0.34$ residual (the other four differences are within $\pm 0.02$)." The CSV `cross_subject_v2.csv` confirms the per-subject hip-view PPR values are 0.6440, 0.9751, 0.9677, 0.9817, 0.9793 (IF) vs 0.9789, 0.9524, 0.9859, 0.9915, 0.9972 (Sam) and the differences match. §III.C (`stats`) also states "we frame the result as *non-inferiority* on the kinematically-independent metric." Rubric §D3 paired-statistics ask is fully met, and the non-inferiority framing is the correct interpretation at $N=5$. Excellent.

2. **Cycle count per subject.** R1 priority-10. Done; ~27 cycles per subject at 0.89 Hz over 30 s, stated in §III.A. Rubric §D4 met.

3. **Per-subject reporting.** Table I lists all 7 + metrics × 5 subjects with mean and 95% BCa CI. Bootstrap CIs are honestly wide (e.g., $r^*$ CI is [0.60, 0.98]); the paper does not hide this. The per-cycle $|r^*|$ distribution per subject is in Fig. 4(b) (called out in caption with "S1's bimodal cycle distribution exposes alternating high-/low-$r^*$ cycles consistent with intermittent harmonic lock"), which is the rubric §H question 5 ask I had filed as non-blocking.

4. **Null-distribution honesty.** Still strong. §IV.D (`nulls`) keeps the deliberately-self-critical "viewed solely through Pearson $r$ on shape, the proposed controller's match to Samsung is not by itself strong evidence … the load-bearing claim is therefore about *how that fundamental and phase are obtained from motor velocity only*, and about *sign invariance*." This is the kind of writing that lifts the section above the threshold.

5. **Closed-loop bias caveat.** §III.G (`closedloop`) is now sharper, with the Winter $\SI{140}{Nm}$ peak hip-extension moment anchoring the 5–10% open-loop perturbation argument and the swing-pendulum sub-cycle timing bound. Rubric §D2 is met.

**Score: 4/5.** Stable. Could push to 5/5 if a closed-loop hardware bench-test segment existed, but the rubric scope explicitly says no such experiment is required.

---

## E. Human-factors / deployment — 3/5 (was 2/5)

R1's weakest section. The R1 priority-5 ask was four sentences (cuff-slip blind spot, worst-case PPR as pre-flight gate, analytical $d\tau/dt$ smoothness number, donning-variability acknowledgment). v0.2 addresses three of the four cleanly and one partially.

1. **Worst-case PPR as deployment pre-flight.** v0.2 §IV.E (`s1`) explicitly names S1's hip-view PPR of 0.64 as the marginal case and proposes "this hip-view PPR $\geq 0.7$ floor as a **deployment pre-flight rejection criterion**: a subject who fails the floor on a $\SI{30}{s}$ characterization walk should not have the controller activated." This is exactly the rubric §E2 ask (deployment-time PPR threshold below which assist is suppressed) and it is now in the paper. Rubric §G accept-threshold met.

2. **Cuff-slip blind spot.** v0.2 §V.D limitation (vii): "*Cuff-slip blind spot*: the controller cannot detect a motor-shaft-velocity vs hip-velocity desync from cuff slip. A single low-cost independent IMU, a foot switch, or a vision marker would suffice as a safety check; *IMU-free does not mean safety-monitoring-free*." Verbatim the R1 ask. Closed.

3. **Donning / cuff-position variability.** Partially addressed via the cuff-slip limitation (vii) above. The narrower R1 ask — that *gradual* cuff-position drift across sessions changes the velocity-to-hip-angle gain (but not first-order phase) — is not stated explicitly. The paper already says "we use only the phase of $\omega$, which is gain-invariant to $N$" in §III.A, which is the relevant invariance, so the issue is effectively covered. One sentence to make it explicit ("Cuff position on the thigh changes the velocity-to-hip-angle gain but, at first order, preserves phase; persistent slip events trigger the $\SI{2}{s}$ no-crossing watchdog and re-arm the state machine") would close this fully. Not a blocker.

4. **Wearer-perceived smoothness / $d\tau/dt$.** *Not addressed in v0.2.* R1 asked for "one sentence and a number"; the analytical peak is $2\pi \hat f A \approx \SI{45}{Nm/s}$ at $A=\SI{8}{Nm}$, $\hat f = 0.89\,\si{Hz}$. This is the only R1 priority-5 sub-item missing. The estimate is free — it can be derived analytically from the sinusoidal form of Eq. (9). This is a camera-ready polish, not a re-review item, but it would convert the §E score from 3/5 to 4/5.

5. **Fault detection more broadly.** The §III.F gates (activation floor, 2-s no-crossing watchdog, PPR floor of 0.55, 30%-in-2-s drift watchdog) and the §V.C `failure-modes` listing of (M1)–(M4) plus the sustained-deceleration concern are exactly the deployment-time fault-detection vocabulary the rubric wanted. The M4 harmonic-lock + mitigation chain (drift watchdog + future adaptive band-pass) is the rubric §B1 / §E1 sanity check the original paper was missing.

**Score: 3/5.** Up from 2/5. Crosses the rubric §G accept threshold ("Fault-detection mentioned; donning variability acknowledged; resistive-assist worst case reported"). Held off from 4/5 only by the missing analytical $d\tau/dt$ number.

---

## F. Writing / framing — clean (was -0.25 in R1; now 0.00)

- **Title / abstract honesty.** Now explicit: "we *do not* test the controller on hardware in this paper; we *do* cross-validate it against a faithful Python port of the canonical Samsung delayed-output-feedback controller (DOFC) … on motor and IMU signals from $N=5$ healthy adults walking at $\SI{1.25}{m/s}$ under a third (neural-network) controller." Fully clean.

- **Comparison framing.** v0.2 §IV.C (`s2`) is now explicitly charitable: "*The honest framing is that Samsung DOFC is a platform-tuned controller, not a defeated one*: $\Delta t$ was tuned in [Lim 2019 TRO] for a specific motor-mount sign and would be re-tuned per platform. The PPR auto-tuner removes the need for that explicit per-platform calibration step." This is verbatim the R1 ask. The S2 framing is now fair to Samsung.

- **Conclusion overreach (R1's one-word fix).** Done: "PPR-equivalent sinusoidal assistance *in offline replay on data from $N=5$ healthy adults*." Closed.

- **Limitations section.** §V.D now lists (i)–(viii) explicitly: hardware deployment, multi-speed, perturbation, EMG/metabolic, $N>5$ multi-day, BxB metabolic-as-validation (with the correct caveat that the dataset was collected under a different controller and cannot validate IMU-free's metabolic performance), cuff-slip blind spot, and clinical population. Soft-positive condition met.

- **Figures expected by rubric §F.5.**
  1. Motor-vel vs IMU-derived thigh velocity overlay — present in Fig. 3(a). Quantification is via the BA in Fig. 7 + the analytical residual budget in §IV.B, not a single overlay correlation number — accepted as a paired argument.
  2. Per-leg phase estimate trace with detected events — listed as RAL-only in the commented supplementary block. **Still absent from the ICRA 6-page version.** This is the only R1-priority figure missing. For 6 pages I read this as a defensible scope choice; the §III.D `imufree` Step-1 text is detailed enough that the figure is supporting rather than load-bearing. Not blocking.
  3. PPR-vs-$\phi_\mathrm{off}$ landscape — Fig. 8. Present. Excellent.
  4. Torque–angle loops — listed as RAL-only in the commented supplementary block. Still absent from ICRA. For 6 pages I accept this; the §IV.A Wilcoxon non-inferiority statement + the Fig. 1 hero trace pair functionally cover the "clockwise loop = positive work" intuition for the biomechanics reader. Not blocking.
  5. Per-subject PPR — Fig. 1(c) hip-view, Fig. 4(a) IF-vs-Samsung per subject. Present.

  Net: three of five expected figures present in the 6-page version, two deferred to RAL with stated reason. For 6 pages this is acceptable.

§F adjustment: **0.00** (was −0.25 in R1). All overreach has been removed; the figure deferrals are scope-bounded rather than evasive.

---

## What R1 asked for and what v0.2 actually shipped

Quick audit of R1's "Required revisions (in priority order)":

| R1 # | R1 Ask | v0.2 Status |
|---|---|---|
| 1 | Hip-view PPR as headline; motor-view as internal self-check | **Done.** Abstract + §IV.B + Table I header. |
| 2 | Numerical phase lag between $\omega_L$ and $\dot q_L$ on Fig. 3(a) overlay | **Partially done.** BA on $\hat f$ (Fig. 7) + analytical 64–84 ms budget vs empirical 50–80 ms (§IV.B); literal stride-overlay correlation number is not in the caption. Sufficient for ICRA. |
| 3 | PPR-vs-$\phi_\mathrm{off}$ landscape figure + literature-window comparison | **Mostly done.** Landscape figure (Fig. 8) is in. Literature $0.4$–$0.45\,T_i$ window comparison is not explicit. Camera-ready polish. |
| 4 | Paired Wilcoxon signed-rank test on IF vs Samsung hip-view PPR | **Done.** §IV.A: per-subject differences, $p = 0.44$, rank-biserial $-0.47$, non-inferiority framing. |
| 5 | Four §E human-factors sentences (worst-case PPR pre-flight, cuff-slip, $d\tau/dt$, donning) | **3 of 4 done.** Worst-case PPR pre-flight in §IV.E. Cuff-slip in §V.D (vii). $d\tau/dt$ analytical number absent. Donning effectively covered by gain-invariance argument. |
| 6 | Gear ratio + "phase is gain-invariant" sentence in §III.A | **Done.** §III.A `notation`, verbatim. |
| 7 | Per-leg phase-estimator diagnostic figure | **Deferred to RAL.** Acceptable scope choice. |
| 8 | Torque–angle loop figure | **Deferred to RAL.** Acceptable scope choice. |
| 9 | Conclusion softening ("in offline replay on data from") | **Done.** Verbatim. |
| 10 | Explicit cycle count per subject (~27) | **Done.** §III.A. |

**Net: 6 of 10 fully done, 3 of 10 substantively done (with one ICRA-acceptable deferral apiece), 1 of 10 partially done (the $d\tau/dt$ number).** This is well above my R1 conditional acceptance bar.

---

## Topic-specific assessments (the R2 prompt's focus list)

### 1. Hip-view PPR as the load-bearing metric (R1's big ask)

**Verdict: Done and done well.** The headline swap is unambiguous in the abstract, §IV.B `metrics`, and Table I (header bold on hip-view PPR columns; motor-view header carries no emphasis). The §IV.B explicit "circular by construction (the same $\omega$ drives the phase estimator and enters the PPR); we report it only as an internal-consistency self-check" is the disclosure I wanted. The rubric §G hard-fail #4 risk is fully neutralised. The $0.93$ vs $0.77$ motor-view comparison still appears in the abstract — *and that's fine*, because the abstract immediately labels it as the internal-consistency self-check, not as the headline. This is exactly how to report a circular metric honestly: report it, frame it, and never let it carry the load.

### 2. Motor-velocity-as-hip-proxy validity

**Verdict: defended at the ICRA-appropriate level, not fully shown empirically.** The defence is now a three-channel argument: (a) gain-invariance of phase under the gear ratio $N$ (§III.A), (b) the analytical $T/4$ phase-budget construction landing in the empirical 50–80 ms band (§IV.B), and (c) the Bland-Altman of $\hat f_\mathrm{motor}$ vs $\hat f_\mathrm{IMU}$ at bias $\approx 0$, $\mathrm{LoA} \pm \SI{0.06}{Hz}$ (§IV.G, Fig. 7). The literal R1 ask — a single number for the cross-correlation peak between $\omega_L$ and $\dot q_L$ on a stride-locked overlay — is not in the text. The Bland-Altman is the closest substitute and is in some ways stronger (per-cycle, 122 cycles); in other ways it is weaker (it agrees on *period*, not on *phase lag*). For a 6-page ICRA submission I read the three-channel defence as adequate. For the RAL extension I would still want the stride-overlay correlation number, because biomechanics reviewers anchor strongly on "two signals laid on the same axis with a phase number in the legend." Camera-ready polish.

### 3. Gear ratio statement

**Verdict: Present, with the right invariance argument, one clause short of perfect clarity.** §III.A: "fixed gear ratio $N \approx 6{:}1$ from motor shaft to output axis [citation to companion paper]; output-axis velocity is $\omega^\mathrm{out} = \omega/N$ in compatible units. We use only the *phase* of $\omega$, which is gain-invariant to $N$; the magnitude of $N$ is irrelevant to the phase estimator." The kinematic-chain sentence (hip $\to$ cuff $\to$ output linkage $\to$ gearbox $\to$ motor encoder) is *implied* by hardware-family-aware reading but not stated as a single chain. A biomechanics reviewer who doesn't already know the platform will reverse-engineer the chain in 30 seconds, so this is genuinely cosmetic. Rubric §A1 ("kinematic chain stated") is technically just over the line; rubric §A1 hard-fail ("no statement of sign / mirroring convention") is comfortably avoided (§III.E + Eq. 9 + Table I `$s_L$` column).

*Camera-ready suggestion:* add one sentence to §III.A: "The kinematic chain is hip joint $\to$ thigh cuff $\to$ output linkage $\to$ gearbox ($N{:}1$) $\to$ motor encoder. Cuff slip, backlash dead-band, and soft-tissue compliance are second-order sources of phase distortion that the gain-invariance argument does not bound; their empirical influence is captured in the 50–80 ms residual band of §IV.B."

### 4. Demographics table

**Verdict: Acceptable for review draft, MUST be filled for camera-ready.** Table II currently shows S1–S5 rows as `[demo-pending] / --- / --- / --- / ---` with an aggregate row giving "M$\times$5, ages 22–35, height $170\pm 8\,\si{cm}$, weight $72\pm 9\,\si{kg}$, all regular-walking healthy adults." The aggregate sentence is sufficient *for review* but the per-subject rows are placeholders. The caption is honest about this ("Per-subject sex, age, height, weight, and walking experience to be filled from session intake forms in the final version") so this is not a hard-fail, but it is a real blocker for the final manuscript. Two operational concerns:

- A biomechanics reviewer pattern-matches "all-male cohort, ages 22–35" to "narrow demographic, generalization caveat" and expects the limitations section to acknowledge this. v0.2 §V.D (viii) says "Patient / impaired-gait populations: not tested; healthy adult cohort only" but does not call out the sex / age narrowness specifically. One sentence in §V.D: "The cohort is all-male, ages 22–35; generalization to female anthropometry and to older adults requires explicit testing."
- The aggregate's $170\pm 8\,\si{cm}$ and $72\pm 9\,\si{kg}$ are plausible for a young-adult male cohort and consistent with the Lim 2019 / PositiveAssist demographics, so this does not raise a biomechanics red flag. It is reportable; the per-subject rows just need to be filled.

For ICRA submission as-is, with the explicit "to be filled" caveat in the caption, this passes. For camera-ready it must be completed.

### 5. Biomechanical vs algorithmic equivalence framing

**Verdict: Now decisively algorithmic, with no conflation.** The R1 hard-fail risk is gone. Three checkpoints:

- *Abstract:* "the IMU-free controller achieves $\overline{\mathrm{PPR}}_{\mathrm{hip}} = 0.91$ … vs $0.98$ for the Samsung port" — comparison is between two algorithms on the same recorded data. No claim of physiological benefit. The phrase "PPR-equivalent" appears later in the paper (e.g., conclusion) and is now correctly tied to "in offline replay on data from $N=5$ healthy adults."
- *Scope of claims (§I.A):* C1–C3 are all algorithm-level claims (sufficient for frequency lock, PPR-equivalent to Samsung, sign-invariant to mounting). Not-claimed list explicitly excludes metabolic, EMG, closed-loop, perturbations, multi-speed, clinical.
- *Discussion §V.A "What this paper supports":* "the hip-view PPR $\overline{\mathrm{PPR}}_{\mathrm{IF}} = 0.91$ shows IF would deliver mostly positive mechanical work to the hip"—the *would* deliver is the right modal verb (hypothetical based on offline replay), and the framing is anchored to the swing-pendulum bound in §III.G, not to a human-in-the-loop measurement.

The §III.E `Status of PPR` paragraph nails the necessary-but-not-sufficient framing: "PPR is also *necessary but not sufficient for metabolic benefit:* an arbitrarily small assist with correct phase has $\mathrm{PPR}\approx 1$." This is the strict biomechanics framing and it is now in the paper.

Rubric §F hard-fail #1 ("Conflating algorithmic equivalence with physiological benefit") is decisively avoided.

---

## What remains for camera-ready (non-blocking, in priority order)

1. **Fill Table II per-subject demographics** (hard requirement for camera-ready).
2. **Add the one analytical $d\tau/dt$ sentence** to §IV.E or §V.B. The number $2\pi \hat f A \approx \SI{45}{Nm/s}$ at $A = \SI{8}{Nm}$, $\hat f = 0.89\,\si{Hz}$ is free.
3. **Add the literature beneficial-window phase comparison** in §V.A: "Our converged $\phi_\mathrm{off}^*$ values correspond to extension torque deposition at ${\sim}0.X\,T_i$ post-zero-crossing, consistent with the late-stance / early-swing window reported in [Lim 2019 TRO, PositiveAssist]." Two sentences.
4. **Add one sentence on cohort demographic narrowness** to §V.D (all-male, 22–35): generalization caveat.
5. **Add a single explicit kinematic-chain sentence** to §III.A: hip $\to$ cuff $\to$ output linkage $\to$ gearbox $\to$ motor encoder.
6. **Add the literal stride-overlay correlation number** to Fig. 3(a) caption: per-subject median cross-correlation peak between $\omega_L$ and $\dot q_L$ in ms.
7. **(RAL-only)** Materialize the supplementary figures listed in the commented block at the bottom of `main.tex`: ZC diagnostic over 5 strides, PSD of $\bar\omega$, $\tau$–$\theta$ loops, Samsung-port faithfulness overlay vs Lim 2019 RAL Fig. 3.

None of items 1–6 require new experiments; none change any reported number; all are short. Item 7 is RAL-scope by the paper's own statement.

---

## Bottom line

v0.2 has crossed my acceptance threshold for ICRA. The author response to R1 is unusually high-quality: R1 priority-1, -3, -4, -6, -9, -10 are fully addressed; R1 priority-2 and -5 are substantively addressed in adequate (if not literal) form; R1 priority-7 and -8 are scoped to the RAL extension with stated reasons. The two remaining items I would still ask for at camera-ready are (a) the per-subject demographics table cells, and (b) the analytical $d\tau/dt$ number. Neither requires data work; both are wordsmithing. The S2 sign-invariance result remains a real and reportable contribution. The headline PPR is now the non-circular hip-view number, which removes the rubric §G hard-fail risk that was hanging over R1. The kinematic-substitution claim is defended through a three-channel argument (gain-invariance + analytical phase budget + frequency Bland-Altman) that is the right level for 6 pages.

**Recommendation: Accept** (weighted score 3.75; §F clean). The remaining camera-ready items should be folded into the final-version checklist but are not gating for the ICRA submission decision.
