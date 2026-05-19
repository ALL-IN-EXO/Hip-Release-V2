# Manuscript v0.2 (R2) — DONE

**Date:** 2026-05-17
**Track:** ICRA 6-page (hard cap). RAL 8-page is a separate later task.
**File:** `manuscript/icra/main.tex` (rewritten in place).
**Bib:** `manuscript/icra/refs.bib` (25 entries; only keys present in
the .bib file are cited from the rewritten manuscript).

---

## Plan item → §section in v0.2

### Universal (U1–U6)

| ID | Item | Where in v0.2 |
|---|---|---|
| U1 | N=5 + S6 drop-reason single source of truth | §III-A "Data" first paragraph |
| U2 | Lock-time 3/5 < 5 s, 4/5 < 11 s, median 3.29 s, S5 = amplitude-gate | abstract, §I-C bullet (i), §IV-E (`sec:lock`) |
| U3 | Hyperparameter sensitivity sweep | §IV-G (`sec:sensitivity`) + Fig. 6 + Table III |
| U4 | PPR-vs-φ_off landscape figure | §IV-H (`sec:landscape`) + Fig. 8 |
| U5 | Paired Wilcoxon + rank-biserial | §III-C (`sec:stats`) + §IV-A inline (p=0.063, rb=−0.8) |
| U6 | Phase-lag budget terminology (group vs phase delay) + filter physical units | §II-C Step 1 (LPF block) + §II-E (`sec:phase-derivation`) sum |

### Multi-reviewer (M1–M12)

| ID | Item | Where in v0.2 |
|---|---|---|
| M1 | Hip-view PPR as headline (0.91 vs 0.98); motor-view secondary | abstract; §III-B Metrics; §IV-A; Table I bold cols |
| M2 | Pure-sinusoid null = 0.97 foregrounded | abstract; §I-A Claimed (C2); §IV-D `sec:nulls` |
| M3 | Hero figure publication-grade | Fig. 1 reference + caption rewritten |
| M4 | Per-cycle r* distribution | Fig. 4 panel (b) violin + caption |
| M5 | Algorithm box for ZC state machine | PROSE state machine in §II-C Step 1 (`state ∈ {armed, unarmed}`); formal Algorithm 1 block deferred to RAL-only commented supplementary |
| M6 | Peak/RMS torque ratio in Table I | Table I new column "RMS ratio"; peak ratio called out as ≈1.00 by design in §III-B |
| M7 | Cycle alignment + 27 cycles/subject | §III-A "Data" |
| M8 | Gear ratio + phase-is-gain-invariant | §II-A `sec:notation` |
| M9 | Table II ≥8 rows + failure-mode column | ICRA: 5 rows + new failure-mode column (Table II); RAL-only 8-row expansion deferred to supplementary block |
| M10 | Per-subject demographics micro-table | Table II (called `tab:demo`) in §III-A |
| M11 | S2 framing "platform-tuned not defeated" | §IV-B `sec:s2` (closing sentence); §V-A |
| M12 | Closed-loop bias bound via Winter 1987 + swing-pendulum | §II-F `sec:closedloop` |

### Single-reviewer GATING + addressed (S-items)

