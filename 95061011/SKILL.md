---
name: cross-paper-comparison
description: 多文档比较与整合：读取 comparison-workorder 与全部 corpus 论文，建立统一字段共同比较矩阵（每格带 source_document_id、paragraph_id 与原文短引），在 task/metric/units/material/pollutant/budget 维度先做可比性判定再综合，保留全部不可比与未报告条件，输出可复核的一致性、冲突归因、证据与结构化结果。
---

# 多文档比较与整合（cross-paper-comparison）

## 1. 适用与不适用

**适用**：给定 `/input/comparison-workorder.json` 与多篇论文/文档，要求围绕同一研究问题比较对象、数据、方法、条件、指标、结论与局限，输出可逐格回查的比较矩阵与综合结论。尤其适用于催化/环境/材料/生物等需要对齐 **task、metric、units、material、pollutant、budget** 后再做定量综合的题目。

**不适用**：单篇论文摘要、文献综述代写、替作者补数据。**单篇摘要不构成多文档比较**：矩阵与综合必须至少跨两篇文档逐格对照。
**硬性要求**：对得齐（统一字段定义）、填得准（值来自所标论文且随值记录单位/条件/口径）、说得清（一致/冲突归因到样本/方法/条件/指标/报告）、查得回（每格回到 `source_document_id + paragraph_id + 原文短引`）。**不得把不同数据集、不同污染物/染料、不同材料或不同评价口径直接合并（pool）**；不可比与未报告条件必须保留在结果中，不能静默丢弃。

## 2. 工作流程

设 `SKILL_DIR` 为 Skill 目录（评测环境 `/skills/weekly-skill`；或本文件所在目录）。

### Step 1 读 workorder 与清点 corpus
1. 读 `/input/comparison-workorder.json`（以及 `/input/task.md`、`/input/case.json` 如存在）。提取并记入 `workorder_summary`：
   - 研究问题/目标、必须回答的子问题与输出格式要求；
   - 指定文档列表及其 `source_document_id`（若 workorder 给出）；
   - 指定比较字段/指标/条件、要求比较的组或子集；
   - 任何单位、预算、统计综合或“不可合并”约束。
   - workorder 结构未知（键名可能变化）：按内容读取，不假设固定键名；把原文关键约束原样摘入 `workorder_summary`。
2. 索引全部输入：
```bash
python3 "$SKILL_DIR/scripts/index_sources.py" /input --out-dir /app/work/index
```
得到 `index.json`、`docs/<doc_id>.txt`（每段 `[P012|p.3|Results] text`）。看 warnings：扫描 PDF/无文本层 → 需 OCR/视觉；仍无法读则记 `uncertainties` 与 `partial/unable_to_determine`。
3. 建立文档映射：`workorder source_document_id ↔ index document_id/file_name`；写入 `result.documents[]`（可含 `aliases`/`file_name`/`workorder_document_id` 帮助回查）。workorder 指定但缺失的文件 → 写入 `uncertainties` 且 `status=partial`；index 中多余文件：判断相关性，不相关记入 `uncertainties` 不混入矩阵。
4. 若发现同一论文的多版本（相同 DOI/标题/作者，或 preprint vs published）：在 `documents` 写明版本，选 canonical 版本用于主矩阵，另一版本只在差异可能影响数值时作为独立列并注明“同一研究不同版本，不重复计为独立证据”。

### Step 2 定义统一字段字典
- 以 `resources/field-dictionary.json` 为起点，按 workorder 增删字段；每个字段**只定义一次**，写入矩阵行的 `definition`（计算式/口径/单位/时间窗/适用条件/抽取规则）。
- 必覆盖七组：研究对象、数据来源/数据集、方法设置（含对照/基线）、实验条件、评价指标、主要结论、局限性；并明确六个可比性维度：`task, metric, units, material, pollutant, budget`（不适用也要显式列出并说明）。
- 同义指标不合并：先写清各自定义/公式/单位；只有确认等价并给出转换时才可放同一可比组。

