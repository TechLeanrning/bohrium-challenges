# 提交前自查（citation-fact-audit）

1. `check_quotes.py` 输出 `missing=0`；所有 `quote` 与 `location.quote` 均为原文逐字（省略用 `...`）。
2. 每条 finding 位置含 `section` + `paragraph_id`（表格/图注可用 `table:N` / `fig:N`），`sentence_id` 可选。
3. `type` 四类严格区分：事实错误 / 证据不足 / 规范问题 / 建议；不把措辞偏好写为 `factual_error`。
4. `severity` 与 `severity_rationale` 匹配：critical=动摇主结论，major=影响主要结果/可复现性，moderate=局部须修，minor=呈现规范，suggestion=优化建议。
5. `suggestion` 四件套齐全：`action`、`target`（具体到句）、`revision_text`（可直接使用，不得空话）、`verification`（改完如何核对）。
6. 六类检查项在 `coverage` 中均交代（`facets_checked` 或 `not_checked`+reason）；未读完的章节如实写入 `sections_checked/uncertainties`。
7. 防误报复核：有意对照、明确假设、示例、转述他人观点、局限性已承认项、四舍五入/单位换算均未误报。
8. 引文全文不可得时的语义支持判定为 `cannot_determine`/`needs_review`，并在 `uncertainties` 说明。
9. `status.code` 与完成度一致：扫描件/超时/只读部分 → `partial` 或 `unable_to_determine`，`reason` 写明已查/未查。
10. `result.json` 外层五字段齐全；`validate_result.py` 为 0 issues；已生成 `report.md` 与 `run-log.json`。11. `result.sources[]` 已登记每个输入文档：`document_id` 与 index 一致、`version_type` 合法、同一研究共用 `study_id`、版本标识/年份/DOI 从原文读出（不编造）。
12. 若 `scan_provenance.py` 报 same-study 分组：已回原文确认预印本/正式版/更正/撤稿差异；`claim_checks` 中给出版本比对双方逐字引文；未把多版本当独立研究重复计数；撤稿/更正优先。
13. `result.claim_checks[]` 覆盖所有带引用句、摘要/结论核心量化主张和版本相关表述；`support_status` 使用六档；`evidence_quotes` 带 `document_id` 与段落/页码且经 `check_quotes` 验证；`version_checked` 写明比对版本；`recommendation_status` 与判定匹配。
14. 没有因“引文全文未提供/正式版未提供”而武断判 `unsupported`；这些条目应为 `unverifiable`/`insufficient_evidence` 并写入 `uncertainties`。
