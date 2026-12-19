---
name: citation-fact-audit
description: 论文引用与事实核验审查：读取论文/PDF/Word 原文及被引来源，建立来源版本登记（预印本/正式版/更正/撤稿），把论文主张拆为逐条可核实台账，标注完全支持/部分支持/不支持/缺证/冲突/无法判定及页段图表定位，并输出带原文短引、四类问题区分、严重度与可执行修改建议的结构化审查结果。
---

# 引用与事实核验审查（citation-fact-audit）

## 1. 适用与不适用

**适用**：给定论文、科研材料及其被引来源/不同版本（PDF/Word/HTML/文本/JSON），要求完成引用与事实核验：引用是否真正支持所在结论、事实与数值是否自洽、来源版本是否可靠、证据定位是否可回查，并输出结构化结果。典型任务包括引用支持判定、预印本/正式版/更正差异核对、事实来源可靠性、摘要/正文/图表数值一致性、论证链、学术规范。

**不适用**：论文润色翻译、综述写作、数据分析建模、替代作者做研究判断。材料中没有依据时不要下结论，标 `needs_review` 或写入 `uncertainties`。

**最高原则**：**只报真实、能回到原文某一句话的问题；每条主张都要对照被引来源的具体页/段/图表/数据字段；定位精确到段落/句；不凭空补结论；不把对照、假设、转述他人观点当成缺陷；不把同一研究的预印本/正式版/更正当成独立证据。** 数量不是目标，正确性 + 版本意识 + 可回查定位 + 可执行建议才是。

**本题核心**：引用格式正确 ≠ 引文支持句子结论；同一研究可能有预印本、正式版、更正/撤稿，数字和结论可能不同。必须逐条给出「完全支持 / 部分支持 / 不支持 / 缺证 / 冲突 / 无法判定」并落到具体来源版本与页段。

## 2. 工作流程（按顺序）

固定使用绝对路径 `/skills/weekly-skill`（若该目录不存在，再回退到本文件所在目录）。

### Step 1 读任务与材料清单
读 `/input/case.json`、`/input/task.md`（以及 `/input` 下任何 output-contract/README/清单）。确认：`case_id`、要审查的稿件、被引来源、审查聚焦点、任务指定的输出字段（若有 `output_contract` 必须逐项保留并在最终 JSON 中满足）。列出 `/input` 全部文件，区分「待审稿件」与「被引来源/附件/数据」，不要只读第一个文件。

### Step 2 建索引 + 来源/版本扫描（必须做）
```bash
python3 /skills/weekly-skill/scripts/index_sources.py /input --out-dir /app/work/index
python3 /skills/weekly-skill/scripts/scan_provenance.py --index /app/work/index/index.json \
  --out /app/work/index/provenance-report.json
```
- 输出 `/app/work/index/index.json`、每篇文档 `docs/<id>.json` 与阅读版 `docs/<id>.txt`（每段带 `[P001|p.3|Results]` 标记；PDF 也会按句界切到可回查粒度）。
- `provenance-report.json` 列出每个文档的 DOI/arXiv/bioRxiv 标识、版本线索（preprint / published / correction / erratum / retraction / supplement）和**疑似同一研究的多版本分组**、各版本数字差异及上下文。把它当作线索而非结论，必须回原文确认。
- 先看脚本打印的 warnings：PDF 无文本层（扫描件）→ 需要 OCR/视觉读取，仍无法取得文本则 `status.code=partial/unable_to_determine` 并说明；不要假装读完了全文。
- 若材料不是 PDF 而是 .docx/.txt/.md/.json，脚本同样处理；如果 case.json 中给出特定文件路径，可把该路径或目录传给脚本。
- 若文本超长：优先通读摘要、引言末段、方法、结果（含图表标题/表注）、讨论与结论、参考文献以及被引来源的对应页段；在 `coverage` 中如实记录已读章节和未读部分。

### Step 3 来源版本登记（先于主张核验）
在 `/app/work/sources.md` 记录并在 `result.sources[]` 输出每个来源：
- `document_id`、`file_name`、`study_id`（同一研究的不同版本用同一 study_id，如 `S1`）、`source_role`（manuscript / cited_source / supplement / dataset）、`version_type`（`preprint|published|accepted_manuscript|correction|erratum|retraction|supplement|dataset|other`）、版本标识（DOI/arXiv/bioRxiv ID、year、journal、version label）、`is_cited_by_manuscript`。
- 同一研究多版本时：比较摘要/结果/图表中的数字、样本量、结论方向和限定词；判断**稿件实际引用的是哪个版本**，以及该主张是否与**最新正式版/更正后**一致。
- 冲突处理规则：更正/勘误/撤稿优先于正式版，正式版优先于预印本；若稿件把预印本结果写成正式版结论、引用旧版数字而正式版/更正已改变、或忽略撤稿/勘误，必须在 `claim_checks` 标 `conflicting`（或 `unsupported`）并在 findings 报 `factual_error`/`norm_violation`，同时在 `evidence_quotes` 给出两个版本各自的逐字短引与位置。
- 同一研究的多个版本不能算作多篇独立文献支持；版本差异未被稿件讨论时，写入 `overall.source_reliability_summary` 与 `uncertainties`。

