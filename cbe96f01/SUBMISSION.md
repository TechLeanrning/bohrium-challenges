# 提交说明：citation-fact-audit（challenge-cbe96f01）

## 好任务

这道题要求对论文做“引用与事实核验”的深度审查：发现问题、也给出证据。它贴近真实科研审稿/质检场景——不是让模型写一段泛泛评价，而是要求逐条给出位置、原文依据、判定、严重度与可执行修改建议，并区分事实错误、证据不足、规范问题与建议性意见，不能把有意对照、明确假设、转述他人观点误判为缺陷，也不能凭空补结论。该题尤其强调：同一研究可能存在预印本、正式版与更正，数字和结论可能不同；因此不能把“引用格式正确”当作“引用支持结论”，也不能把同一研究的多个版本当作多篇独立证据。评测用真实论文与多个固定案例，区分度来自证据是否可回查、引用是否真正支持结论、版本是否核对清楚、以及是否少而准，而不是堆砌问题数量。

## 好作品

`citation-fact-audit` 采用“读原文 → 段级索引 → 来源/版本扫描 → 主张—来源核验台账 → 六类筛查 → 去误报复核 → 结构化输出 → 确定性校验”的流水线：

1. `scripts/index_sources.py`：纯标准库抽取 PDF/DOCX/Markdown/TXT/HTML/CSV/JSON 等，生成带 `P001…` 段落号、章节、页码的 `index.json` 与便于通读的 `docs/*.txt`；PDF 缺空行时按句界切分保持段落可定位，无文本层/抽取失败显式 warning，提示扫描件需视觉/OCR，不假装读完。
2. `scripts/scan_provenance.py`：扫描每个输入文档的 DOI/arXiv/bioRxiv 标识与版本线索（preprint / published / correction / erratum / retraction / supplement），按标识或标题相似度把同一研究的多版本分组，列出各版本数字差异及上下文，提醒逐项核对——这是本题“预印本 vs 正式版 vs 更正”要求的确定性抓手。
3. 主张—来源核验台账：SKILL 要求把每个带引用/量化主张拆入 `result.claim_checks[]`，逐条给出稿件定位、被引来源、支持判定六档（`fully_supported` 完全支持 / `partially_supported` 部分支持 / `unsupported` 不支持 / `conflicting` 冲突 / `insufficient_evidence` 缺证 / `unverifiable` 无法判定）、来源逐字短引 `evidence_quotes`（带 `document_id` 与段落/页码）、`version_checked` 与处置 `recommendation_status`（none/rewrite/add_evidence/cannot_determine）；`result.sources[]` 先做版本登记（同一研究共用 `study_id`），防止把版本当独立文献。
4. `scripts/check_quotes.py`：递归提取 `result.json` 中所有 `quote`（包括 findings、claim_checks.manuscript_location 与 evidence_quotes），做空白/引号/省略号归一化后回原文逐字匹配（支持 `...` 分段引文），并检查给定 `paragraph_id` 是否一致；`missing` 直接暴露伪造或改写引文。
5. `scripts/validate_result.py`：校验外层五字段、`sources` 版本登记与 `claim_checks` 台账字段/判定枚举/支持判定所需证据引文、finding 全字段、类型/检查项/严重度枚举、六类检查项覆盖、`suggestion` 四件套并拦截“加强论证/进一步完善”等空话、`needs_review` 与 evidence/quote-check 联动。
6. `scripts/render_report.py`：生成 `report.md`（总体结论与来源可靠性说明、来源版本登记表、主张—来源核验台账、覆盖表、按严重度排序的问题详情与修改建议），供人直接复核。
7. `references/audit-rules.md`、`references/source-version-rules.md`、`references/output-schema.md`、`resources/audit-lexicon.json` 把六类检查项、版本优先级与冲突判定（撤稿 > 更正 > 正式版 > 接收稿 > 预印本）、六档支持判定、严重度标准与防误报守卫显式化；引文全文不在材料内时标 `unverifiable/needs_review`，不武断判不支持。

## 好效果

在自拟合成论文（25 段、故意植入多类可核验问题，非评测固定案例）上的真实自测结果：

- 正确样例：12 条 finding 覆盖全部六类检查项与四类问题；另含 `sources` 版本登记与 6 条 `claim_checks` 台账（1 条引用全文缺失 `unverifiable`、5 条摘要/结果/讨论冲突或部分支持，均给出稿件与来源逐字引文及改写建议），演示摘要-正文样本量 90 vs 96、21% vs 1.3 个百分点、p=0.052 称显著、9.6 分因果断言等冲突如何进入台账并联动 finding；同时把“样本小、未设盲”已承认局限性排除在缺陷之外。
- 版本扫描测试：对匿名合成的同题预印本/正式版/更正材料，`scan_provenance.py` 识别出 2 个同研究文档、DOI/版本状态并分组，提示数字差异（90 vs 96、21% vs 1.3 pp）。
- `check_quotes.py`：38/38 quotes verified、0 missing、0 locator mismatch（findings、claim_checks 稿件短引与 evidence_quotes 全量校验）。
- `validate_result.py`：0 issues、0 warnings；`render_report.py` 正常产出 17,226 字符报告（含来源版本表与主张台账）。
- 坏样例（伪造 quote、空话建议、漏 `method_design` 覆盖、缺外层 `evidence`、缺 `claim_checks`/`sources`）：`validate_result` 均报出 issue 并逐条指出路径，验证了确定性兜底而非口头约束。
- 运行开销：全部脚本纯 Python 标准库、无网络请求，单次索引+校验均在秒级，适配 64 请求/900 秒评测预算。