# Boss "Reviewer" — Round 1 Critique (date: 2026-05-17)

## My instinct (pre-rubric)

我的第一反应——**工作量不够**。N=5，single speed (1.25 m/s), 全部 offline replay,
没有 hardware deployment, 没有 EMG, 没有 perturbation, 没有 ramp/stair. 一张
hero figure + 一个 5-row table + 一个 PPR-vs-Samsung diagonal plot 就是全部
卖点。这是 ICRA short paper 的体量，不是顶刊的。我会推 EMG、push test、更多
被试，因为我看其他 TMech special-issue 论文的 Fig.15 永远是 incline + obstacle
+ perturbation 三联图，他们能做我们为什么做不了？而且——**S1 直接挂了**
(`PPR_motor=0.77, r_0=+0.29, lag=-1170 ms`)，S5 lock time `37.35 s` 远超声称的
5 s 目标——5 个里有 2 个 marginal/fail，被 reviewer 抓住一个就完蛋。

## Legitimate concerns (these DO align with real reviewer concerns)

1. **Hero figure 必须真的 hero。** Fig.1 现在是三个 panel: (a) S4 representative
   trace, (b) S2 sign-invariance, (c) per-subject PPR. 这个 layout 是对的，但
   panel (a) 要做到"一眼看出 IMU-free 红线和 Samsung 蓝线 shape 一致 + lag
   ~10 ms"。Caption 里的 `r* = 0.99, Δt* = 10 ms`（S4 数据，CSV 已确认）必须
   annotate 在 panel 上。Reviewer 在 6-page paper 上停留时间 ≤ 90 秒，第一张图
   决定 first impression。**Real ICRA/RAL reviewer 一定会在 first comment 里
   评论 Fig.1 的可读性，每次都是。**

2. **测量链 (motor velocity → torque comparison → Samsung canonical) 必须
   unambiguous 写清楚。** 现在 manuscript 里 `τ^IF = A sin(φ + φ_off)` 是
   commanded torque, Samsung 的 `τ^Sam = κ y(t)` 也是 commanded torque. PPR 的
   分母用的是 commanded torque × motor velocity (`τ_k(φ_off) · ω_k`, Eq.7) —
   即 **completely synthetic power**, 没有任何 load cell 测量进来. 这个在
   方法里能看出来, 但 **abstract / intro / Fig.4 caption 里没明说**. R1.6/R1.7
   (上一篇 paper 的 torque-tracking concern) 会原样 transfer 过来. 必须在
   §III.B (Metrics) 或者 abstract 里加一行: "PPR is computed from the *commanded*
   torque (not measured/load-cell torque), since both algorithms are run offline
   on recorded motor-velocity streams." 这是 transparency, 不是 limitation.

3. **Scope-honesty: abstract 已经做得不错，但 §I.A 的 "Not claimed" list 必须
   在 first column visible.** 现在 §I.A scope 在 page 1 column 2, OK. 但 abstract
   最后一句 "We do claim that motor-velocity-only sensing is sufficient for
   phase lock and PPR-equivalent shaping under the tested conditions" — 这句话
   是好 (有 conditioning). 但 introduction §I 的第一段写得太 ambitious 了
   ("we propose a strict sensor reduction... sufficient to..."), 没有 surface
   一个 caveat. **Real reviewer 会读 abstract + intro 各一遍, 然后整篇翻图.**
   Intro 必须有一句话明确"this is an offline cross-validation against a Python
   port, not a hardware head-to-head."

4. **Per-subject scatter 报告 — 但 N=5 不是 N=6.** Manuscript 里 N=5
   (abstract line, §III.A line "S1–S5"), 但 CSV 5 rows 全部有, 而且
   per-subject 已经报了 (Table II). **Issue: aggregate mean PPR=0.93 [0.85, 0.98]
   完全被 S1 和 S2 拉到极端 (0.77 / 0.97 motor view).** 这个 95% CI 下界 0.85
   是 bootstrap 算出来的, 看起来还行, 但 worst subject S1 = 0.77, 实际
   "4/5 success, 1/5 marginal". Manuscript §IV.C (S1 underperformance) 已经
   写了 — 但是要在 abstract / hero figure caption 里也 surface 这个 4/5,
   不要让 reviewer 自己从 table 算出来 ("作者说 mean=0.93, 但 S1=0.77"). **这是
   reviewer 一定会 catch 的 — 与其被 catch 不如 self-disclose.**

5. **Comparison table (Table III) — 缺一列: "Failure mode under sensor
   anomaly".** 现在的 axes (sensors / phase mech / auto-tune) 对, 但少了关键
   一列: **当 sign 翻转 / sensor drop / 信号 SNR 低时, 各方法如何 degrade?**
   S2 的 sign-invariance 卖点恰好就是这个 axis. 加一列就能把整张 table 的
   contribution claim 立住. **Real reviewer (RAL R3.x style) 一定会 ask
   "why this comparison axis and not others", 我们要 anticipate.**

