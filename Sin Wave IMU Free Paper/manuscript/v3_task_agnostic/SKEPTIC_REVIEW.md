# Skeptical Review — *Task-Agnostic Hip-Exoskeleton Assistance via Real-Time Positive-Power-Ratio Phase Tuning* (v3, manuscript dated 2026-05-18)

Reviewer role: IEEE Transactions / RAL adversarial reviewer (biomechanics + control).
Files examined: `main.tex`, `refs.bib`, `experiments/results/task_agnostic_{v2,agg}.csv`, `experiments/scripts/task_agnostic_v2.py`, `tools/imufree_vs_samsung.py`, `manuscript/v2_ppr_surrogate/V3_TASK_AGNOSTIC_PLAN.md`.

---

## Verdict: **Major Revision (leaning Reject in current form)**

The mechanism contribution (bilateral-antiphase collapse, eq. 3) is real, the math is correct, and the data file confirms it cleanly — that part is publishable. But the *title's* claim ("task-agnostic") is not supported by the paper's own numbers: by the data file the authors submitted, Samsung wins 12 of 15 task families on mean positive power, ours wins 3, and the 3 wins ride on a methodological leak in the amplitude-matching protocol that the manuscript text actively misrepresents. Until the amplitude-matching issue is fixed and the title walks back to what is actually established, this paper cannot go to T-RO / RAL.

---

## Critical issues (would vote reject if not fixed)

**C1. Amplitude matching is leakage, and the manuscript misdescribes it.** §IV.B (lines 282–285) reads:
> "The amplitude A in (4) is matched on a per-trial basis to the Samsung peak so that the across-task comparison is at equal headroom."
However `experiments/scripts/task_agnostic_v2.py:138` is:
```python
if_amp = max(sam_peak, 4.0)  # target amplitude for ours
```
This is a floor, not an equal-headroom match. The resulting amplitude inflation on exactly the symmetric tasks the paper headlines is:

| family       | mean Samsung peak (Nm) | ours amplitude (Nm) | ratio |
|--------------|------------------------:|--------------------:|------:|
| jump_vert    | 1.09                   | 4.09                | **3.75×** |
| sit_to_stand | 1.30                   | 4.00                | **3.07×** |
| squat        | 1.25                   | 4.00                | **3.21×** |
| stairs_down  | 2.99                   | 4.00                | 1.34×  |
| walk_back    | 3.24                   | 4.00                | 1.23×  |
| (everything else) | ≥4.0             | ≈ Samsung          | 1.00×  |

The headline "5–10× more positive power on S2S and jump" is therefore partly a tautology: ours is allowed to push 3× as hard. Squaring is what matters for power, so a 3.07× amplitude with the same shape would alone deliver ~3× the mean positive power — i.e. the *real* effect on S2S after correcting for the amplitude floor is closer to 2× rather than 5×, and on jump closer to 3× rather than 10×. **The paper must (a) correct the prose to describe the actual procedure, and (b) rerun the comparison either at strictly matched per-trial peak or — more honestly — at a single fixed deployable amplitude (e.g. A = 4 Nm or A = 8 Nm) applied to *both* controllers. The current text is not just imprecise; it states something the script does not do.**

**C2. The "task-agnostic" claim is unsupported by the paper's own data.** From `task_agnostic_agg.csv`, ours wins on mean positive power on **3 of 15** families (walk_2.0, sit_to_stand, jump_vert). It loses on 11 and ties on incline_down10 — and squat ours collapses to identical zero. On stairs_up the data is brutal: ours delivers 0.54 W vs Samsung's 5.85 W, an 11× *loss*. On stairs_down it is 0.14 W vs 1.18 W. On incline_up10 it is 4.76 vs 9.00 W. These are not "roughly competitive": ours leaves more than half the available positive power on the table on the operating points where deployed hip exos are actually used. A "task-agnostic" controller that wins on jump but loses 11× on stair ascent is a *task-specialized* controller for symmetric transients — which is a legitimate paper, but it is not the paper currently written. **The title and abstract must change.** Suggested working title: *"A Per-Leg PPR-Tuned Hip-Exoskeleton Controller for Bilaterally-Symmetric Transient Tasks (Sit-to-Stand, Jump): A Mechanism and Cross-Task Characterization."*

**C3. Dataset-validity gap is acknowledged in one sentence but not engineered around.** Phase 1&2 hip kinematics are MoCap on subjects walking *without* an exo. In closed loop, the human's q_L, q_R, ω_L, ω_R will respond to whatever torque is applied; the replayed traces are therefore the response to *no* assistance, not to the assistance the paper proposes. This is a survivable limitation for a characterization paper, but only if the paper makes the open-loop assumption load-bearing in its own claims rather than hiding it in §I.D. Two concrete asks: (i) move the open-loop disclaimer into the abstract — it is currently buried in a final paragraph the reader may skim past; (ii) for at least the two headline tasks (S2S, jump), include a sensitivity analysis: perturb q_L, q_R by ±5° / ±10°/s and show that the PPR phase lock and the delivered P+ are stable. Without (ii) the closed-loop claim "ours delivers task-relevant assistance" is unfalsifiable from this dataset.

