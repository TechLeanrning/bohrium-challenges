# 提交说明：argument-logic-audit（challenge-16d4414d）

## 好任务

这道题要求对论文做“逻辑与论证”深度审查：不只指出问题，还要给出证据与可执行修改建议。任务把五个突破方向写得很清楚——论点/主张抽取（区分作者主张、他人观点、假设情形）、证据支撑、推理链（跳跃/隐含假设/替代解释/相关因果混用）、章节与前后一致、严重度与建议。真实审稿中模型最容易犯的错是“泛泛说逻辑不严”“把已承认的局限性再报一遍”“把假设或引用观点当成作者主张”；这道题能有效区分是否真正读懂论证结构。

## 好作品

`argument-logic-audit` 以“主张台账 → 证据/推理核查 → 去误报复核 → 结构化输出 → 确定性校验”为主干：

1. `SKILL.md` 固定五方向工作流：先建段级索引，再在 `/app/work/claims.md` 列主张台账（作者主张/引用他人/假设/建议 + 强度 observed→policy），再逐条查推理链与跨章节一致性。
2. `scripts/index_sources.py`：纯标准库抽取 PDF/DOCX/Markdown/TXT/HTML/CSV/JSON，生成带 `P001…`、章节、页码的 `index.json` 与 `docs/*.txt`；扫描件/抽取失败显式 warning，不假装读完。
3. `scripts/check_quotes.py`：递归核验 `result.json` 中全部 `quote`（finding.quote 与 location.quote）是否原文逐字可查（支持 `...` 分段），并检查段落定位一致；`missing` 即暴露改写/编造引文。
4. `scripts/validate_result.py`（默认 `mode=audit_logic`）：校验外层五字段、finding 必填字段、type/severity 枚举、`severity_rationale`、七项 coverage（六类 + `cross_section_consistency`）、`suggestion` 四件套与空话黑名单，并联动 quote-check 报告。
5. `scripts/render_report.py`：输出含总体判断、主张台账、覆盖范围、按严重度排序的问题总表、逐条证据/逻辑链/影响/替换文本/核对方式的 `report.md`。
6. `references/logic-rules.md`、`output-schema.md`、`resources/logic-lexicon.json` 把“主张四类/强度五档、替代解释清单（回归均值/安慰剂/选择偏倚/反向因果等）、逻辑谬误表、严重度三问、防误报守卫”成文；schema 支持 `logic_steps` 记录“前提→隐含假设→结论→缺口”。

## 好效果

在自拟合成论文（横断面睡眠-GPA 调查，30 段，非固定评测案例）上的真实自测：

- 正确样例：12 条 finding 覆盖论点抽取、证据支撑、推理链、跨章节一致、严重度建议五方向；包括横断面写成因果（F01，major）、0.6 vs 0.37 效应量矛盾（F02）、无趋势检验却称 dose-response/causal（F03）、无干预比较却称“most effective”并要求大学强制推迟上课（F04，critical）、摘要编出未测量的 dropout 风险（F05）、排除混杂与仅调整学年（F06）、ANOVA 缺事后比较/效应量（F07，suggestion）、26.7% 应答率无无应答分析（F08）、引言[1]引用与断言错配（F09，needs_review）、[3]未被引用（F10）、假设“相关”到结论“因果/政策”漂移（F11）、缺伦理/数据声明（F12）。
- 防误报验证：Limitations 已承认的横断面、自报、单校样本未被重复报为缺陷，只追结论句中仍未降级的过度表述。
- `check_quotes.py`：24/24 verified、0 missing；`validate_result.py`：0 issues、0 warnings；`render_report.py` 产出 16,979 字符报告。
- 坏样例（伪造 quote、空话建议、漏 `cross_section_consistency`）：`check_quotes` 报 2 missing，`validate_result` 报 4 issues 并定位到具体路径，验证确定性兜底有效。
- 全部纯 Python 标准库、无网络依赖，秒级完成，适配 64 请求/900 秒预算。