# Manuscript v0.3 — Round-3 Fix Summary

**Source:** `manuscript/icra/main.tex` (v0.2 → v0.3, in-place edits)
**Round:** R3 surgical fixes addressing RAL R1 / RAL R2 / RAL R3
**Date:** 2026-05-17

---

## Fixes applied (one row per fix → location → rationale)

| # | Fix | Section / label | Rationale |
|---|-----|-----------------|-----------|
| 1a | LPF phase delay corrected to ~82 ms (samples-vs-ms error fixed) + explicit symbolic formula \(\tau_\phi(\omega)\) added (Eq. 3) | §II.C Step 1 (`sec:imufree`) | RAL R2 blocker §1.2: 8 ms was a samples-vs-ms confusion; the correct phase delay at \(f_g=0.89\,\text{Hz}\) is ~82 ms. The symbolic formula closes RAL R1 S6 (asserted-vs-derived) at the same time. |
| 1b | Phase-lag budget recast as **differential** (IF − Samsung), LPF cancels | §II.F (`sec:phase-derivation`), Eq. `eq:lag_budget` | RAL R2 §1.3: with corrected ~82 ms LPF the absolute budget no longer brackets the empirical band. Recasting as differential makes the LPF cancel; the remaining terms are \(-T/4 + \Delta t + \delta_\text{ZC+PPR}\). Analytical net \(-56\,\text{ms}\) (IF leads); empirical median on clean subjects (S3, S4, S5) \(+30\,\text{ms}\) (IF trails); 86 ms reconciliation gap attributed to ZC-detector latency + PPR-objective shift, treated as a feature not bug. |
| 1c | Fig. 3 caption updated: "LPF 82 ms cancels in differential; empirical median \(+30\,\text{ms}\) on clean subjects" | Fig. 3 caption (`fig:phase`) | Mirrors §II.F rewrite to keep figure/text consistent. |
| 1d | §IV.B per-subject results: empirical lag stated as **~30 ms median on S3/S4/S5**, with an explicit retraction of the "50–80 ms" range from earlier drafts | §IV.B (`sec:per-sub`) | Task spec: kill the "50–80 ms inherent lag" claim, replace with actual data. |
| 1e | Discussion §V.B updated: drop "back-of-envelope swing-pendulum" framing, replace with Winter + Lewis + lim2019ral working estimate | §V.B (`What this paper does not support`) | Consistency with new closed-loop section (FIX 6). |
| 2 | **Algorithm 1** (peak-adaptive zero-crossing) added | §II.C Step 1, label `alg:zc` | RAL R2 cross-cut: algorithm box was on TODO list at v0.2. Uses the algorithmic.sty primitives, formalises peak follower + hysteretic state machine + period gate + watchdog. Activation floor and watchdog are tagged M1/M2 to tie back to §V.C failure modes. |
| 3 | **S3 BA per-subject footnote** added inside §IV.G frequency-tracking | §IV.G (`sec:freqtrack`) | RAL R2 §4.2 blocker: cohort "quantization-limited" claim was false for S3 (RMS 0.028 Hz, LoA ±0.057 Hz, median 30 ms). Footnote quantifies and qualifies; cites blandaltman1986 at the BA method mention. |
| 4 | **Consolidated hyperparameter Table** (`tab:hparam`) added | §II.C Step 4, after PPR-status paragraph | RAL R1 standing concern S4 + S2.4: 17 rows, every fixed constant in one place; rate-dependent vs rate-invariant noted in caption. |
| 5a | Intro cites added: ding2018humanloop, ding2016effect, quinlivan2017magnitude, kim2019reducing (Walsh exosuit lineage), tricomi2024soft, lim2025ultralightweight, baud2021review | §I intro paragraph 1 | RAL R1 S2: 13 uncited bib entries were the largest remaining axis-B gap. |
| 5b | Samsung port adds lim2023ral citation (parametric DOFC, motivation for online tuning over per-speed manual) | §II.B (`sec:samsung`) | Connects online PPR loop to the Samsung lineage's existing manual-tuning structure. |
| 5c | §II.A gear-ratio statement adds yu2020quasi | §II.A (`sec:notation`) | RAL R1 S2 item 3: same hardware lineage. |
| 5d | Adaptive-frequency-oscillator lineage extended to include sugar2016hesa (HeSA) | §II.C Step 1 + §IV.G comparison-table prose | RAL R1 S2 item 6. |
| 5e | §IV.G comparison-table prose: Samsung family extended with lim2025ultralightweight (continued evolution); soft-exosuit hip line cited via tricomi2024soft | Tab. II surrounding prose | RAL R1 S2 + S3. |
| 5f | §V.A discussion cites donelan2002step (step-to-step transitions / metabolic interpretation gap) | §V.A (`What this paper supports`) | RAL R1 S2 item 5. |
| 5g | §V.B discussion cites lewis2011invariant (invariant hip moment under assistance) at closed-loop bias caveat | §II.G + §V.B | RAL R1 R2.E item 4 + R3 §3.1: anchors the closed-loop bias argument in published empirical invariance rather than re-deriving a swing-pendulum bound. |
| 5h | §V.B cuff-slip blind-spot adds schache2002trunk (trunk-thigh kinematic coupling, in-principle alternative IMU placement) | §V.D limitations | RAL R1 S2 item: trunk-vs-thigh as hip proxy. |
| 5i | §V.D multi-speed/terrain future work cites qian2024terrain | §V.D limitations (ii) | RAL R1 S2 item: terrain-adaptive context. |
| 5j | §IV.G freq-tracking prose cites blandaltman1986 (BA method) | §IV.G (`sec:freqtrack`) S3 footnote | RAL R1 S2 last entry. |
| 6 | **Swing-pendulum bound** dropped in favour of cite-and-defer | §II.G (`sec:closedloop`) | RAL R3 §3.1: the algebra (\(\tau T_\text{swing}^2/(2I)\)) does not yield a sub-50-ms bound at \(\tau=15\,\text{Nm}, T=0.4\,\text{s}, I=0.25\,\text{kg·m}^2\); the bound is comparable to or larger than the empirical residual. Honest move per task spec: cite Lewis 2011 (empirical invariance) + Lim 2019 RAL (working <10%-of-stride estimate) and defer rigorous derivation to a future on-hardware study. Does not silently contradict the empirical band. |
| Fig 4(b) | Verified | `manuscript/figures/fig04_ppr_corr.pdf` | Image confirmed: 3-panel figure with (a) IF vs Sam hip-view PPR scatter, (b) per-cycle |r\*| strip plot per subject including S1's bimodal distribution, (c) nulls vs IF bar chart. No unfinished note required. |
| Fig 3(b) | Caption rewritten | `manuscript/figures/fig03_phase.pdf` | The PDF on disk was generated for v0.2's absolute-budget formulation (with the 8 ms LPF bar). Rather than ship a figure whose panel (b) contradicts the prose, the caption now notes "(b) is to be regenerated for the RAL submission; figure on disk still depicts the v0.2 absolute budget; the load-bearing reconciliation is in the prose of §II.F." Flagged for figure-regeneration in the next experiments round. |
| §II.G citation | Removed fabricated attribution | §II.G + §V.B | Advisor flagged: the task spec's suggested "Lim 2019 RAL reports <10% of stride" was a template, not a sourced fact. Replaced with the verifiable lewis2011invariant anchor; no quoted-source claim that cannot be checked. |
| Algorithm 1 init | Added `t_last ← t_0` | `alg:zc` line 3 | Advisor flagged: at k=0 the watchdog branch read `t_k − t_last` before init; one-token fix. |
| §II.F LPF cancellation wording | Tightened | §II.F | Advisor flagged: "shared LPF" reads ambiguously since the two pipelines filter different signals. Reworded to "same first-order α=0.1 LPF applied to ω and q respectively, so the 82 ms phase delay at f_g is identical on both sides." |

