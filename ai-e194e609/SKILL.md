---
name: faithful-ai-rewrite
description: 科研写作保真改写：针对 Word 原稿中已圈定（E01–E08 编号、黄色高亮或批注）的段落做“去 AI 味儿”的可直接替换改写，同时逐项保住事实、数据、比较方向、术语、引文归属、研究状态（计划/已做/示例/解释）、必要限定与论断力度，并交付逐段替换稿与保真核对表。当任务要求润色/改写论文段落、去除 AI 套话、按 Word 批注修改、或交付替换稿+保真核对表时使用。
---

# 科研写作保真改写（faithful-ai-rewrite）

## 1. 适用与不适用

**适用**：输入含完整原稿 Word（.docx），其中用编号（E01–E08）、黄色高亮或原生批注圈定了需要处理的段落；要求逐段给出“可直接替换原文”的改写稿，并说明保真核对情况。语言可能是中文或英文（跟随原稿，不擅改语言）。

**不适用**：未圈定段落的全篇润色；重写研究内容或补写缺失论证；翻译任务；数据复算；参考文献格式统一。未编号段落只读作上下文，**不改**。

## 2. 硬性红线（任何一条都不能犯）

1. **只改圈定段落**（E01–E0N 或高亮/批注指定的段落）。锁定文本（作者要求中注明“锁定/不得改动/逐字保留”的句子或引文）逐字保留；未编号段落零改动。
2. **不新增、不篡改事实**：数字、单位、样本量、对象、时间、比较基准、方法步骤与方向、术语定义，必须与原文一致。
3. **不动证据**：引用标记（如 `[12]`、`(Smith et al., 2020)`）、引文归属、引号内原文、否定范围必须原样保留，不得把引文挪到另一项主张。
4. **不升级研究状态**：把计划/拟验证/假设/示例/解释写成“已完成/已证实/实际观察到”属于重大错误；反之，已完成的观察也不能写成设想。
5. **不改变论断力度与边界**：描述性/相关性不能改写成因果；有限发现不能扩大为普遍结论；“may/might/suggest/初步/部分/在……条件下”等必要限定不得为了顺口而删。
6. **不反向**：不能改反比较方向（升高↔降低、高于↔低于、正相关↔负相关）、不能把否定改成肯定。
7. 若原文已清楚（如明确交代路线和未开展状态的一句话），**可保持原样**并在 rationale 中说明理由，或作有实际改善的等义轻改；不要为改而改。
8. 不得编造 Word 中没有的作者要求、批注、锁定范围或数据；解析失败或材料缺失时如实记入 `uncertainties`。

> 判定顺序：先问“这句话在说什么事实/状态/边界？”→ 看是否在保护清单内 → 再看是否有 AI 套话可改。**删除任何内容前先确认删掉后不丢独有事实、必要限定或引文落点。**

## 3. 工作流程（六步）

设 `SKILL_DIR` 为本 Skill 所在目录（评测环境固定为 `/skills/weekly-skill`；若不存在则用本 `SKILL.md` 所在目录）。所有命令用 `python3`，仅依赖标准库。

**Step 1 读取输入与范围**
- 读 `/input/case.json`、`/input/task.md`（若存在，其它路径以实际为准），确认案例编号 `case_id`、材料路径、案例特别说明（如“C01 的 E01 可保留并说明理由”）。
- 用脚本抽取 Word 的正文、表格、黄色高亮与**原生批注**：
  ```bash
  python3 "$SKILL_DIR/scripts/extract_docx.py" "<材料.docx>" --out-dir /app/work/extract
  ```
- 阅读生成的 `/app/work/extract/extracted.md`；特别注意 `directives`（作者范围/锁定要求）和每个目标的 `comments`。把作者要求里逐字锁定的片段（若有）每行一条写入 `/app/work/locks.txt`（无则留空文件）。

