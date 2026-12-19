# result.json 输出字段规范（逻辑与论证审查）

最终文件：`/app/output/result.json`；报告：`/app/output/report.md`；运行日志：`/app/output/run-log.json`。

## 1. 外层结构（五字段必填）

```json
{
  "case_id": "原文/任务中的 case id",
  "result": {
    "overall": {
      "verdict": "major_revision_recommended",
      "summary": "总体判断（≥2 句：主结论是否有证据支撑、主要问题类型、哪些局限已承认不重复计）",
      "main_claims": [
        {"claim_id": "C01", "text": "作者核心主张（含限定）", "location": "Abstract ¶P004",
         "claim_type": "author_claim", "strength": "causal"}
      ],
      "no_material_problem": false
    },
    "findings": [ { "...见下..." } ],
    "coverage": {
      "facets_checked": ["factual_verification", "citation_support", "method_design",
        "statistics_reporting", "argument_chain", "academic_norm", "cross_section_consistency"],
      "sections_checked": ["Abstract", "Introduction", "Methods", "Results", "Discussion", "References"],
      "not_checked": [{"facet": "academic_norm", "reason": "原文无伦理/声明栏目且任务未要求"}]
    }
  },
  "evidence": [
    {"type": "quote", "locator": "P024 / Discussion", "content": "原文短引…"},
    {"type": "audit_log", "locator": "/app/work/index/index.json", "content": "索引摘要与 warnings"}
  ],
  "status": {"code": "success", "reason": ""},
  "uncertainties": ["引文[2]全文未提供，其语义支持无法核实"]
}
```

- `case_id` 非空；`overall.main_claims` 既可为对象数组（推荐，含 claim_type），也可为字符串数组。
- `claim_type` ∈ `author_claim | cited_view | hypothesis | recommendation`；`strength` ∈ `observed | suggestive | causal | clinical | policy`。
- `status.code` ∈ `success | partial | unable_to_determine | refused | failed`；非 success 时写 `reason`（说明完成部分与限制）。
- `uncertainties` 必须是数组（无则 `[]`）。
- `evidence` 至少 1 条对象/字符串；记录关键原文对照与索引状态。

## 2. findings 单条字段（全部必填）

```json
{
  "id": "F01",
  "facet": "argument_chain",
  "type": "insufficient_evidence",
  "severity": "major",
  "severity_rationale": "主结论从 n=84、未设盲的 pilot 跳到“effective treatment”，影响主结论强度；但只需降级措辞与补限定，不需重做研究，故 major 而非 critical。",
  "location": {"section": "Discussion", "paragraph_id": "P026", "sentence_id": 1,
    "quote": "These results demonstrate that robot-assisted cognitive stimulation is an effective treatment for working memory decline."},
  "quote": "These results demonstrate that robot-assisted cognitive stimulation is an effective treatment for working memory decline.",
  "issue": "结论强度超出证据：pilot、完成者分析 84 人、8 周 n-back 替代终点、评估者未设盲，且无可扩展性数据，却写 demonstrate/effective treatment。",
  "evidence": "Methods P014 未设盲；Results P017 n=84；Discussion P026 第2句承认 small sample/lack of blinded outcome assessment；全文无 scalability 数据。",
  "impact": "误导读者认为已可临床推广；削弱主结论可信度与外部效度。",
  "suggestion": {
    "action": "soften_claim",
    "target": "Discussion ¶P026 第1句；Abstract ¶P005 同步",
    "revision_text": "改为“In this pilot sample, robot-assisted cognitive stimulation was associated with greater short-term improvement in n-back accuracy than an active control; larger blinded trials with clinical outcomes are needed before efficacy as a treatment can be established.” 摘要改为“may improve ... in a pilot setting”。",
    "verification": "全文检索 demonstrate/effective treatment，确认只保留在与设计强度匹配的句中；核对摘要与结论措辞一致。"
  },
  "logic_steps": "前提：84 名完成者 8 周 n-back 7.2→8.5 vs 对照 7.0→7.3；隐含假设：短期替代指标改善=临床治疗有效且可推广；结论：effective treatment/scalable。缺口：无盲法、无长期功能结局、无成本/可扩展性数据。",
  "claim_type": "author_claim",
  "impact_on_main_claim": "supports_downgrade",
  "confidence": "high",
  "status": "confirmed"
}
```

约束：
- `id` 唯一（F01、F02…）。
- `facet` ∈ `factual_verification | citation_support | method_design | statistics_reporting | argument_chain | academic_norm | cross_section_consistency`。
- `type` ∈ `factual_error | insufficient_evidence | norm_violation | suggestion`（与 severity=`suggestion` 对应时 type 也用 `suggestion`）。
- `severity` ∈ `critical | major | moderate | minor | suggestion` + `severity_rationale`（写：是否影响主结论/可修正性/可复现性）。
- `location`：`section` + `paragraph_id`（表格/图注可用 `table:1`/`fig:2`）+ 可选 `sentence_id` + `quote`；`quote` 必须原文逐字（可用 `...` 省略），与顶层 `quote` 相同。
- `issue` / `evidence` / `impact` 分开写、彼此不重复：issue=问题是什么；evidence=对照的原文位置/数字/逻辑规则；impact=对结论或可复现性的后果。
- `suggestion`：`action` ∈ `replace_sentence|add_evidence|soften_claim|fix_citation|add_limit|correct_number|add_definition|delete_sentence|restructure|other`；`target` 到句；`revision_text` 可直接采用（≥8 字；禁“加强论证/进一步完善/有待深入研究/strengthen the argument”）；`verification` 可操作。
- `confidence` ∈ `high|medium|low`；`status` ∈ `confirmed|needs_review`；仅原文证据明确时 confirmed；需全文/外部材料时 needs_review 并进 uncertainties。
- 可选 `logic_steps`、`claim_type`、`impact_on_main_claim` 用于承载五方向细节，建议对每条 major/critical 填 `logic_steps`（“前提→隐含假设→结论→缺口”）。

## 3. coverage
- 七个检查项（六类 + `cross_section_consistency`）必须全部出现在 `facets_checked` 或 `not_checked` 中（validator 检查）；真实未查的写 `{facet, reason}`，不得谎报。
- `sections_checked` 写实际读过的章节；读部分时如实说明并放入 uncertainties。

## 4. run-log.json
```json
{
  "case_id": "...",
  "inputs": [{"path": "/input/paper.pdf", "sha256": "...", "bytes": 123456}],
  "index": {"paragraphs": 48, "warnings": []},
  "commands": ["python3 .../index_sources.py /input --out-dir /app/work/index", "..."],
  "checks": {"quote_check": {"verified": 12, "missing": 0}, "validation": {"issues": 0, "warnings": 0}},
  "started_at": "ISO8601", "notes": "已读全文章节；引文[2]全文未提供"
}
```