### Step 4 抽取「主张—证据」逐条台账（核心）
逐节抽取，并写入 `result.claim_checks[]`（见输出契约）：
- 范围：每个带引用的句子/引用簇、摘要与结论中的核心量化主张、图表标题/表注中的关键数字、与来源版本有关的表述（“已发表/正式版/证明/首次”等）。
- 每条记录：原文主张与稿件定位（`manuscript_location`：`document_id` + `paragraph_id` + `quote`）、`cited_source_ids`、实际比对来源版本、`support_status`：
  - `fully_supported` 完全支持：来源在限定条件、对象、方向、数值上明确支持该句，未超出范围；
  - `partially_supported` 部分支持：只支持子结论/更窄范围/不同人群或条件，或把相关写成因果、把可能写成确定；
  - `unsupported` 不支持：来源结论与句子相反或无关（须有来源原文为证）；
  - `conflicting` 冲突：稿件内部数字/结论冲突，或同一研究不同版本（预印本 vs 正式版/更正）与稿件表述互相矛盾；
  - `insufficient_evidence` 缺证：来源没有报告该指标/无可核查数据，或引文只支撑背景未支撑该结论；
  - `unverifiable` 无法判定：引文全文/关键页不在材料中、扫描件不可读或信息不足。
- `evidence_quotes[]`：来源原文逐字短引，每条带 `document_id`、`paragraph_id`（或 `page`/图表号）、`quote`、`note`（该引文支持/反驳哪一点）。支持/不支持/冲突判定必须有逐字引文；`insufficient_evidence` 要说明来源缺什么字段；`unverifiable` 要说明缺哪份材料。
- `version_checked`：写明比对过的版本/文档 ID（例：`doc2=preprint v1; doc3=published version; doc4=correction`）；`recommendation_status`：`none | rewrite | add_evidence | cannot_determine`；需要修改/补证/待复核的条目填对应 `finding_id`。
- 边界：**只能依据给定材料判断**；引文全文不在材料中时，不得武断说“引文不支持”，标 `unverifiable`/`needs_review`，除非存在内部自相矛盾、引用条目缺失或材料中已有相反版本证据。

### Step 5 六类检查项逐项筛查（全部记录 coverage）
1. `factual_verification` 事实核验：数值、样本量、对象、方法步骤、图表标题/单位与正文是否一致；摘要与正文是否一致；引用条目作者/年份/期刊/DOI 是否与正文一致；预印本/正式版/更正/撤稿的数字与结论差异是否被正确引用。
2. `citation_support` 引用支持：逐条引用支持判定（六档）；是否把引文的“相关/可能/动物/特定条件”写成“证明/导致/普遍”；是否多篇拼接成单一主张；是否漏引关键来源或只引预印本；正文引用与参考文献列表是否对应；是否“装饰性引用”。
3. `method_design` 方法设计：方法能否回答研究问题；对照/基线是否公平；样本量/重复是否合理；混杂变量、选择偏倚；结论是否超出设计（相关性写成因果、体外写成临床）。
4. `statistics_reporting` 统计报告：检验方法与数据类型是否匹配；p 值/置信区间/效应量/样本量是否齐全一致；显著性 vs 实际意义；多重比较；均值/百分比计算；n 与总和矛盾；误差线含义不明；不同版本间统计量变化。
5. `argument_chain` 论证链：前提→结论跳跃、循环论证、替代解释未排除、以偏概全、因果倒置、否定范围错误；版本冲突是否被论证掩盖。
6. `academic_norm` 学术规范：数据/代码可得性声明、利益冲突、伦理审批、作者贡献、重复发表、参考文献格式与自引异常、预印本引用标注与更正/撤稿披露、版本引用规范。

### Step 6 去误报复核（每条 finding 落盘前都要过）
逐条问：
- 这是否是有意设计的对照/阴性对照/基线？原文是否明确标注？
- 这是否是作者明确标注的假设、示例、引述他人观点或待验证计划？
- 原文是否已在局限性/结果中承认这一限制？
- 是否只是四舍五入/单位换算/符号差异（能对齐就不要报）？
- 引文全文不在材料中时，我是否有充分依据判“不支持”，还是只能 `needs_review`/`unverifiable`？
- 我是否把“存在引用”误当成“引用支持”，或把“引用不支持”仅凭标题/摘要推断？
- 我是否把同一研究的预印本、正式版、更正当成独立文献重复计数？是否忽略版本差异？
- 我报的每个问题是否都能在 `claim_checks` 或来源版本登记中找到对应证据？
不满足依据的降级为 `suggestion`/`needs_review` 或删除；不确定点写入 `uncertainties`。

