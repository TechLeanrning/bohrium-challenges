# 来源版本与可靠性核查规则（source-version-rules）

## 1. 为什么要单独做版本核查

同一项研究常以多种形态存在：预印本（arXiv / bioRxiv / medRxiv / SSRN / 机构库）、投稿稿、正式发表版（version of record）、更正/勘误（correction / erratum / corrigendum）、撤稿声明（retraction）、补充材料（supplementary）。不同版本可能在以下方面不同：

- 样本量、主要终点、效应量、p 值、置信区间、图表数字；
- 结论方向与限定词（“可能相关”→“显著降低”；亚组结论被删除或降级）；
- 作者列表、利益冲突、数据/代码可用性；
- 正式版可能新增对照、调整统计模型或补充局限性。

因此：**引用格式正确不代表引文支持结论；同一研究的多个版本也不能当作多篇独立研究来数。**

## 2. 版本类型与优先级

| version_type | 识别线索（原文中找，不要凭文件名猜） | 证据权重 |
|---|---|---|
| `correction` / `erratum` | 标题/页首含 “Correction to…”, “Erratum”, “Corrigendum”, “corrected version”，常列出原文 DOI 与被替换数字 | 最高：更正后的数字/结论覆盖原正式版 |
| `retraction` | “Retraction notice”, “Retracted”, “withdrawn” | 该研究不得作为有效证据；稿件仍当正面证据引用属重大问题 |
| `published` | “version of record”, 期刊名+卷期页, 正式 DOI | 高于预印本 |
| `accepted_manuscript` | “accepted manuscript”, “author accepted”, Embargo | 接近正式版但可能缺最终校对 |
| `preprint` | arXiv/bioRxiv/medRxiv/SSRN、 “preprint”, “not peer-reviewed” | 仅代表当时版本；后续正式版可能已改 |
| `supplement` | “Supplementary Information”, “Supporting Information” | 作为主文补充，不单独替代主文 |
| `dataset` / `other` | 数据仓库、代码库、注册页、其他 | 按任务说明使用 |

**冲突处理顺序**：撤稿 > 更正/勘误 > 正式版 > 接收稿 > 预印本 > 补充材料/其他。若更正只改某一张表/某一句，只替换被更正部分，其余仍以正式版为准；不要整篇作废。

## 3. 扫描与确认步骤

1. 运行 `scan_provenance.py` 得到候选同研究分组与数字差异；这只是**线索**，必须回原文核对标题、作者、DOI/arXiv 号、版本字样与具体句子。
2. 在 `result.sources[]` 登记每个输入文档：`document_id`、`study_id`（同研究共用，如 `S1`）、`version_type`、`version_identifier`（DOI/arXiv/bioRxiv/年份/期刊）、`source_role`、`is_cited_by_manuscript`。
3. 对每个同研究多版本组，列出**逐项差异表**（写入 `/app/work/sources.md`，关键结论写入 `claim_checks` 和 findings）：
   - 数字：样本量、主终点、百分比、p 值、效应量；
   - 结论方向与强度；
   - 作者/利益冲突/数据代码声明/伦理；
   - 稿件引用的是哪一个版本（看参考文献条目、年份、期刊/arXiv 标注、正文表述）。
4. 如果材料只含预印本而稿件声称“已发表研究”且无正式版文件：在 `uncertainties` 记录“正式版未提供”，对版本可靠性给 `needs_review` 或 `suggestion`，不得编造正式版数字；若材料中确有正式版/更正，则必须逐字引证比对。

## 4. 典型版本冲突情形与判定

| 情形 | claim_check.support_status | finding.type / facet | 说明 |
|---|---|---|---|
| 稿件引用预印本数字，正式版/更正已改，稿件未说明 | `conflicting` | `factual_error` / `factual_verification` 或 `citation_support` | 在 evidence_quotes 给出预印本与正式版/更正各自原文短引；建议改为正式版数字或明确标注预印本版本 |
| 稿件把预印本结论说成“已证实/已发表”，但正式版结论更弱或已删 | `partially_supported` 或 `conflicting` | `insufficient_evidence` 或 `factual_error` / `citation_support` | 建议按正式版限定词改写并补引正式版 |
| 稿件引用被撤稿研究作为正面证据 | `unsupported`（若有撤稿声明原文）或 `conflicting` | `factual_error` / `academic_norm` | critical/major；建议删除或改为撤稿说明 |
| 同一研究两个版本被稿件当作两项独立证据并列支撑 | `conflicting` 或 `partially_supported` | `factual_error` 或 `norm_violation` / `citation_support`、`academic_norm` | 指出重复计数，合并为一项或说明版本关系 |
| 稿件正确引用并明确标注预印本，数字与预印本一致，但正式版存在不同数字 | 对预印本本身 `fully_supported`；版本可靠性在 `overall.source_reliability_summary`/`suggestion` 说明 | `suggestion` / `academic_norm` 可选 | 不要误报为事实错误；仅建议补引/核对正式版 |
| 正文数字与同一文档内表格/摘要不一致 | `conflicting` | `factual_error` / `statistics_reporting` | 给出两处原文短引，标严重度按是否影响主结论 |
| 稿件引用二手转述，被引来源原文只有更窄结论 | `partially_supported` / `unsupported` | `citation_support` / 对应 type | evidence_quotes 必须来自被引来源自身原文，并说明范围差异 |

## 5. 不可判定与边界

- 引文全文/正式版/更正声明不在输入材料中：不要断定“不存在正式版”或“数字一定改了”；标 `unverifiable`/`needs_review`，在 `uncertainties` 写明“需获取正式版/更正原文”。若扫描件 OCR 不可靠，同样降级。
- 预印本与正式版仅有排版差异、数字在四舍五入/单位换算范围内：不报错误；需要时降为 `suggestion`。
- 稿件对预印本与正式版差异已明确讨论并给出解释：不报 `factual_error`；核对数字是否准确即可。
- 同一研究不同版本不要重复写进 `overall.main_claims` 当作多条独立证据。

## 6. 证据引文写法

每条版本比对至少给出两条逐字短引（同研究两个版本各一），并写清：

- `document_id` + `paragraph_id`（或 `page`/`table:2`/`fig:3`）；
- `quote`：逐字复制，含数字与限定词；跨句用 `...` 连接；
- `note`：左引文支持什么、右引文反驳/改成什么（例：“preprint v1 报告 n=120；published version 修正为 n=108”）。

`check_quotes.py` 会验证所有 `quote` 是否在原文中可逐字找到；找不到的引文不得保留。