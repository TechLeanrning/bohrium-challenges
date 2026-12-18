# 保真核对表（fidelity-checklist）

每个目标 E## 对应一条 checklist；`checks` 为布尔值，**全部为 true 才能把 `status` 置为 `pass`**；否则按实际置 `pass_with_note` / `needs_review` / `fail`。

## 1. checks 键名（与 `assemble_result.py` 对应）

| 键名 | 含义 | 判定要点 |
|---|---|---|
| `scope_only_target` | 范围正确 | 只改本目标段落；未编号段落未动；锁定文本逐字保留 |
| `numbers_units` | 数字与单位 | 数字、单位、百分比、样本量、阈值、时间与原句完全一致；无新增数字 |
| `facts_comparison` | 事实与比较 | 对象/状态/比较方向（高/低、升/降、正/负）/基线未变 |
| `terms_method` | 术语与方法 | 术语、缩写、定义未换；方法步骤与方向未变 |
| `citations_attribution` | 引文与归属 | 引用标记、作者-年份、引号内原文、引文所支持的主张未变、未挪位 |
| `research_status` | 研究状态 | 计划/拟/待验证/示例/假设/解释未被写成已完成或已证实 |
| `claim_strength_scope` | 力度与边界 | hedge、限定条件、否定范围、适用边界未删未强化；相关未写成因果 |
| `locked_text` | 锁定文本 | 作者要求锁定的句子/短语逐字保留（若无锁定，仍填 true） |
| `expression_improved` | 表达改善 | 指定 AI 特征（套话/重复/机械结构/拔高）确已处理；成稿具体顺畅、语域适配；keep 时说明为何原句已足够好 |
| `paragraph_function` | 段落功能 | 仍是同一段落功能（主题/结果/解释/局限/结论/过渡），与上下文衔接自然 |

## 2. status 取值

- `pass`：10 项全 true，且 `verify_fidelity.py` 对本目标无 ERROR。
- `pass_with_note`：10 项全 true，但有 WARN（如 hedge 数量变化、压缩比例较大）且已判断为等义改写；在 `notes` 写清理由。
- `needs_review`：存在不确定的边界/歧义/原稿疑似问题，需要人工复核；写清哪一条、为什么。
- `fail`：无法安全完成该目标（如材料缺失、锁定冲突无法兼顾）；在 notes 写明。

## 3. notes 写法

- 简短指明：处理了哪类 AI 特征 + 最关键的保护点 + 若有 WARN 的处置（如“hedge 由 2 个减为 1 个：原句 may potentially 冗余堆叠，保留 may，力度未变”）。
- 不得写“已全部核对无误”而没有具体说明；不得编造未做的检查。

## 4. 常见错误对照表

| 现象 | 为什么错 | 修正 |
|---|---|---|
| `verify_fidelity.py` 报 `numbers_missing` | 改写时丢了数字/样本量/条件 | 把缺失数字连同其单位、修饰条件补回 |
| `numbers_added` | 自行补了原文没有的数据 | 删除新增数字；若确需说明，写入 notes 而不是正文 |
| `citation_missing` / `citation_added` | 改动/挪动/新增引文 | 保持引文标记与其支持句原位 |
| `locked_text_changed` | 锁定片段被改写 | 逐字恢复；只改锁定片段之外的文字 |
| `status_plan_markers_missing` / `status_example_markers_missing` | 计划/示例被写成事实 | 恢复 plan/aim/拟/for example/假设 等状态标记 |
| `causal_upgrade` / `correlation_to_causal` | 相关被写成因果 | 改回 associated/correlated/相关/关联 等 |
| `contrast_negation_lost` | “不是 A 而是 B”的否定/对照被删 | 恢复 not…but / 并非…而是 / 而非 结构 |
| `action_keep_but_text_changed` | 标 keep 却改了文字，或反之 | `keep` 时 `revised` 必须与 `original` 逐字一致；有改动就用 `light_edit`/`rewrite` |
| `hedges_reduced` WARN | 可能变强 | 若非冗余堆叠，恢复一个同强度限定 |
| `heavy_compression` WARN | 压缩过狠可能丢信息 | 对照原文逐句检查是否有独有事实/限定丢失；必要时补回 |
| `expansion` WARN | 扩写可能加入新内容 | 删掉原文没有的解释/例子/评价 |
| `missing replacement for E##` | 漏了目标 | 补齐该目标全部字段 |
| checklist `status=pass` 但有 checks=false 或验证 ERROR | 口径不一致 | 按实际改 checks/status 或修正改写稿 |