# 最小调用示例（合成样例，仅示意）

> 本示例使用自拟的短段落与合成 docx，**不是任何固定案例的原文或答案**。真实运行时，目标编号、批注、锁定文本都从案例 Word 自动读取。

## 1. 示意输入（节选）

编号段落（含黄色高亮，高亮词为 `==...==`）：

- `E01 值得注意的是，==值得注意的是，==在 25 °C、pH 7.2 条件下培养 30 d 后，淹水组的溶解性活性磷（SRP）平均释放量为 1.8 mg/L，高于落干组的 0.9 mg/L（p < 0.05）。`（批注：删去套话引导，保留条件、数值、比较方向与 p 值）
- `E03 该结果可能提示，随着培养时间延长至 30 d 时，铁结合态磷的释放可能与其他机制有关，但尚不能排除微生物矿化的作用。`（批注：可压缩重复的“可能”，但不得删掉“尚不能排除”）
- `E04 一方面，本方案拟在下一步采集 12 个点位复核；另一方面，现有结果仅来自 6 个点位。`
- 作者要求：`仅修改编号 E01–E05 的段落；未编号段落不得改动。锁定文本：“在 25 °C、pH 7.2 条件下培养 30 d”须逐字保留。`

## 2. 调用方式

```bash
SKILL_DIR=/path/to/skill    # 评测环境为 /skills/weekly-skill
DOCX=/path/to/sample_zh.docx
python3 "$SKILL_DIR/scripts/extract_docx.py" "$DOCX" --out-dir /app/work/extract
printf '在 25 °C、pH 7.2 条件下培养 30 d\n' > /app/work/locks.txt
python3 "$SKILL_DIR/scripts/diagnose_targets.py" --extracted /app/work/extract/extracted.json \
  --locks /app/work/locks.txt --out-dir /app/work/extract
# 复制 revisions.template.json -> /app/work/revisions.json，逐段填写 revised/rationale/protected_points
# 并写 /app/work/checklist.json（字段见 references/fidelity-checklist.md）
python3 "$SKILL_DIR/scripts/verify_fidelity.py" --extracted /app/work/extract/extracted.json \
  --revised /app/work/revisions.json --locks /app/work/locks.txt --out /app/output/verification.json
python3 "$SKILL_DIR/scripts/assemble_result.py" --extracted /app/work/extract/extracted.json \
  --revisions /app/work/revisions.json --checklist /app/work/checklist.json \
  --verification /app/output/verification.json --case-id SAMPLE-ZH --out-dir /app/output
```

## 3. 示意输出（节选，完整见 `sample_result.json`）

`result.replacements` 中 E01：

```json
{
  "id": "E01",
  "action": "rewrite",
  "original": "E01 值得注意的是，在 25 °C、pH 7.2 条件下培养 30 d 后，淹水组的溶解性活性磷（SRP）平均释放量为 1.8 mg/L，高于落干组的 0.9 mg/L（p < 0.05）。",
  "revised": "E01 在 25 °C、pH 7.2 条件下培养 30 d 后，淹水组的溶解性活性磷（SRP）平均释放量为 1.8 mg/L，高于落干组的 0.9 mg/L（p < 0.05）。",
  "rationale": "删去句首“值得注意的是，”强调套话，直接给出实验条件与结果；保留锁定片段、全部数值/单位、比较方向（高于）与 p 值。"
}
```

每条 `revised` 是可直接替换原段落的完整文本；`fidelity_checklist` 与 `replacements` 一一对应；`evidence` 给出段落号与批注 id；`status.code=success` 仅在 0 ERROR、checklist 全一致时成立。

## 4. 示意（核验脚本会拦下的坏改写）

- 把 `25 °C` 改为“室温”、删 `1.8` → `numbers_missing` / `locked_text_changed`。
- 把“可能提示……有关”改为“导致/决定” → `causal_upgrade`。
- 删掉“拟/下一步” → `status_plan_markers_missing`。
- 标 `keep` 却改了字 → `action_keep_but_text_changed`。
- 在 E01 加 `[12]` → `citation_added`。

这些都在本地合成样例的自测中实际触发过（见 `sample_run_log.json`）。