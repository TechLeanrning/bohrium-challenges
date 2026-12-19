# 多文档比较与整合规则

## 1. 四个原则怎么落地
| 原则 | 落地动作 | 不合格例 |
|---|---|---|
| 对得齐 | 每个字段一个共同定义（口径、公式、单位、时间点、适用条件）；同义指标先定义再决定是否等价 | A 文抽“去除率”、B 文抽“速率常数”放在同一行直接比大小 |
| 填得准 | 每格记录 `source_document_id`、`value`、`unit`、`comparison_condition`、`paragraph_id`、`quote`；换算要写原值+因子 | 把 B 文的 95% 写成 A 文的 95%；丢掉单位 mg/L vs g/L |
| 说得清 | 一致只在可比组内说；冲突给 `attribution`（sample/method/condition/metric/reporting/unresolved）+ 解释 + 位置 | 两篇不同染料的结果不同，直接写“结论矛盾” |
| 查得回 | 任意格可按 `source_document_id → paragraph_id → quote` 回原文；报告可抽样核对/复算 | 只写“多篇研究均表明”，无段落、无原文引文 |

## 2. 六维可比性闸门（定量综合前必须逐维判定）
对每篇/每组文档填写 `comparability_assessment` 行：`{dimension, decision, comparable_groups, noncomparable, reason, evidence_locator?}`。

### 2.1 `task`
- 是否同一任务：降解/吸附/氧化/检测/合成/抗菌/毒性？去除 vs 矿化？间歇 vs 连续？实验室配水 vs 实际废水？
- 目标不同（如去除率 vs 产氢量 vs 成本）不可直接同表排名；可放在同一矩阵但综合分开。

### 2.2 `metric`
- 记录指标定义与公式：去除率 `R%=(C0−Ct)/C0×100`、假一级速率常数 `k`（min⁻¹）、吸附容量 `qe`（mg/g）、矿化率（TOC 去除）、COD 去除、动力学模型、选择性/产率、能耗、稳定性循环次数。
- 检查：是否扣暗吸附后计算？（光催化常见坑：去除率把暗吸附算进去）；基于初始浓度还是实测 C0；时间点是否一致（30 min vs 120 min）；是否用峰面积或标准曲线；误差类型（SD/SEM）与重复数 n。
- 同一指标不同口径（如“降解率”vs“去除率”）未对齐前视为 `partially_comparable` 或 `not_comparable`，不能直接比数值大小。

### 2.3 `units`
- 先列原单位再判等：可换算的用明确因子，且保留原值；常见换算见 `resources/field-dictionary.json` 的 `unit_conversions`（如 mg/L↔g/L、h↔min、%↔比例、mmol↔µmol）——注意速率常数单位阶数不同不能直接换（k 的单位随反应级数与浓度归一化方式变化）。
- 单位不可换算或口径不同（如 mg/g vs mg/cm²；per g catalyst vs per g active metal；每 L 处理液 vs 每 mol 污染物）→ `units=not_comparable` 或 `partially_comparable`，只在可比子集综合，其他列出不合并。
- **不得用未给出的汇率/价格年换算预算**；如需换算必须来自 workorder 或可核来源并写明假设。

### 2.4 `material`
- 记录材料名/化学组成/晶型/掺杂比例/负载量/比表面积/粒径/剂型/合成批次；不同材料（TiO₂ vs g-C₃N₄ vs MOF；不同掺杂比例；同名称但合成不同）不视为同材料。
- 若 A 文研究 TiO₂、B 文研究 g-C₃N₄：不能写“两文都证明某材料最好”；只能按材料分组列结果、做定性对比；不做跨材料合并效能排名。
- 同材料不同剂量/负载量 → 在 `comparison_condition` 记录，条件不同的数值不混池。

### 2.5 `pollutant`
- 目标污染物/染料/底物/基质（亚甲基蓝 MB、罗丹明 B RhB、苯酚、四环素、Cr(VI)、实际废水等）与初始浓度必须记录；**不同染料/污染物绝不 pool**（任务硬性要求），不同初始浓度、不同基质（纯水 vs 自来水 vs 废水）也不能直接合并。
- 同一染料但不同浓度：只有在确认反应级数/归一化方式一致时才可比较，否则列条件并标注 partially_comparable；比值/倍率计算需注明基于哪个浓度。
- 混合污染物：各污染物分别列格，不用“总去除率”替代单组分（除非原文有并注明定义）。

### 2.6 `budget`
- 成本口径：CAPEX vs OPEX、材料/能源/催化剂用量、每 L 处理水 / 每 mol 污染物 / 每 g 材料 / 每循环、实验室规模 vs 中试、币种与年份、电价/汇率假设。
- 处理：原样记录数值、币种、年份、口径；口径不同 → `partially_comparable`/`not_comparable`，不能直接按数字排名；未报告 → `not_reported` 并写 note；如需折算，必须依赖 workorder 给出的因子或明示假设与计算式，并保留原值。
- 不要编造成本；不要把“未提成本”当“低成本”。

### 2.7 闸门判定算法（建议）
```
for dim in [task, metric, units, material, pollutant, budget]:
    classify each doc/pair
decision per dim:
  comparable        -> all compared docs align on this dim (with conversion if needed, recorded)
  partially_comparable -> align after an explicit conversion/restriction, documented
  not_comparable    -> key mismatch (different pollutant/dye/material/dataset/scope)
  not_reported      -> paper(s) omit required value; exclude from quantitative synthesis
  not_applicable    -> dim genuinely irrelevant to this workorder (state why)
comparable_groups = only doc sets where EVERY required dim is comparable/partially_comparable (after conversion)
```
- `partially_comparable` 组内综合只使用对齐后的子集，并在 `reason` 说明转换/限定条件。
- 任一关键维度 `not_comparable` 或 `not_reported` → 不进入 pool；可以 `compare_qualitatively` 式描述方向差异，但不能汇总数值或排名。
- **不要**把不可比误写成“发现矛盾”：先区分“不可比（条件不同）”与“同条件可比但结论冲突”。

