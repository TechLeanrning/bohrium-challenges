# result.json 输出字段规范

最终文件：`/app/output/result.json`；人类可读报告：`/app/output/report.md`；运行日志：`/app/output/run-log.json`。

## 1. 外层结构（必须全部出现）

```json
{
  "case_id": "case 中的 id 原样",
  "result": {
    "overall": {
      "verdict": "overall judgment in one line",
      "summary": "总体判断（≥2 句）",
      "main_claims": ["作者核心主张1（含位置）", "核心主张2"],
      "source_reliability_summary": "来源等级/版本差异/更正撤稿/引文可得性说明（≥1句）",
      "no_material_problem": false
    },
    "sources": [ { ...见下 2.1... } ],
    "claim_checks": [ { ...见下 2.2... } ],
    "findings": [ { ...见下... } ],
    "coverage": {
      "facets_checked": ["factual_verification", "citation_support", "method_design",
                         "statistics_reporting", "argument_chain", "academic_norm"],
      "sections_checked": ["Abstract", "Introduction", "Methods", "Results", "Discussion", "References"],
      "not_checked": [ {"facet": "可选，若某类没查", "reason": "原因"} ]
    }
  },
  "evidence": [
    {"type": "quote", "locator": "P012 / p.3 Results", "content": "原文短引…"},
    {"type": "reference", "locator": "Ref.[12]", "content": "条目内容/与正文对比说明"},
    {"type": "audit_log", "locator": "/app/work/index/index.json", "content": "索引进度与warnings摘要"}
  ],
  "status": {"code": "success", "reason": ""},
  "uncertainties": ["引文[7]全文未提供，其支持程度无法核实"]
}
```

- `case_id`：字符串，非空；若 case.json 有 id/task_id 就原样用。
- `status.code`：`success|partial|unable_to_determine|refused|failed`；非 success 时 `reason` 必须写明原因和已完成部分。
- `uncertainties`：字符串数组（无则 `[]`）。记录材料缺失、**引文全文不可得导致无法判定支持性**、扫描件限制、范围外章节等。
- `evidence`：对象数组（或字符串），至少 1 条；每条尽量含 `type/locator/content`。
- `overall.no_material_problem`：仅当确实未发现实质问题时为 `true`，不得为省事设 true。

## 2.1 sources[]（来源与版本登记，全部必填）

```json
{
  "document_id": "doc2",
  "file_name": "paper_preprint.pdf",
  "study_id": "S1",
  "source_role": "cited_source",
  "version_type": "preprint",
  "version_identifier": "bioRxiv 2023.05.12.540123v1 / 2023-05-12",
  "is_cited_by_manuscript": true,
  "notes": "稿件正文引用的是该预印本；另一输入 doc3 为正式版，doc4 为更正"
}
```
- `document_id` 必须与 index 中的 id 一致且不重复；`source_role` ∈ `manuscript|cited_source|supplement|dataset|other`。
- `version_type` ∈ `preprint|published|accepted_manuscript|correction|erratum|retraction|supplement|dataset|other`。
- `study_id`：同一研究不同版本共用同一 ID（S1/S2…），用于防止把版本当独立文献；`version_identifier` 写 DOI/arXiv/bioRxiv ID/期刊卷期/年份/版本号（从原文读，勿编造）。
- `is_cited_by_manuscript`：该文档是否被待审稿件引用/作为版本对照；`notes` 记录版本差异与待核对点。

## 2.2 claim_checks[]（主张—来源核验台账，全部必填，核心）