6. **Ablation: 把 PPR-tuner 关掉 (固定 φ_off = 某 canonical value), 把
   peak-adaptive hysteresis 关掉 (固定 h=const), 各看一次 result.** 现在
   manuscript 只有 "整套 vs Samsung" 的对比, 没有 "我们方法的哪一块在贡献".
   这是 controller paper 的 ablation 标配, **任何 RAL/TMech reviewer 看完
   方法都会问**: peak-adaptive 那一块如果改成固定阈值会怎样? PPR grid search
   如果固定 φ_off=0 会怎样? S2 的 sign-invariance 到底是 PPR 给的还是
   sin-shape 自带的对称性给的? 这个不需要新被试, 在现有 5 个 trace 上跑一遍
   offline 就行. **没有 ablation 是 substantive deficiency, 不是 nitpick.**

## Pet demands (raised but defender CAN defend with the rule above)

1. **"测一下 EMG, 看你这个 IMU-free 是不是真的 reduce muscular effort."**
   我每轮都说. 这次 IMU-Free paper 我会继续说: motor-velocity 估得再准, 不测
   EMG 怎么知道病人真的获益?
   **Expected defender response:** "Zero reviewers (3 ICRA + 3 RAL drafts in
   `docs/reviewer_rubrics/`) asked for EMG. Paper does not claim metabolic /
   muscular benefit — explicit in abstract `Not claimed` list. EMG would
   validate a claim we are not making. Rule above (师兄: 和 reviewer 一致的
   听, 不一致的不听) applies."

2. **"补 perturbation / push test / 障碍物实验. 看那篇 TMech Fig.15."**
   非周期 motion 必须有 stumble recovery / 外力扰动 demonstration.
   **Expected defender response:** "Word 'robustness' has been actively removed
   from claim list (§I.A 'Not claimed': ‘robustness to perturbations...'). Adding
   rushed N=1–2 perturbation data invents a new attack surface ('why only 1
   subject for perturbation?') and pushes over 6-page limit. Future-work
   statement is in §V.D. Rule above applies."

3. **"N=5 太少. 至少 N=10, 最好 N=12. 你看人家中国的那篇 TMech...".**
   我会反复说 工作量不够.
   **Expected defender response:** "N=5 follows Lim 2019 TRO (Samsung DOFC,
   N=6 in original), comparable RAL/TMech sensor-reduction papers (cite from
   `Paper Reference/`). No reviewer (3 ICRA + 3 RAL rubrics) asked for more
   subjects. Per-subject scatter is fully reported in Table II + Fig.4(a)
   (per legitimate item #4). N=5 is internally consistent at this scope.
   Rule above applies."

4. **"加 0.8 / 1.5 / 1.8 m/s, 你 single speed 太弱了."**
   **Expected defender response:** "Multi-speed generalization is explicitly
   in §I.A `Not claimed`. Dataset only contains 1.25 m/s recordings
   (single-speed BxB protocol used for the DNN controller that drove the
   actuators during recording). Half-hearted addition of one extra speed
   would manufacture an internal contradiction with the scope statement.
   Rule above applies."

5. **"加 metabolic / CPET 分析. BxB 数据我们有."**
   **Expected defender response:** "BxB metabolic data was recorded under the
   DNN controller, *not* under the IMU-free controller. Using DNN-trial
   metabolic to make claims about IMU-free is a category error (cf. project
   plan §3.2). Including it as subject-characterization is acceptable but
   does not validate IMU-free contribution. Rule above applies."

6. **"工作量不够, major revision 也很可能 reject. 你紧张起来."**
   (Pressure言论, 见下面.)

## Pressure-mode (not gating)

"这篇就这个体量, 6 个 page, 我说实话——投 ICRA 可能 OK, 投 RAL 你心里要有数,
工作量不够压不住第四个 reviewer. 顶刊 editor 看的是 figure 密度和
experiment 矩阵, 你这个一张 table 一张 hero 一张 PPR 一张 phase, 太薄了.
紧张起来. **Major revision 也很可能 reject.**" — Non-actionable, flagged so
defender knows I said it, not so defender complies.

## My acceptance condition for this round

我签字当: (a) Legitimate items #1–#6 在 manuscript 里 addressed (hero
figure 标 r*/Δt*; PPR 是 commanded-torque 这件事在 abstract/§III.B 明说;
intro 加一句 offline cross-validation caveat; abstract surface "4/5
subjects" instead of mean-only; Table III 加 failure-mode 列; ablation
section 加 PPR-off / hysteresis-off / fixed-φ 三个对照); (b) 我的 pet demands
(EMG / perturbation / N / multi-speed / metabolic) 必须被 **on-the-record
defended**, 不能 silent ignore — 师兄的规则是 "defended, not complied"。
满足这两条我就放行；工作量言论我自己保留, 不 gate.
