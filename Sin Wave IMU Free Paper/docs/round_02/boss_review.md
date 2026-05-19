# Boss "Reviewer" — Round 2 Critique (date: 2026-05-17)

## My instinct (pre-rubric)

我看到 v0.2，第一反应还是同一句——**工作量看起来仍然是 ICRA short paper 的
体量**，N=5、single speed、offline replay 全部没变, S1 还是那个 hip-view
PPR=0.64 的 marginal 案例, S5 lock time 37.35 s 还在表里挂着. 凡是我上一轮
能拍桌子的地方, 实质数据都还在. 但——这是我个人的"顶刊工作量"棒子, 不是
reviewer 棒子. 师兄的规则线我自己也写在 rubric 里: *signed off when
defended, not when complied with.* 我现在要做的是把这条线认真执行, 不能
用我个人的 escalation 习惯绕过它. 下面按 R1 的 6 条 legitimate gate 逐项
对照 manuscript, 再看 5 条 pet demand 是否被 on-the-record defended.

## Legitimate concerns — R1 item-by-item verification against v0.2

**R1 #1 — Hero figure 标 r*/Δt*.**
Fig. 1 caption (manuscript Results §IV opening, the `\begin{figure*}` block):
> "(a) S4 IMU-free (red, dashed) and Samsung-port (blue, solid) torque traces
> over $\SI{12}{s}$: $r^* = 0.99$, $\Delta t^* = \SI{10}{ms}$, hip-view
> $\mathrm{PPR}=0.98$."

数字直接在 caption 里, S4 best case, panel (b) 是 S2 sign-flip with
$\mathrm{PPR}^{\mathrm{motor}}_{\mathrm{IF}}=0.97$ + $r_0=-0.99\to r^*=+0.97$,
panel (c) 是 per-subject hip-view PPR with S1 callout. 三个 panel 就是我上轮
要求的 (representative trace + sign-invariance demo + per-subject scatter).
**Addressed.** Reviewer 90 秒 first impression 上能直接读到 "r*=0.99,
shape match, sign-flip recovered". Pass.

**R1 #2 — Measurement chain (commanded torque, not load cell) 必须明说.**
§III.B Metrics:
> "Both $\tau^{\mathrm{IF}}$ and $\tau^{\mathrm{Sam}}$ are **commanded torques**
> synthesized offline; no load-cell measurement of delivered torque enters PPR,
> so the hip-view PPR uses an independent power but not an independent torque."

PPR motor-view 在 §III.B 也明说"circular by construction (the same $\omega$
drives the phase estimator and enters the PPR); we report it only as an
internal-consistency self-check." Abstract (line 49–56) 把 hip-view 设为
rubric-relevant headline ($\mathrm{PPR}^{\mathrm{hip}} = 0.91$ vs $0.98$),
把 motor-view ($0.93$ vs $0.77$) 显式标记为 "internal-consistency check on
the proposed phase-lock loop and is circular by construction." 这正是我上轮要的
transparency — 不是把它放进 Limitation 而是放在 abstract 和 Metrics §III.B
里直接说. **Addressed.** Pass.

**R1 #3 — Scope honesty in abstract + intro 第一列可见.**
Abstract 末尾:
> "We explicitly do not claim metabolic benefit, multi-speed generalization,
> perturbation robustness, hardware equivalence to Samsung, or transfer to
> clinical / impaired-gait populations."

§I 第一段 (line 89–92) 加了 offline-replay caveat:
> "the head-to-head is an offline replay of both algorithms on a shared
> motor-velocity stream recorded under a third (DNN) controller, so all
> claims below pertain to algorithmic phase recovery, not closed-loop
> hardware metabolic outcomes."

§I.A "Scope of claims" (line 110+) 把 Claimed (C1–C3) 和 Not claimed 分两段
直接列出来. 第一列 visible. 这是我上轮明确点名的 — "intro 必须有一句话明确
this is an offline cross-validation against a Python port, not a hardware
head-to-head." 那句话在 §I 第一段最后, **exactly** 这个内容. **Addressed.** Pass.