```json
{
  "claim_id": "C01",
  "claim_text": "作者在该句中断言干预组较对照组降低 32% 并声称已由正式版证实。",
  "manuscript_location": {
    "document_id": "doc1",
    "section": "Abstract",
    "paragraph_id": "P002",
    "quote": "intervention reduced risk by 32% (OR 0.68, 95% CI 0.51-0.90)"
  },
  "cited_source_ids": ["doc2", "doc3"],
  "support_status": "conflicting",
  "explanation": "预印本报告 32%，但正式版更正后为 21%（OR 0.79）；稿件只引预印本却写成已证实，数字与版本均与正式版/更正冲突。",
  "evidence_quotes": [
    {"document_id": "doc2", "paragraph_id": "P017", "quote": "risk was reduced by 32% (OR 0.68)", "note": "预印本数字，稿件据此"},
    {"document_id": "doc4", "paragraph_id": "P003", "quote": "the corrected risk reduction is 21% (OR 0.79)", "note": "更正后的正式版数字"}
  ],
  "version_checked": "doc2=preprint v1; doc3=published; doc4=correction 2024-02",
  "recommendation_status": "rewrite",
  "finding_id": "F01"
}
```
约束：
- `claim_id` 唯一（C01…）；`claim_text` ≥10 字；`manuscript_location` 必含 `document_id`、`paragraph_id`（可用 `table:2`/`fig:3`）和逐字 `quote`（≥6 字，可被 `check_quotes` 验证）。
- `cited_source_ids` 非空数组；`support_status` ∈ `fully_supported|partially_supported|unsupported|conflicting|insufficient_evidence|unverifiable`（对应 完全支持/部分支持/不支持/冲突/缺证/无法判定）。
- `explanation` ≥15 字，说明为什么是该判定（对象/范围/数字/版本差异）。
- `evidence_quotes` 数组：`{document_id, paragraph_id?/page?, quote, note}`；`fully_supported|partially_supported|unsupported|conflicting` 必须至少 1 条来源逐字引文；`insufficient_evidence` 要说明来源缺哪个字段/指标；`unverifiable` 要说明缺哪份材料。来源引文同样会被 `check_quotes` 验证。
- `version_checked` ≥3 字：写明比对过的版本/文档 ID；没有多版本也要写“仅有正式版 doc1，无其他版本”。
- `recommendation_status` ∈ `none|rewrite|add_evidence|cannot_determine`：完全支持用 `none`；部分支持/不支持/冲突用 `rewrite` 或 `add_evidence`；缺证/无法判定用 `cannot_determine`（或 `add_evidence`）。
- `finding_id`：需要修改/补证的问题条目填对应 findings[].id；纯完全支持可省略。
- 覆盖要求：所有带引用的句子、摘要/结论核心量化主张、涉及版本差异或“首次/已证实”表述的句子都应进入台账。

## 2. findings 单条字段（全部必填）

```json
{
  "id": "F01",
  "facet": "citation_support",
  "type": "factual_error",
  "severity": "major",
  "severity_rationale": "被引文献结论为相关性，原句写成因果且用于支撑主要结论，影响核心解释，但可通过改写降级而不推翻数据。",
  "location": {
    "section": "Discussion",
    "paragraph_id": "P030",
    "sentence_id": 2,
    "quote": "与原文逐字一致的短引（≤200字符，可用 ... 连接不连续片段）"
  },
  "quote": "与 location.quote 相同的逐字短引",
  "issue": "一句话指出问题（≥12 字）：哪里与什么矛盾/缺什么",
  "evidence": "判断依据（≥8 字）：对照的原文/数字/引文条目/统计规则",
  "impact": "对结论、可复现性或可信度的影响（≥8 字）",
  "suggestion": {
    "action": "soften_claim",
    "target": "§Discussion ¶P030 第2句",
    "revision_text": "可执行的替换/补写文本（≥8 字；不要写“建议加强论证”）",
    "verification": "改完如何核对（如对照 Ref.[7] 原文/重算百分比/对齐 Table 2）"
  },
  "confidence": "high",
  "status": "confirmed"
}
```

