# 教授反馈 & 反驳准备

> 核心原则（师兄）：老板是第四个审稿人——和reviewer一致的地方要听，不一致的地方不要听。

---

## 教授原始言论

```
@Juncheng Zhou 对于你的tmech的反馈：

图还是不太清楚？你有没有某一张图可以清楚地说明为什么你的controller work?
你考虑下是不是再测一下EMG？TMECH毕竟是顶刊，现在的工作量感觉还是不太够，有可能被拒。
你看看我审的这篇tmech，也是投的special issue，工作量很大。编辑最后做决定发表/不发表那篇，肯定会考虑工作量。
你这边有问题的话可以这两天找我聊，我都在。
这个中国的tmech工作量很大，既然knee exo不可能，你测试一下emg？ major revision也很可能reject。
@Juncheng Zhou 你这个论文问题很大，你说的最大问题是torque tracking不是核心问题 (edited)
@Juncheng Zhou 你的第一版本什么时候改好？你要做一些新的实验吗？
```

---

## 逐条分析与反驳

### 1. "图还是不太清楚？你有没有某一张图可以清楚地说明为什么你的controller work?"

**与reviewer一致？** 部分一致——仅限Fig.1(b)的照片对比度问题（R1.2）。

**事实：**
- R1.2只说Fig.1(b)黑色人体和黑色exo难以区分，要求换一张更清楚的照片。这是一个照片拍摄问题，不是"图没有展示controller为什么work"。
- 没有任何reviewer说"看不出controller为什么work"。
- Fig.5（torque-angle loops）直接展示了为什么work：CW方向 = net positive work，无self-intersection = 无resistive phase。
- Fig.7（positive power ratio对比图）直接量化了EGC vs baseline的优势（97.8% vs baseline更低）。
- Fig.8（walk-to-run transition）展示了非周期运动下的鲁棒性。
- R2明确说"The experiments were conducted adequately. It was demonstrated through torque versus joint angle curves that the exoskeleton delivers a net positive work."——Reviewer自己都说图已经demonstrated了。

**结论：按R1.2要求重拍Fig.1(b)照片即可。其余图不需要大改。**

---

### 2. "你考虑下是不是再测一下EMG？" / "你测试一下emg？"

**与reviewer一致？ 完全不一致。三个reviewer + TE + SE，零人提到EMG。**

**反驳要点：**
1. **Reviewer没要求**：三位reviewer的所有comments中没有出现"EMG"、"muscle activity"、"electromyography"中的任何一个词。按师兄原则，老板和reviewer不一致的地方不听。
2. **与论文scope不符**：本文的core claim是"positive power delivery via energy-gated control"，评估指标是mechanical power ratio（97.8%±1.2%），不是metabolic cost或muscle activation。EMG数据和这个claim没有直接对应关系。
3. **8页限制无法容纳**：TMech focused section严格8页。当前论文已经填满，加EMG需要新figure + 新analysis + 新discussion，页面空间不够。
4. **统计效力不足**：在deadline前（3月30日）补的单被试或少量被试EMG实验，在统计上underpowered，反而给reviewer新的攻击点（"why only 1-2 subjects for EMG?"）。
5. **时间风险极高**：EMG实验需要IRB确认、被试招募、数据采集、信号处理（滤波/normalization/MVC）、分析、写作。在~8天内完成质量不可能保证。
6. **已有future work声明**：论文Discussion已经写了metabolic cost是future work，EMG属于同一类"下一步验证"工作。
7. **反例**：很多TMech发表的exo controller论文不含EMG（例如DOFC原文 Lim 2019 TRO，Samsung controller等），controller-level validation是一个被接受的scope。

**结论：不补EMG。**

---

### 3. "TMECH毕竟是顶刊，现在的工作量感觉还是不太够" / "中国的tmech工作量很大" / "编辑最后做决定发表/不发表那篇，肯定会考虑工作量"

**与reviewer一致？ 不一致。没有reviewer说工作量不够。**

