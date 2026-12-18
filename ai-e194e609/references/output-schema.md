# 输出字段与文件规范（output-schema）

## 1. 交付目录（默认 `/app/output`）

| 文件 | 必需 | 内容 |
|---|---|---|
| `result.json` | 是 | 机器可读主结果，含外层五字段与 `result.replacements` / `result.fidelity_checklist` |
| `rewrites.md` | 是（脚本生成） | 逐段“原文 / 替换稿 / 修改说明”的可读版 |
| `fidelity-checklist.md` | 是（脚本生成） | 逐段核对表（表格） |
| `verification.json` | 是（脚本生成） | `verify_fidelity.py` 的确定性核验结果 |
| `run-log.json` | 是 | 实际输入、命令、模型/工具、起止时间、修订与限制记录 |
| `validation-report.json` | 建议（脚本生成） | `assemble_result.py` 的一致性校验报告 |

## 2. `result.json` 外层字段（固定）

```json
{
  "case_id": "C01",
  "result": {
    "language": "zh",
    "replacements": [],
    "fidelity_checklist": []
  },
  "evidence": [],
  "status": {"code": "success", "reason": ""},
  "uncertainties": []
}
```

- `status.code` ∈ `success` / `partial` / `unable_to_determine` / `refused` / `failed`；
  不完整、有未解决 ERROR、材料缺失或超预算时不要标 `success`，用 `partial` 并写 `reason`。
- `uncertainties` 为字符串数组：未报告、冲突、权限、适用边界、解析警告、未解决项。
- `evidence` 为对象数组：`{"target_id":"E01","type":"location|comment|directive|quote","locator":"¶12 / comment id=3 / ¶5","content":"原文短引或说明"}`。

## 3. `result.replacements[]`

```json
{
  "id": "E01",
  "paragraph_indices": [12],
  "action": "keep|light_edit|rewrite",
  "original": "原稿该编号段落的逐字原文",
  "revised": "可直接替换的成稿（keep 时与 original 一致）",
  "rationale": "改了什么、为什么、保留了什么",
  "protected_points": [
    {"type": "number|data|comparison|term|method|status|citation|negation|strength|scope|locked|other",
     "detail": "具体保护的事实/数字/引文/状态/限定"}
  ],
  "residual_risks": ["可空；有则写清未消除的边界或待复核点"]
}
```

要求：
- 覆盖 `/app/work/extract/extracted.json` 的每个 target（E01–E0N；无编号时用 H01… 并在 uncertainties 说明）；
- `original` 与抽取结果逐字一致（不要把 `E01` 编号删掉；保留原段全部文字）；
- `revised` 是完整段落文本，不是要点清单，也不是“建议……”。

## 4. `result.fidelity_checklist[]`

```json
{
  "id": "E01",
  "checks": {
    "scope_only_target": true,
    "numbers_units": true,
    "facts_comparison": true,
    "terms_method": true,
    "citations_attribution": true,
    "research_status": true,
    "claim_strength_scope": true,
    "locked_text": true,
    "expression_improved": true,
    "paragraph_function": true
  },
  "status": "pass",
  "notes": "处理了……；保留了……"
}
```

与 replacements 同编号、同数量、一一对应。全部 checks 为 true 且无 ERROR 才可 `pass`。

## 5. 中间文件（`/app/work/`）

| 文件 | 产生方式 | 说明 |
|---|---|---|
| `extract/extracted.json` / `.md` | `extract_docx.py` | 正文、表格、高亮、批注、directives、targets |
| `extract/diagnoses.json` | `diagnose_targets.py` | 每个 target 的候选模式/保护项/数字/锁定命中 |
| `extract/revisions.template.json` | `diagnose_targets.py` | 复制为 `/app/work/revisions.json` 后填写 |
| `revisions.json` | 模型撰写 | `{"case_id":"C01","targets":[...]}`，每项含 id/original/action/revised/rationale/protected_points/residual_risks |
| `checklist.json` | 模型撰写 | `{"items":[{"id":"E01","checks":{...},"status":"...","notes":"..."}]}` |
| `meta.json` | 模型撰写（可选） | `{"evidence":[...],"status":{...},"uncertainties":[...]}` |
| `locks.txt` | 模型从作者要求/批注整理 | 每行一条需逐字保留的锁定文本 |

## 6. `run-log.json` 建议字段

```json
{
  "case_id": "C01",
  "inputs": [{"path": "materials/xxx.docx", "sha256": "..."}],
  "tools": ["python3", "extract_docx.py", "diagnose_targets.py", "verify_fidelity.py", "assemble_result.py"],
  "commands": ["..."],
  "model": "记录实际使用的模型/版本（不编造）",
  "started_at": "ISO 8601",
  "finished_at": "ISO 8601",
  "iterations": [{"round": 1, "verification_errors": 2, "note": "..."}],
  "manual_changes": "若有人工修订：actor=human 与前后值；无则写 none",
  "limits": "未能完成的检查、未取得材料、超预算部分等"
}
```