**R1 #4 — N=5 per-subject scatter, surface "4/5 success / 1/5 marginal".**
Abstract line 69–70:
> "The cohort splits $4/5$ success / $1/5$ marginal (S1, hip-view
> $\mathrm{PPR}=0.64$, harmonic-lock susceptibility documented in
> §\ref{sec:s1})."

Lock-time 也是 self-disclosed: "$3/5$ subjects lock within $\SI{5}{s}$ and
$4/5$ within $\SI{11}{s}$; one subject (S5) takes $\SI{37.35}{s}$ because the
amplitude floor gates output during a slow initial buildup, not because the
estimator itself fails to lock." 这正是 R1 要求的 "self-disclose, 不要让
reviewer 自己从 table 算". Table II 给完整 per-subject 数据,
Fig. 4(a) 是 per-subject hip-view PPR scatter, Fig. 4(b) 是 per-cycle
$|r^*|$ violin/strip 暴露 S1 bimodal distribution. **Addressed.** Pass.

**R1 #5 — Comparison table 加 "Failure mode under sensor anomaly" 列.**
Table III (§IV.J Comparison to prior sensor-minimal controllers):
> | & Sensors & Phase mech. & Auto-tune & **Sign-flip failure mode** |
> | Samsung DOFC & 2 thigh IMU & sin q delay & none & **antiphase output** |
> | Param. DOFC & 2 thigh IMU & sin q delay & speed-specific & **antiphase output** |
> | EGC & 2 thigh IMU & energy gate & none & **gate fails closed** |
> | OAIC-GC & joint enc. & impedance & none & **sign-invariant** |
> | **This work** & motor enc. & motor-vel ZC + osc. & **PPR phase** & **sign-invariant** |

"Sign-flip failure mode" 是第 5 列, exactly the axis I asked for. S2 sign-
invariance result 直接 plug 到这一列, 把 Table III 的 contribution claim
立住. **Addressed.** Pass.

**R1 #6 — Ablation: PPR-off, hysteresis-off, fixed-φ.**
§IV.G Hyperparameter sensitivity and ablation, Table IV:
> | Arm & PPR^hip & vs. baseline |
> | BASELINE & 0.91 & --- |
> | PPR-OFF (fix φ_off = 0.4·T_g) & 0.42 & −0.49 |
> | HYST-OFF (fix h = 300 rpm) & 0.93 & +0.02 |
> | BOTH-OFF & 0.07 & −0.84 |

而且 manuscript 给了诚实的解释: HYST-off 不太掉是因为 "the recording does
not stress-test the low-SNR regime where hysteresis would bite" — 这是
honest scoping 而不是 over-claiming. PPR-off 从 0.91 → 0.42, both-off 0.07
直接证明 "PPR auto-tuner is the load-bearing component on this data" — 这是
exactly the controller-paper ablation I demanded. **Addressed.** Pass.

**Summary of legitimate-gate verification:**
R1 #1 (hero), #2 (measurement chain), #3 (scope), #4 (4/5), #5 (failure
mode column), #6 (ablation) — 6 / 6 addressed in v0.2. No legitimate gate
is left dangling.

## Pet demands — on-the-record defense check

师兄规则: *"和 reviewer 一致的地方要听，不一致的地方不要听 — 但 defender
必须 on-the-record 应答, 不能 silent ignore."* §V.D "Limitations and future
work" (the section the task brief refers to as "§V-E"; my rubric reads the
substance, not the label) 把 B1–B5 全部 enumerate 出来:

**B1 — EMG.** §V.D (iv):
> "EMG / metabolic outcomes: future work; the controller is not designed to
> claim metabolic benefit."

加上 §I.A Not claimed 第一项 "metabolic / EMG outcomes". Defender 没有补
EMG, 但 explicitly 在 manuscript 内承认了 EMG 不在 claim list — rule-above
defense 成立. **On the record. Defended.**

**B2 — Perturbation / push test.** §V.D (iii):
> "Perturbation / push / stumble recovery: future work; not in dataset."

加上 §I.A "robustness to perturbations, ramps, stairs" 在 Not claimed.
Defender 没有补 perturbation 数据 — defense 是 "claim list doesn't include
robustness, dataset doesn't contain perturbation, adding rushed N=1–2 opens
new attack surface". 在 manuscript 里 visible. **On the record. Defended.**

