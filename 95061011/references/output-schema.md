# result.json 输出字段规范（多文档比较与整合）

最终文件：`/app/output/result.json`；可读报告：`/app/output/report.md`；逐格表：`/app/output/comparison_matrix.csv`；运行日志：`/app/output/run-log.json`。

## 1. 外层结构（五字段必填）

```json
{
  "case_id": "workorder/case.json 中的 id 原样",
  "result": {
    "workorder_summary": {
      "question": "workorder 的核心比较问题",
      "comparison_goal": "目标/需回答的子问题",
      "required_documents": ["DOC_A", "DOC_B", "DOC_C"],
      "required_fields": ["material", "task", "metric", "units", "pollutant", "budget", "..."],
      "constraints": ["原文关键约束，如不得合并不同染料/数据集", "输出要求"],
      "raw_excerpt": "workorder 关键原文摘录（若有）"
    },
    "documents": [ { "...见 2..." } ],
    "comparison_matrix": [ { "...见 3..." } ],
    "comparability_assessment": [ { "...见 4..." } ],
    "synthesis": { "agreements": [], "conflicts": [], "unreported": [], "quantitative_synthesis": [] },
    "coverage": {"documents_covered": ["DOC_A","DOC_B"], "fields_completed": 14, "unreported_cells": 6, "limits": "..."}
  },
  "evidence": [
    {"type": "quote", "locator": "DOC_A P014 (p.3 Results)", "content": "原文短引…"},
    {"type": "audit_log", "locator": "/app/work/index/index.json", "content": "3 docs indexed; no extraction warnings"}
  ],
  "status": {"code": "success", "reason": ""},
  "uncertainties": ["DOC_C 未报告预算；不同染料不可合并；..."]
}
```

- `status.code` ∈ `success | partial | unable_to_determine | refused | failed`；非 success 写 `reason`。
- `documents` 必须覆盖所有相关 corpus 文档；每个元素至少含 `source_document_id`（与矩阵一致）与 `title`；建议带 `workorder_document_id`, `file_name`, `aliases` 便于与 index/workorder 对齐。
- `evidence` 至少 1 条对象/字符串。
- `uncertainties` 数组必填（可空），记录缺失文档、扫描件、图仅、单位/预算不可比、冲突未归因等。

## 2. documents 元素
```json
{
  "source_document_id": "DOC_A",
  "workorder_document_id": "DOC_A",
  "file_name": "docA_TiO2_MB.md",
  "aliases": ["docA", "TiO2-MB"],
  "title": "Visible-light photocatalytic degradation of methylene blue over TiO2",
  "study_type": "lab batch photocatalysis",
  "material": "TiO2 (anatase, P25)",
  "pollutant": "methylene blue (MB, cationic dye)",
  "dataset": "lab-prepared pure water",
  "notes": "canonical version; no duplicate found"
}
```
无关文档：`notes:"excluded_irrelevant: reason"` 并说明不进矩阵；多版本：`notes:"version A; canonical; another version DOC_A_v2 not double-counted"`。

## 3. comparison_matrix 行与单元格
```json
{
  "field": "removal_efficiency",
  "group": "metric",
  "definition": "去除率 R% = (C0−Ct)/C0×100，Ct 取指定时间点；是否扣除暗吸附以原文说明为准；单位 %；时间/条件随值记录",
  "values": [
    {
      "source_document_id": "DOC_A",
      "value": "98.2",
      "unit": "%",
      "comparison_condition": "MB 10 mg/L, catalyst 0.5 g/L, pH 7, 300 W Xe lamp visible light, 60 min, dark adsorption not stated",
      "reported": true,
      "paragraph_id": "P014",
      "quote": "removal efficiency reached 98.2% within 60 min under visible light",
      "note": ""
    },
    {
      "source_document_id": "DOC_B",
      "value": "not_reported",
      "unit": "",
      "comparison_condition": "",
      "reported": false,
      "paragraph_id": "",
      "quote": "",
      "note": "未报告 60 min 去除率；Results 仅给出速率常数 k，且未给时间序列"
    }
  ]
}
```
硬约束（validator 检查）：
- 每个 value 必有可解析的 `source_document_id`（必须是 documents/index 里存在的文档，或已在 documents.aliases 声明）；值非空（未报告用 `reported:false` + `value:"not_reported"` + `note` 说明，不能留空）；报告值必须有 `paragraph_id` 或 `source_locator`（表格可用 `table:2`，图注 `fig:3`）。
- 若给 `quote`，必须原文逐字（`check_quotes` 验证），可用 `...` 省略。
- 多条件/多污染物拆成多个 value 或数组并在 `comparison_condition` 逐项说明；不同污染物/染料不得合并在同一个 `value` 里求均值。
- 计算值加 `"derived": true, "formula": "...", "inputs": [{"source_document_id":"DOC_A","paragraph_id":"P014","value":"98.2"}]`。