**C4. Samsung baseline is straw-manned by single-Δt deployment.** §IV.B fixes Δt = 250 ms and κ = 8.0 across all 15 families. Lim 2019 (TRO and RAL) tuned Δt against VO₂ on walking; running the same Δt on jump_vert and squat is not a fair characterization of "Samsung-DOFC architecture", it is a characterization of *Samsung-DOFC frozen at a walking operating point*. At minimum, the paper should either (a) include a Samsung-with-task-adapted-Δt sweep (Δt ∈ {50, 100, 150, 200, 250, 300, 400} ms × 15 families) to find the per-task best Δt, or (b) include the energy-gated Samsung variant — which is exactly what the lab's own companion `[positiveassist2026]` provides. Without one of these, the "5–10× on jump" headline reads as comparing a tuned algorithm against a deliberately mis-tuned strawman.

**C5. The "5–10× more positive power" claim is a category error.** On S2S and jump, Samsung's silence fraction is 80–87%; it is not delivering assistance with the wrong phase, it is *not delivering assistance at all*. Comparing a 0.69 W output to a 0.14 W output when one of them is the integral of near-zero noise is not a 5× ratio — it is one number versus a measurement floor. Reframe as: "Samsung is silent on 80% of frames; ours is silent on 47%; on the active frames the delivered positive power is X vs Y." Additionally, the absolute value of 0.69 W on S2S is itself small: a 75 kg adult performing a 0.45 m CoM rise in 2 s requires ~166 W of body CoM work; even taking the hip-flexor share at ~35% per side gives ~29 W of single-hip mechanical work, of which 0.69 W is ~2.4%. The paper should either argue this is meaningful (citing a specific clinical threshold) or stop calling it "task-relevant assistance."

---

## Major issues (must be addressed for acceptance)

**M1. N = 5 / 6 / 463 — the headline number is unclear and underpowered for IEEE Transactions.** The abstract (l.47) and §I (l.122–123) say *N = 5 subjects*, but `task_agnostic_v2.csv` contains 6 subjects (BT01, BT02, BT03, BT06, BT07, BT08). One of these is silently dropped in the manuscript narrative (§Results l.475 names BT01/02/03/06/07 = 5). Fix the inconsistency. More importantly, even 5–6 subjects is on the low side for *15-family × 2-algorithm × bootstrap-CI* claims. Lim 2019 TRO had N = 10. No hypothesis test is performed; no multiple-comparison correction is applied. At minimum: (i) report a Wilcoxon signed-rank with Holm-Bonferroni across 15 families, (ii) state effect sizes (Cliff's δ or paired Cohen's d), (iii) be honest that with N = 5 only effects of d ≥ 1.4 are detectable at α = 0.05 / 0.8 power.

**M2. Gait-cycle-estimator floor is asserted but never measured.** §V.A regime C states the floor is "0.7 Hz" (l.410) — what's the actual measurement? The estimator has `GAIT_MIN_DT_S = 0.25` and `GAIT_MAX_DT_S = 2.0` in `imufree_vs_samsung.py:78–79`, giving f ∈ [0.5, 4.0] Hz. The squat trials in the data file show `gait_freq_hz_mean = 0` (the estimator never locked), but sit_to_stand sometimes locks and sometimes doesn't (the same code branch is one variable away from collapse). What is the empirical f_min as a function of velocity amplitude? Until this is mapped, the success on S2S is fragile to subject demographics and to the choice of `HYST_FRAC = 0.20` / `PEAK_MIN = 20.0`. Add a figure: estimator lock probability vs (peak velocity, fundamental frequency).

