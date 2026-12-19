---
name: argument-logic-audit
description: 论文逻辑与论证审查：抽取作者主张并区分他人观点/假设情形，检查证据是否支撑结论、推理链是否跳跃或混淆相关与因果、章节与图表前后是否一致，输出带原文短引、位置、类型、严重度与可执行修改建议的结构化问题清单。当任务要求审查论文逻辑、论证链、证据支撑、前后一致性或给出有依据的修改建议时使用。
---

# 论文逻辑与论证审查（argument-logic-audit）

## 1. 适用与不适用

**适用**：对论文做“论点—证据—推理—表达一致性”的深度审查，发现问题也给出证据。要求覆盖五个方向：①论点/主张抽取（区分作者主张、引用他人观点、假设情形）；②证据支撑核查（结论是否超出数据、引用是否不支持）；③推理链完整性（跳跃、隐含假设、替代解释、相关/因果混用）；④章节衔接与前后一致（摘要-正文-图表-结论）；⑤严重度判断与修改建议（是否影响主结论/可修正/可复现）。

**不适用**：纯语言润色、翻译、文献综述代写、替作者补写数据。不能凭摘要片段猜全文结论；材料不足时标 `needs_review` 或 `insufficient_evidence`，不硬判。

**最高原则**：只报有原文依据的逻辑/论证/一致性问题；精确定位到段落；**区分“作者主张 / 引文他人观点 / 假设或示例 / 作者已承认的局限”**，不把后三者误判为作者缺陷；不虚构数据或文献。

## 2. 工作流程

设 `SKILL_DIR` 为 Skill 目录（评测环境 `/skills/weekly-skill`；或本文件所在目录）。

### Step 1 读任务
读 `/input/case.json`、`/input/task.md`，确认 `case_id`、待审论文文件、任务特别要求（例如要求列主张清单或限定审查方向）。

### Step 2 建段级索引（必须）
```bash
python3 "$SKILL_DIR/scripts/index_sources.py" /input --out-dir /app/work/index
```
输出 `/app/work/index/index.json` 与 `docs/<id>.txt`（每段 `[P012|p.3|Results] text`）。先看 warnings：PDF 无文本层（扫描件）→ 需视觉/OCR；读不了就 `status.code=partial/unable_to_determine` 并说明未读页，不得假装读完。超长时按“摘要、引言末、方法/结果（含图表注）、讨论、结论”优先读，coverage 如实记录。

### Step 3 论点台账（写 `/app/work/claims.md`）
逐节列出（每条含位置 Pxxx + 短引）：
1. **作者核心主张**（abstract/conclusion 各列，标限定条件：人群、范围、强度词）；
2. **次要主张/机制解释/推荐做法**；
3. **引用他人观点**（带引用编号，标 `cited_view`，不是作者主张）；
4. **明确标注的假设/示例/模型设定/未来计划**（标 `hypothesis`/`example`，不是事实断言）；
5. 支撑每项主张的**前提/数据/引文**与所依赖的**隐含假设**（warrant）。

### Step 4 按五方向 + 六类检查项核查
必须过一遍全部方向，并在 `result.coverage` 记录（`facets_checked` 与 `not_checked`）；`facets_checked` 应至少覆盖：
`claim_extraction`（可用 `argument_chain` 汇总，但建议 finding 的 facet 用 canonical 值，见输出契约）、`evidence_support`、`reasoning_chain`、`cross_section_consistency`，以及任务通用六类 `factual_verification, citation_support, method_design, statistics_reporting, argument_chain, academic_norm`。**注意：本 Skill 的 finding.facet 允许值 = 六类 + `cross_section_consistency`；validator 要求这 7 个在 coverage 中都出现（checked 或 not_checked）。**