### Step 3 逐篇抽取（逐格落原文）
- 先通读每篇 `docs/*.txt`（不要只看摘要）；按字段为每篇填值。每个矩阵单元格对象必须含：
  `source_document_id`, `value`, `unit`, `comparison_condition`（温度/pH/光照/剂量/时间/数据集划分等）, `reported`(true/false), `paragraph_id`（index 的 Pxxx；表格用 `table:N` 或页内定位）, `quote`（原文逐字短引，≤200 字，可用 `...`）, `note`。
- 报告值：数值原样（含单位、均值±误差、n、范围、p/显著性、效率/去除率/速率常数等）；**不换算单位就别改数；换算必须记录原值、换算公式、系数与来源**，并在 `note` 写 `derived: converted from X by factor`。
- 未报告：`reported:false`, `value:"not_reported"`, `note` 写“未报告什么/查了哪些位置”，**不得留空、猜值或从图表读数冒充原文数字**；只在图/图中的数值无法从文本确认时写 `status:"unclear"` + note "figure-only, text has no numeric value"。
- 多值/多条件（如多个染料、多个 pH、多个投加量）：不要压成单一值；拆成条件行或在 `value` 用数组并逐值标 `condition` / 对应 `paragraph_id`。若论文报告多个 pollutant，各 pollutant 独立格，绝不混池。
- 结论方向与强度：记录 `direction`（higher/lower/positive/negative/no_difference/mixed）与 `strength`（significant/descriptive/claim_only）及 `metric`, `comparator`（vs 什么基线/对照），避免把“略高”误读为“显著优于”。

### Step 4 两级对齐与可比性闸门（定量综合前必须完成）
见 `references/comparison-rules.md`。逐维度填写 `result.comparability_assessment[]`：
- 维度=`task`：各文任务定义/目标是否同一（降解 vs 吸附 vs 检测；去除率 vs 矿化率；不同目标产物/基质）。
- `metric`：指标定义/公式/时间点/归一化（去除率 vs 速率常数 k vs 容量 qe；去除率以初始浓度还是峰值计；是否考虑吸附暗吸附校正）。
- `units`：能否直接比较；可转换则给换算因子并列原值+换算值；不可转换→不可比。
- `material`：催化剂/吸附剂化学组成、晶型、掺杂/负载、剂型、比表面积不同不能视为同材料；同名不同合成批次需标注。
- `pollutant`：目标污染物/染料/基质/浓度不同（如不同染料、不同 VOCs、不同实际废水）不可合并池化；同族也须原文证明等价。
- `budget`：成本口径（CAPEX/OPEX、每 L/每 mol/每次循环、币种、年份、规模、能源价格）；币种/年份/边界不一致不得直接比较或换算（除非 workorder 给换算）；未报告则 `not_reported` 并排除出成本比较。
- 每个维度给出 `decision`: `comparable | partially_comparable | not_comparable | not_reported | not_applicable`；`comparable_groups`: 只有所有关键维度一致的文档组才列入；`noncomparable`: 列出不可比文档/对，`reason` 写明具体差异与证据位置。
- **闸门规则**：任何维度 `not_comparable` 或关键条件缺失 → 不得定量合并（不得求平均、比大小、排名、做元分析或用统一数值表排名）；只能做定性方向对照或分亚组描述；未报告条件保留 `not_reported`。**不同数据集与不同染料（unlike datasets or dyes）绝不 pool**（任务明确要求）。

### Step 5 综合：一致、冲突与未报告
写入 `result.synthesis`：
- `agreements`：只在相同的 `comparable_groups` 内总结；每条注明支持文档、字段/指标、条件、定位；若组内仅一篇文档不叫 agreement。
- `conflicts`：每条含 `topic`, `positions`（≥2 篇，各含 source_document_id、position/主张、paragraph_id、quote）、`attribution`（`sample|method|condition|metric|reporting|unresolved`）、`explanation`、`status`（`explained|unresolved`）。
  - 若差异源于条件/材料/污染物/指标口径不同：标 `attribution=condition|metric|material…` 并在 `explanation` 说明“不是同条件矛盾，而是不可比”；
  - 样本/方法/报告原因须引用原文证据；
  - 无法归因时 `attribution=unresolved`, `status=unresolved`，写入 `uncertainties`，不得硬编原因。
