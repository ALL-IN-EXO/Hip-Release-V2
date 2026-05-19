# RAL Reviewer #3 — Rubric

**Persona**: IEEE RAL Reviewer #3, methodology critic. Low tolerance for hand-wavy
validation. Demands quantitative metrics with confidence intervals. Has previously
rejected papers where the "ground truth" was unclear or where claims outran the
evidence.

**Disposition**: Skeptical by default. The paper *can* pass an 8-page bar without
new hardware experiments — but only if (a) claims are scoped exactly to what the
data supports, and (b) the validation rigor is bullet-proof for *that* scope.
Anything that smells like "we have N=6, we got 0.93 correlation, therefore it works"
will be marked Reject.

**References surveyed for community norms**:
- Lim 2019 RAL (Samsung DOFC, knee + hip GEMS) — sets the canonical algorithm I
  will demand the paper port faithfully.
- Lim 2019 TRO (DOFC hip, stability analysis, metabolic + perturbation tests) —
  sets the rigor bar for "we propose a hip assistance controller" papers. The TRO
  paper does NOT do hardware Samsung-vs-X comparison either; it validates by (i)
  closed-form stability analysis, (ii) DDE simulation, (iii) on-hardware metabolic
  + power generalizability. I will use that template to judge whether *offline
  sim cross-validation* is a legitimate substitute for one of those three legs.
- Janna 2024 IROS (OAIC-GC, encoder-only impedance with gravity comp) — relevant
  precedent for "sensor-minimal" claims. The paper claims novelty on IMU-free; I
  will check whether OAIC-GC already covers that ground.
- Other refs (PositiveAssist, knee stair-ascent RAL 2025, hybrid soft exo RAL 2019,
  delayed feedback RAL 2019) sampled for general RAL methods-section rigor.

---

## Section 0 — The Single Methodological Issue This Paper Lives Or Dies On

The validation design is:

> Record IMU + motor signals while the subject walks under **DNN** control.
> Then in offline Python, run two controllers — **IMU-Free** and a Samsung-DOFC
> port — on the *same* recorded signals. Report Pearson r between the two
> torque traces, averaged over N=6.

This has **three latent threats to validity** that the paper MUST confront on the
page, not bury:

1. **Closed-loop bias** (the big one). The motor velocity trace was generated
   *under* DNN torque assistance. Both IMU-Free (which consumes motor velocity)
   and the Python-port Samsung (which consumes hip angle) are running open-loop
   on signals shaped by a third controller. Neither replicates the closed-loop
   behavior either would produce on its own hardware. The two ports correlate
   because they're both phase-locked to the *same* DNN-shaped gait — not because
   they would behave identically if deployed.

2. **Comparator-not-baseline framing.** The recorded torque is from the DNN, not
   from Samsung. Samsung's torque shape in this paper is **synthesized in Python**
   from the recorded IMU. It is therefore a **reference algorithm**, not a
   **measured baseline**. The paper must say this in the abstract, not just
   methods. Anything that implies "we compared against Samsung on the same
   hardware" is a misrepresentation and a Reject trigger.

3. **Pearson r on cyclic signals is inflated.** Two sinusoids at the same gait
   frequency, even with substantial amplitude / phase / harmonic differences,
   will hit r > 0.9 trivially. The metric must be defended against this null.

If the paper handles all three openly, I am willing to accept "offline algorithm
cross-validation on shared input data" as a legitimate 8-page contribution. If it
hand-waves any of them, the paper is not RAL-rigor.

---

## Section 1 — Claim Scoping (Reject trigger if missing)

The paper MUST contain, *verbatim or close to it*, both of the following in the
abstract AND in a dedicated Section II.A "Scope of Claims":

**What is claimed:**
- Motor velocity alone provides sufficient phase information to lock onto the
  steady-state walking gait fundamental, at 1.25 m/s, in N=6 healthy adults.
- A Python implementation of IMU-Free, fed the recorded motor velocity from
  DNN-controlled walking trials, produces a torque profile whose shape
  (Pearson correlation, normalized cross-correlation, or equivalent) matches a
  Python implementation of Samsung DOFC fed the recorded hip IMU from the same
  trials, with [reported number] ± [reported CI] across subjects.
- The ~50–80 ms inherent phase lag between motor-velocity-driven and
  angle-driven sinusoidal references is consistent with the analytical
  90° phase relationship between velocity and angle for a quasi-sinusoidal
  gait, and is compensable via PPR/delay tuning.

**What is NOT claimed** (must appear as an explicit list):
- Metabolic / biomechanical / EMG benefit of IMU-Free vs IMU-based.
- Hardware-measured equivalence to Samsung DOFC (no paired hardware trials).
- Closed-loop equivalence — both algorithms were evaluated open-loop on
  signals shaped by a different (DNN) controller.
- Robustness to perturbations, irregular gait, stops, ramps, stairs, or
  speeds other than 1.25 m/s.
- Patient-population generalization.

A reviewer should be able to circle the abstract and point to every claim and
its support. If I cannot do this in 30 seconds, Reject.

