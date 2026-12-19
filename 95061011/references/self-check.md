# 提交前自查（cross-paper-comparison）

1. 已读 `/input/comparison-workorder.json` 与每一篇 corpus 文档；`documents` 覆盖全部相关文档；缺失/无关/多版本都有说明（不混入、不重复计数）。
2. 每个矩阵行有统一 `definition`（公式/口径/单位/时间条件/抽取规则），不是各写各的。
3. 每个报告单元格有 `source_document_id` + `paragraph_id`（表格 `table:N`）+ `unit` + `comparison_condition` + 原文 `quote`；`check_quotes` 0 missing。
4. 未报告格 `reported:false, value:"not_reported"` + `note` 说明查了哪里；没有留空/填 0/猜数/从图目测。
5. `comparability_assessment` 包含六个维度：task、metric、units、material、pollutant、budget（不适用写 not_applicable + reason）；每个 decision 与 reason/comparable_groups/noncomparable 自洽。
6. 所有 key 维度对齐的文档才进 `comparable_groups`；不同数据集/染料/污染物/材料/指标口径/单位/预算口径没有被合并池化或排名。
7. 不可比条件全部保留（noncomparable + `unreported` + uncertainties），而不是静默删掉。
8. 冲突每条有 ≥2 篇位置 + attribution + explanation + status；无法归因标 unresolved 并进 uncertainties；没有把不可比硬写成冲突。
9. `agreements` 只在可比组内，注明支持文档与定位；`quantitative_synthesis`（若有）只汇总可比组并列 excluded_docs 与原因。
10. `status.code` 与完成度一致（无法读取/缺文档/超时 → partial/unable_to_determine + reason）；外层五字段齐全；`validate_result.py --mode multidoc` 0 ISSUE；已生成 `report.md`、`comparison_matrix.csv` 与 `run-log.json`。