## 4. comparability_assessment（六个维度必须齐全）
```json
{
  "dimension": "pollutant",
  "decision": "not_comparable",
  "comparable_groups": [],
  "noncomparable": ["DOC_A", "DOC_C"],
  "reason": "DOC_A 目标物为亚甲基蓝 (MB, cationic dye)，DOC_C 为罗丹明 B (RhB)；不同染料，按要求不得合并池化；仅可各自方向描述。",
  "evidence_locator": "DOC_A P006; DOC_C P005"
}
```
- `dimension` 必须含 `task`, `metric`, `units`, `material`, `pollutant`, `budget`（不适用可 `decision:"not_applicable"`，但必须有 reason）。其他维度可加 `dataset`, `sample`, `conditions` 等。
- `decision` ∈ `comparable | partially_comparable | not_comparable | not_reported | not_applicable`。
- `decision=comparable` 必须给非空 `comparable_groups`（每组文档 id 列表，≥2 才有分组意义；单篇组写清楚但 validator 仅检查非空）。
- `not_comparable / partially_comparable / not_reported / not_applicable` 必须写 `reason`。
- `noncomparable` 列出不可比文档 id（将被 validator 解析核对），原因写在 `reason`。
- 规则：`comparable_groups` 只能在所有关键维度对齐的文档间成立；不同数据集/染料/污染物/材料/单位口径绝不能列入同一 comparable group。

## 5. synthesis
```json
{
  "agreements": [
    {"statement": "在 DOC_A 与 DOC_B 相同条件（同染料、同剂量、同 60 min）下，改性材料去除率均高于对照",
     "source_document_ids": ["DOC_A", "DOC_B"],
     "basis_fields": ["removal_efficiency", "material"],
     "condition": "MB 10 mg/L, 0.5 g/L, visible light, 60 min",
     "locator": "DOC_A P014; DOC_B P021"}
  ],
  "conflicts": [
    {"topic": "可见光下改性 TiO2 是否优于对照",
     "positions": [
       {"source_document_id": "DOC_A", "position": "改性 TiO2 去除率 98.2% vs 对照 61.0%，显著更高", "paragraph_id": "P014", "quote": "..."},
       {"source_document_id": "DOC_C", "position": "改性 TiO2 在相同条件下去除率与对照无显著差异", "paragraph_id": "P019", "quote": "..."}
     ],
     "attribution": "condition",
     "explanation": "DOC_C 使用不同污染物（RhB）与更高初始浓度（50 mg/L），属条件/对象差异，不构成同条件冲突；在相同染料条件下不可比。",
     "status": "explained"}
  ],
  "unreported": [
    {"field": "budget", "documents": ["DOC_B", "DOC_C"], "impact": "无法进行成本比较/排名；仅 DOC_A 报告每升处理成本"},
    {"field": "stability_cycles", "documents": ["DOC_A"], "impact": "长期稳定性不可比"}
  ],
  "quantitative_synthesis": [
    {"comparable_group": ["DOC_A", "DOC_B"], "metric": "removal_efficiency", "statement": "2 篇同条件研究报告去除率 91.0%–98.2%", "n_docs": 2, "excluded_docs": ["DOC_C"], "reason_excluded": "染料/pollutant 不同，不合并"}
  ]
}
```
约束：
- `conflicts[]` 每条至少 2 个 `positions`，每个 position 有可解析的 `source_document_id` 与位置；`attribution` ∈ `sample|method|condition|metric|reporting|unresolved`；`status` ∈ `explained|unresolved`；`status=explained` 时 `attribution` 不能是 unresolved；`explanation` ≥8 字符。
- 冲突若实际是不可比而非同命题矛盾：在 explanation 明确说明“不是同条件冲突/不可比”，并确保对应维度写 `not_comparable`；不要把不可比当作结论冲突。
- 不可归因时 `attribution=unresolved`, `status=unresolved`，并写入 `uncertainties`。
- `unreported` 必须是数组（可为空但通常非空）；`agreements` 仅在可比组内成立。
- `quantitative_synthesis` 可选；若存在，必须只引用 `comparable_groups` 内文档，并列出 excluded_docs 与原因；禁止跨不可比组汇总。

## 6. coverage / run-log（建议）
```json
"coverage": {"documents_covered": ["DOC_A","DOC_B","DOC_C"], "fields_completed": 14,
             "unreported_cells": 5, "limits": "3/3 docs read; DOC_C budget not reported"}
```
`run-log.json`：
```json
{"case_id": "...", "inputs": [{"path": "/input/docA.pdf", "sha256": "...", "bytes": 123}],
 "index": {"documents": 4, "warnings": []},
 "commands": ["python3 .../index_sources.py /input --out-dir /app/work/index", "..."],
 "checks": {"quote_check": {"verified": 14, "missing": 0}, "validation": {"issues": 0, "warnings": 0}},
 "started_at": "ISO8601", "notes": "已读全部 3 篇 corpus；1 个冲突 unresolved"}
```

## 7. 最小示例（片段）
```json
{
  "dimension": "units",
  "decision": "partially_comparable",
  "comparable_groups": [["DOC_A", "DOC_B"]],
  "noncomparable": ["DOC_C"],
  "reason": "DOC_A 与 DOC_B 均为 % 去除率可直接比较；DOC_C 报告 pseudo-first-order k (min⁻¹) 而未报去除率，指标口径不同不可直接比大小，除非用原文数据重算。",
  "evidence_locator": "DOC_A P014; DOC_B P018; DOC_C P016"
}
```