## 3. 矩阵与单元格规范
- 字段行建议 12–20 行，覆盖：研究对象/材料、数据来源/数据集、样本量/重复、方法/对照/基线、实验条件（剂量、浓度、pH、温度、光照/功率、时间、基质）、主要指标及定义/单位、主要结果数值、结论方向与强度、局限性、以及 `task/metric/units/material/pollutant/budget` 对应的比较字段（可与前面复用但需在 definition 写明口径）。
- 每个 value 对象：
```json
{"source_document_id":"DOC_A","value":"98.2","unit":"%","comparison_condition":"MB 10 mg/L, 0.5 g/L catalyst, 60 min, visible light","reported":true,"paragraph_id":"P014","quote":"...removal efficiency reached 98.2% within 60 min...","note":""}
```
- 报告多值/多条件：每条件一个 value 对象或 value 用数组并逐项注条件；禁止只取最大值代表全文（若 workorder 要“最佳条件”，写清 extraction_rule “best among conditions, condition=…” 并保留条件）。
- 未报告：`{"source_document_id":"DOC_B","value":"not_reported","unit":"","comparison_condition":"","reported":false,"paragraph_id":"","quote":"","note":"未报告成本；Results/Discussion 均无成本或能耗数据"}`。`paragraph_id` 可空但 note 必须说明查了哪里；validator 接受未报告不需要定位，但加上更好（如 `P018` 处明确说 not measured）。
- 计算值（如比率/差值/每克活性组分归一化）：加 `derived:true`, `formula`, `inputs:[{doc, paragraph_id, value}]`，不能只给结果。
- 表格/图：文本表格中的值用 `table:N` 定位并 quote 表头+行；图独有的数值若文本未给，标 `status:"unclear"`/not_reported 并 note “figure-only”，不要目测数字或编造。

## 4. 结论综合与冲突归因
### 4.1 一致（agreements）
- 只在同一 `comparable_groups` 内、同一字段/指标/条件下成立；写清 `docs`、`basis`（哪些格）、`statement`、`strength`（方向一致/量级接近/完全一致）。
- 两篇都报告“效率 >90%”但条件不同（不同染料/浓度）→ 不是 agreement，应写入 condition-specific observations 或 `unreported/noncomparable` 说明。

### 4.2 冲突（conflicts）
每条：`topic`, `positions:[{source_document_id, position, paragraph_id, quote}]`（至少 2 篇），`attribution` ∈ `sample | method | condition | metric | reporting | unresolved`, `explanation`, `status` ∈ `explained | unresolved`。
归因路径：
1. **metric**：指标定义不同（去除率 vs 速率常数；是否扣暗吸附；时间点不同）→ 解释为口径差异，不算真实结论冲突。
2. **condition**：条件不同（剂量、pH、光照强度、浓度、基质、温度、时间）→ 条件差异解释，保留为不可比/条件依赖。
3. **material / pollutant**：对象不同 → 本质不是同一命题的冲突，写 `not_comparable` 或归因 `condition/material`（若 attribution 枚举没有 material，用 `condition` 并在 explanation 说明对象差异；schema 归因枚举以 validator 为准：sample/method/condition/metric/reporting/unresolved）。
4. **method**：合成方法/表征/统计/对照设置差异（如是否设暗对照、重复数、是否统计检验）。
5. **sample**：样本/批次/地点/人群/数据集差异。
6. **reporting**：报告不一致/疑似错误（数字与图表不符、只报显著、选择性报告）→ 引用两处位置，标 unexplained/需核对，必要时归 unresolved。
7. **unresolved**：材料不足或上述均不能解释；status=unresolved，写入 `uncertainties` 并说明需要什么信息才能判定。
- 不得把“不可比组”强行叫做冲突来凑冲突；也不得为了“说得清”给冲突编造原因。

### 4.3 未报告（unreported）与缺口
按字段/条件列出缺失文档与影响：例如“DOC_C 未报告成本（P001-P020 无 cost/energy 数据），故无法进入 budget 可比组”；“所有文档均未报告相同染料下的 120 min 数据，长期稳定性不可比”。这些是结果的一部分，不是失败。

## 5. 复核、复用与更新
- `report.md` + `comparison_matrix.csv` 逐格可查：field/definition/doc/value/unit/condition/paragraph/quote/reported。
- 新论文加入：按同一 field dictionary 抽格 → 重新跑六维闸门 → 只更新受影响的 comparable_groups/conflicts/unreported，不需重写全表；版本变化记录在 `documents.notes`/run-log。
- 复核抽样：随机抽 3 格按 `source_document_id + paragraph_id + quote` 回原文核对值/单位/条件；每格能复算（含 derived 公式）。

## 6. 常见坑（直接避免）
1. 把不同染料/污染物/材料混池求平均或排名（明令禁止）。
2. 只抽摘要里的最大值，忽略正文条件、重复数与单位。
3. 把去除率 99% 直接说成“优于”速率常数更大者（指标不可比）。
4. 忽略暗吸附校正、初始浓度基准、误差类型。
5. 预算只写“expensive/cheap”，无币种/年份/口径；或跨币种直接比大小。
6. 未报告格留空或写 0；未报告不是 0。
7. 拿单篇文档写“多篇一致”；或只写综述式段落无矩阵。
8. 冲突不归因或硬把不可比说成冲突。
9. 同一论文 preprint+正式版当两篇独立证据重复计数。
10. quote 改写而非原文逐字；`check_quotes` 报 missing 仍保留。