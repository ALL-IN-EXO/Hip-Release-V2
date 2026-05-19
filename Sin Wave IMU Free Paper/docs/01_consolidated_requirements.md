# Round-0 Consolidated Requirements (from 7 reviewer rubrics)

Sources: `docs/reviewer_rubrics/{icra_reviewer_1,2,3,ral_reviewer_1,2,3,boss_reviewer}.md`.

Severity legend:
- **MUST**: reject trigger if violated (multiple reviewers explicit)
- **SHOULD**: borderline → reject if violated; common request
- **NICE**: cited by 1 reviewer

---

## 1. Scope honesty (MUST, RAL R3 explicit reject trigger)

In **abstract** and a dedicated **§II.A "Scope of Claims"** section, two explicit lists:

**Claimed**:
- Motor-velocity-only phase lock for steady walking @ 1.25 m/s, N=6
- Python port of IMU-Free vs Python port of Samsung DOFC on same recorded data → torque-shape correlation X.X ± Y.Y (CI)
- ~50–80 ms phase lag is analytically explained by velocity-vs-angle 90° relationship + filter group delay

**Not claimed**:
- Metabolic / EMG / biomechanical outcome
- Hardware-measured equivalence to Samsung (no paired hardware trials exist)
- Closed-loop equivalence (offline replay = open-loop by construction)
- Robustness to perturbations / multi-speed / stops / stairs / patients
- "First sensor-minimal hip exo controller"

Boss/ICRA R1/RAL R1/RAL R3 all flag this. ICRA R1 rejects on scope inflation in abstract.

## 2. Control law as equations (MUST)

ICRA R1 + R2: control law must be written in equation form τ(t) = … in the style of Lim 2019 TRO Eqs. (1)–(3). One block diagram, one set of equations. No "code-as-spec".

Required equations:
- (i) Gait-frequency state machine (peak-adaptive hysteresis): `armed`/`unarmed` transitions, threshold = 0.2·p̂(t), peak-follower `p_{k} = max(|sig_k|, β·p_{k-1})` with β = exp(-dt/τ_p), τ_p = 5 s, etc.
- (ii) Continuous-phase oscillator: φ_{k+1} = φ_k + 2πf̂·dt
- (iii) Sin-wave assist: τ_L = A·sin(φ + φ_off_L), τ_R = A·sin(φ + φ_off_R)
- (iv) PPR objective: PPR(φ_off) = ∫_W max(τω, 0) dt / ∫_W |τω| dt

Every symbol defined. Every numeric value with unit. Group-delay numbers shown.

## 3. Phase-lag derivation (MUST)

ICRA R1, ICRA R2, RAL R1 all demand: explicit derivation that ω = dθ/dt has 90° phase lead over θ for a pure sinusoid; at f_gait ≈ 0.9 Hz that's 250 ms; subtract for filter group delay (~17 ms for α=0.1 LPF at 100 Hz on 1 Hz) to get net inherent timing offset.

One labeled equation block + one budget table:
```
inherent lag (ms) = 90° / 360° · T_gait − filter_group_delay − ZC_detection_delay
                  = 250 − [filter] − [detector]
```

## 4. PPR objective formalization (MUST)

ICRA R1 + R2: PPR must be a written equation, with window length, sign convention, per-leg vs bilateral spec, floor value, gate trigger.

## 5. Per-subject statistical reporting (MUST, all 7 reviewers)

- Table: subject ID, r per leg, NRMSE per leg, peak-τ ratio, RMS-τ ratio, gait freq estimate, lock time
- 95% CI on mean via bootstrap (state procedure for N=6)
- Per-subject scatter / box-whisker on a key figure (no aggregate-only)
- Paired statistic where appropriate (IMU-Free vs Samsung per subject)

## 6. Null comparator (MUST per RAL R3, supports correlation metric)

Report r for at least one null:
- (a) Pure sinusoid at gait-freq vs Samsung port
- (b) Samsung port vs Samsung port on shuffled motor velocity
- (c) Cross-subject Samsung-vs-Samsung baseline

If r_null ≈ r_IMUfree → contribution is null. The paper must show null < IMU-Free.

## 7. Closed-loop bias acknowledgement (MUST, RAL R3 reject trigger)