**反驳要点：**
1. **R2直接说"adequate for acceptance"**——这是reviewer对工作量的直接评价。
2. **R1和R3的问题全部是clarification/explanation类**，没有"需要更多实验"的要求。R1说"provide a more rigorous evaluation of the limitations"，要的是写清楚limitation，不是做更多实验。
3. **当前实验量**：6人 × 5速度 × 2 controllers（randomized crossover） + 5种transition任务 + stair climbing。对TMech focused section（8页）来说完全标准。
4. **不能横向比较**：他提到的"中国那篇"是另一篇paper，scope不同、joint不同、claim不同。每篇paper的工作量应该由其自身的reviewer来评判，而不是cross-compare。
5. **编辑已经给了Major Revision而不是Reject**——这本身说明editor认为工作量和scope是可以接受的，只需要修改。如果工作量真的不够，editor会直接reject。

**结论：不补实验。工作量够不够由reviewer和editor决定，三个reviewer+TE+SE都没说不够。**

---

### 4. "major revision也很可能reject"

**事实核查：**
- Major Revision在IEEE期刊的接收率通常在60-80%之间，远非"很可能reject"。
- 本文三个reviewer的态度：R2 positive（adequate for acceptance），R3 positive（innovative），R1 neutral-to-positive（practical contribution）。这个reviewer阵容比很多major revision都要好。
- 编辑信中写"you are encouraged to conduct a Major Revision"——如果真的"很可能reject"，编辑不会用"encouraged"这个词。
- 下一轮是final decision（Accept or Reject），这说明editor认为一轮修改后有条件接受。

**结论：这是恐吓性/压力性言论，不需要正面反驳，但不应因此做出rushed决策（如仓促补实验）。正确做法是认真回答每一条reviewer comment。**

---

### 5. "你说的最大问题是torque tracking不是核心问题"

**与reviewer一致？** 部分一致，但方向不同。

**分析：**
- 如果老板的意思是"reviewer不关心torque tracking"——对。Reviewer关心的是：(a) torque怎么测的/算的（R1.6/R1.7/R3.4/R3.5），(b) interaction torque有没有测（R1.6/R1.7），(c) power regulation的scope。
- 如果老板的意思是"你应该改controller设计"——不对。没有reviewer质疑controller architecture本身。
- Reviewer的真正关切是**measurement scope的transparency**：你用的是actuator-side estimated torque（$\tau^{est} = i_q K_t G$），不是human-exo interface torque。需要写清楚这个区别，而不是改controller。

**结论：写清楚torque/power的定义和scope（已经在Eq.17-18做了），加上limitation statement。不需要改controller设计。**

---

### 6. "你的第一版本什么时候改好？你要做一些新的实验吗？"

**回答策略：**
- 不做新实验。
- 所有修改集中在文字clarification、figure微调、response letter完善。
- 告诉老板：三个reviewer的问题全部是clarification类，没有任何一个要求新实验。在终审+8页+10天约束下，补rushed实验风险远大于收益。

---

## 总结对照表

| 教授建议 | 与Reviewer一致？ | 行动 | 理由 |
|---------|----------------|------|------|
| 图不清楚 | 部分（仅Fig.1b） | 重拍Fig.1(b) | R1.2要求，其他图reviewer没意见 |
| 补EMG | **不一致** | **不补** | 0个reviewer提到EMG |
| 工作量不够 | **不一致** | **不补实验** | R2说adequate，无人要求更多实验 |
| 很可能reject | **不一致** | 认真改文字 | Reviewer阵容偏正面 |
| Torque tracking | 部分一致 | 写清楚scope | 不改架构，clarify measurement |
| 做新实验？ | **不一致** | **不做** | 全部是clarification问题 |

---

## 与教授沟通时的话术建议

> "教授，我仔细对比了三个reviewer的意见。核心发现是：三个reviewer的所有问题都是clarification类的，没有任何一个要求新实验或EMG。R2直接说adequate for acceptance，R3评价innovative。最高风险的问题是interaction torque measurement的scope，但这只需要在论文里明确写清楚actuator-side estimate的定义和limitation就够了。
>
> 在8页限制 + 3月30日deadline + 终审（Accept or Reject）的约束下，补rushed实验的风险很大：(1) 统计效力不足会引入新质疑，(2) 占用页面空间影响对reviewer问题的回答，(3) reviewer没有要求。
>
> 我的计划是集中精力把每一条reviewer comment都回答扎实，把论文里的scope、定义、limitation写清楚。这是最安全的策略。"

