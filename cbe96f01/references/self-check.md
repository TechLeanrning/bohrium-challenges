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
10. `result.json` 外层五字段齐全；`validate_result.py` 为 0 issues；已生成 `report.md` 与 `run-log.json`。