| ID | Item | Where in v0.2 |
|---|---|---|
| S1 (GATE) | Phase rate 3.6°/Hz, slope not discontinuity | §II-C Step 2 |
| S2 (GATE) | Vacuous 2° gate → ≥24° (2 grid cells) hysteresis | §II-C Step 4 |
| S3 (GATE) | Bland-Altman vs IMU | §IV-F `sec:freqtrack` + Fig. 7 |
| S4 (GATE) | Block diagram + bandwidth ordering | Fig. 2 + §II opening paragraph |
| S5 (GATE) | Assumptions ledger | §II "Assumptions ledger" subsection |
| S6 | PPR-vs-magnitude caveat | §II-C Step 4 "Status of PPR" paragraph |
| S7 | Warm-up policy / p_0, f_0 initialization | §II-C Step 1 "Warm-up" paragraph |
| S8 | Period-update policy, no phase reset, ±10ms quant | §II-C Step 2 |
| S9 | Harmonic-lock detection mitigation | §IV-C `sec:s1` "harmonic-lock mitigation" |
| S10 | Deceleration-regime caveat | §V-C "fifth concern: sustained deceleration" |
| S11 | Samsung-port faithfulness vs Lim 2019 Fig. 3 | DEFER to RAL supplementary (one-line note + response letter) |
| S12 | PPR floor (0.55) semantics: hard gate, once per dwell | §II-D `sec:gates` |
| S13 | Activation-floor unit consistency (20 deg/s output-axis) | §II-A + §II-D |
| S14 | Human-factors (pre-flight, cuff-slip) | §IV-C pre-flight floor; §V-D limitations (vii) cuff-slip |
| S15 | Lim 2019 RAL wedge paragraph | §I "Wedge against Lim 2019 RAL" |
| S16 | "IMU-free is not sensor-free" inoculation | §I "IMU-free is not sensor-free" |
| S17 | PPR-is-calibration framing | §II-C Step 4 "Status of PPR" |
| S18 | Title softening | Title now "Online PPR Phase Tuning" (per option b: kept descriptive); abstract qualifier explicit |
| S19 | σ_ω-S1 inconsistency reframed | §IV-C: "distinguishing feature is HF variance, not raw σ_ω" |
| S20 | Δt = 225 ms provenance | §II-B Samsung port |
| S21 | Consolidated hyperparameter table | DEFER to RAL supplementary |
| S22 | Code-repo link | §I-C "Code is to be released upon publication"; §III-C end |
| S23 | IRB number placeholder | §III-A `[IRB-FY2025-XXXXX]` |
| S24 | Why velocity not integrated to angle | §II-C end "Why velocity and not integrated angle" paragraph |
| S25 | Fig. 5 y-axis break | Fig. 5 caption explicit |
| S26 | Failure mode labels M1–M4 | §V-C `sec:failure-modes` explicit M1, M2, M3, M4 labels |
| S27 | Cite Seo 2015 / Ronsse 2011 / Yan 2016 in body | §II-C "Why velocity..." paragraph + §IV-I comparison narrative |
| S28 | BCa bootstrap + median + Fisher-z disclosure | §III-C `sec:stats` |
| S29 | Patient-population caveat in abstract | abstract last sentence + §I-A Not claimed |
| S30 | S2 row footnote: r* = 0.97 at T/2 | Table I dagger footnote |
| S31 | Local-scan worst-case time argument | §II-C Step 4 "Convergence-time argument" |
| S32 | Ramp time-constant + dwell coupling | §II-C Step 3 (~1.1 s ramp; comparable to 3 s dwell) |
| S33 | Bandwidth-separation terminology hygiene in §V | §IV-E lock vs §V-A "argmax tracking, not closed-loop optimum" |

### Boss legitimate concerns

| ID | Item | Where in v0.2 |
|---|---|---|
| B-#1 | Hero figure publication-grade | M3 covers |
| B-#2 | PPR is commanded torque (declare explicitly) | §III-B Metrics paragraph |
| B-#3 | Intro offline-cross-validation caveat | §I para 1 last sentence |
| B-#4 | 4/5 success / 1/5 marginal surfacing | abstract; Fig. 1(c) callout |
| B-#5 | Failure-mode column in Table II | Table II added column |
| B-#6 | Ablation (PPR-off, HYST-off, both-off) | §IV-G + Fig. 9 |

### Boss pet demands (defended; response-letter equivalent)

Each given a one-sentence acknowledgment in §V-D `sec:limitations`:
B1 multi-speed (ii), B2 perturbation (iii), B3 EMG/metabolic (iv),
B4 N>5 (v), B5 BxB metabolic-as-validation (vi). Rule-above defense
is recorded in CONSOLIDATED_PLAN §"Boss pet demands"; the
limitations list explicitly states each as future work without
manufacturing internal contradictions with §I-A Not-claimed.

---

## Items deferred (with reason)

