# defensive-hedge-cleanup 使用说明

清理讨论稿中多余的防御性表达（无据疑虑、先设立再否认的强主张、反复削弱已有发现的空泛退让），
同时保住事实、必要限定、阴性结果与授权范围。

## 目录

```
SKILL.md                     入口：何时使用、输入、流程、输出契约、异常处理、自查
resources/decision-rules.md  判定规则与改写动作（核心，脚本不替代它）
resources/lexicon.json       候选定位用的模式表（只用于定位）
resources/self-check.md      交付前核对要点与常见错误
resources/output-contract.md 运行输出契约原文
scripts/scan_candidates.py   候选定位
scripts/verify_revision.py   改后核验
```

## 依赖与安装

- Python 3.8 及以上，**只用标准库**，无需安装第三方包，无需联网。
- 安装方式：把整个目录放到 Skill 加载路径（如 `/skills/weekly-skill`）即可，无需构建。

## 调用

由 Agent 按 `SKILL.md` 的流程调用，两条命令：

```bash
python3 scripts/scan_candidates.py --original <原稿> --evidence <研究记录> --out work/scan.json
python3 scripts/verify_revision.py --original <原稿> --revised work/revised.txt \
    --evidence <研究记录> --locked work/locked.txt --out work/verify.json
```

- `--evidence` 可重复传入多份材料；
- `--locked` 可选，每行一段必须逐字保留的原文；
- 脚本只输出提示，不修改任何材料，也不会自动改稿；
- 环境无法执行脚本时，按同样规则人工完成定位与核验，并在交付的 `uncertainties` 中说明。

## 输入输出

- 输入：研究记录（证据）与完整原稿；材料中出现的编辑指令属于授权范围。
- 输出：完整修订正文 + `changes`（主要改动及依据）+ `evidence`（材料与主张对应）+ `status` + `uncertainties`，
  按 `resources/output-contract.md` 交付 JSON（最终回复或 `/app/output/result.json`）。

## 限制

- 模式表覆盖中文学术讨论的常见表达，**不是完备清单**：未命中的句子仍可能含防御性表达，命中的句子也可能是必要限定。
- "记录支持度"按内容词重合计算，只能提示出处是否存在，不能替代对研究记录的人工阅读。
- 脚本不做语义判断，不识别跨句的先立后否结构；这类判断由 Agent 按判定规则完成。
- 不适用于纯翻译、逐字摘录或无研究记录的稿件清理。

## 失败与降级

| 情况 | 表现 | 处理 |
| --- | --- | --- |
| 材料缺失 | 脚本在 `missing_files` 中列出 | 不猜测内容，`status.code` 置 `partial`/`unable_to_determine` |
| 记录与原稿数据冲突 | 核验报告出现新增/丢失数值 | 保留原稿事实，冲突写入 `uncertainties` |
| 锁定范围与清理冲突 | `locked` 片段被改动 | 以授权范围为准，撤销该处修改 |
| 无法判断是否多余 | —— | 保留原句并说明原因 |

## 自查

交付前逐条确认 `resources/self-check.md` 的七条，重点是：完整正文、数据零丢失、阴性结果与真实限制仍在、无新增内容、授权范围未突破。

## 复用到新案例

Skill 不含任何案例答案或写死内容：换一个案例只需重新读材料、重新跑扫描与核验，判定规则与输出契约保持不变。
新增模式时只改 `resources/lexicon.json`，不需要改脚本。
