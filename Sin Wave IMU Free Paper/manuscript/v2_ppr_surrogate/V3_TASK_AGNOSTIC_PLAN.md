# v3 Plan — Task-Agnostic Sin+PPR Assistance

**Date**: 2026-05-18.
**Trigger**: user observation that DOFC formula `y = sin(q_R) - sin(q_L)` requires bilateral antiphase, collapsing to ~0 on symmetric two-leg tasks (squat, sit-to-stand, jump). Sin+PPR has no such constraint.

## The new wedge

| | DOFC (Samsung) | Sin+PPR (ours) |
|---|---|---|
| Input variable | $q_L, q_R$ as **difference** $y=\sin q_R - \sin q_L$ | $(\omega_L+\omega_R)/2$ as **mean** + per-leg PPR |
| Antiphase required? | **YES** — output is identically 0 when $q_L=q_R$ | NO |
| Walking | ✓ works | ✓ works |
| Stairs / incline | ✓ works (asymmetric) | ✓ works |
| Squat / sit-to-stand | **✗ output ≈ 0** | ✓ works (symmetric drive on mean velocity) |
| Vertical jump | **✗ output ≈ 0** | ✓ works |
| Lift weight (both legs) | **✗ output ≈ 0** | ✓ works |
| Lunge (single-leg) | partial (decays as it gets less periodic) | partial |
| Sensors saved | (already encoder-based) | one IMU set saved — hip ≈ thigh − pelvis, motor IS thigh-relative-to-pelvis, no pelvis IMU needed |

**The new wedge isn't sensor count**. It's the **breadth of tasks the same controller can assist** without an algorithmic switch.

## Why this is potentially scientific (not just engineering)

The user explicitly flagged a class of scientific claim that's defensible with the data we have:

> "Walking is just the foundation. After laying the foundation, the important stuff comes."

The "important stuff" is: **a single controller architecture that delivers positive mechanical work across periodic AND symmetric AND quasi-periodic two-leg motions, without task labels, without mode switching, without per-task tuning.**

The literature does NOT have this. Samsung DOFC is locked to bilateral antiphase. EGC (companion paper) is energy-gated but still uses a phase variable derived from bilateral leg-angle relative-phase. HITL exosuits use per-task profiles. Task-agnostic single-knob assistance via sin+PPR — if our offline characterization holds — is a real conceptual contribution.

## Phase-1and2 dataset map (what we'll use)

Data at `Exo Gait Dataset Analysis/2.1 Task Agnostic Phase1_2/data/proceed/parsed_phase1and2/{SUBJECT}/{TASK}/`. 200 Hz, healthy subjects, 100+ task variants per subject.

Per-trial columns we'll consume:
- `*_angle.csv` — `hip_flexion_l/r`, `knee_angle_l/r`, etc.
- `*_velocity.csv` — already-differentiated joint velocities (saves us numerical differentiation)
- `*_grf.csv` — ground reaction force (optional, for validation)
- `*_moment.csv` — joint moment (for hip-power computation, the gold-standard mechanical work)

Tasks we'll target (each maps to a controller-design question):

| Task code | Description | Why it matters | Expected DOFC outcome | Expected Sin+PPR outcome |
|---|---|---|---|---|
| `normal_walk_*_1-2` | Steady walking ~1.2 m/s | Baseline (already in v1) | works | works |
| `incline_walk_*_up5` | Uphill 5° | Symmetric extensor demand | works (still antiphase) | works |
| `incline_walk_*_down5` | Downhill 5° | Symmetric flexor/eccentric | works | works |
| `stairs_*_up` | Stair ascent | Asymmetric, periodic | works | works |
| `stairs_*_down` | Stair descent | Asymmetric, periodic | works | works |
| `sit_to_stand_*` | Sit-to-stand | **Symmetric, transient** | **collapses** | works |
| `squats_*` | Squats | **Symmetric, periodic** | **collapses** | works |
| `step_ups_*_left/right` | Step-ups | Single-leg-dominant | partial | works |
| `lunges_*` | Lunges | Slow, near-symmetric | partial | works |
| `lift_weight_*` | Lift weight | Symmetric stance | **collapses** | works |

## Validation plan

For each task × subject pair:

1. **Load `angle.csv`** → extract `hip_flexion_l/r` at 200 Hz
2. **Down-sample to 100 Hz** (firmware-native rate)
3. **Run DOFC port** on `q_L, q_R` → produce $\tau^{\text{Sam}}(t)$
4. **Run Sin+PPR port** on $\omega_L, \omega_R$ (from velocity.csv or numerical diff of angle) → produce $\tau^{\text{IF}}(t)$
5. **Compute hip-view PPR** for each algorithm against the IMU-derived hip velocity (same as v1/v2 protocol)
6. **Per-task aggregate** across subjects:
   - PPR_Sam vs PPR_IF mean ± CI
   - Pearson r between traces
   - Sign analysis: when does Sam produce zero / antiphase output?
7. **Failure characterization**: when Sam fails (PPR < 0.55 or zero), report at what point in the task the formula collapses.

## Metrics

| Metric | Definition | Purpose |
|---|---|---|
| $\mathrm{PPR}^{\text{hip}}_{\text{IF}}$ | Hip-view PPR of our controller | does our controller do positive work? |
| $\mathrm{PPR}^{\text{hip}}_{\text{Sam}}$ | Hip-view PPR of Lim's controller | does Samsung do positive work? |
| $\Delta = \mathrm{PPR}_{\text{IF}} - \mathrm{PPR}_{\text{Sam}}$ | per-task per-subject | how much does each algo win/lose? |
| **Task coverage** | # tasks with $\mathrm{PPR}^{\text{hip}} \ge 0.55$ | the headline number |
| Output silence rate | fraction of task time where $|\tau| < 0.1$ Nm | exposes Samsung's "zero output" failure |

## What this would let us claim

**Hypothesis**: A controller using *bilateral-mean motor velocity + sin oscillator + PPR phase tuning* delivers positive hip-power across {walking, incline, stairs, sit-to-stand, squat, step-up, lunge, lift-weight} on N=K subjects without architecture or hyperparameter switch.

**Claim ceiling we can support (from data alone)**:
- "On Phase1&2 dataset (NN subjects, NN tasks), Sin+PPR achieves PPR ≥ X on M of N tasks; DOFC achieves PPR ≥ X on M' of N tasks; in particular DOFC's output is silent (|τ|<0.1 Nm) on TT% of frames in {squat, sit-to-stand, lift-weight}."
- "The mechanism: DOFC's bilateral-difference reduction loses input signal under leg-symmetric motion; PPR's per-leg objective does not."

**Claim ceiling we can NOT support without hardware**:
- "Subjects feel better"
- "Metabolic cost is reduced"
- "Closed-loop stability is preserved" (open-loop replay only)

## Skeptic agent role (Task #43)

A skeptic agent will argue:
1. Samsung was never designed for squat; calling it "broken on squat" is unfair scope
2. EGC (energy-gated, companion paper) probably handles squats anyway — what makes ours novel over that?
3. Phase1&2 angles are from MoCap, not from a worn exo's motor — extrapolation gap
4. PPR is amplitude-invariant; without ground-truth assistance amplitude per task, our "per-task PPR ≥ X" claim hides what the user actually feels
5. Healthy young subjects — generalisation to elderly / patient is the actual use case for sit-to-stand

The defender must respond to each on the record. Convergence ≡ skeptic signs off OR we explicitly add boundary statements.

## Folder structure

```
manuscript/v2_ppr_surrogate/      # current home (re-named v3-in-place)
experiments/scripts/
    task_agnostic.py             # NEW: cross-task batch runner
experiments/results/
    task_agnostic.csv            # NEW: per-task per-subject metrics
    task_silence_rate.csv        # NEW: Samsung silence fraction per task
manuscript/figures/
    fig10_task_coverage.pdf      # NEW: PPR per task heatmap
    fig11_squat_trace.pdf        # NEW: squat sample — Samsung flat, ours active
    fig12_incline.pdf            # NEW: incline up/down sample
docs/v3/
    SKEPTIC_REVIEW.md            # skeptic agent output
    DEFENDER_RESPONSE.md         # defender response
```

## Success criteria

The v3 contribution is accepted by the skeptic agent if:
1. The dataset → algorithm path is reproducible (script + CSV)
2. At least 3 fundamentally-different task families (e.g., walking, sit-to-stand, squat) show the "Samsung silence / ours active" pattern
3. The "task-agnostic single-knob controller" claim is bounded by clear failure modes (e.g., quasi-stationary postures yield zero output, very short bursts may not lock)
4. The scope is honestly limited to **offline open-loop replay on MoCap hip angles** — not hardware deployment

If accepted, v3 reframes v2's "PPR-as-surrogate" abstract to also include "and the surrogate paradigm extends naturally to non-walking two-leg tasks where DOFC's bilateral antiphase requirement fails." This is the **big-paper-quality** result.