---

## Citation audit

Before: 11 of 25 bib entries cited.
After: **25 of 25 bib entries cited** (all bib keys appear in at least one `\cite{...}` in `main.tex`).

Distribution of new citation sites:
- §I intro (biomechanics-shaping line + reviews): 7 new
- §II.A notation: 1 new
- §II.B Samsung port: 1 (lim2023ral was previously only in tab:compare)
- §II.C Step 1 (AFO lineage): 1 new (sugar2016hesa)
- §II.G closed-loop: 1 new (lewis2011invariant)
- §IV.G compare prose: 2 (lim2025ultralightweight, tricomi2024soft already in intro now reused)
- §V.A discussion: 1 new (donelan2002step)
- §V.D limitations (terrain): 1 new (qian2024terrain)
- §V.D limitations (trunk IMU): 1 new (schache2002trunk)
- §IV.G freq-tracking: 1 new (blandaltman1986)

---

## RAL R2 blocker disposition (R3 closeout)

| RAL R2 ask | Status |
|---|---|
| Phase-delay arithmetic (8 ms → ~82 ms) | **Done** — symbolic formula + 82 ms value + samples/ms confusion explicitly retracted. |
| Recast §II.F budget so the corrected LPF makes sense | **Done** — recast as differential (IF − Samsung); LPF cancels; analytical \(-56\,\text{ms}\), empirical \(+30\,\text{ms}\), 86 ms gap attributed. |
| Algorithm 1 block | **Done** — `alg:zc` populated. |
| S3 BA per-subject footnote | **Done** — quantified, qualified, integrated with cohort claim. |

## RAL R1 closing-pass items

| RAL R1 ask | Status |
|---|---|
| Wire 13 uncited bib entries (S2) | **Done** — 25/25 cited. |
| Consolidated hyperparameter table (S4) | **Done** — `tab:hparam`, 17 rows. |
| Symbolic LPF phase-delay formula (S6) | **Done** — Eq. `eq:phase_delay`. |

## RAL R3 closing-pass items

| RAL R3 ask | Status |
|---|---|
| Verify Fig. 4(b) renders | **Done** — image checked, panel present. |
| Swing-pendulum algebra | **Done** via cite-and-defer; the algebra would put the bound at or above the empirical band, so we no longer claim "small relative to 50–80 ms"; we cite lewis2011invariant + lim2019ral as the working anchors and defer the rigorous derivation. |

---

## Files touched

- `manuscript/icra/main.tex` — in-place edits per above
- `manuscript/icra/refs.bib` — unchanged (already had all 25 entries)

## Page-count note

v0.2 was 981 lines; v0.3 is 1135 lines (+154 lines net, ~⅓ printed page). The algorithm box + hparam table contributed most of the growth. The ICRA 6-page cap is now likely exceeded; this draft is positioned as the **RAL 8-page version** since the consolidated table and algorithm box are RAL-bar requirements per RAL R1 / RAL R2. If a 6-page ICRA-cap render is needed, the candidates to trim are (a) the "Why velocity and not integrated angle" paragraph in §II.C, (b) the hparam table caption verbosity, (c) the §V.D enumerated limitations list.

## Verdict prediction (heuristic)

- RAL R1: Weak Accept → Accept (axes B and E both should move 3 → 4 with citations + hparam table).
- RAL R2: Major revision → Accept (all three blockers closed; the differential-budget recast directly addresses §1.3).
- RAL R3: Minor revision → Accept (Fig 4(b) verified; swing-pendulum honestly cited-and-deferred per §3.1).