核查细则见 `references/logic-rules.md`，核心清单：
1. **论点抽取**：主张是否明确、可检验；结论与假设是否混淆；作者主张 vs 他人观点 vs 假设示例是否被自己混用。
2. **证据支撑**：结论强度是否超出数据（pilot/小样本/观察性/单一模型/替代终点写成确证或临床推荐）；选择性报告、只引支持自己的结果、把引用文献没说的内容算成共识；引文全文不可得时不武断判“不支持”。
3. **推理链**：
   - 跳跃：前提与结论之间缺桥（如基线差异→归因干预；短期替代指标→长期功能）；
   - 隐含假设未检验（如剂量线性、测量等效、依从性固定）；
   - 替代解释未排除（回归均值、安慰剂/霍桑、选择偏倚、共同原因、反向因果）；
   - 相关写成因果（“相关/伴随”升为“导致/是…的原因”）；
   - 过度概括（动物→人、单一亚组→总体、post-hoc 亚组→确证结论）；
   - 循环论证、稻草人、虚假两难、幸存者偏倚、基数忽略。
4. **章节一致性**：摘要/引言/结果/讨论/结论之间方向、强度词、数字、样本、限定条件一致；正文与图表/表注一致；假设与检验是否对应；结论是否回答引言问题；方法与结果步骤对应。
5. **严重度与建议**：每条写是否影响主结论、可修正性、可复现性；给出改哪句/补什么依据/如何降级或验证，禁止空话。

### Step 5 防误报复核（报告前逐条自问）
- 有意对照/阴性对照/基线不是缺陷；
- 明确标注的假设、示例、模型参数、未来计划不是事实断言；
- 转述他人观点/被引文献的立场不是作者主张；
- 作者已在 Limitations 承认的限制不重复当新发现（若结论措辞仍超出，只报结论措辞，不另报局限本身）；
- 探索性分析可以作为假设生成而非“证明”——若原文已如此表述则不报；
- 数字四舍五入/单位换算/SD vs SEM 先对齐；
- 引文全文不在材料里时只报 `cannot_determine`/`needs_review`；不凭标题猜。
不满足依据的降级或删除，并写入 `uncertainties`。

### Step 6 写输出并跑校验
写 `/app/output/result.json`（规范见 `references/output-schema.md`），然后：
```bash
python3 "$SKILL_DIR/scripts/check_quotes.py" --index /app/work/index/index.json \
  --result /app/output/result.json --out /app/work/quote-check.json
python3 "$SKILL_DIR/scripts/validate_result.py" --result /app/output/result.json \
  --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
  --mode audit_logic --out /app/work/validation-report.json
python3 "$SKILL_DIR/scripts/render_report.py" --result /app/output/result.json \
  --mode audit_logic --out /app/output/report.md
```
`check_quotes` 报 `missing` 必须回原文改 quote 或删该条；`validate_result` 报 `ISSUE` 逐条修完重跑；再写 `/app/output/run-log.json`（输入 sha256、命令、已读章节、未完成项、复核点）。

## 3. 输出契约（外层字段固定）

`result.json` 必须含 `case_id`、`result`、`evidence`、`status`、`uncertainties`：
- `result.overall`：`{verdict, summary, main_claims:[{claim_id, text, location, claim_type:"author_claim|cited_view|hypothesis|recommendation", strength:"observed|suggestive|causal|clinical|policy"}], no_material_problem:false}`；也可兼容字符串列表（validator 接受）。
- `result.findings[]`：`id`(F01…)、`facet`(七选一)、`type`(factual_error / insufficient_evidence / norm_violation / suggestion)、`severity`(critical/major/moderate/minor/suggestion)、`severity_rationale`、`location`{section, paragraph_id, sentence_id?, quote}、`quote`（原文逐字，同 location.quote）、`issue`、`evidence`、`impact`、`suggestion`{action, target, revision_text, verification}、`confidence`(high/medium/low)、`status`(confirmed/needs_review)。
  - 附加可选字段用于承载五方向细节：`logic_steps`（“前提→隐含假设→结论”文字链）、`claim_type`、`impact_on_main_claim`（`"supports_downgrade"|"limits_scope"|"local"`）。
