# RAL R1 — Round 3 Review (date: 2026-05-17)

**Manuscript under review**: `manuscript/icra/main.tex` (v0.3, post-R2
surgical fixes per `docs/round_02/MANUSCRIPT_V03_DONE.md`).
**Bibliography under review**: `manuscript/icra/refs.bib` (25 entries,
unchanged from R2).
**Reviewer persona**: Senior wearable-robotics reviewer, novelty /
related-work / rigor lens.

---

## Overall verdict

**Accept** — the two R2 standing fixes (hyperparameter table; cite all
13 previously-unused bib entries) are both resolved and the bonus
phase-delay arithmetic correction (8 ms → 82 ms, recast as a
differential budget) is handled honestly. The manuscript now clears
the RAL bar on every axis I score.

---

## Status of R2 standing fixes

1. **Consolidated hyperparameter table** — **RESOLVED**.
   `tab:hparam` is at §II.C lines 417–450 of `main.tex`, 17 rows,
   covers every fixed constant ($T_s$, $\alpha$, $\tau_p$, $h/p$,
   activation floor, period gate, watchdog, $W$ bounds, PPR floor,
   saturation gate, cold-start grid, steady-state local scan, dwell,
   grid hysteresis, drift watchdog, ramp, amplitude). Caption flags
   which constants are rate-dependent vs rate-invariant and points to
   the porting formula ($\alpha' = 1 - e^{-T_s'/\tau}$, §II.C). This
   was Axis-E S4 and it is closed.

2. **All 25 bib entries cited in prose** — **RESOLVED**.
   I grepped `\cite{…}` against `\@…{` keys in `refs.bib`: every one
   of the 25 keys appears in at least one in-text citation. The 13
   R2-unused entries — `lim2025ultralightweight`, `sugar2016hesa`,
   `ding2018humanloop`, `ding2016effect`, `quinlivan2017magnitude`,
   `kim2019reducing`, `tricomi2024soft`, `qian2024terrain`,
   `yu2020quasi`, `lewis2011invariant`, `donelan2002step`,
   `schache2002trunk`, `blandaltman1986`, `baud2021review` — are each
   wired into §I (Walsh exosuit lineage cluster + review context), §II.A
   (gear ratio, `yu2020quasi`), §II.C (`sugar2016hesa` extending the
   AFO lineage), §II.G/§V.B (`lewis2011invariant` anchoring the
   closed-loop bias caveat), §IV.G (`blandaltman1986` at the BA method
   mention, `lim2025ultralightweight`/`tricomi2024soft` extending the
   comparison-table prose), §V.A (`donelan2002step`), §V.D
   (`schache2002trunk` for trunk-vs-thigh proxy, `qian2024terrain` for
   terrain-adaptive future work). This was Axis-B S2 and it is closed.

3. **Phase-delay arithmetic 8 ms → 82 ms (bonus RAL R2 fix)** —
   **RESOLVED, well**. §II.C lines 271–282 now derives the symbolic
   $\tau_\phi(\omega)$ formula (Eq. `eq:phase_delay`), evaluates it to
   $\approx 82\,\text{ms}$ at $f_g = 0.89\,\text{Hz}$, cross-checks
   against the continuous-time approximation $\arctan(\omega\tau)/\omega
   \approx 87\,\text{ms}$, and explicitly retracts the v0.2
   samples-vs-ms confusion ("Earlier drafts confused samples with ms").
   The downstream consequence — that the absolute lag budget no longer
   brackets the empirical band with the corrected $\tau_\phi$ — is
   handled by recasting §II.F as a *differential* budget (IF − Samsung)
   in which the identical LPF on both sides cancels (Eq.
   `eq:lag_budget`). Analytical net: $-(T/4) + \Delta t = -56\,\text{ms}$
   (IF leads); empirical median on clean subjects S3/S4/S5: $+30\,\text{ms}$
   (IF trails); the $\sim 86\,\text{ms}$ reconciliation gap is openly
   attributed to ZC-detector latency and the integrated-positive-work
   bias of the PPR objective. This is a substantively stronger,
   not weaker, treatment than v0.2's "50–80 ms inherent lag"
   assertion. Symbolic LPF derivation (Axis-D S6) closes at the same
   time.

---

## What's improved since R2

