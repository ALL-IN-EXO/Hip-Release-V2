# Sin Wave IMU Free Paper — Project Plan

## Goal
Three independent acceptances:
1. **ICRA/IROS** (6-page) — 3 reviewers Accept
2. **IEEE RAL** (8-page) — 3 reviewers Accept
3. **Unreasonable boss** — bounded by `Unreasonable/against.md` core rule:
   *"老板是第四个审稿人——和reviewer一致的地方要听，不一致的地方不要听"*

## Core Claim
A motor-velocity-only, IMU-free hip exoskeleton control law that produces a
torque profile within close shape correlation of canonical Samsung DOFC.

## Constraint
- Only steady-state walking @ 1.25 m/s data, 6 subjects.
- No paired Samsung-baseline trials (no on-hardware Samsung experiment).
- Validation is **algorithm cross-validation in offline simulation**, fed by
  6-subject IMU + motor data collected during DNN-controlled walking.
- Metabolic CPET (BxB) data exists but is from DNN trials — **not a claim
  about IMU-Free reducing metabolic cost.** Use it only to document subject
  characteristics / data quality.

## What we DO claim
1. Motor-velocity sufficient for gait-frequency lock (zero-cross + peak-adaptive hyst)
2. Phase auto-tuning via PPR grid search → indistinguishable (corr > 0.93) from canonical Samsung DOFC torque shape on N=6 subjects
3. ~50–80 ms inherent phase lag explained by vel-vs-angle 90° phase relationship
4. Practical implications: IMU-failure tolerance, reduced setup complexity

## What we DON'T claim
- "IMU Free reduces metabolic cost" (not tested)
- "IMU Free outperforms IMU-based" on biomechanical outcomes
- "Robustness to perturbations" (no perturbation data)
- "Generalizes across speeds" (single speed)

## Excluded References
aaron young, collins, jennie si, gregg, sawiaki, halen huang.

## Multi-Agent Roster
| Role | Count | Source of standards |
|---|---|---|
| ICRA/IROS reviewer | 3 | Paper Reference/ — emphasize novelty, clarity, 6-page tight |
| RAL reviewer | 3 | Paper Reference/ — emphasize rigor, validation, 8-page deeper analysis |
| Unreasonable boss | 1 | Bounded by Unreasonable/against.md |
| Defender | 1 | The paper writer |

## Round protocol
- Each round: (1) reviewers each post a critique → docs/round_NN/, (2) defender consolidates required vs. unreasonable, (3) revises manuscript, (4) repeat.
- Round termination: all 7 agents output "Accept" verdict.
