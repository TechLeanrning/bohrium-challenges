# 科研写作保真改写 Skill（faithful-ai-rewrite）

面向“已圈定段落的去 AI 味儿改写 + 保真核对”的 Skill 包：读取 Word 原稿中的编号（E01–E08）、黄色高亮与原生批注，逐段给出可直接替换原文的成稿，并用确定性脚本核验数字、引文、锁定文本、研究状态、因果与论断力度是否被改动。

## 1. 目录结构

```
SKILL.md                        入口（YAML frontmatter: name + description）
references/
  rewrite-rules.md              保护清单、AI 特征判断、改写动作库、陷阱与决策流程
  fidelity-checklist.md         逐段核对表字段、状态取值与常见错误表
  output-schema.md              result.json 与中间文件字段规范
resources/
  pattern-lexicon.json          候选模式与受保护标记词表（仅提示，不自动判定）
scripts/
  extract_docx.py               抽取 docx 正文/表格/高亮/批注/目标编号
  diagnose_targets.py           标注候选与保护项，生成 revisions 模板
  verify_fidelity.py            原文↔改写稿的保真核验
  assemble_result.py            合成 result.json / rewrites.md / 校对表并校验
examples/
  SAMPLE.md                     合成样例的最小调用示例（非固定案例答案）
  sample_result.json            合成样例输出（示例）
  sample_run_log.json           自测运行记录（合成样例）
SUBMISSION.md                   好任务 / 好作品 / 好效果
GITHUB_URL.txt                  公开作品链接
```

## 2. 依赖

- Python ≥ 3.8，**只用标准库**（`zipfile`、`xml.etree.ElementTree`、`re`、`json` 等），不需要安装 python-docx。
- 可选：若遇到 `.doc`/`.wps` 等旧格式，用系统 `soffice --headless --convert-to docx` 转换后再抽取（非必需）。

## 3. 快速调用

设 `SKILL_DIR` 为本目录（评测环境为 `/skills/weekly-skill`），`<DOCX>` 为案例 Word，`<CASE_ID>` 为 C01/C02/C03 等：

```bash
# 1) 抽取正文、表格、高亮、批注与 E## 目标
python3 "$SKILL_DIR/scripts/extract_docx.py" "<DOCX>" --out-dir /app/work/extract

# 2) 读 extracted.md / diagnoses.json；把作者要求中需逐字保留的锁定片段写入 /app/work/locks.txt
python3 "$SKILL_DIR/scripts/diagnose_targets.py" --extracted /app/work/extract/extracted.json \
  --locks /app/work/locks.txt --out-dir /app/work/extract

# 3) 复制 revisions.template.json -> /app/work/revisions.json，逐段填写 action/revised/rationale/protected_points
#    同时写 /app/work/checklist.json（字段见 references/fidelity-checklist.md）

# 4) 保真核验（ERROR 必须修到 0；WARN 逐条判断并在 checklist notes 说明）
python3 "$SKILL_DIR/scripts/verify_fidelity.py" --extracted /app/work/extract/extracted.json \
  --revised /app/work/revisions.json --locks /app/work/locks.txt --out /app/output/verification.json

# 5) 组装并校验输出
python3 "$SKILL_DIR/scripts/assemble_result.py" --extracted /app/work/extract/extracted.json \
  --revisions /app/work/revisions.json --checklist /app/work/checklist.json \
  --verification /app/output/verification.json --case-id "<CASE_ID>" \
  --meta /app/work/meta.json --out-dir /app/output
```

生成文件：`/app/output/result.json`（主结果）、`rewrites.md`、`fidelity-checklist.md`、`verification.json`、`validation-report.json`；另按 `references/output-schema.md` 写 `run-log.json`。

## 4. 输入 / 输出

- 输入：`/input/case.json`、`/input/task.md`、案例材料 `.docx`（含编辑要求、E01–E0N 编号/黄色高亮/批注、锁定范围）。
- 输出外层字段固定为 `case_id`、`result`、`evidence`、`status`、`uncertainties`；`result.replacements` 给逐段替换稿，`result.fidelity_checklist` 给逐段核对表。详见 `references/output-schema.md`。

## 5. 判断口径（摘要）

1. **只改圈定段落**；未编号段落与锁定文本逐字不动。
2. 先列保护清单（事实/数据/比较方向/术语/方法；引文与归属；计划/示例/解释 vs 已完成；hedge/边界/否定；锁定文本），再判断 AI 特征。
3. 动作从轻到重：keep → 等义轻改 → 删套话/合并重述/重排/拆句/具体化；禁止新增事实、移动引文、删必要限定、把相关写因果、把计划写完成。
4. 机器核验只是“可机检项”，不能替代上下文判断；`diagnose_targets.py` 的候选命中不是判定结果，不得按命中数量改稿。

## 6. 限制与失败处理

| 情况 | 行为 |
|---|---|
| 非 .docx / 损坏 / 加密 | 尝试系统转换；失败则 `status.code=unable_to_determine` 并在 `uncertainties` 写缺项与影响 |
| 找不到 E## 编号 | 以黄色高亮段落回退为 H01… 并在报告说明；无线索时不臆造编号 |
| 目标编号缺失/跳跃 | 按实际存在编号处理，缺号写入 `uncertainties` |
| 锁定与编辑要求冲突 | 锁定优先；冲突写入 `uncertainties`，相关 checklist 标 `needs_review` |
| 时间/请求预算不足 | 先保存已完成部分（`status.code=partial`），再增量补齐 |
| 核验 ERROR 未解决 | 不标 `success`；修复或在 `residual_risks`/`uncertainties` 如实说明 |

## 7. 复用到新案例

1. 只需替换 `<DOCX>` 与 `<CASE_ID>`；语言、体裁、锁定文本都从 Word 的 directives、批注和正文读取，不写死在脚本里。
2. 新领域术语若需要保护，可追加到 `/app/work/locks.txt`（逐条逐字），或把新短语加入 `resources/pattern-lexicon.json` 的 `protected_markers`（不影响已有规则）。
3. 若作者要求与默认规则不同，以 Word 作者要求为准，并在 `rationale`/`checklist notes` 说明依据。

## 8. 自测与已知边界

- 用自拟合成 docx（中文 5 目标、英文 5 目标，含黄色高亮、原生批注、表格、锁定文本）验证了抽取→诊断→改写→核验→组装的完整链路；正常改写 0 ERROR、1 WARN（hedge 堆叠压缩，已在 checklist 记录）；故意构造的坏改写 5/5 目标被核验捕获（数字/引文/锁定/状态/因果/keep 改动等）。
- 固定案例的 .docx 仅在评测运行时提供，公开包只有 `input.json` 与共用说明，因此未对固定案例运行；也未拿到 P01 的原始 docx。详见 `examples/sample_run_log.json` 与 `SUBMISSION.md`。