### Step 7 写输出并跑三道校验
写 `/app/output/result.json`（字段见 `references/output-schema.md`，规则见 `references/audit-rules.md`、`references/source-version-rules.md`），然后依次运行：
```bash
python3 /skills/weekly-skill/scripts/check_quotes.py --index /app/work/index/index.json \
  --result /app/output/result.json --out /app/work/quote-check.json
python3 /skills/weekly-skill/scripts/validate_result.py --result /app/output/result.json \
  --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
  --mode audit_citation --out /app/work/validation-report.json
python3 /skills/weekly-skill/scripts/render_report.py --result /app/output/result.json \
  --mode audit_citation --out /app/output/report.md
```
- `check_quotes` 报 `missing`：说明 quote 不是原文逐字内容（可能被改写/编造）→ 必须回到原文改 quote 或删掉该条；不得保留未验证的“引文”。
- `validate_result` 报 `ISSUE`：逐条修复后重跑（特别是 `claim_checks`、`sources`、`overall.source_reliability_summary`）。
- 再写 `/app/output/run-log.json`：输入文件及 sha256、执行命令、模型/工具、起止时间、已读章节、版本比对记录、未完成项、人工复核点。

## 3. 输出契约（外层字段固定）

`/app/output/result.json` 必须包含 `case_id`、`result`、`evidence`、`status`、`uncertainties`（若任务另有 output_contract 字段，一并保留）：

- `result.overall`：`{verdict, summary, main_claims:[...], source_reliability_summary, no_material_problem:false}`；`source_reliability_summary` 说明来源等级/版本差异/更正/撤稿/引文可得性（≥1 句）；无实质问题时须 `no_material_problem:true` 且说明查过哪些。
- `result.sources[]`：`{document_id, file_name, study_id, source_role, version_type, version_identifier, is_cited_by_manuscript, notes}`；`version_type` 取 `preprint|published|accepted_manuscript|correction|erratum|retraction|supplement|dataset|other`。
- `result.claim_checks[]`：每条含 `claim_id`（C01…）、`claim_text`、`manuscript_location`（`{document_id, section?, paragraph_id, quote}`）、`cited_source_ids`（数组）、`support_status`（`fully_supported|partially_supported|unsupported|conflicting|insufficient_evidence|unverifiable`）、`explanation`、`evidence_quotes`（数组，元素 `{document_id, paragraph_id?/page?, quote, note}`）、`version_checked`、`recommendation_status`（`none|rewrite|add_evidence|cannot_determine`）、`finding_id?`；核心带引用/量化主张至少逐条覆盖。
- `result.findings[]`：每条必须含
  `id`（F01…）、`facet`（上述六类之一）、`type`（`factual_error|insufficient_evidence|norm_violation|suggestion`）、`severity`（`critical|major|moderate|minor|suggestion`）、`severity_rationale`、`location`（`{document_id?, section, paragraph_id, sentence_id?, quote}`）、`quote`（原文逐字短引，≤200 字，与 location.quote 相同）、`issue`、`evidence`、`impact`、`suggestion`（`{action, target, revision_text, verification}`）、`confidence`（high/medium/low）、`status`（confirmed/needs_review）。
- `result.coverage`：`{facets_checked:[六类…], sections_checked:[…], not_checked:[{facet, reason}]}`；六类必须要么在 `facets_checked` 要么在 `not_checked` 中明确说明。
- `evidence`：对象数组 `{type:"quote|reference|location|audit_log", locator:"P012 / p.4 / 参考文献[12]/doc2", content:"…"}`；至少 1 条。
- `status`：`{code:"success|partial|unable_to_determine|refused|failed", reason:""}`。
- `uncertainties`：字符串数组；包括材料缺失、引文全文不可得、版本无法确认、扫描件限制等。

详细字段、示例见 `references/output-schema.md`；写作与证据定位规则见 `references/audit-rules.md`；版本比对规则见 `references/source-version-rules.md`。

## 4. 严重度标准（须写 severity_rationale）

| 级别 | 含义 | 例 |
|---|---|---|
| critical | 直接动摇主结论/核心主张或使核心证据不可信；修正需重做关键分析 | 核心数值自相矛盾使主结论反向；关键引用与句子含义相反且支撑主结论；未披露撤稿/更正改变核心结论 |
| major | 实质影响一项主要结果/解释或可复现性，但不颠覆全文 | 某主结果缺对照组/统计方法错误；引文不支持该段关键句；摘要与结果关键数字不一致；稿件把预印本旧数字写成正式版结论 |
| moderate | 局部事实/引用/报告缺陷，需在投稿前修正 | 次要数字不一致；引用编号/年份错配；漏报效应量；方法描述不足以复现某一步；漏标预印本版本 |
| minor | 不影响结论的规范/呈现问题 | 参考文献格式不统一；缩写未定义；图表单位标注不一致 |
| suggestion | 改进建议，不是错误 | 建议报告置信区间/敏感性分析；建议补充开源链接 |

