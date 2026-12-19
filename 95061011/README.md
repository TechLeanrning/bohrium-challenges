# cross-paper-comparison

多文档比较与整合 Skill：读取 `/input/comparison-workorder.json` 与全部 corpus 论文，建立统一字段比较矩阵（每格带 `source_document_id`、`paragraph_id`、单位、条件与原文短引），在 **task / metric / units / material / pollutant / budget** 六维先做可比性闸门，再做一致性/冲突归因与证据整合；输出 `result.json`、`report.md`、`comparison_matrix.csv`，可逐格回查与复算。

## 目录结构

```
cross-paper-comparison/
├── SKILL.md                        # 入口：工作流、矩阵/可比性/综合规则、输出契约、异常处理、自查
├── README.md
├── SUBMISSION.md                   # 好任务 / 好作品 / 好效果（真实自测记录）
├── GITHUB_URL.txt
├── references/
│   ├── comparison-rules.md         # 四原则落地、六维可比性闸门算法、矩阵规范、冲突归因、复核复用
│   ├── field-dictionary.md         # 七组字段 + 六维字段定义、允许值、单位换算注意、抽取规则
│   ├── output-schema.md            # result.json/workorder_summary/documents/matrix/comparability/synthesis 规范
│   └── self-check.md
├── resources/
│   └── field-dictionary.json       # 机读字段字典、六维检查清单、单位换算表、禁止合并规则、归因顺序
├── scripts/
│   ├── index_sources.py            # 多格式抽取 + 段落/章节/页码索引 + docs/*.txt 阅读版
│   ├── check_quotes.py             # 递归核验所有 quote 逐字可查与段落定位（支持 DOC_A 别名）
│   ├── validate_result.py          # 默认 mode=multidoc：外层五字段、文档覆盖、矩阵每格定位、六维可比性、冲突归因、quote 联动
│   └── render_report.py            # result.json -> report.md，并导出 comparison_matrix.csv
└── examples/
    ├── SAMPLE.md
    ├── comparison-workorder.json   # 合成 workorder
    ├── docA_TiO2_MB.md / docB_gcn_MB.md / docC_compilation_RhB.md  # 3 篇合成论文
    ├── sample_result.json
    └── sample_run_log.json
```

## 快速开始

```bash
python3 scripts/index_sources.py /input --out-dir /app/work/index
# 读 /input/comparison-workorder.json 与 index/docs/*.txt；先定字段定义，再逐格抽取写 /app/output/result.json
python3 scripts/check_quotes.py --index /app/work/index/index.json \
    --result /app/output/result.json --out /app/work/quote-check.json
python3 scripts/validate_result.py --result /app/output/result.json \
    --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
    --mode multidoc --out /app/work/validation-report.json
python3 scripts/render_report.py --result /app/output/result.json \
    --mode multidoc --out /app/output/report.md
# 同时生成 /app/output/comparison_matrix.csv
```

## 设计要点

- **先对齐再综合**：`comparability_assessment` 必须覆盖 `task, metric, units, material, pollutant, budget`（不适用也要写 `not_applicable` 与理由）；只有各关键维度对齐的文档才进 `comparable_groups`；不可比文档与原因保留在 `noncomparable`/`reason`/`unreported`，不静默丢弃、不 pool 不同数据集或染料。
- **逐格可回查**：每个报告值带 `source_document_id + paragraph_id + unit + comparison_condition + quote`；未报告写 `reported:false, value:not_reported, note`；`validate_result.py` 检查漏文档、漏定位、漏六维、未知文档 id、冲突缺归因等。
- **别名兼容**：`documents[].aliases / file_name / index_document_id` 可把 workorder 的 `DOC_A` 映射到索引文档 `docA_TiO2_MB`，validator 自动解析并核验所有格子的 id。
- **冲突归因**：`positions` 至少两篇；`attribution` ∈ sample/method/condition/metric/reporting/unresolved；不可比造成的“表面矛盾”在 explanation 里说明为条件/对象差异，不硬写成科学冲突；无法归因标 unresolved 并进 uncertainties。
- **纯 Python 标准库**：无网络依赖；PDF 解析优先现有库并回退 `pdftotext -layout`，扫描件/缺文档/图仅值会给出 warnings 与 partial 指引。

## 自测

3 篇合成论文（N-TiO2/MB、g-C3N4/MB、N-TiO2/RhB 二次汇编）+ workorder：15 个字段行 × 3 篇 = 45 格；`check_quotes` 47/47 verified；`validate_result --mode multidoc` 0 issue、0 warning；`render_report` 产出 17,327 字符 report.md 与 45 行 comparison_matrix.csv；坏样例（未知文档 id、删 budget 维度、报告值缺定位、漏 DOC_B）被拦为 21 issues。见 `SUBMISSION.md`、`examples/SAMPLE.md`。