# 提交说明：cross-paper-comparison（challenge-95061011）

## 好任务

这道题要求在多篇论文之间做“对得齐、填得准、说得清、查得回”的比较与整合。它的难点不在单篇总结，而在于：不同论文的指标定义、单位、材料、污染物/染料、数据集与预算口径往往不同，直接合表或求平均会产生虚假结论。题目明确要求在定量综合前检验 task、metric、units、material、pollutant、budget 的可比性，保留不可比与未报告条件，不得合并不同数据集或染料。这高度贴近真实科研综述、技术选型与 Meta 分析前的证据整理工作。

## 好作品

`cross-paper-comparison` 是一个“字段字典 → 逐格抽取 → 六维闸门 → 冲突归因 → 三件交付物”的可复用工作流：

1. `SKILL.md`：先读 `/input/comparison-workorder.json` 与全部 corpus；对未知 workorder 结构按内容解析并原样摘录约束；统一字段字典（七组 + 六可比性维度）；逐格抽取带 `source_document_id/paragraph_id/quote/unit/condition`；六维闸门用 `comparable | partially_comparable | not_comparable | not_reported | not_applicable` 判定并给出 `comparable_groups/noncomparable/reason`；综合阶段仅在可比组内说一致/定量，冲突必须给出至少两方原文位置与 `attribution`（sample/method/condition/metric/reporting/unresolved）。
2. `references/comparison-rules.md`、`field-dictionary.md`、`output-schema.md` 与 `resources/field-dictionary.json`：写清六维判定细则（例如去除率是否扣暗吸附、k 的级数与单位、材料组成/晶型、不同染料/污染物、预算 CAPEX/OPEX 与币种年份、每 L vs 每 mol）、常见单位换算注意、不可合并规则与归因决策顺序；可直接被他人用于自己的论文集合或扩充新论文。
3. `scripts/index_sources.py`：纯标准库解析 PDF/DOCX/Markdown/TXT/HTML/CSV/JSON，生成带 `P001…`、章节、页码的索引与阅读版；扫描件/解析失败显式 warning。
4. `scripts/check_quotes.py`：递归提取所有 `quote` 逐字回原文验证（支持 `...` 分段与 doc 别名），`missing` 暴露改写/编造引文。
5. `scripts/validate_result.py`（默认 `mode=multidoc`）：校验外层五字段、全部 corpus 文档覆盖、每格 `source_document_id` 可解析、报告值必须有 `paragraph_id/source_locator`、未报告必须有 `note`、六维可比性齐全且 comparable 必须有 groups、冲突 positions≥2 且有 attribution/explanation/status、quote-check 联动；支持 workorder 文档别名映射。
6. `scripts/render_report.py`：生成 `report.md`（任务、文献表、逐字段矩阵、可比性表、一致/冲突/未报告/定量综合、状态与不确定性）并导出 `comparison_matrix.csv`（UTF-8 BOM，便于逐格抽样核对）。
7. 异常处理：解析失败/扫描件、workorder 文档缺失、无关文档、同一论文多版本、单位不可换算、预算口径不同、冲突无法归因、单篇或全不相关等情况均有明确处置与 `status.code=partial/unable_to_determine` 路径，不编造数据。

## 好效果

在合成样例（3 篇虚构论文：DOC_A N-TiO2/MB 原始实验、DOC_B g-C3N4/MB 原始实验、DOC_C N-TiO2/RhB 二次汇编；workorder 要求六维可比性与不得合并不同染料/数据集）上的真实自测：

- 产出 15 个字段行 × 3 篇 = 45 格比较矩阵，覆盖任务、材料、污染物、数据来源、重复数、对照、条件、暗吸附校正、指标定义、去除率、速率常数、稳定性、预算、主要结论、局限；其中 6 格为 `reported:false + note`（B 成本明确未做、C 重复数/对照/暗吸附校正/稳定性未报告等），无空格、无猜值。
- 可比性：正确识别 A/B 同为 MB 10 mg/L、0.5 g/L、pH 7、60 min、扣暗吸附、n=3 的原始实验，可并列比较同条件去除率（91.0%–98.2%）；C 为 RhB 50 mg/L、1.0 g/L、120 min、二次汇编、暗吸附校正不明、无 SD → pollutant/dataset/metric 不可与 A/B 合并，定量综合仅纳入 A/B 并写明 excluded_docs 与原因；预算 A 含电耗/按 5 次复用，C 仅材料采购/单次使用，B 未做 → budget `partially_comparable`、无 comparable group、不排名。
- 冲突归因：DOC_A 称 N-TiO2 优于 P25（98.2% vs 61.0%），DOC_C 称匹配亚组中 N 掺杂未改善（78.0% vs undoped 92.0%）；说明显示受染料/浓度/剂量/时间/数据集差异影响，归因 `condition`、`status=explained` 且明确不合并；DOC_C 内部 92.5% 与亚组 78.0% 的张力保留在 `uncertainties` 不强行解释。
- 校验：`check_quotes` 47/47 verified、0 missing；`validate_result --mode multidoc` 0 issues、0 warnings；`render_report` 输出 17,327 字符 `report.md` 与 45 行 `comparison_matrix.csv`。
- 坏样例（未知文档 id、删 budget 维度、报告值缺 paragraph_id、漏列 DOC_B）：validator 报 21 issues（含 1 warning 重复字段提示），确认对“漏文档/漏维度/漏定位/假 id”有确定性兜底。
- 纯标准库、无网络依赖，索引/校验秒级，适配 64 请求/900 秒预算。