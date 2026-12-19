# argument-logic-audit

论文逻辑与论证审查 Skill：抽取主张并区分作者主张/引用观点/假设，检查证据支撑、推理链完整性、章节与图表前后一致，输出带原文短引、位置、四类区分、严重度与可执行修改建议的 `result.json` + `report.md`，并自带引文逐字核验与输出契约校验。

## 目录结构

```
argument-logic-audit/
├── SKILL.md                        # 入口：五方向工作流、硬性原则、输出契约、异常处理、自查
├── README.md
├── SUBMISSION.md                   # 好任务 / 好作品 / 好效果（真实自测记录）
├── GITHUB_URL.txt
├── references/
│   ├── logic-rules.md              # 主张分类、证据支撑、推理链/谬误/替代解释、跨章节一致、严重度与建议、防误报
│   ├── output-schema.md            # result.json / finding / overall / coverage / run-log 规范与示例
│   └── self-check.md
├── resources/
│   └── logic-lexicon.json          # 五方向、主张类型/强度、过度推断词、逻辑谬误、空话黑名单、误报守卫
├── scripts/
│   ├── index_sources.py            # 多格式抽取 + 段落/章节/页码索引
│   ├── check_quotes.py             # 递归核验所有 quote 逐字可查与段落定位
│   ├── validate_result.py          # 外层五字段、finding、七项 coverage、建议可执行性、quote 报告联动（默认 mode=audit_logic）
│   └── render_report.py            # result.json -> report.md（总览/主张台账/严重度排序问题表/逐条详情）
└── examples/
    ├── SAMPLE.md
    ├── synthetic_paper.md          # 自拟合成论文（横断面睡眠-GPA 调查，含故意植入论证问题）
    ├── sample_result.json
    └── sample_run_log.json
```

## 快速开始

```bash
python3 scripts/index_sources.py /input --out-dir /app/work/index
# …读 docs/*.txt，写 /app/work/claims.md 台账，再写 /app/output/result.json…
python3 scripts/check_quotes.py --index /app/work/index/index.json \
    --result /app/output/result.json --out /app/work/quote-check.json
python3 scripts/validate_result.py --result /app/output/result.json \
    --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
    --mode audit_logic --out /app/work/validation-report.json
python3 scripts/render_report.py --result /app/output/result.json \
    --mode audit_logic --out /app/output/report.md
```

## 设计要点

- **先抽主张再评逻辑**：`overall.main_claims` 用 `claim_type`（author_claim/cited_view/hypothesis/recommendation）与 `strength`（observed/suggestive/causal/clinical/policy）显式标注，避免把假设/他人观点当成作者主张，也便于检查强度漂移。
- **推理链可审计**：major/critical finding 建议附 `logic_steps`（前提→隐含假设→结论→缺口），将“跳跃/替代解释/因果混用”落到原文。
- **跨章节一致性**：摘要/正文/图表/讨论/结论的数字、方向、限定与假设-检验对应；`check_quotes.py` 保证每条引文逐字可回溯。
- **四类严格区分 + 可执行建议**：`factual_error / insufficient_evidence / norm_violation / suggestion`；建议必须含 `action/target/revision_text/verification`，空话被 validator 拦截。
- **防误报**：有意对照、明确假设、示例、转述他人观点、Limitations 已承认项、四舍五入均在规则与 lexicon 中列为不报/降级条件。

## 自测

合成论文 30 段 → 12 条 finding 覆盖五方向与七项检查项（含 1 critical、3 major、5 moderate、3 minor/suggestion）；正确样例 `check_quotes` 24/24 verified、`validate_result` 0 issue、`render_report` 产出 16,979 字符报告；坏样例（伪造 quote、空话建议、漏 `cross_section_consistency`）被拦截为 2 missing + 4 issues。见 `SUBMISSION.md`、`examples/SAMPLE.md`。