约束：
- `id` 唯一（F01、F02…）。
- `facet` ∈ `factual_verification | citation_support | method_design | statistics_reporting | argument_chain | academic_norm`。
- `type` ∈ `factual_error`（事实错误：矛盾/错报）｜`insufficient_evidence`（证据不足：现有证据撑不起结论）｜`norm_violation`（规范问题）｜`suggestion`（建议性意见：无错但可更好）。
- `severity` ∈ `critical | major | moderate | minor | suggestion`，并有 `severity_rationale` 说明是否影响主结论/可修正性/可复现性；`suggestion` 类型用 `severity=suggestion` 或 `minor`，不要用 critical。
- `location`：`document_id`（多文档时必写）、`section`（Abstract/Introduction/Methods/Results/Discussion/Conclusion/References/Table 2 等）、`paragraph_id`（index 里的 P001…；表格/图注可用 `table:2`/`fig:3`）、`sentence_id`（可选，从 1 起）、`quote`。
- `quote` 必须**逐字**来自原文（可用 `...` 省略中间），与 `location.quote` 一致；不要把改写/摘要/翻译写成 quote。
- `issue/evidence/impact` 分开写，不要把三者揉成一段；`evidence` 要能指向原文另一处或规则。
- `suggestion.action` ∈ `replace_sentence|add_evidence|soften_claim|fix_citation|add_limit|correct_number|add_definition|delete_sentence|restructure|other`；必须给 `target`、`revision_text`（或 `steps` 列表）与 `verification`，禁止“建议加强论证/进一步完善/有待深入研究”式空话。
- `confidence` ∈ `high|medium|low`；`status` ∈ `confirmed|needs_review`。
- 仅对已有原文证据的问题用 `confirmed`；需外部材料或人工确认用 `needs_review`（并在 `uncertainties` 说明）。

## 3. coverage 说明
- `facets_checked` 至少列出实际检查过的；若某类未查（如无统计方法可查），在 `not_checked` 以 `{facet, reason}` 明确说明——validator 要求六类都出现在二者之一。
- `sections_checked` 写实际读过的章节；若只读了部分（如只读摘要+结果），如实写并放入 `not_checked` 或 `uncertainties`。

## 4. run-log.json（建议）
```json
{
  "case_id": "...",
  "inputs": [{"path": "/input/paper.pdf", "sha256": "...", "bytes": 123456}],
  "index": {"paragraphs": 48, "warnings": ["..."]},
  "provenance": {"documents": 4, "same_study_groups": 1, "version_conflicts": 1},
  "checks": {"quote_check": {"verified": 8, "missing": 0},
             "validation": {"issues": 0, "warnings": 1}},
  "commands": ["python3 .../index_sources.py /input ..."],
  "started_at": "ISO时间", "artifact": "/app/output/result.json"
}
```

## 5. 最小示例（片段）
```json
{
  "id": "F03",
  "facet": "statistics_reporting",
  "type": "factual_error",
  "severity": "moderate",
  "severity_rationale": "摘要与结果中同一干预组样本量不一致，影响读者判断统计功效，但主结论方向不变，可通过核对原始记录修正。",
  "location": {"section": "Abstract", "paragraph_id": "P002", "quote": "n = 90 participants were randomized"},
  "quote": "n = 90 participants were randomized",
  "issue": "摘要写随机分配 n=90，而 Results P014 与 Table 1 均写 n=96（84 完成随访）。",
  "evidence": "Results P014 原文：“A total of 96 participants were enrolled...”；Table 1 合计 96，亚组 48+48=96。",
  "impact": "样本量前后矛盾会削弱对随机化与失访处理（90 vs 84）的信任，并让读者无法核对统计功效。",
  "suggestion": {"action": "correct_number", "target": "Abstract P002 第2句",
    "revision_text": "将“n = 90 participants were randomized”改为与 Table 1 一致的随机化样本量，并单独写明完成随访人数（如 n = 84）。",
    "verification": "核对 Table 1 与 Results 的入组/随机/完成随访三步流程图数字后统一全文。"},
  "confidence": "high",
  "status": "confirmed"
}
```