§II/III dedicated paragraph:
> "Motor velocity was recorded under DNN-controlled walking. Both algorithms (IMU-Free port, Samsung port) run open-loop on this signal in offline replay. The cross-validation therefore tests algorithmic equivalence of torque-shape *given identical input*, not closed-loop behavior the deployed IMU-Free would produce. We argue the velocity *phase relative to gait cycle* is approximately invariant to which controller applies assistance at the tested assistance magnitude, drawing on the sinusoid-approximation in §[Phase-lag derivation] and Lim 2019 TRO §II.C pendulum dynamics."

Sensitivity test if dataset allows: re-run on a low-assist / zero-assist segment (if any exists).

## 8. Comparison to prior sensor-minimal work (MUST per RAL R3, R1)

Cite + delta from:
- Lim 2019 TRO / RAL DOFC (canonical IMU-based)
- Lim 2023 RAL parametric DOFC
- Janna 2024 IROS OAIC-GC (encoder-only impedance, gravity comp)
- PositiveAssist / EGC (companion paper, same hardware) — clearly disambiguate
- Ronsse oscillator-based
- Seo adaptive frequency oscillator
- Sugar phase oscillator

Comparison table axes: # sensors, IMU required?, gait-freq mechanism, phase-tuning method, failure-mode behavior. (Boss item #4.)

## 9. Hero figure (SHOULD, Boss item #1, ICRA R1 item #9)

One figure on page 1 or 2: motor-velocity-derived torque trace overlaid on Samsung-port torque trace, one subject one cycle, with cross-correlation number + best-lag annotation. Same colors used consistently.

## 10. Ablations (SHOULD)

Boss item #6 + ICRA R2: ablate at least:
- Zero-cross only vs zero-cross + peak-adaptive hyst (does hysteresis matter?)
- Constant φ_off (median across subjects) vs PPR-grid-tuned φ_off (does auto-tune matter?)

## 11. Hyperparameter sensitivity (SHOULD)

ICRA R1 item #8 + RAL R2 R2.2: at least one sweep:
- Grid resolution (15° vs 30° vs 5° at cold-start)
- Hysteresis fraction (0.1, 0.2, 0.3, 0.5)
- LPF α (0.05, 0.1, 0.2)

Show torque-shape correlation as function of param across 6 subjects.

## 12. Reproducibility (SHOULD, RAL R1 explicit)

- Public code repo
- Parameter table (every value, unit, source)
- Data subset release if licensable

## 13. Hardware / measurement-chain transparency (Boss item #2)

State: motor velocity unit conversion (rev/s · 360 / gear_ratio → output-axis deg/s), Samsung port consumes hip-IMU angles (deg), torque commanded in Nm at actuator output. PositiveAssist hardware Fig 1 cited.

## 14. Failure modes paragraph (SHOULD per RAL R3 §4.3)

What does IMU-Free do when:
- Person standing (motor velocity peak < threshold)
- Walking very slowly (gait freq < 0.5 Hz)
- Walk-to-stop transition (peak follower decays)
- Single-leg dragging (asymmetric)

By construction, not by experiment.

## 15. Companion paper disambiguation (NICE per ICRA R1 item #10)

One sentence in §I distinguishing PositiveAssist (EGC, IMU-based, same hardware) from this paper (IMU-Free, sensor reduction, same hardware).

---

## Reviewer-specific must-haves to track

| Reviewer | Key reject triggers |
|---|---|
| ICRA R1 | Scope inflation in abstract; ground-truth caveat absent; <2 of: equations / phase-lag derivation / sensitivity / per-subject stats / DOFC param justification |
| ICRA R2 | No closed-loop scope statement; no PPR landscape figure; phase-lag claim unqualified |
| ICRA R3 | Conflates algorithmic with biomechanical equivalence; no failure-mode statement; no proxy-validity caveat |
| RAL R1 | A=1 (no novelty over Lim) or C=1 (no statistics); no Lim/Janna/PositiveAssist comparison |
| RAL R2 | Hysteresis state-machine not formal; lock-time stats missing; no noise/dropout sensitivity |
| RAL R3 | Section 1 (scope) failure; no nulls; closed-loop bias unacknowledged |
| Boss | Items 1-6 in legitimate list addressed; pet demands defended on the record (not ignored) |

---

## Strict NON-demands (don't waste effort)

- Multi-speed
- Perturbation / push test
- EMG / metabolic on IMU-Free
- Hardware Samsung baseline
- Stair / incline
- Stability proof of full DDE
- Alternative hardware
- N > 6