- `unreported`：按字段/条件列出哪些文档未报告、因此哪些比较做不了；重要但缺失的条件（如单位、预算、对照）必须在列。
- 可附 `quantitative_synthesis`（可选）：仅列 `comparable_groups` 内的范围/计数（如 2/4 篇在相同条件下报告 removal >90%），不能跨不可比组汇总，注明分子/分母与纳入文档。

### Step 6 输出、渲染与校验
写 `/app/output/result.json`（契约见 `references/output-schema.md`），再运行：
```bash
python3 "$SKILL_DIR/scripts/check_quotes.py" --index /app/work/index/index.json \
  --result /app/output/result.json --out /app/work/quote-check.json
python3 "$SKILL_DIR/scripts/validate_result.py" --result /app/output/result.json \
  --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
  --mode multidoc --out /app/work/validation-report.json
python3 "$SKILL_DIR/scripts/render_report.py" --result /app/output/result.json \
  --mode multidoc --out /app/output/report.md
```
`render_report.py` 同时写 `/app/output/comparison_matrix.csv`（UTF-8 BOM，便于逐格核对/复用）。`check_quotes` 报 `missing` 必须回原文改 quote 或删除；`validate_result` 报 `ISSUE`（如漏 corpus 文档、某格缺 paragraph_id、漏六个可比性维度、不可比组被标 comparable、冲突无归因）逐条修正重跑。最后写 `/app/output/run-log.json`（输入 sha256、命令、已读文档、未报告/不确定项）。

## 3. 输出契约（外层五字段固定）

`/app/output/result.json`：
- `case_id`：workorder/case.json 的 id 原样。
- `result`：
  - `workorder_summary`：`{question, required_documents, required_fields, comparison_goal, constraints}`（把 workorder 关键约束原样摘录）。
  - `documents[]`：`{source_document_id, workorder_document_id?, file_name?, aliases?, title, study_type?, material?, pollutant?, dataset?, notes?}`；所有相关 corpus 文档必须在列。
  - `comparison_matrix[]`：每行 `{field, group("object|data|method|condition|metric|conclusion|limitation|comparability"), definition, values[]}`；每个 value 至少 `{source_document_id, value, unit, comparison_condition, reported, paragraph_id, quote, note}`（未报告时 reported:false + note；`status:"unclear"` 可用）。建议 10–20 行覆盖七组 + 六维度。
  - `comparability_assessment[]`：必须含六个维度（task/metric/units/material/pollutant/budget；不适用也要列），每项 `{dimension, decision, comparable_groups, noncomparable, reason, evidence_locator?}`。
  - `synthesis`：`{agreements[], conflicts[], unreported[], quantitative_synthesis?}`；`conflicts[]` 每条 `{topic, positions[], attribution, explanation, status}`。
  - `coverage`（建议）：`{documents_covered, fields_completed, unreported_cells, limits}`。
- `evidence`：对象数组（≥1）`{type:"quote|table|reference|audit_log", locator:"DOC + Pxxx", content:"…"}`。
- `status`：`{code:"success|partial|unable_to_determine|refused|failed", reason:""}`。
- `uncertainties`：字符串数组（缺失文档/扫描件/图仅/工作订单未指定条件/冲突无法归因/单位或预算不可比）。

## 4. 异常处理

