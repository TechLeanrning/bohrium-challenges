# 合成示例说明（非固定案例答案）

`examples/` 下是自拟合成样例（与评测固定案例无关）：`comparison-workorder.json` 要求在 3 篇虚构论文间比较可见光催化染料降解，先检验 task/metric/units/material/pollutant/budget 六维可比性，不得合并不同染料或数据集。三篇文档：
- DOC_A：N-TiO2 降解 MB 10 mg/L，0.5 g/L，pH 7，300 W 氙灯 420 nm 截止，60 min，扣暗吸附，n=3，P25 对照 61.0% vs 98.2%，k=0.045 min^-1，5 次循环保留 92.0%，运行成本 0.42 CNY/L（含电耗、5 次复用）。
- DOC_B：exfoliated g-C3N4 降解 MB 10 mg/L，0.5 g/L，pH 7，同光源，60 min，扣暗吸附，n=3，去除率 91.0%，k=0.032 min^-1，5 次后 85.0%，无基准对照、明确未做成本分析。
- DOC_C：N-TiO2 降解 RhB 50 mg/L，1.0 g/L，pH 7，可见光 120 min，来自 12 篇研究的二次汇编 Dataset D2，去除率 92.5%（匹配亚组 78.0% vs undoped 92.0%），k=0.021 min^-1，暗吸附校正未说明、无重复数/SD，成本 0.38 CNY/L 仅材料采购/不含电耗人工/单次使用。

示例输出要点（`sample_result.json`）：
- 15 字段行 × 3 篇 = 45 格，每格带 source_document_id/paragraph_id/unit/condition/quote（未报告 6 格写 reported:false + note）。
- 可比性：task/metric/dataset `partially_comparable`（A/B 同条件可并列；C 为不同染料/汇编/口径不清）；units `comparable`（% 与 min^-1 可对齐但受其他维度约束）；material `partially_comparable`（B 为不同材料不并池，A/C 名义同材料但来源差异）；pollutant `partially_comparable`（A/B 同 MB；C 为 RhB 不合并）；budget `partially_comparable`（无可比组，口径不同不排名）；无任何跨染料/跨数据集 pool。
- 冲突：DOC_A（N-TiO2 优于 P25）vs DOC_C（亚组中 N 掺杂未改善）→ attribution=condition, status=explained，解释列为染料/浓度/剂量/时间/数据来源不同，不可比而非同条件矛盾；DOC_C 内部 92.5% vs 78.0% 张力保留到 uncertainties。
- 定量综合仅 A/B 同条件 MB：范围 91.0%–98.2%，excluded_docs=[DOC_C]，不合并原始数据、不跨材料求平均。

真实自测：`check_quotes` 47/47 verified；`validate_result --mode multidoc` 0 issues/0 warnings；`render_report` 生成 17,327 字符 report.md 与 45 行 comparison_matrix.csv；坏样例（DOC_Z 假 id、删 budget 维度、报告值缺 paragraph_id、漏列 DOC_B）被 validator 报 21 issues。