## 5. 异常与状态

| 情况 | 处置 |
|---|---|
| PDF 无文本层/加密/损坏 | 尝试其他读取方式（如已装 OCR/转换）；无法读取时 `status.code=partial` 或 `unable_to_determine`，在 `uncertainties` 说明缺哪些页/不能判断什么，不编造原文 |
| 无参考文献列表/引文全文缺失 | 只核对能核对的（正文引用与列表对应、元数据、内部事实一致性、已有版本线索）；对引文语义支持标 `unverifiable`/`needs_review`，不武断判“不支持” |
| 同一研究多版本并存 | 先建 `sources` 版本登记，明确稿件引用版本；逐项比对数字/结论；忽略更正或新旧数字混用要报 `conflicting`；不得当独立文献计数 |
| 材料超长或时间不足 | 先保存已验证 `claim_checks`/findings 的 `result.json`（partial），coverage 说明已查/未查章节；不要声称查完 |
| 只找到少量问题 | 不要为凑数造问题；仍要完成 claim_checks 台账与来源登记；无实质问题时 `no_material_problem:true` 并列出已核查范围与残留不确定性 |
| 原文有歧义/冲突 | 标 `needs_review` + `uncertainties`，给出两种可能解释与需人工确认的点 |

## 6. 效率预算（64 次请求 / 900 秒）

- 先索引 + provenance 扫描一次，读 `docs/*.txt`、`provenance-report.json` 和 index 摘要；不要反复读整篇 PDF。
- 用一次系统扫描建立 claims/reference/version 列表（写在 `/app/work/claims.md` 或 scratch JSON），再写 claim_checks 与 findings。
- 先写全 `sources` 和覆盖核心主张的 `claim_checks`（8–15 条足够），再写 6–12 条高质量、可验证 findings；不要写 30 条低置信度复述。
- 先保存 result.json 初稿（哪怕 findings 少），再增量补；最后统一跑校验。

## 7. 交付前自查（10 条）

1. 每条 `claim_checks` 的稿件引文与 `evidence_quotes` 在 `check_quotes` 中为 `verified`（无 missing）；每条 `finding.quote` 同样 verified。
2. 位置含 `document_id` + 章节 + 段落 ID（+ 图表号），他人可一步回查；来源版本逐条对应。
3. `type` 四类区分正确：事实错误 vs 证据不足 vs 规范问题 vs 建议，没有把建议写成错误。
4. 每条都有可执行建议：明确指出改哪句/补什么证据/如何核对，不是“建议加强论证”。
5. 严重度与 `severity_rationale` 匹配，不全堆同一档。
6. 六类检查项在 coverage 中都交代（已查/未查原因）；未读章节未冒充满分。
7. 没有把对照、假设、示例、他人观点、局限性已承认内容误报为缺陷。
8. `result.sources` 完成版本登记；若有预印本/正式版/更正差异，已在 `claim_checks` 标 `conflicting` 并给出双方逐字引文；未把同一研究多版本当独立证据。
9. `result.claim_checks` 覆盖带引用主张与核心量化主张，且每条非完全支持的条目给出 `recommendation_status`（rewrite/add_evidence/cannot_determine）与可核查依据。
10. `result.json` 外层五字段齐全，`validate_result` 0 ISSUE（或已修复）。

## 8. 资源清单

- `references/audit-rules.md`：六类检查项的核查清单、引用支持判定、数值/统计一致性检查法、误报陷阱、建议写法。
- `references/source-version-rules.md`：预印本/正式版/更正/撤稿的版本比对规则与冲突处理。
- `references/output-schema.md`：`result.json`、sources、claim_checks、finding、coverage、evidence、run-log 字段规范与示例。
- `scripts/index_sources.py`：多格式文档抽取 + 段落/页码/章节索引 + 阅读副本。
- `scripts/scan_provenance.py`：DOI/arXiv/bioRxiv/版本线索扫描 + 同研究多版本分组与数字差异提示。
- `scripts/check_quotes.py`：核验 quote 是否原文可查并给出段落/页码定位。
- `scripts/validate_result.py`：输出契约、六类覆盖、来源版本登记、claim_checks、严重度/建议/状态一致性与 quote 报告联动校验。
- `scripts/render_report.py`：从 result.json 生成人类可读 report.md。
- `examples/`：合成论文与多版来源样例、示例输出（**示例，非固定案例答案**）。