**Step 2 标注候选与保护项**
```bash
python3 "$SKILL_DIR/scripts/diagnose_targets.py" --extracted /app/work/extract/extracted.json \
  --locks /app/work/locks.txt --out-dir /app/work/extract
```
- 读 `/app/work/extract/diagnoses.json`：`candidate_patterns` 只是提示，**必须结合上下文与作者要求判断**是否真构成编辑问题；命中词的句子若承载必要限定、引文或技术术语，应保留。`protected`/`numbers`/`locked_matches` 是必须守住的清单。
- 生成 `/app/work/extract/revisions.template.json`：把它复制为 `/app/work/revisions.json`，其中 `original` 已逐字填好，**不要改动 original**。

**Step 3 逐段诊断与改写**
- 对每个 E##：先读它所在章节（上下文段落）确认段落功能；写清“保护清单”（事实/数据/比较方向/术语/方法/状态/引文/否定/力度/边界/锁定）；再判断 AI 特征属于哪类并选择动作。
- 规则详见 `references/rewrite-rules.md`；核对项见 `references/fidelity-checklist.md`；输出字段见 `references/output-schema.md`。常见病句/套话模式与改写示例见 `references/rewrite-rules.md`。
- 改写时保持原语言、原术语和原段落功能（主题句/过渡/局限/结论），优先“删空话、并重述、拆长句、把抽象表态落到具体命题”，而不是换同义词。

**Step 4 写 `/app/work/revisions.json`**
每个目标填写：`id`、`original`（保持模板原样）、`action`（`keep` / `light_edit` / `rewrite`）、`revised`（可直接粘贴的成稿；`keep` 时等于原文）、`rationale`（改了什么、为什么、保留了哪些保护点）、`protected_points`（类型+细节的对象数组）、`residual_risks`（字符串数组，可空）。

**Step 5 机器核验并迭代**
```bash
python3 "$SKILL_DIR/scripts/verify_fidelity.py" --extracted /app/work/extract/extracted.json \
  --revised /app/work/revisions.json --locks /app/work/locks.txt --out /app/output/verification.json
```
- `ERROR`（数字/引文/锁定文本/计划或示例状态/因果升级/对照否定/keep 却改动等）必须修正后重跑，直到为 0。
- `WARN`（hedge 数量变化、引号未逐字、压缩比例、绝对词新增等）逐条人工判断：若是有意的等义改写，在 checklist 备注或 `uncertainties` 说明；若造成含义漂移则改回。

**Step 6 组装并校验交付**
1. 写 `/app/work/checklist.json`：`{"items":[{"id":"E01","checks":{...}, "status":"pass|pass_with_note|needs_review|fail","notes":""}]}`，检查项键名见 `references/fidelity-checklist.md`。
2. （建议）写 `/app/work/meta.json`：`{"evidence":[...], "status":{"code":"success","reason":""}, "uncertainties":[]}`；不写则由脚本自动从目标位置/批注生成。
3. 运行：
   ```bash
   python3 "$SKILL_DIR/scripts/assemble_result.py" --extracted /app/work/extract/extracted.json \
     --revisions /app/work/revisions.json --checklist /app/work/checklist.json \
     --verification /app/output/verification.json --case-id "<C01/C02/C03>" \
     --meta /app/work/meta.json --out-dir /app/output
   ```
4. 若打印 `ISSUE`/`VER-ERROR`，修正对应文件后重跑；确认 `/app/output/result.json`、`rewrites.md`、`fidelity-checklist.md`、`verification.json` 均已生成且一致。
5. 写 `/app/output/run-log.json`：记录实际输入文件与 SHA-256、执行的脚本与命令、模型/工具、开始与结束时间（ISO 8601）、人工或模型修订说明、已知限制、未完成部分。不要编造模型名或耗时。

## 4. 输出契约（必须落地）

最终以 `/app/output/result.json` 为准，外层字段固定为 `case_id`、`result`、`evidence`、`status`、`uncertainties`：

- `result.replacements`：按 `E01…` 排列，每条含 `id`、`action`、`original`、`revised`、`rationale`、`protected_points`、`residual_risks`。
- `result.fidelity_checklist`：与 replacements 同编号一一对应，每条的 `checks` 为布尔对象，`status` 与 `notes` 准确。
- `evidence`：定位记录（段落号、Word 批注 id、作者要求段落、原文短引），能被他人按记录回查。
- `status`：`{"code":"success|partial|unable_to_determine|refused|failed","reason":"..."}`。
- `uncertainties`：未解决歧义、材料缺失、脚本提示中未处理项、边界说明。