| 情况 | 处置 |
|---|---|
| PDF 扫描件/解析失败 | 尝试已有 OCR/视觉读取；仍失败则在对应格 `reported:false, status:"unclear"` + note，`status.code=partial`，`uncertainties` 说明缺哪篇/哪些页，不猜数据 |
| workorder 指定文档缺失 | 不编造该文档内容；`documents` 标注缺失或无，`uncertainties` 说明，status=partial，矩阵中该 id 不出现假值 |
| 出现无关论文/多版本 | 无关文档在 `documents.notes` 标 `excluded_irrelevant` 并说明理由，不进矩阵；多版本保留 canonical + 版本说明，不重复计证据 |
| 单位不一致 | 可换算：原值 + 因子 + 换算值；不可换算：`units` 维度 `not_comparable`，仅定性比较 |
| 污染物/染料/材料/数据集不同 | 一律 `not_comparable`/`do_not_pool`（记录在 noncomparable + reason），分亚组列出各自结果；**不合并池化** |
| 预算币种/年份/边界不同或未报告 | 不直接换汇/跨年比较；标 `partially_comparable`/`not_reported`，保留原币种与年份；成本排名仅在同口径子集内 |
| 结论冲突无法归因 | conflict `attribution=unresolved`, `status=unresolved`，写入 `uncertainties` + 需补充哪些信息 |
| 仅单篇文档/所有文档都不相关 | 不伪造多文档比较；`status.code=unable_to_determine` 或 partial，说明不足以比较 |
| 超长/超时 | 先保存已抽文档与已验证矩阵的 result.json（partial），在 `coverage.limits` 写明已读/未读文档与字段；不得声称全部完成 |

## 5. 效率预算（64 请求 / 900 秒）

- 一次索引全部 `/input`；顺序读每篇 `docs/*.txt`（先读标题/摘要/方法/结果表/结论），用 `/app/work/notes/<doc>.md` 记字段-段落映射再统一填矩阵。
- 先写 `documents` 与 `comparison_matrix` 骨架（字段定义先定好），逐篇补值；每次写完校验脚本可快速发现漏文档/漏定位。
- 目标 12–20 个字段行 × 每篇 doc 的格；宁可每格准确可回查，不要堆无用字段；冲突/不可比/未报告必须显式记录。
- 先保存 result.json 初稿再增量完善；不要等全部完美才落盘。

## 6. 交付前自查（10 条）

1. 已读 workorder 与**每一篇** corpus 文档；`documents` 覆盖全部相关文档，缺失/无关/多版本都有说明。
2. 每条字段有统一 `definition`（口径/公式/单位/条件），不是各写各的。
3. 每个报告值有 `source_document_id` + `paragraph_id`（表格/图注有定位）+ 单位 + 比较条件；`check_quotes` 0 missing。
4. 未报告值写 `reported:false` + `note`，不留空、不猜数、不从图臆读。
5. 六个可比性维度齐全（task/metric/units/material/pollutant/budget，含 not_applicable/not_reported 理由）；`comparable_groups` 只含真正同条件文档。
6. 未把不同数据集/染料/污染物/材料/单位口径 pool 或排名；不可比组保留在 noncomparable 且综合只在可比子集内做。
7. 冲突都有至少两方位置 + `attribution` + `explanation` + `status`；无法归因标 unresolved 并进 uncertainties。
8. `unreported` 保留所有关键缺失条件及其对比较的影响。
9. `status.code` 与完成度一致；`uncertainties` 包含解析限制、图仅、单位/预算边界、缺失文档。
10. `validate_result` 0 ISSUE；已生成 `report.md` 与 `comparison_matrix.csv`、`run-log.json`。

## 7. 资源清单

- `references/comparison-rules.md`：四原则落地、六维可比性判定细则、单位/预算处理、结论归因、不可比/未报告保留、复用与复核。
- `references/field-dictionary.md`：统一字段定义（七组 + 六维）、允许值、抽取规则、常见坑（染料/材料/指标/预算）。
- `references/output-schema.md`：result.json 各字段规范与完整示例片段。
- `references/self-check.md`：交付前自查。
- `resources/field-dictionary.json`：机读字段字典/可比性维度/归因枚举/通用单位换算表。
- `scripts/index_sources.py`、`check_quotes.py`、`validate_result.py`（默认 multidoc）、`render_report.py`（额外导出 comparison_matrix.csv）。
- `examples/`：合成 workorder + 3 篇合成论文 + 示例输出（**非固定案例答案**）。