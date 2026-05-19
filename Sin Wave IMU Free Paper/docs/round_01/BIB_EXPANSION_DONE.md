# Bibliography Expansion — Round 1 -> Round 2

**Source bib**: `manuscript/icra/refs.bib`
**Before**: 11 entries. **After**: 25 entries (target met).
**Date**: 2026-05-17

## Project-policy filter applied

Excluded co-author surnames (any paper with one of these is OUT):
`aaron young`, `collins`, `jennie si`, `gregg`, `sawicki`, `hellen huang`, `dario farina`.

Notable exclusions from the neighboring `Latex Reference/Reference.bib`:
- `bryan*`, `franks2024comparing` (Collins)
- `young2017influence`, `pan2023effects`, `sawicki2020exoskeleton`, `kang2025online`,
  `scherpereel2025deep`, `camargo2021comprehensive`, `molinaro*` (Young / Sawicki / Kang+Young)
- `lin2024modular`, `medrano2023realtime` (Gregg)
- `wen2020online`, `li2022towards`, `zhang202xoptimal` (Si + He Huang)
- `nuckols2020mechanics`, `elliott2013elastic` (Sawicki)
- `park2026learning` (Kang; also had bogus arXiv ID 2603.04166)

## New keys added (14)

### Category 1: Hip exo controllers WITHOUT explicit gait phase
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `lim2025ultralightweight` | Cat 1 | Recent (2025) Samsung-group anti-phase torque hip exo — extends Lim lineage. |
| `seo2015adaptive` (replaces stub) | Cat 1 | Cleaner full bibliographic record for the Seo AFO ICRA paper. |
| `ronsse2011tbme` | Cat 1 | Companion TBME paper on adaptive-oscillator human-robot synchrony (already partially cited). |
| `sugar2016hesa` | Cat 1 | Sugar/Hollander HeSA hip exo — concrete oscillator-driven hardware citation. |

### Category 2: Biomechanics-shaping hip / exosuit controllers
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `ding2018humanloop` | Cat 2 | Walsh-lab Sci Robotics flagship — human-in-the-loop hip exosuit optimization. |
| `ding2016effect` | Cat 2 | Earlier Ding/Walsh paper on hip-extension timing (biomechanics-shaping). |
| `quinlivan2017magnitude` | Cat 2 | Quinlivan/Walsh Sci Robotics — assistance magnitude vs metabolic cost. |
| `kim2019reducing` | Cat 2 | Walsh-lab Science (2019) — versatile portable exosuit walking + running. |
| `tricomi2024soft` | Cat 2 | Masia lab soft hip-exosuit shorts — non-Walsh exosuit shaping work. |

### Category 3: Phase estimation from kinematics
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `yan2016oscillator` | Cat 3 | Yan/Vitiello phase-estimation via AFO + event detector + smoothing — non-Young phase-variable method. |
| `qian2024terrain` | Cat 3 | Terrain-adaptive predictive gait-mode + phase recognition; no filter hits. |

### Category 4: Sensor-minimal exo hardware
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `yu2020quasi` | Cat 4 | Quasi-direct-drive hip exo hardware (same lineage as our actuator); supports IMU-free framing. |

### Biomechanics / hip-moment / step-to-step norms
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `lewis2011invariant` | Norms | Lewis & Ferris J Biomech — invariant hip moment under exoskeleton (closed-loop bias bound argument). |
| `donelan2002step` | Norms | Donelan & Kram step-to-step transition energetics — cited by ICRA R3 §C.2. |
| `winter2009biomechanics` | Norms | Replaces broken Winter stub with valid BibTeX (4th edition, 2009). |
| `schache2002trunk` | Norms | Trunk/pelvis/thigh angular kinematic coupling — supports trunk vs thigh angle argument from against.md. |

### Statistics
| Key | Bucket | One-line reason |
|-----|--------|-----------------|
| `blandaltman1986` | Stats | Bland-Altman seminal Lancet paper for agreement-method stats section. |
| `efron1979bootstrap` | Stats | Efron Annals of Statistics original bootstrap paper for CI methodology. |

## Carried over from R1 bib (kept, 7)
`lim2019tro`, `lim2019ral`, `lim2023ral`, `ronsse2011oscillator`, `janna2024oaicgc`,
`positiveassist2026`, `baud2021review`.

## Notes for manuscript writer
- All new keys use lowercase + year + short slug convention.
- Authors listed as full names (no `et al`) where verified; preserves bibtex sort order.
- Two entries are "in review / preprint" (`positiveassist2026`, `janna2024oaicgc`)
  — flag if RAL requires final-published citations only.
- `winter2009biomechanics` replaces the old `winter1987biomechanics` key — update any
  `\cite{winter1987biomechanics}` in the manuscript to the new key.
- `lim2023ral` title was corrected from the R1 stub to the actual published title
  ("Parametric Delayed Output Feedback...").