- `result.coverage`：`{facets_checked:[…7项…], sections_checked:[…], not_checked:[{facet, reason}]}`；七个检查项必须在 `facets_checked` 或 `not_checked` 出现。
- `evidence`：对象数组 `{type, locator, content}` ≥1。
- `status`：`{code:"success|partial|unable_to_determine|refused|failed", reason:""}`。
- `uncertainties`：字符串数组。

## 4. 严重度标准

| 级别 | 含义 |
|---|---|
| critical | 主结论因推理链断裂、证据相反或核心数字矛盾而无法成立；修正须重做关键分析 |
| major | 影响一项主要结论的解释/强度/可复现性；可通过降级措辞、补分析或换证据修复 |
| moderate | 局部论证跳跃、图表/章节不一致或次要主张过度推断，投稿前应修 |
| minor | 不影响论证方向的呈现/定义/引用格式问题 |
| suggestion | 增强论证透明度的可选改进（补敏感性分析、报告效应量等），非错误 |

## 5. 异常与状态

| 情况 | 处置 |
|---|---|
| 扫描件/无法抽取文本 | `status.code=partial`/`unable_to_determine`，说明缺哪些页与不能判断的论证，绝不编造原文 |
| 只有摘要/海报，无全文 | 仅审可得部分，标 partial + coverage；不推断缺失方法“不存在” |
| 引文全文缺失 | 不判“引文不支持”；标 `cannot_determine`/`needs_review` 并写入 uncertainties |
| 超时/超长 | 先保存已验证 findings 的 result.json（partial），coverage 写已查/未查；不声称查完 |
| 未发现实质问题 | `overall.no_material_problem:true`，说明已查范围与残留不确定性；不凑数造问题 |
| 原文有歧义 | `needs_review` + uncertainties，给出两种读法与需人工确认点 |

## 6. 效率预算（64 请求 / 900 秒）

- 先索引一次，读 `docs/*.txt`；不要逐页重读 PDF。
- 用一份 `/app/work/claims.md` 完成主张+证据台账，再写 findings。
- 优先 8–15 条高置信、跨五方向覆盖的发现，而非 30 条低价值复述。
- 先落 result.json 初稿再增量补；统一跑三校验。

## 7. 交付前自查（8 条）

1. `check_quotes` 无 missing，每条 quote 逐字可查、位置含章节+段落。
2. `overall.main_claims` 已区分 author_claim / cited_view / hypothesis / recommendation，未把假设或他人观点当作者主张。
3. findings 覆盖五方向（可用 `claim_extraction` 体现在 coverage/overall.main_claims 与 finding facet=argument_chain/evidence_support 等），且七项 coverage 均交代。
4. 每条问题都有“前提→跳跃/混淆→结论”的证据，不空泛贴“逻辑不严”标签。
5. 四类区分正确（错误/证据不足/规范/建议），严重度与 rationale 匹配、不堆同一档。
6. suggestion 四件套具体可执行（target 到句、revision_text 可直接用、verification 可核）。
7. 未误报有意对照、假设、示例、转述他人观点、已承认局限性、四舍五入。
8. 外层五字段齐全，`validate_result` 0 ISSUE；生成 report.md 与 run-log.json。

## 8. 资源清单

- `references/logic-rules.md`：五方向检查细则、主张分类、逻辑谬误清单、替代解释表、严重度/建议写法、防误报守卫。
- `references/output-schema.md`：result.json / finding / overall / coverage / run-log 字段与示例。
- `references/self-check.md`：提交前逐条自查。
- `resources/logic-lexicon.json`：检查项、主张类型、推理谬误词表、建议动作、空话黑名单、误报守卫。
- `scripts/index_sources.py`、`check_quotes.py`、`validate_result.py`、`render_report.py`。
- `examples/`：合成论文样例与示例输出（**非固定案例答案**）。