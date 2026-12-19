---
name: citation-fact-audit
description: 论文引用与事实核验审查：读取论文/PDF/Word 原文，逐条核对引用是否真正支持所在结论、事实与数值是否自洽、来源与定位是否可回查，输出带原文短引、段落定位、四类区分、严重度与可执行修改建议的结构化问题清单。当任务要求核查引用支持、事实一致性、参考文献、数值/统计口径或论文质量审查时使用。
---

# 引用与事实核验审查（citation-fact-audit）

## 1. 适用与不适用

**适用**：给定一篇论文或科研材料（PDF/Word/HTML/文本）及审查任务，要求输出可回查的问题清单：每条含位置、原文短引、判定、类型（事实错误/证据不足/规范问题/建议）、严重度、依据与可立即执行的修改建议。典型任务包括引用是否支持结论、事实来源是否可靠、证据定位、摘要/正文/图表数值一致性、论证链、学术规范。

**不适用**：论文润色翻译、综述写作、数据分析建模、替代作者做研究判断。材料中没有依据时不要下结论，标 `needs_review` 或写入 `uncertainties`。

**最高原则**：**只报真实、能回到原文某一句话的问题；定位精确到段落/句；不凭空补结论；不把对照、假设、转述他人观点当成缺陷。** 报出数量不是目标，正确性 + 定位 + 可执行建议才是。

## 2. 工作流程（按顺序）

设 `SKILL_DIR` 为本 Skill 目录（评测环境 `/skills/weekly-skill`；若不存在取本文件所在目录）。

### Step 1 读任务与材料
读 `/input/case.json`、`/input/task.md`（如存在），确认：`case_id`、要审查的论文/材料路径、审查聚焦点与特殊要求（可能指定六类问题中的某几类或全部）。

### Step 2 建立段级可回查索引（必须做）
```bash
python3 "$SKILL_DIR/scripts/index_sources.py" /input --out-dir /app/work/index
```
- 输出 `/app/work/index/index.json`、每篇文档 `docs/<id>.json` 与阅读版 `docs/<id>.txt`（每段带 `[P001|p.3|Results]` 标记）。
- 先看脚本打印的 warnings：PDF 无文本层（扫描件）→ 需要 OCR/视觉读取，仍无法取得文本则 `status.code=partial/unable_to_determine` 并说明；不要假装读完了全文。
- 如果材料不是 PDF 而是 .docx/.txt/.md/.json，脚本同样处理；如果 case.json 中给出特定文件路径，可把该路径或目录传给脚本。
- 若文本超长：优先通读摘要、引言末段、方法、结果（含图表标题/表注）、讨论与结论、参考文献；在 `coverage` 中如实记录已读章节和未读部分。

### Step 3 抽取“主张—证据”台账（先在 `/app/work/claims.md` 记笔记）
逐节抽取：
- 核心主张（摘要/引言末/结果/讨论/结论各列一条，带限定条件）；
- 每个带引用的句子：引用标记、参考文献条目、该句断言类型（事实/数据/比较/机制/他人观点）；
- 所有关键数字：样本量、百分比、均值±误差、p 值、倍数、单位、时间点；比较摘要 vs 结果 vs 图表 vs 讨论；
- 方法与统计口径：设计、对照、随机化、样本量依据、统计检验、多重比较、缺失值。
- 核验引用支持时区分四档：`supported`（原文明确支持）/ `partially_supported`（只支持部分/范围更窄）/ `unsupported`（语义相反或无关）/ `cannot_determine`（只有摘要或没有引文全文）。**只能依据给定材料判断；引文全文不在材料中时，不得武断说“引文不支持”，标 `cannot_determine`/`needs_review`，除非是内部自相矛盾或引用条目缺失。** 核心是区分“引用存在”与“引用支持结论”。

