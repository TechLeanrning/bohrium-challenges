# 提交说明：citation-fact-audit（challenge-cbe96f01）

## 好任务

这道题要求对论文做“引用与事实核验”的深度审查：发现问题、也给出证据。它贴近真实科研审稿/质检场景——不是让模型写一段泛泛评价，而是要求逐条给出位置、原文依据、判定、严重度与可执行修改建议，并区分事实错误、证据不足、规范问题与建议性意见，不能把有意对照、明确假设、转述他人观点误判为缺陷，也不能凭空补结论。评测用真实论文与多个固定案例，区分度来自证据是否可回查、引用是否真正支持结论、以及是否少而准，而不是堆砌问题数量。

## 好作品

`citation-fact-audit` 采用“读原文 → 段级索引 → 台账式核查 → 去误报复核 → 结构化输出 → 确定性校验”的流水线：

1. `scripts/index_sources.py`：纯标准库抽取 PDF/DOCX/Markdown/TXT/HTML/CSV/JSON 等，生成带 `P001…` 段落号、章节、页码的 `index.json` 与便于通读的 `docs/*.txt`；PDF 无文本层/抽取失败会显式 warning，提示扫描件需视觉/OCR，不假装读完。
2. `scripts/check_quotes.py`：递归提取 `result.json` 中所有 `quote`，做空白/引号/省略号归一化后回原文逐字匹配（支持 `...` 分段引文），并检查给定 `paragraph_id` 是否一致；`missing` 直接暴露伪造或改写引文。
3. `scripts/validate_result.py`：校验外层五字段（`case_id/result/evidence/status/uncertainties`）、finding 全字段、类型/检查项/严重度枚举、六类检查项覆盖、`suggestion` 必须带 `target/revision_text/verification` 且拦截“加强论证/进一步完善”等空话、`needs_review` 与 evidence/quote-check 联动。
4. `scripts/render_report.py`：生成按严重度排序的 `report.md`（总览、覆盖表、问题总表、逐条引文/依据/影响/替换建议/核对方式），供人直接复核。
5. `references/audit-rules.md`、`references/output-schema.md`、`resources/audit-lexicon.json` 把六类检查项（事实核验、引用支持、方法设计、统计报告、论证链、学术规范）、引用支持四档（完整/部分/不支持/无法判定）、严重度标准与防误报守卫显式化；SKILL 固定要求“引文全文不在材料内时不得武断判不支持，标 `cannot_determine/needs_review`”。

## 好效果

在自拟合成论文（25 段、故意植入多类可核验问题，非评测固定案例）上的真实自测结果：

- 正确样例：12 条 finding 覆盖全部六类检查项与四类问题（事实错误/证据不足/规范问题/建议），含摘要-正文样本量矛盾（90 vs 96）、百分比算错（32/43 标 72.1%）、p=0.052 被称显著、讨论效应量 9.6 vs 1.3 个百分点、引文 [1] 被误述为“逆转 80% 痴呆”、[3] 未被引用、缺失数据/利益声明、因果外推等；同时把“样本小、未设盲”已承认局限性排除在缺陷之外。
- `check_quotes.py`：24/24 quotes verified、0 missing、0 locator mismatch（finding.quote 与 location.quote 双重校验）。
- `validate_result.py`：0 issues、0 warnings；`render_report.py` 正常产出 13,531 字符报告。
- 坏样例（伪造 quote、空话建议、漏 `method_design` 覆盖、缺外层 `evidence`）：`check_quotes` 报 2 missing，`validate_result` 报 6 issues 并逐条指出路径，验证了确定性兜底而非口头约束。
- 运行开销：全部脚本纯 Python 标准库、无网络请求，单次索引+校验均在秒级，适配 64 请求/900 秒评测预算。