**B3 — N>5.** §V.D (v):
> "$N>5$, multi-day: future work."

加上 abstract 把 N=5 self-disclosed 为 4/5 + 1/5 marginal, Table II 完整
per-subject, statistics §III.C 明说 "exact paired Wilcoxon... all $5!=120$
permutations enumerable at $N=5$" — 这是 N=5-appropriate 统计而不是 hide-
behind-mean. Defender 的论点是 "no reviewer asked for more subjects, per-
subject scatter fully reported" — exactly the rule-above defense. **On the
record. Defended.**

**B4 — Multi-speed.** §V.D (ii):
> "Multi-speed generalization (0.8 / 1.5 / 1.8 m/s): future work; the dataset
> contains only $\SI{1.25}{m/s}$."

加上 §I.A Not claimed 显式包括 "speeds other than 1.25 m/s". Defender 在
manuscript 里 explicitly 说明 dataset 限制. **On the record. Defended.**

**B5 — CPET / metabolic-as-validation.** §V.D (vi):
> "BxB metabolic-as-validation: not applicable; those trials were collected
> under a different controller and cannot make claims about IMU-free's
> metabolic performance."

这是 category-error defense 在 manuscript 里直接 surface 出来. Defender 没有
绕过这一点, 而是 on-the-record 说"用 DNN-trial 的代谢去 validate IMU-Free
是 category error". 这是我自己 rubric 里写的 expected defender response —
defender 完全照着 rule-above 应答. **On the record. Defended.**

**Pet demand defense summary:** B1 EMG, B2 perturbation, B3 N>5, B4
multi-speed, B5 CPET — 5 / 5 acknowledged in §V.D Limitations + Not claimed
list. 没有一条被 silent ignore. Defender showed up.

(注: 任务 brief 写 "§V-E", manuscript label 是 §V.D — 这是 numbering 而非
substance. 我读 substance, 不挂这种 label drift.)

## Pressure-mode (not gating)

我的"顶刊工作量不够"言论这一轮还是适用 — N=5 / single speed / offline
replay 仍然只能撑 ICRA short paper. 如果 4 个真 reviewer 里有任何一个独立
raise N too small / no multi-speed / no perturbation, 我会原地 join the
chorus. 但 R1 reviewer 一致没说 — 我 rubric 里写得很清楚: *"my pet demands
lose to the unanimous silence of three real reviewers."* 这条言论我留在
record 上, 让 defender 知道我说过, 不让 defender 行动. **Not actionable.
Not gating.**

## Acceptance condition for this round

我 R1 写: *"我签字当: (a) Legitimate items #1–#6 在 manuscript 里 addressed
(...); (b) 我的 pet demands (EMG / perturbation / N / multi-speed / metabolic)
必须被 on-the-record defended, 不能 silent ignore — 师兄的规则是 'defended,
not complied'. 满足这两条我就放行."*

**(a) Legitimate items: 6/6 addressed (verified item-by-item above against v0.2
manuscript text — hero figure annotated r*/Δt*; measurement chain spelled out as
commanded-torque in abstract and §III.B; scope honesty surface to abstract +
§I.A + §I first paragraph offline-replay caveat; 4/5 split self-disclosed in
abstract; Table III has Sign-flip failure mode column; §IV.G has the four-arm
ablation table).**

**(b) Pet demands: 5/5 on-the-record defended in §V.D Limitations + §I.A Not
claimed (B1 EMG, B2 perturbation, B3 N>5, B4 multi-speed, B5 CPET-as-
validation). Defender did not silent-ignore any of them.**

Both conditions met. **Per my own rubric: I sign off when defended, not when
complied with — this is the explicit boundary the lab has set on me.**

### Verdict: **Accept** (within my bounded authority).

工作量言论保留在 record 上, 不 gate. 任何后续 reviewer 提出与我 pet demand
重合的实质 concern, 那时我会重新 escalate; 在这之前, defender 已经按规则
defended, 我没有依据继续拦.

---

*One-line confirmation:* **All six R1 legitimate gates verified addressed in
v0.2 + all five pet demands on-the-record defended in §V.D — Accept.**