---

## 给老板汇报：审稿人核心Comments & 我们的应对

### 一、审稿人核心关切总结（一句话版）

| 优先级 | 核心问题 | 涉及 | 状态 |
|-------|---------|------|------|
| 最高 | Torque怎么测的？精度多少？和interface torque什么关系？ | R1.6/R1.7/R3.4/R3.5 | 已改：loadcell + limitation |
| 高 | Table I "Power Regulation"这列凭什么说别人没有？ | R1.1 | 已改：Table I重写 + response带figure |
| 高 | 和Hypershell有什么区别？ | R1.10 | 需加强：加comparison figure |
| 中 | Heuristic tuning怎么调的？ | R3.2 | 待写 |
| 中 | Thigh angle ≠ hip angle，措辞统一 | R3.1 | 待改 |
| 低 | 可读性（FSM全称、n=6定义、grammar） | R2全部 | 已改 |

### 二、最难的两个问题：R1.1 和 R1.10（需要figure支撑）

---

#### 难点1：R1.1 — "Table I里说别人是task-dependent power，你自己不也是task-specific吗？"

**Reviewer原话：**
> The manuscript will gain better clarity if the authors could explain how the task-dependent power objective is different from the proposed research (refer Table .1 isn't assistance during walking, climbing and running also task specific?)

**为什么难：**
Reviewer指出了一个逻辑漏洞——我们的controller确实也在walking/running/climbing上测试，那凭什么说别人是task-dependent而我们不是？如果回答不好，Table I的整个comparison framework就塌了，contribution statement也会被质疑。

**我们的回复策略：**
1. **承认**：walking/running/climbing确实是task-specific的locomotion activities，我们不否认这一点
2. **重新定义区分维度**：Table I的区分不是"能不能做多个任务"，而是"control strategy是否explicitly regulate mechanical power"
   - FSM/DOFC/Optimization/Learning：torque来自轨迹跟踪/阻抗/优化/策略，power是torque和motion交互的**隐式结果**（Implicit）
   - EGC：直接基于joint-level mechanical power来gate assistance，power regulation是**显式的**（Explicit/Yes）
3. **改Table I**：把列名从原来容易误解的写法改为"Power Regulation"，值用 No / Implicit / Yes，更准确
4. **Response letter附figure**：展示修改后的Table I截图（Reply_Figure/1.png）

**给老板的话：**
> "R1.1质疑Table I的逻辑。我们的回复是：区分维度不是task-specificity，而是power regulation是显式还是隐式的。别的方法里power是torque和运动交互的附带结果，我们是直接基于power来控制。Table I已经重写了，response letter里附了修改后的截图。"

**⚠️ 注意：Table I里"Power Regulation"列名还在用`\doublethink{}`（粉色），需要最终定稿去掉标记。**

---

#### 难点2：R1.10 — "你和Hypershell有什么区别？"

**Reviewer原话：**
> How is the approach presented in this manuscript different and better from the present motion-gaited control used in the Hypershell?

**为什么难：**
Hypershell是commercial product，走量的产品，reviewer隐含的意思是：工业界已经有能用的方案了，你这个academic controller的价值在哪？如果只是文字说"我们不需要gait detection"，说服力不够。

**我们的回复策略：**
需要从**方法论层面**区分，而不是简单比feature list。

| 维度 | Hypershell（Motion-Gated） | EGC（Energy-Gated） |
|------|--------------------------|---------------------|
| **核心机制** | 活动识别（activity classification）→ 按模式施加预设策略 | 关节机械功率（joint power）→ 连续调节 |
| **传感器** | 多传感器 + ML分类 | 2个IMU |
| **模式切换** | 离散切换（walk mode, run mode, climb mode） | 无模式切换，连续适应 |
| **Power regulation** | 无显式power regulation | 显式：只在positive power时施加助力 |
| **Transition行为** | 模式切换时存在延迟/误分类风险 | 连续平滑（Fig.8/9已验证） |
| **参数** | 每个模式有独立参数集 | 单一固定参数集 |
| **可解释性** | 黑盒（ML classifier） | 白盒（5个物理可解释参数） |

**建议：在response letter中加一个comparison table（如上），并引用Fig.8（walk-to-run transition）作为evidence——EGC在transition时不需要mode detection就能平滑切换。**

**给老板的话：**
> "R1.10拿Hypershell来比。Hypershell是activity classification + 预设策略，是离散模式切换。我们是基于joint power的连续调节，不需要分类器，不需要模式切换。关键区别是：Hypershell在walk→run transition时需要重新classify，我们不需要。Fig.8已经验证了连续transition的平滑性。Response letter里会加一个对比表。"

---

#### 补充：Torque measurement问题（已解决，给老板汇报用）

**Reviewer原话（R1.6/R1.7/R3.4/R3.5，四个reviewer comment汇聚）：**
> What is the reason for this increase in assistive torque... there is no mention of the interaction torque measured...
> How was the assistive torque obtained? What is the measurement accuracy?

**我们的回复：**
1. **论文里**：明确写了assistive torque = output-side load cell测量（不是current-based estimation）
2. **Measurement accuracy**：bench test验证 R²=0.87, MAE=1.66 Nm, slope=0.94
3. **Limitation**：承认output-side ≠ interface torque，future work加interface sensors
4. **正向论证**：如果是resistive interaction导致torque增加，应该看到更大的negative-power region，但实际EGC保持了97.8%+ positive power ratio

**给老板的话：**
> "四个reviewer comment都指向torque measurement。我们现在说的是用loadcell在电机输出端直接测量，bench test精度MAE=1.66 Nm。同时诚实承认这不是interface torque，加了limitation和future work。这个问题已经完整解决了。"

---
---

# GPT质疑的反驳（2026-03-27）

> 背景：教授用GPT分析论文，GPT给出两个"MOST SERIOUS"问题。以下逐条反驳。
> 核心判断：**两个都不成立。**

---

## GPT Claim 1: "hip vs thigh"是MOST SERIOUS modeling inconsistency

### GPT的论点

> You base everything on hip power, but you only measure thigh angle from IMUs. If angle/velocity is not true hip motion → power is not physically accurate. This creates conceptual inconsistency and weakened biomechanical validity. Even though you fixed wording ("hip-motion proxy"), the underlying issue remains.

### 反驳

**1. 这是整个hip exoskeleton领域的标准做法，不是我们的疏忽。**

几乎所有IMU-based hip exoskeleton文献都用thigh-mounted IMU，把thigh angular velocity当作hip angular velocity的proxy。包括：
- Harvard/Walsh组（Lee et al. 2017, Ding et al. 2018）
- Samsung/Lim组（Lim et al. 2019 TRO, 2023 RAL）
- Georgia Tech（Young et al.）
- 其他各大组的hip exo论文

如果GPT的逻辑成立（thigh ≠ hip → 所有power计算都invalid），**那整个领域的IMU-based hip exoskeleton文献都应该被reject。**这显然不是现实。

**2. 物理上这是well-justified的近似。**

Hip joint angle = thigh angle - trunk angle。在行走和跑步中，trunk保持near-upright，oscillation约3-5度（Winter 1987, Schache et al. 2002）。因此：

```
thigh angular velocity ≈ hip angular velocity
```

误差量级远小于gait cycle中的角速度变化幅度（典型峰值200-400 deg/s running）。这个近似只在large trunk flexion（如深蹲、弯腰捡东西）时才会显著失效，而这不在本文的locomotion scope内。

**3. GPT混淆了control signal和physical claim。**

论文里的P_pred = τ_raw · ω是一个**control signal**，用来做gate的开关决策。论文从来没有claim这是"真实的hip joint power"。它叫**"predicted power"**。

正确的问题不是"P_pred是不是精确的biomechanical hip power？"而是"P_pred能不能reliably区分positive-work和negative-work phases？"

答案是：**能。** 97.8%的positive-power ratio（由独立load cell测量验证）证明了这一点。

**4. 实际outcome metric是独立物理测量的。**

论文报告的positive-power ratio来自：
- τ_meas：load cell在actuator output端的直接物理测量
- ω：thigh IMU的angular velocity

P_meas = τ_meas · ω 是实际的exoskeleton mechanical power。这不依赖于τ_raw，不依赖于P_pred，是完全独立的物理测量。

**5. 三个domain expert reviewer + 两个editor都没有质疑这个。**

R3.1确实问了"是hip angle还是thigh angle？"但这是一个**terminology clarification**，不是validity challenge。Reviewer的原话：

> "Could the authors please clarify how the hip angle was measured?"

这是在问"你怎么测的？"而不是在说"你测错了"。我们clarify之后reviewer没有继续追问，说明答案被接受了。

如果thigh-as-hip-proxy真的是"MOST SERIOUS"的fundamental flaw，5个审稿相关人不可能全部放过。

**6. 论文已经transparent地处理了这个问题。**

- L175: "These signals serve as low-dimensional proxies for hip motion and are not direct anatomical joint measurements."
- Fig 3 caption: "thigh angle (IMU-derived hip-motion proxy)"
- L105 footnote: "IMU inputs are sagittal-plane thigh angles and angular velocities."

不是在隐瞒，是在诚实、透明地说明sensing和modeling的关系。

**7. 最致命的反驳：P_meas根本不涉及hip vs thigh的争论。**

GPT的整个argument建立在"thigh ≠ hip → power不准"的逻辑上。但论文报告的P_meas（outcome metric）的定义是（L432-437）：

```
P_meas = τ_meas(load cell) × ω(IMU on thigh bar)
```

- **τ_meas**：load cell安装在motor gearbox output和**thigh linkage**之间，测的是actuator output torque
- **ω**：IMU装在exoskeleton的**thigh bar**上，测的是这根bar的angular velocity

这是**exoskeleton device的output power**——电机通过thigh linkage给人传递的mechanical power。这和"hip joint的biomechanical power"是完全不同的物理量。论文全文用的是"mechanical power"、"exoskeleton mechanical power"、"delivered power"，从未claim这是hip joint power。

所以GPT说的"if angle/velocity is not true hip motion → power is not physically accurate"根本不适用。这里测的ω就是thigh bar的实际angular velocity（物理测量，没有任何近似），τ就是load cell的实际读数（物理测量，没有任何近似）。两个物理测量的乘积就是device output power，和hip angle vs thigh angle的distinction完全无关。

**即使叫"assistive power"也完全合理**——电机通过linkage给人施力，这个力乘以linkage速度，就是电机传递给人的功率。这就是assistive power的定义。

---

## GPT Claim 2: "Energy-based control" is not truly energy-based

### GPT的论点

> Power is computed from synthetic torque signal (τ_raw) and IMU velocity, NOT from measured joint torque or real interaction torque. This is controller-internal power, not physical power. The "energy gate" is gating based on a "constructed signal."

### 反驳

**1. GPT犯了根本性的理解错误：混淆了control signal和outcome metric。**

论文里有两种"power"：

| | P_pred（predicted power） | P_meas（measured power） |
|---|---|---|
| **公式** | τ_raw · ω | τ_meas(load cell) · ω |
| **用途** | Gate的开关决策信号 | 论文报告的outcome metric |
| **性质** | Feedforward prediction | 物理测量 |
| **依赖** | Controller内部计算 | 独立load cell |

GPT攻击的是P_pred不是"real physical power"。但论文从来没claim P_pred是physical power。它叫**predicted** power，是设计出来做gating decision的。

**2. P_pred作为feedforward prediction是一个deliberate、elegant的设计。**

P_pred = τ_raw · ω 回答的问题是：

> "如果我把这个torque τ_raw发出去，它和当前的joint motion ω的乘积是正的还是负的？"

- 如果P_pred > 0 → proposed torque和motion同向 → gate opens → 发力
- 如果P_pred < 0 → proposed torque和motion反向 → gate closes → 不发力

这是一个**feedforward check**：在真正发力之前，先预测这个力会做正功还是负功。这恰恰是"energy-gated"这个名字的由来——gating decision基于predicted energy flow direction。

**3. 用"constructed signal"做控制决策是完全正常的。**

如果GPT的逻辑成立（基于constructed signal做决策 → 方法命名不成立），那：

- **Model Predictive Control (MPC)** 是假的——因为它基于model prediction而不是measured future states做决策
- **Feedforward control** 是假的——因为它基于model而不是实测的output做决策
- **Impedance control** 不是"真正的impedance-based"——因为你没有直接测量impedance，你用的是position/velocity error来modulate force
- **Admittance control** 不是"真正的admittance-based"——同理

这个推理显然是**荒谬的**。在控制领域，用model-based/predicted signal来命名和构建control law是完全标准的做法。

**4. τ_raw不是arbitrary的；它有明确的物理含义。**

τ_raw来自delayed relative-leg phase signal（Eq. 8），基于实际的thigh IMU measurements计算。它代表controller **打算** apply的torque profile。P_pred = τ_raw · ω 问的是"这个打算施加的torque和当前运动方向是否一致？"这是一个物理上meaningful的问题。

**5. 实际energy delivery由独立物理测量验证。**

论文Section III明确写了（L432-437）：
- Load cell（LZ-NJ60/97.5/10）安装在motor gearbox output和thigh linkage之间
- P_meas = τ_meas · ω 是actuator output的实际mechanical power
- 97.8%±0.5%的positive-power ratio是从这个**物理测量**计算的，不是从P_pred计算的

GPT攻击P_pred不是physical power → 结论应该是"P_pred不能用来evaluate performance"。但论文evaluate performance用的是P_meas（load cell），不是P_pred。GPT的攻击打在了错误的目标上。

**6. "Energy-Gated"这个命名是准确的。**

- "Energy"指的是mechanical energy / power，是gating criterion的物理量
- "Gated"指的是gate function g(t)对torque的开关调制
- Gate的opening/closing基于predicted power flow direction

这就像"temperature-controlled"指的是用temperature作为control variable，不要求你直接测量heat flow；"impedance control"指的是用impedance relationship来shape behavior，不要求你直接测量impedance。

**命名反映的是control law的design principle，不是measurement method。**

---

## 总结

| GPT的Claim | 事实 |
|------------|------|
| hip vs thigh是MOST SERIOUS inconsistency | 全领域标准做法；物理上well-justified；论文已transparent说明；三个expert reviewer没有质疑 |
| P_pred是"controller-internal"不是physical power | 论文从未claim P_pred是physical power；P_pred是feedforward prediction by design；实际power由load cell独立测量 |
| "Energy-based control"命名不成立 | Gating decision基于predicted energy flow，命名反映design principle，和impedance/admittance control命名逻辑一致 |
| Reviewer implicitly questioned this | 没有。R3.1是terminology clarification，5个审稿相关人无一质疑fundamental validity |

**GPT的根本错误：** 把controller内部的feedforward prediction signal（P_pred）当成了论文claim的physical outcome measurement（P_meas）。整个论证建立在这个混淆之上。论文里这两个quantity有明确不同的定义、不同的来源、不同的用途，GPT没有区分它们。

---

## 与教授沟通话术

> "教授，我看了GPT的分析。它提的两个问题都是基于一个误解：它把controller内部的predicted power（P_pred，用来做gating决策的feedforward signal）和论文报告的measured power（P_meas，load cell实测的outcome metric）混为一谈了。
>
> 论文里P_pred确实是constructed signal，但这是feedforward control的正常做法（和MPC用predicted state做决策一样）。实际的positive-power ratio是由load cell独立测量的，不依赖P_pred。
>
> 至于hip vs thigh的问题，这是整个IMU-based hip exo领域的标准做法（Harvard、Samsung、Georgia Tech都这样做）。我们在论文里已经transparent地写了'thigh angle (IMU-derived hip-motion proxy)'，三个reviewer看了之后没有质疑。
>
> 这两个都不是real concern。Reviewer真正关心的问题（torque measurement、parameter tuning rationale、Table I对比逻辑）我们都已经回答了。"

---

## GPT Claim 8: "Robustness is argued, not demonstrated" → 要求补perturbation实验

### GPT的论点

> You claim works in non-periodic tasks. But: no perturbation tests, no stumble recovery, no external disturbances. Even acknowledged: perturbation cases not tested.

教授跟进："你可以做这个实验吗？"（附另一篇paper的Fig 15：incline walking + obstacle + push test）

### 反驳

**1. 没有reviewer要求perturbation test。**

三个reviewer + TE + SE的所有comments中，零人要求perturbation、push test、stumble recovery、incline walking或obstacle的实验。按核心原则：老板和reviewer不一致的地方不听。

**2. 论文根本没claim "robustness"。**

GPT说"robustness is argued, not demonstrated"——但我们**已经把robustness这个词从全文删掉了**。论文的actual claim是"operates across multiple tasks with a single fixed parameter set"，不是"robust to external perturbations"。GPT在攻击一个**我们没有make的claim**。这是strawman argument。

**3. Exp2已经是non-periodic motion的demonstration。**

论文里的五个non-periodic tasks本身就包含real-world的motion variability：
- **Walk-to-run-to-stop**：sudden speed change + complete stop（这IS motion perturbation）
- **Stair climbing**：terrain change + 不同的biomechanical pattern
- **Speed transition**：连续加速减速
- **Run-stop-walk**：从跑步到急停到走路
- **Walk-stop-walk**：走路-停-走

这些不是steady-state treadmill walking。它们覆盖了speed transition、gait-type transition、complete stops、terrain change。说"没有demonstration"是无视Exp2的全部内容。

**4. 48小时内不可能完成。**

今天3/27，3/29提交。Perturbation实验需要：
- IRB protocol确认push test的安全性（可能需要amendment）
- 实验设备setup（incline treadmill？obstacle course？perturbation device？）
- 被试招募和scheduling
- 数据采集（至少需要多个condition × 多个trial）
- 信号处理 + 分析
- 写作 + figure制作
- 论文8页限制内找空间

全部在48小时内完成，质量不可能保证。

**5. Rushed实验是reviewer的新攻击面。**

如果补了一个n=1或n=2的rushed perturbation实验：
- Reviewer会问"why only 1-2 subjects?"
- 数据质量不够 → "results are not convincing"
- 新figure占页面 → 挤掉对现有reviewer问题的回答
- 净效果是**负的**：引入了新问题，同时削弱了对已有问题的回答质量

**6. 8页放不下。**

当前论文已经满了。一个perturbation figure（像那篇paper的Fig 15那样3个panel）+ analysis text至少需要0.5-1页。在8页focused section里没有空间。

**7. Limitation已经正确处理。**

L619已经写了："Perturbation cases such as stumble recovery, where both legs may move in a more symmetric pattern, were not tested and warrant future investigation."

这是正确的科学态度：明确scope boundary，承认未测试的scenario，指出future direction。Reviewer看到这句话会认为作者是transparent的，而不是在逃避。

**8. 那篇competing paper不可横向比较。**

教授附的那个Fig 15（incline + obstacle + push）来自另一篇paper，很可能是：
- 不同的journal或scope（可能不是8页focused section）
- 不同的reviewer要求
- 不同的submission timeline
- 不同的claim和contribution

每篇paper的实验量应该由它自己的reviewer来评判。用另一篇paper的实验列表来要求我们加实验，就像用Nature的工作量标准来要求一篇Letter。

**9. 这应该是下一篇paper的内容。**

Perturbation robustness + incline walking + obstacle negotiation 本身就够写一篇完整的follow-up paper。把它rushed地塞进8页的revision里，是对这个研究方向的浪费。

### 与教授沟通话术

> "教授，这个实验3/29之前做不了——IRB、被试、数据、分析、写作全部在48小时内无法保证质量。
>
> 但更关键的是：三个reviewer没有任何一个要求perturbation test。论文里我们已经deliberately避免了robustness这个词，不claim perturbation能力。Exp2的walk-to-run-to-stop和stair climbing本身就是non-periodic的motion变化，已经demonstrate了controller在task transition下的行为。
>
> Perturbation和incline walking是很好的future work方向，完全值得一篇独立的follow-up paper。但在这轮8页revision里加rushed实验，风险远大于收益——reviewer没要求，时间不够，页面放不下，而且rushed数据反而会给reviewer新的攻击点。"
