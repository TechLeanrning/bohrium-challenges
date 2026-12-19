# citation-fact-audit

论文引用与事实核验审查 Skill：读原文 → 段级索引 → 来源/版本扫描（预印本/正式版/更正/撤稿）→ 主张—来源逐条核验台账（完全支持/部分支持/不支持/冲突/缺证/无法判定）→ 六类问题筛查 → 输出带原文短引、版本定位、四类区分、严重度与可执行修改建议的结构化结果 + 人类可读报告，并自带确定性校验（引文逐字核验、输出契约/版本登记/台账校验、报告渲染）。

## 目录结构

```
citation-fact-audit/
├── SKILL.md                       # 入口：工作流、硬性原则、输出契约、异常处理、自查
├── README.md
├── SUBMISSION.md                  # 好任务 / 好作品 / 好效果（真实自测记录）
├── GITHUB_URL.txt
├── references/
│   ├── audit-rules.md             # 六类检查项细则、引用支持判定、防误报清单、建议写法
│   ├── source-version-rules.md    # 预印本/正式版/更正/撤稿版本比对与冲突判定规则
│   ├── output-schema.md           # result.json / sources / claim_checks 字段规范与示例
│   └── self-check.md              # 提交前逐条自查
├── resources/
│   └── audit-lexicon.json         # 检查项/类型/严重度/建议动作/空话黑名单/误报守卫
├── scripts/
│   ├── index_sources.py           # 多格式抽取 + 段落/页码/章节索引 + docs/*.txt 阅读版
│   ├── scan_provenance.py         # DOI/arXiv/bioRxiv/版本线索扫描 + 同研究多版本分组与数字差异
│   ├── check_quotes.py            # 全 result 递归核验 quote 是否原文逐字可查、定位是否一致
│   ├── validate_result.py         # 外层五字段、sources/claim_checks、findings、coverage、quote 联动
│   └── render_report.py           # result.json -> report.md（来源版本表、主张台账、问题详情）
└── examples/
    ├── SAMPLE.md                  # 合成示例说明（非固定案例答案）
    ├── synthetic_paper.md         # 自拟合成论文（含故意植入的可核验问题）
    ├── sample_result.json         # 含 sources 与 6 条 claim_checks 的完整示例输出
    ├── provenance-report.sample.json  # 版本扫描输出格式示例
    └── sample_run_log.json
```

## 快速开始

```bash
python3 scripts/index_sources.py /input --out-dir /app/work/index
python3 scripts/scan_provenance.py --index /app/work/index/index.json \
    --out /app/work/index/provenance-report.json
# …阅读 index/docs/*.txt 与 provenance-report.json 并写出 /app/output/result.json…
python3 scripts/check_quotes.py --index /app/work/index/index.json \
    --result /app/output/result.json --out /app/work/quote-check.json
python3 scripts/validate_result.py --result /app/output/result.json \
    --index /app/work/index/index.json --quote-check /app/work/quote-check.json \
    --mode audit_citation --out /app/work/validation-report.json
python3 scripts/render_report.py --result /app/output/result.json \
    --mode audit_citation --out /app/output/report.md
```

## 设计要点

- **证据可回查**：`index_sources.py` 为每段生成稳定 `P001…` 与 `section/page`，支持 PDF（fitz/pypdf/pdfplumber/pdftotext 逐级回退）、DOCX、Markdown/TXT/HTML 等；`check_quotes.py` 逐字核验所有 `quote`（含 `location.quote`），不匹配即报 `missing`。
- **四类问题严格区分**：`factual_error` / `insufficient_evidence` / `norm_violation` / `suggestion`；主张支持判定用六档 `fully_supported|partially_supported|unsupported|conflicting|insufficient_evidence|unverifiable`，拿不准的引文支持标 `unverifiable/needs_review`，不硬判。
- **版本意识**：`scan_provenance.py` 识别预印本/正式版/更正/撤稿并分组同研究多版本；SKILL 要求先建 `result.sources` 版本登记，再在 `result.claim_checks` 逐条比对并给出双方逐字引文，禁止把同一研究多版本当独立证据。
- **防误报**：把“有意对照、明确假设/示例、转述他人观点、局限性已承认项、四舍五入”写入 SKILL 与 lexicon，提交前过一遍。
- **建议必须可执行**：`action/target/revision_text/verification` 四件套；`validate_result.py` 拦截“加强论证/进一步完善”等空话。
- **纯 Python 标准库**：无网络依赖；PDF 解析优先用环境已有库，缺库时回退 `pdftotext -layout`，失败会给出 warnings 与 partial 状态指引。

## 自测

见 `SUBMISSION.md` 与 `examples/SAMPLE.md`：合成论文 29 段，12 条 finding + 6 条 claim_checks + sources 版本登记；正确样例 `check_quotes` 38/38 verified、`validate_result` 0 issue / 0 warning；坏样例（伪造 quote、空话建议、漏检查项、缺外层字段、缺 claim_checks/sources）全部被拦截。