### Step 4 按六类检查项逐项筛查
必须六类都过一遍，并在 `result.coverage` 记录已查/未查原因：
1. `factual_verification` 事实核验：数值、样本量、对象、方法步骤、图表标题/单位与正文是否一致；摘要与正文是否一致；引用条目作者/年份/期刊/DOI 是否与正文一致；引文断言是否与引文自身结论一致（有全文时）。
2. `citation_support` 引用支持：引用是否真的支持该句（四档判定）；是否把引文的“相关/可能”写成“证明/导致”；是否把多篇文献结论拼接到单一主张；是否漏引关键来源；同一作者年份是否 a/b 区分；正文引用是否在参考文献列表中缺失/多出；是否“装饰性引用”。
3. `method_design` 方法设计：方法能否回答研究问题；对照/基线是否公平；样本量/重复是否合理；混杂变量、选择偏倚；结论是否超出设计（如相关性设计写成因果）。
4. `statistics_reporting` 统计报告：检验方法与数据类型是否匹配；p 值/置信区间/效应量/样本量是否齐全一致；显著性 vs 实际意义；多重比较；均值/百分比计算；n 与总和矛盾；误差线含义不明。
5. `argument_chain` 论证链：前提→结论是否有跳跃、循环论证、替代解释未排除、以偏概全、因果倒置、否定范围错误。
6. `academic_norm` 学术规范：数据/代码可得性声明、利益冲突、伦理审批、作者贡献、重复发表线索、参考文献格式与自引异常、预印本/版本冲突等（仅在材料中有依据时报告）。

### Step 5 去误报复核（每条发现落盘前都要过）
逐条问：
- 这是否是有意设计的对照/阴性对照/基线？原文是否明确标注？
- 这是否是作者明确标注的假设、示例、引述他人观点或待验证计划？
- 原文是否已在局限性/结果中承认这一限制？
- 是否只是四舍五入/单位换算/符号差异（能对齐就不要报）？
- 引文全文不在材料中时，我是否有充分依据判“不支持”，还是只能 `needs_review`？
- 我是否把“存在引用”误当成“引用支持”，或把“引用不支持”仅凭标题/摘要推断？
不满足依据的降级为 `suggestion`/`needs_review` 或删除；并把不确定点写入 `uncertainties`。

### Step 6 写输出并跑三道校验
写 `/app/output/result.json`（字段见 `references/output-schema.md`，规则与严重度见 `references/audit-rules.md`），然后依次运行：
```bash
python3 "$SKILL_DIR/scripts/check_quotes.py" --index /app/work/index/index.json \
  --result /app/output/result.json --out /app/work/quote-check.json
python3 "$SKILL_DIR/scripts/validate_result.py" --result /app/output/result.json \
  --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
  --mode audit_citation --out /app/work/validation-report.json
python3 "$SKILL_DIR/scripts/render_report.py" --result /app/output/result.json \
  --mode audit_citation --out /app/output/report.md
```
- `check_quotes` 报 `missing`：说明 quote 不是原文逐字内容（可能被改写/编造）→ 必须回到原文改 quote 或删掉该条；不得保留未验证的“引文”。
- `validate_result` 报 `ISSUE`：逐条修复后重跑。
- 再写 `/app/output/run-log.json`：输入文件及 sha256、执行命令、模型/工具、起止时间、已读章节、未完成项、人工复核点。

## 3. 输出契约（外层字段固定）

`/app/output/result.json` 必须包含 `case_id`、`result`、`evidence`、`status`、`uncertainties`：

- `result.overall`：`{verdict, summary, main_claims:[...], no_material_problem:false}`；无实质问题时须 `no_material_problem:true` 且说明查过哪些。
- `result.findings[]`：每条必须含
  `id`（F01…）、`facet`（上述六类之一）、`type`（`factual_error|insufficient_evidence|norm_violation|suggestion`）、`severity`（`critical|major|moderate|minor|suggestion`）、`severity_rationale`、`location`（`{section, paragraph_id, sentence_id?, quote}`）、`quote`（原文逐字短引，≤200 字，与 location.quote 相同）、`issue`、`evidence`、`impact`、`suggestion`（`{action, target, revision_text, verification}`）、`confidence`（high/medium/low）、`status`（confirmed/needs_review）。
- `result.coverage`：`{facets_checked:[六类…], sections_checked:[…], not_checked:[{facet, reason}]}`；六类必须要么在 `facets_checked` 要么在 `not_checked` 中明确说明。
- `evidence`：对象数组 `{type:"quote|reference|location|audit_log", locator:"P012 / p.4 / 参考文献[12]", content:"…"}`；至少 1 条。
- `status`：`{code:"success|partial|unable_to_determine|refused|failed", reason:""}`。
- `uncertainties`：字符串数组；包括材料缺失、引文全文不可得、无法判断项、扫描件限制等。