- **Axis B (related-work coverage)**: 3 → **4**. With all 25 entries
  cited, the four required buckets are now visible to the reader, not
  just present in the bib. The Walsh exosuit lineage (Ding 2018 / Ding
  2016 / Quinlivan / Kim) clustered in §I gives the
  biomechanics-target alternative to the sin-shape line the prose
  contrast the rubric was asking for; `lim2025ultralightweight`
  showing the Samsung lineage continued evolution is exactly the
  positioning sentence requested in R2 S2 item 2. (`tab:compare` is
  still 5 rows — this would need to grow to clear a 5 on Axis B at the
  full 8-page version, but the prose engagement is now adequate for
  Accept at 4.)

- **Axis E (reproducibility)**: 3 → **4**. The 17-row `tab:hparam` is
  the single most-fixable Axis-E deficit identified in R2 S4 and it
  is now closed. Re-implementing the controller no longer requires
  grepping six places. Caption flags rate-dependent vs rate-invariant
  cleanly. (Loses the 5 only because the anonymized code-repo link is
  still "to be released upon publication" — that is a final-camera-
  ready item, not a review-stage blocker.)

- **Axis D (algorithmic depth)**: 4 → **4 (re-affirmed, strengthened)**.
  The symbolic $\tau_\phi(\omega)$ formula is now on the page
  (closes S6). The differential-budget recast in §II.F is a more
  honest analytical move than v0.2's absolute-budget framing:
  it cancels the term that is identical on both sides and quantifies
  the residual against a per-subject empirical median, with the
  reconciliation gap openly attributed rather than hand-waved.

- **Algorithm 1** (peak-adaptive ZC state machine) at §II.C
  formalises the controller in pseudocode with M1/M2 failure-mode
  tags tied to §V.C. This was on the R2 RAL-additions list (item 12,
  Algorithm 1 box) and is now delivered.

- **S3 Bland-Altman per-subject footnote** at §IV.G honestly walks
  back the cohort "quantization-limited" framing for S3
  (RMS 0.028 Hz, LoA ±0.057 Hz vs cohort median ±0.020 Hz). This
  addresses the R2 minor-issue item about S3 driving the cohort LoA
  alone. Good self-correction.

- **Closed-loop bias caveat** (§II.G, §V.B): the v0.2
  "back-of-envelope swing-pendulum" framing was honestly dropped
  rather than papered over. The current text cites
  `lewis2011invariant` (empirical invariance of hip moment under
  assistance) and `lim2019ral` as the working anchors and defers the
  rigorous on-hardware derivation. I prefer this honest cite-and-defer
  to a forced algebraic bound that does not actually constrain the
  empirical residual at the assumed parameter values.

---

## Remaining issues (if any, ideally none for Accept)

None blocking. Two items worth flagging for the editor / camera-ready
pass, neither of which moves my Accept verdict:

- **Fig. 3 panel (b)**: the v0.2 absolute-budget bar chart on disk is
  inconsistent with the v0.3 differential-budget prose. The caption
  honestly flags this for regeneration before the RAL submission.
  Reviewers will accept the prose as the load-bearing claim for the
  current draft; the figure needs to be re-rendered for the final
  version.

- **IRB placeholder `[IRB-FY2025-XXXXX]`** at §III.A and `[demo-pending]`
  rows in Tab. I (`tab:demo`). These are submission-stage items the
  editor will flag automatically; not a review concern.

- **`tab:compare` is still 5 rows.** I would prefer ≥8 for a final
  RAL camera-ready (R2 S3); the prose around the table now references
  `lim2025ultralightweight`, `sugar2016hesa`, and `tricomi2024soft`,
  which is acceptable for Accept-grade at the present version. Worth
  expanding to a wider table before camera-ready.

None of these are blockers. All three are camera-ready clean-up.

---

## Reviewer's bottom line

The author team did exactly what R2 asked for: consolidated the
hyperparameter table, wired every previously-uncited bib entry into
prose, and — as a bonus — corrected the samples-vs-ms phase-delay
error with a symbolic derivation and a recast differential budget that
is more honest than the v0.2 framing. The closed-loop bias caveat was
walked back rather than forced. The S3 Bland-Altman cohort claim was
quantified rather than glossed. This is the level of self-correction I
hope for between R2 and R3 and rarely actually see.

Weighted-mean trajectory R1 → R2 → R3 on my axes:
2.85 → 3.85 → **~4.05** (A=4, B=4, C=4, D=4, E=4, F=5).
Above the RAL Accept threshold (mean ≥ 4.0, A ≥ 4, C ≥ 4) on all
constraints.

**Accept** at the RAL bar. The remaining items (Fig. 3(b) regenerate,
IRB / demo rows, `tab:compare` expansion to ≥8 rows) are camera-ready
clean-up, not review-stage blockers.

---

**End of Round 3 critique. Reviewer #1 (RAL, wearable robotics).**