**Pass / Borderline / Reject:**
- **Pass**: both lists present, explicit, in abstract + methods, and consistent
  with results section wording throughout.
- **Borderline**: lists present but some result-section sentence overreaches
  ("IMU-Free achieves Samsung-equivalent assistance" without qualifier).
- **Reject**: paper anywhere implies hardware comparison, metabolic benefit,
  or closed-loop equivalence without the open-loop / Python-port caveat.

---

## Section 2 — Validation Rigor on the Correlation Metric

A single Pearson r averaged across 6 subjects is **not enough**. I will require:

**2.1 Statistical reporting:**
- Per-subject r (table), not just the mean.
- 95% CI on the mean across subjects (bootstrap is fine for N=6; report the
  bootstrap procedure).
- Distribution of per-cycle r within each subject (box/violin), not just
  per-subject means. A subject with r=0.95 averaged over 200 cycles where 30
  cycles are r<0.5 is a different story than uniform r=0.95.
- A non-correlation shape metric reported alongside: NRMSE of the
  amplitude-normalized waveform, or RMSE in Nm with axis units, plus a
  timing-error metric (peak-to-peak lag in ms).

**2.2 Null-distribution sanity check** (this is the methodology critic's hill):
- The paper must report what r would be between Samsung DOFC and a
  **null comparator** on the same data. Suggested nulls:
  - A pure sinusoid at the gait frequency (phase-aligned to angle).
  - The Samsung-port torque computed on a **time-shuffled** or **subject-shuffled**
    version of the motor velocity (breaking the within-cycle structure but
    preserving spectral content).
  - Samsung-port vs Samsung-port across **different subjects' data**.
- If IMU-Free vs Samsung gives r=0.93 and sinusoid-vs-Samsung gives r=0.91,
  the IMU-Free contribution is almost nothing. The paper must show the null
  is meaningfully worse.

**2.3 Magnitude vs shape:**
- Pearson r ignores scale. The paper must separately characterize peak torque
  match (ratio or %) and RMS torque match. Two waveforms with identical shape
  but 50% scale will have r=1.0 — that is not an equivalent assistance.

**2.4 Reproducibility of the Python ports:**
- Both port implementations must be in a public repo or supplementary code
  drop, with the canonical parameter values (Samsung Δt, κ, α; IMU-Free PPR,
  hysteresis thresholds, zero-cross logic) explicitly listed in a table.
- The Samsung port must be cross-validated against a published Samsung trace
  (e.g., reproduce the canonical "1 Hz sinusoidal forced response" from
  Lim 2019 TRO Fig 3, or the assistance torque shape from Lim 2019 RAL Fig 3)
  to demonstrate the port is faithful. If the Samsung port is custom-tuned to
  make IMU-Free look good, the whole experiment is invalid.

**Pass / Borderline / Reject:**
- **Pass**: all of 2.1, at least one of 2.2's nulls, 2.3 reported, 2.4
  Samsung-port faithfulness validated against a published trace.
- **Borderline**: 2.1 + 2.3 present, 2.2 missing, 2.4 hand-waved.
- **Reject**: only mean r across subjects with no CI, no nulls, no scale
  metric.

---

## Section 3 — The Closed-Loop Bias Argument

This is the section the paper will most want to skip. I will not let it.

The motor velocity trace fed to *both* offline controllers carries DNN's
torque response baked into the dynamics. The paper must answer:

**3.1 Forward identifiability:** Can the offline IMU-Free port even *in principle*
   reproduce what it would do on hardware? If the actual deployed IMU-Free
   would change the swing dynamics via its own torque (which it will), then
   the recorded motor velocity is NOT the signal IMU-Free would see in
   closed loop. The paper needs an argument — preferably with a simple
   leg-pendulum-with-feedback simulation — that the **velocity phase
   relative to gait cycle** is approximately invariant to which controller
   is applying assistive torque, *at the assistance magnitudes used*. The
   Lim 2019 TRO paper (Section II.C, swing-pendulum stability) is a
   reasonable template. If hip-velocity phase shifts by, say, 30 ms under
   IMU-Free vs DNN at the same RMS torque, the entire correlation argument
   has a 30 ms error bar on it that the paper must own.

**3.2 Empirical proxy:** Is there a low-assist or zero-torque baseline trial
   in the 6-subject dataset? If yes, the paper should repeat the cross-
   validation on a zero-/low-assist segment as a sensitivity check — there
   the motor velocity is closer to the "unforced" signal and the offline
   result is less DNN-contaminated. If the cross-validation r holds up under
   low-assist, the closed-loop bias is bounded. If it collapses, the paper
   needs to say so honestly.

**3.3 What does correlation actually mean here:** The paper must state in
   plain English: "this experiment shows that IF the motor velocity signal
   under our deployed system is sufficiently similar to that under DNN
   assistance, THEN IMU-Free would produce a torque whose shape correlates
   with Samsung DOFC at r=X. We have not closed this loop on hardware. The
   bridge from this offline result to predicted hardware behavior rests on
   [assumption Y], which we partially defend via [pendulum-sim / low-assist
   trial / cite to TRO stability]."

**Pass / Borderline / Reject:**
- **Pass**: 3.1 addressed with at least a simulated bound, 3.2 attempted or
  honestly noted as not possible from this dataset, 3.3 stated verbatim.
- **Borderline**: 3.3 only.
- **Reject**: paper doesn't acknowledge the issue, or worse, frames the
  offline result as predictive of hardware behavior without caveat.

---

## Section 4 — The "Pathological Match" Problem

A controller can correlate with Samsung's shape without doing the right thing.
Concrete failure modes I want the paper to rule out:

**4.1 Phase-only coupling:** IMU-Free might be a glorified sinusoid generator
   locked to gait frequency. Samsung DOFC, by Lim 2019 RAL Eq. (1)–(3), is
   essentially a delayed sinusoid in y = sin(q_r) - sin(q_l). If both
   reduce to "sine wave at gait freq with appropriate phase," they will
   correlate at r > 0.9 trivially. The paper must show IMU-Free's torque
   captures **non-fundamental harmonics** that Samsung also produces, or
   honestly state that the contribution is "matching the fundamental, which
   is sufficient for assistance" — but then the comparator-vs-pure-sinusoid
   null in 2.2 becomes the real benchmark.

**4.2 Failure modes on transitions:** All 6 subjects walking at 1.25 m/s
   steady state is the **easy regime**. The paper should at minimum identify
   and discuss the first/last few cycles of each trial (acceleration / stop)
   if the recordings contain them — even qualitatively. If they were trimmed
   out, say so explicitly.

**4.3 What does IMU-Free do when motor velocity is degenerate?** Standing,
   slow shuffle, single-leg stance with the other leg arrested. The paper
   doesn't need experiments here, but a paragraph stating the **failure
   modes by construction** (e.g., "zero-cross detection requires |ω| above
   threshold; below threshold the controller commands zero torque, which is
   safe but provides no assistance") is required for an honest 8-page paper.

**Pass / Borderline / Reject:**
- **Pass**: 4.1 addressed with harmonic analysis or honest scoping, 4.2
  acknowledged, 4.3 has a failure-modes paragraph.
- **Borderline**: only 4.3.
- **Reject**: paper presents the r=0.93 number as if it means IMU-Free is
  Samsung-equivalent.

---

## Section 5 — Comparison to Prior Sensor-Minimal Work

Janna 2024 IROS (OAIC-GC) already does encoder-only impedance control on a
lower-limb exoskeleton with gravity compensation, citing "internal pose
feedback (joint position) rather than external sensors such as EMG, torque,
or force." The paper must:

- Cite this work (and equivalent prior art on encoder-only control).
- Articulate the delta. Plausible deltas: IMU-Free uses *motor velocity only*,
  not joint position; it produces sinusoidal assistance torque (Samsung-style)
  rather than impedance/admittance shaping; it is single-joint hip; etc.
- Not overclaim novelty as "first sensor-minimal exo controller" — that ship
  has sailed.

**Pass / Borderline / Reject:**
- **Pass**: prior sensor-minimal work cited, delta articulated in one
  paragraph.
- **Borderline**: prior work cited but novelty framing is fuzzy.
- **Reject**: claims "first" or "novel sensor-minimal control" without
  engaging the encoder-only literature.

---

## Section 6 — Things I Am NOT Going To Gate On

Per the hard constraint, I will NOT require:
- A hardware Samsung-vs-IMU-Free paired comparison (the paper explicitly
  scopes this out and that scope is acceptable IF Section 1 is honest).
- Perturbation experiments.
- EMG measurements.
- Metabolic CPET comparison between IMU-Free and IMU-based (the existing
  CPET data is from DNN trials and the paper does not claim metabolic
  benefit).
- Multiple walking speeds.
- Patient population data.

These are reasonable future work. A clean, honest, well-validated single-speed
N=6 steady-state cross-validation paper is publishable in RAL.

---

## Section 7 — Verdict Mapping

I score each of Sections 1, 2, 3, 4, 5 as Pass / Borderline / Reject.

- **Accept**: all five Pass.
- **Minor revision**: at most one Borderline, no Rejects, AND the Reject
  triggers in Section 1 are all clearly absent.
- **Major revision**: two Borderlines, OR one Reject in Section 2 / 3 / 4 /
  5 that is fixable without new hardware data.
- **Reject**: any Section 1 Reject trigger present (claim scoping failure),
  OR Section 2 Reject (no CIs, no nulls, no scale metric), OR Section 3
  Reject (closed-loop bias unacknowledged).

The single most important sentence in this rubric: **honest scoping with
modest claims and rigorous validation beats ambitious scoping with shaky
validation.** Authors should err on the side of under-claiming.

---

## Section 8 — Reviewer's One-Line Summary For The Editor

"The paper makes a defensible 8-page contribution IF it explicitly frames the
study as offline algorithm cross-validation on shared input data — comparator,
not baseline — with statistical bounds on the correlation metric, a null-
distribution sanity check, and an honest treatment of closed-loop bias. Absent
any of these, the work is not ready for RAL."