详细字段、示例见 `references/output-schema.md`；写作与证据定位规则见 `references/audit-rules.md`。

## 4. 严重度标准（须写 severity_rationale）

| 级别 | 含义 | 例 |
|---|---|---|
| critical | 直接动摇主结论/核心主张或使核心证据不可信；修正需重做关键分析 | 核心数值自相矛盾使主结论反向；关键引用与句子含义相反且支撑主结论；样本量矛盾导致主要比较无效 |
| major | 实质影响一项主要结果/解释或可复现性，但不颠覆全文 | 某主结果缺对照组/统计方法错误；引文不支持该段关键句；摘要与结果关键数字不一致 |
| moderate | 局部事实/引用/报告缺陷，需在投稿前修正 | 次要数字不一致；引用编号/年份错配；漏报效应量；方法描述不足以复现某一步 |
| minor | 不影响结论的规范/呈现问题 | 参考文献格式不统一；缩写未定义；图表单位标注不一致 |
| suggestion | 改进建议，不是错误 | 建议报告置信区间/敏感性分析；建议补充开源链接 |

## 5. 异常与状态

| 情况 | 处置 |
|---|---|
| PDF 无文本层/加密/损坏 | 尝试其他读取方式（如已装 OCR/转换）；无法读取时 `status.code=partial` 或 `unable_to_determine`，在 `uncertainties` 说明缺哪些页/不能判断什么，不编造原文 |
| 无参考文献列表/引文全文缺失 | 只核对能核对的（正文引用与列表对应、元数据、内部事实一致性）；对引文语义支持标 `cannot_determine`，不武断判“不支持” |
| 材料超长或时间不足 | 先保存已验证 findings 的 `result.json`（partial），在 coverage 说明已查/未查章节；不要声称查完 |
| 只找到少量问题 | 不要为凑数造问题；无实质问题时 `no_material_problem:true` 并列出已核查范围与残留不确定性 |
| 原文有歧义/冲突 | 标 `needs_review` + `uncertainties`，给出两种可能解释与需人工确认的点 |

## 6. 效率预算（64 次请求 / 900 秒）

- 先索引一次，读 `docs/*.txt` 和 index 摘要；不要反复读整篇 PDF。
- 用一次系统扫描建立 claims/reference 列表（可写在 `/app/work/claims.md` 或 scratch JSON），再写 findings。
- 每条 finding 只写必要字段；建议 6–12 条高质量、可验证的发现优先于 30 条低置信度复述。
- 先保存 result.json 初稿（哪怕 findings 少），再增量补；最后统一跑校验。

## 7. 交付前自查（8 条）

1. 每条 finding 的 `quote` 在 `check_quotes` 中为 `verified`（无 missing）。
2. 位置含章节 + 段落 ID（+ 句号/表格号），他人可一步回查。
3. `type` 四类区分正确：事实错误 vs 证据不足 vs 规范问题 vs 建议，没有把建议写成错误。
4. 每条都有可执行建议：明确指出改哪句/补什么证据/如何核对，不是“建议加强论证”。
5. 严重度与 `severity_rationale` 匹配，不全堆同一档。
6. 六类检查项在 coverage 中都交代（已查/未查原因）；未读章节未冒充满分。
7. 没有把对照、假设、示例、他人观点、局限性已承认内容误报为缺陷。
8. `result.json` 外层五字段齐全，`validate_result` 0 ISSUE（或已修复）。

## 8. 资源清单

- `references/audit-rules.md`：六类检查项的核查清单、引用支持四档判定、数值/统计一致性检查法、误报陷阱、建议写法。
- `references/output-schema.md`：`result.json`、finding、coverage、evidence、run-log 字段规范与示例。
- `scripts/index_sources.py`：多格式文档抽取 + 段落/页码/章节索引 + 阅读副本。
- `scripts/check_quotes.py`：核验 quote 是否原文可查并给出段落/页码定位。
- `scripts/validate_result.py`：输出契约、六类覆盖、严重度/建议/状态一致性与 quote 报告联动校验。
- `scripts/render_report.py`：从 result.json 生成人类可读 report.md。
- `examples/`：合成论文样例与示例输出（**示例，非固定案例答案**）。