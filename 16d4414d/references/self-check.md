# 提交前自查（argument-logic-audit）

1. `check_quotes.py` 输出 `missing=0`；每条 `quote` 与 `location.quote` 为原文逐字（省略用 `...`）。
2. 位置含 `section` + `paragraph_id`（图表用 `table:N`/`fig:N`），他人可一步回查。
3. `overall.main_claims` 已区分 `author_claim / cited_view / hypothesis / recommendation`；未把假设、示例或他人观点当成作者主张。
4. findings 覆盖五方向：论点抽取（体现在 main_claims + facet）、证据支撑、推理链、跨章节一致性、严重度与建议；`coverage` 中七项均交代（checked 或 not_checked+reason）。
5. 每条 major/critical 的 `logic_steps` 写清“前提→隐含假设→结论→缺口”，不是空泛说“逻辑不严”。
6. `type` 四类区分正确；`severity` 与 `severity_rationale` 匹配（影响主结论/可修正性/可复现性），不堆同一档。
7. `suggestion` 四件套齐全：`action`、`target`（具体到句）、`revision_text`（可直接使用，不得空话）、`verification`（如何核对）。
8. 防误报：有意对照、明确假设、示例、转述他人观点、Limitations 已承认项、四舍五入均未误报。
9. 引文全文不可得时不判“不支持”，标 `cannot_determine`/`needs_review` 并进 `uncertainties`。
10. `status.code` 与完成度一致（partial 写明原因）；外层五字段齐全；`validate_result.py` 0 issues；已生成 `report.md` 与 `run-log.json`。