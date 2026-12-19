# 统一字段字典（多文档比较）

先按 workorder 调整；以下为默认字段集。每个矩阵行必须有共同 `definition`（口径/公式/单位/条件/抽取规则），不能各写各的。

## A. 七组字段
| 组 | field 示例 | definition 必含 | value/unit 示例 |
|---|---|---|---|
| object 研究对象 | `material`, `pollutant`, `target_organism_or_system` | 材料化学名/组成/晶型/负载；污染物/染料/基质；对象与范围 | `g-C3N4`, `TiO2 (anatase)`, `methylene blue (MB)` |
| data 数据 | `data_source`, `dataset`, `sample_size`, `replicates`, `study_type` | 实验/中试/配水/实际废水/文献数据集；样本/重复定义（生物学 vs 技术重复） | `lab batch`, `n=3`, `survey N=298`, `actual wastewater` |
| method 方法 | `method`, `control_or_baseline`, `characterization`, `analysis_method` | 合成/处理/测量方法；对照类型与基线；统计/表征手段 | `visible-light photocatalysis`, `dark adsorption control`, `pseudo-first-order kinetics` |
| condition 条件 | `dose`, `initial_concentration`, `pH`, `temperature`, `light_intensity`, `contact_time`, `matrix` | 具体条件与单位；多值逐条列 | `0.5 g/L`, `10 mg/L`, `pH 7`, `60 min`, `300 W Xe lamp` |
| metric 指标 | `removal_efficiency`, `rate_constant_k`, `adsorption_capacity_qe`, `mineralization`, `stability_cycles`, `toxicity`, `cost` | 公式、基准（是否扣暗吸附）、时间点、误差类型、单位 | `R% = (C0−Ct)/C0×100`, `98.2 %`, `k=0.045 min⁻¹` |
| conclusion 结论 | `main_finding`, `direction`, `strength`, `limitation` | 相对什么对照、条件、结论强度（significant/descriptive/claim） | `higher removal than TiO2 under visible light` |
| limitation 局限 | `limitations` | 作者陈述的限制或材料未报告项（明确区分“作者承认” vs “未报告”） | `no long-term stability test` |

## B. 六个可比性维度字段（必须逐维判定）
- `task`：同一研究任务/目标/产出。示例：光催化降解 vs 吸附 vs 检测；去除率 vs 矿化率；水处理 vs 抗菌。
- `metric`：同一指标定义/公式/时间点/归一化方式（见上）。
- `units`：单位可否换算；换算因子与来源写入 note。
- `material`：材料是否同一（组成/晶型/掺杂/负载/剂量）；同名≠同材料。
- `pollutant`：目标污染物/染料/基质/初始浓度是否同一；**不同染料/污染物绝不 pool**。
- `budget`：成本口径/币种/年份/规模/边界（CAPEX/OPEX、每 L、每 mol、每循环）。

## C. 允许值与判定
- `reported`: `true | false`（未报告不写 0、不留空；必要时 `status:"unclear"`）。
- `decision`: `comparable | partially_comparable | not_comparable | not_reported | not_applicable`。
- `attribution`: `sample | method | condition | metric | reporting | unresolved`。
- `status`（冲突）：`explained | unresolved`。
- `direction`: `higher | lower | positive | negative | no_difference | mixed | unclear`。
- `strength`: `significant | descriptive | claim_only | unclear`。
- `group`: `object | data | method | condition | metric | conclusion | limitation | comparability`。

## D. 常见单位换算（只做明确换算并保留原值）
| 维度 | 换算 | 注意 |
|---|---|---|
| 浓度 | `1 mg/L = 1 µg/mL = 1 ppm (稀水溶液近似)`；`1 g/L = 1000 mg/L` | 仅水溶液近似；注明密度/温度假设 |
| 时间 | `1 h = 60 min = 3600 s` | 速率常数单位随之变化，需换算后重新换算 k |
| 比例 | `1% = 0.01`；百分比改善相对或绝对差要注明 | 去除率 99% ≠ 速率常数 |
| 速率常数 | 一阶 k: min⁻¹↔s⁻¹ 除以 60；但不同级数/不同归一化不可换 | 若 k 基于不同浓度单位或每克催化剂，先看定义 |
| 剂量 | `g/L ↔ mg/mL`（1 g/L = 1 mg/mL）；`g/cm³` 等体积密度不同不可换 | 需明确是每 L 液体还是每 g 材料 |
| 温度 | °C→K 加 273.15（只有公式需要时） | 比较条件用原单位加注明 |
| 预算 | 不自行换汇/跨年通胀调整 | 必须来自 workorder 或明示假设+公式；保留原币种/年份/口径 |
| 能量/功率 | `1 W = 1 J/s`；光强 `mW/cm²` 与灯功率 W 不可直接互换 | 反应器体积/距离不同不可比 |

## E. 抽取规则（避免误读）
1. 数字连同其限定一起抽：条件、n、误差、时间、单位、是否显著。
2. 同一论文多个最佳值/条件：保留全部条件，注明“best reported condition”；不要只抽摘要最大值。
3. 去除率必须查是否扣暗吸附；未说明时在 note 写“not stated whether dark adsorption corrected”，不假设已扣。
4. 速率常数 k 必须记录反应级数/模型与单位（如 pseudo-first-order, min⁻¹）；未给模型则标 unclear，不与其它 k 直接比。
5. 预算/成本：记录值、货币、年份、口径（CAPEX/OPEX、每 L/每 mol/每循环、规模），缺失写 not_reported。
6. 图表值：优先引用正文/表格数字；只有图无文本数字时标 `status:"unclear", note:"figure-only"`，不目测。
7. 结论方向：以原文比较对象为准（vs 什么材料/对照/条件），不要把“提升 10%”误读成“显著优于”（需统计或原文措辞）。

## F. 机读版本
`resources/field-dictionary.json` 提供同内容的 JSON（字段名、必填、允许值、换算表、六维检查清单、归因枚举），可直接由脚本或 Agent 读取。Workorder 定制字段以此为基础增删，但 **task/metric/units/material/pollutant/budget 六维判定不能省**。