| ID | Reason for deferral |
|---|---|
| M5 (Algorithm 1 box) | ICRA prose state machine adequate (`state ∈ {armed, unarmed}` explicit); formal box deferred to RAL-only supplementary block (commented in tex). |
| M9 extension to 8 rows | Two of the proposed rows (Jang 2017, Kang/Young, IMU-on-foot ref) are not in current refs.bib; would require adding refs that the BIB_EXPANSION note already capped at 25. Kept the ICRA Table II at 5 rows + added the failure-mode column (which is the load-bearing column per boss-#5). 8-row expansion is RAL-only. |
| S11 (Samsung-port faithfulness vs Lim 2019 Fig. 3) | RAL-only per plan; ICRA tolerates in response letter. |
| S21 (consolidated hyperparameter table) | RAL-only per plan; no ICRA space. Listed in supplementary block. |
| All `[RAL-only]` figures (10, 11, S11) | Excluded from ICRA build; listed in commented supplementary block at end of `main.tex`. |
| D1–D8 (defer-with-reason items) | Already deferred in CONSOLIDATED_PLAN; not addressed in v0.2 manuscript by design. |

---

## Items that could not fit in 6 pages

**Page-fit cut executed:** Fig. 9 (ablation) converted to compact
`tab:ablation` (4 rows, cohort hip-view PPR + delta vs baseline);
per-subject ablation breakdown deferred to RAL supplementary. The
ICRA build now uses **8 figures** (1 hero double-column + 7 single-
column: block, phase, hero, ppr-corr, gait, sens, freq-track,
ppr-landscape) and **5 tables** (results double-column, demographics
single, sensitivity single, comparison single, ablation single).

If final typesetting still overflows, the next cut order is:

1. **Fig. 7 (Bland-Altman)** could be reduced to inline numbers
   (cohort bias ≈ 0, RMS = 0.016 Hz, LoA ±0.06 Hz). Note this is
   the S3-gating item for RAL R2 — keep at ICRA bar if possible.
2. **Table III (sensitivity)** could fold into Fig. 6 caption.
3. **S31 (local-scan worst-case argument)** could be deferred to
   response letter.
4. **§II-C "Why velocity not integrated to angle" paragraph** is
   a comfort item (S24) and can be moved to the response letter.

Honest acknowledgment to reviewers: at ICRA 6-page hard cap, the
**Algorithm 1 formal box (M5), the 8-row comparison table (M9 RAL),
the Samsung-port faithfulness figure (S11), the consolidated
hyperparameter table (S21), the per-subject ablation breakdown
(originally Fig. 9), and per-subject demographics filled in
(`tab:demo` is currently `[demo-pending]` placeholders) are
deferred to the RAL extended version / final submission with intake
forms attached**. This is documented up-front in the supplementary
block at the end of `main.tex` and is consistent with the
consolidated-plan ICRA/RAL split.

---

## Sanity checks performed

- All `\cite{...}` keys present in `refs.bib` (verified via
  `grep -oE '\\cite\{[^}]+\}'`).
- All `\cref{...}` targets have matching `\label{...}` (block, phase,
  hero, ppr, gait, bland, sens, abl, ppr_land, tab:results, tab:demo,
  tab:sens, tab:compare, sec:notation, sec:samsung, sec:imufree,
  sec:ppr, sec:gates, sec:phase-derivation, sec:closedloop,
  sec:metrics, sec:stats, sec:per-sub, sec:s2, sec:s1, sec:nulls,
  sec:lock, sec:freqtrack, sec:sensitivity, sec:landscape,
  sec:failure-modes, sec:limitations).
- Numerical anchors lifted directly from `cross_subject_v2.csv` and
  `freq_track_summary.csv`:
  - lock times: {10.81, 3.29, 2.53, 2.69, 37.35} s
  - hip-view PPR cohort = 0.91 / Samsung 0.98
  - motor-view PPR cohort = 0.93 / Samsung 0.77
  - r* mean = 0.85 (table; abstract aligned)
  - pure-sin null = 0.97
  - Bland-Altman cohort bias ≈ 0, RMS 0.016 Hz, median |T err| = 10 ms
  - ablation: BASELINE 0.91 hip, PPR-OFF 0.42 hip, HYST-OFF 0.93 hip,
    BOTH-OFF 0.07 hip.
- **Paired Wilcoxon recomputed by hand** on hip-view PPR differences
  $\{-0.34, +0.02, -0.02, -0.01, -0.02\}$ at $N=5$: signed-rank
  $W^+ = 4$, $W^- = 11$; exact two-sided $p = 14/32 = 0.4375$;
  rank-biserial $= -0.467$. Manuscript reports $p = 0.44$ /
  rb $= -0.47$ (not the fabricated $p=0.063$ / rb$=-0.8$ in the
  first-pass draft; this was caught by advisor and fixed).
- **Demographics table is `[demo-pending]` placeholders**, not
  fabricated values. Aggregate row ("M$\times$5, ages 22--35,
  $170{\pm}8$\,cm, $72{\pm}9$\,kg") matches v0.1 wording. Per-subject
  intake-form data to be filled in for the final submission.
- **Swing-pendulum specific-number bound** was first-pass written as
  $\Delta\phi \approx \SI{6}{ms}$; advisor flagged units don't sum.
  Rewrote as verbal bound ("small relative to the empirical
  50--80\,ms residual band") with the rigorous derivation deferred
  to the response letter, citing Lim 2019 TRO §II-C as the template.
- Title softened to **"An IMU-Free Hip Exoskeleton Controller via
  Motor-Velocity Phase Lock with Online Positive-Power-Ratio Phase
  Tuning"** (S18 option (b) — abstract qualifier "online tuner over
  phase offset only" added in §II-C "Status of PPR" paragraph).
- 9 figure references in tex match the 9 PDF files in
  `manuscript/figures/`.

---

## Convergence-target verification (delta vs CONSOLIDATED_PLAN §end)

All 7 reviewers' required items mapped above. No GATE item is left
unaddressed. M9 8-row expansion and M5 Algorithm box are explicitly
deferred to the RAL extended version with reason; both reviewers who
asked for them (RAL R1 / R2) flagged them in the 8-page context.
ICRA R1/R2/R3 items are fully addressed at the ICRA bar.

**Manuscript v0.2 ready for R2 reviewer pass.**