**M3. PPR-tuning loop is barely characterized.** The two-stage grid search (24-candidate cold-start over 3 s dwell, then ±60° local at 12° resolution) is described in §III.A and Algorithm 1 but never validated in this paper. Open questions: convergence time as a function of task; behavior when PPR has multiple local maxima (which it does — sin τω is bimodal in φ_off); stability of φ_off across trial repetitions for the same subject; behavior across a task transition (does φ_off get stuck on the previous task's optimum?). The companion paper presumably covers some of this; cite it specifically and either (i) summarize the relevant results, or (ii) defer the PPR-tuning analysis to the companion and frame this paper as "PPR converges per-leg phase to within Δφ° of the offline optimum (companion); we use the converged φ_off here."

**M4. Mechanism claim (eq. 3) is correct *and* verified by the data — make this the centerpiece.** The Taylor expansion sin q_R − sin q_L = cos(q)(q_R − q_L) + O(·)² is correct, and the data file unambiguously supports the collapse: across 263 antiphase trials std(sin q_R − sin q_L) median = 0.48, std(sin (q_R+q_L)/2) median = 0.06; across the 156 symmetric trials these swap to 0.08 and 0.38 respectively. This is by far the strongest result in the paper, and it would be a contribution even on its own. The paper currently buries it behind a weak power-delivery claim that has methodological problems (C1, C2). **Restructure so this is the lead, and the power-delivery numbers are secondary supporting evidence.**

**M5. Reproducibility gaps.** (i) The random seed for the BCa bootstrap (2000 resamples per family) is not stated — fix it and state it. (ii) `task_agnostic_v2.py:192` uses `list_subjects()[:6]` — silently slicing the first 6 alphabetically; if any future user adds BT04 / BT05 the result will silently change. Either lock the subject IDs explicitly or document the slicing. (iii) The figure-generation scripts are not referenced in the manuscript or visible in the experiments/ tree (only the data-generation script is). At submission time, all of (figures, tables, CIs) should be regeneratable from a single Make target.

**M6. Citation gaps and one strategic blind spot.** (i) `[positiveassist2026]` is cited but the manuscript never says what it actually does — readers cannot evaluate whether it is "complementary" or whether it's the obvious comparator that would dissolve the present paper's headline. Add a 4-sentence summary in §I.D of what the companion's energy-gating actually computes and *why* it is not simply a Samsung-fix-for-squat. (ii) For the squat failure, the discussion (l.620) says "a continuous-phase Hilbert estimator would not have this failure mode" — cite a Hilbert-phase gait paper to support this, and ideally implement it as a falsification check rather than asserting it. (iii) The exclusion list (Young, Collins, Si, Gregg, Sawicki, Huang, Farina, per project policy) means a non-trivial swath of the task-agnostic-control literature is omitted. This is a publication-strategy choice, not a science choice; reviewers will notice. Be prepared to defend, perhaps by citing the underlying *concepts* via earlier or alternative references.

**M7. The "honest failure mode" framing is good — extend it.** The paper already names squat as a failure (Regime C, l.405) and stair ascent as a Samsung-win (Regime A, l.387). It does *not* name lift_weight: the data shows ours collapsing to 0.14 W vs Samsung's 0.56 W with 63% silence (`task_agnostic_agg.csv:13`). The manuscript text (l.418–420) softens this as "Samsung wins by 3–4× in delivered positive power"; the right framing is "ours fails on lift_weight in the same way it fails on squat, by a less acute version of the same mechanism (low velocity + near-static)." Three honest failures, not one. Likewise stairs_up: an 11× loss is a failure of the controller as deployed, even if it is not a failure of the architecture in principle.

---

## Minor issues

**m1. Table I numbers don't always match the CSV.** `tab:families` (l.335–357) shows P+_S = 1.18 for stairs_down, but the agg CSV row 10 has 1.1819. These round-trips are fine; spot-check stairs_up: table = 0.54, CSV = 0.5357 ✓. Run a single regenerate-table-from-csv script and lock it.

**m2. The Taylor expansion in eq. 3 is correct but the second-order remainder is not made quantitative.** A reviewer will ask "how big is the next term?" For (q_R − q_L) up to ~30° the next term contributes <5% of leading order; state this in one line.

**m3. The 0.5 Nm silence threshold is arbitrary.** Briefly justify (it's roughly the static-friction torque of an SEA hip exo?), or do a sensitivity sweep (silence at 0.2, 0.5, 1.0 Nm).

**m4. Figures are referenced in `\graphicspath` but no figure files were inspected; assume they exist.** Caption of fig:hero (l.165–180) overclaims ("DOFC silent / ours active") on the same data that shows ours losing on 11 of 15 families. Soften captions to match the data.

**m5. "Per-leg" is a misnomer in eq. 4.** The two legs share *one* φ_off knob (l.244), so the controller is per-leg in the *signal extraction* but globally-coupled in the *tuning*. A reviewer will press on this — say it explicitly in §III.B.

**m6. Donelan 2002 (l.638) is cited as the surrogate justification, but the link is mechanical work → metabolic cost on *walking* — the very paradigm the paper is trying to escape.** State that the surrogate's metabolic validity outside walking is itself unproven and is a deferred experiment.

**m7. "Bootstrap-BCa 95% CIs over 2000 resamples" (l.371) — over what? Subjects? Trials? With N = 5 subjects, BCa is on shaky ground; state the resampling unit and consider mixed-effects modeling instead.

---

## Recommendation to authors — the one to-do that would unlock acceptance

**Run one closed-loop pilot, even a small one, on a single able-bodied subject in your own lab's hardware, on sit-to-stand only.** N = 1 subject × 10 trials × 2 conditions (your controller / null), report measured hip mechanical work delivered (not commanded), and a within-subject EMG or RPE delta. This converts the paper from "open-loop replay of a controller that *would have* commanded X Nm" to "deployed controller that *delivered* Y W with the human responding". If Y is positive and the controller doesn't induce oscillation, the headline survives and the title becomes defensible. If Y collapses because the human pre-empts the assistance, that is a finding worth reporting and is exactly the closed-loop falsification the paper itself calls for in §VI.D (l.659–661).

Absent that pilot, the second-best option is to **rerun the offline comparison at a fixed deployment amplitude (A = 4 Nm, applied identically to both algorithms), redo Table I, and rewrite the abstract to claim only what survives**: a mechanism, a per-leg architectural alternative, and a *bounded* sit-to-stand / jump benefit. That paper is a clean RAL / TBME submission. The current task-agnostic framing is a T-RO swing-for-the-fences that the data does not support.

---

*~2350 words.*