另外保留可读版 `/app/output/rewrites.md`、`/app/output/fidelity-checklist.md`、`/app/output/verification.json`、`/app/output/run-log.json`。完整字段规范见 `references/output-schema.md`。

## 5. 异常与状态处理

| 情况 | 处置 |
|---|---|
| 材料是 .doc/.wps/加密/损坏，`extract_docx.py` 失败 | 尝试用系统工具转换（如 `soffice --headless --convert-to docx`）后再抽取；仍失败则 `status.code=unable_to_determine`，说明缺项与影响，不编造正文 |
| 抽取不到 E## 编号 | 检查 `extracted.md` 的 `[YELLOW]` 段落与批注；脚本会以 `H01…` 作为回退编号并在报告中说明；若仍无线索，在 `uncertainties` 说明并用最接近的高亮段落，不臆造编号 |
| 某目标缺失/编号跳跃 | 按实际存在的编号处理；缺失编号写入 `uncertainties`，不补写未给段落 |
| 上下文过长/预算紧张 | 先保存已完成的 `result.json` 初稿（`status.code=partial`），再逐个目标增量更新；每次先保证已写目标的 `revised` 与 `original` 完整 |
| 锁定范围与编辑委托冲突 | 以 Word 作者要求和锁定文本为准（锁定优先）；冲突写入 `uncertainties` |
| 核验脚本报 ERROR 但认为原稿有误 | 不擅自“修正”原稿事实；保持忠实并在 `residual_risks`/`uncertainties` 说明，checklist 状态置 `needs_review` |

## 6. 效率预算（参考执行限制 64 次请求 / 900 秒）

- 抽取→诊断一轮完成；不要逐段重复读整个 docx，读 `extracted.md` 和 `diagnoses.json` 即可。
- 先一次性写完 8 段初稿（或分两批），再跑一次核验集中修错；通常 2–3 轮核验足够。
- 每段 `revised` 建议不超过原文的 1.2 倍；不要改写未圈定段落或添加原稿没有的引用。

## 7. 交付前自查（8 条）

1. 只改了 E01–E0N；未编号段落与锁定文本逐字未动。
2. 每个目标都有 `revised`、`rationale`、`protected_points`；`keep` 的目标 `revised==original` 且写明理由。
3. 数字/单位/样本量/比较方向与原文一致，无新增数字。
4. 引用标记与引文归属一致，引号原文未改。
5. 计划/拟验证/示例/解释没有被写成已完成研究。
6. hedge 与边界没有被删除或强化；相关性没有被写成因果。
7. `verify_fidelity.py` 的 ERROR 为 0；WARN 已解释或修正。
8. `result.json` 外层五字段齐全，`fidelity_checklist` 与 replacements 一一对应且状态真实。

## 8. 资源清单

- `references/rewrite-rules.md`：保护清单、AI 特征判断、改写动作库、陷阱与决策流程（写稿前必读）。
- `references/fidelity-checklist.md`：逐段核对表字段与常见错误表。
- `references/output-schema.md`：`result.json` 及各中间文件字段定义。
- `resources/pattern-lexicon.json`：候选模式与受保护标记词表（仅定位提示，不得按命中数量判分或改稿）。
- `scripts/extract_docx.py`：标准库抽取 docx 正文/表格/高亮/批注/E## 目标。
- `scripts/diagnose_targets.py`：标注候选模式、受保护成分、锁定词，并生成 revision 模板。
- `scripts/verify_fidelity.py`：原文↔改写稿的确定性保真核验。
- `scripts/assemble_result.py`：合并产出 `result.json`、可读稿与核对表并校验一致性。
- `examples/`：合成样例（**示例，非固定案例输出**）及自测运行记录，展示输入→输出的最小调用方式。

## 9. 最小示例（说明接口）

见 `examples/SAMPLE.md`：对一个自拟短段（标注 `E01`）演示抽取、填写 revisions、核验与产出 `result.json` 的完整流程。示例输出仅为示意，不是任何固定案例的答案。