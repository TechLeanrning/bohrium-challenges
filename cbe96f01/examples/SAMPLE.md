# 合成示例说明（非固定案例答案）

本目录下的 `synthetic_paper.md` 是为自测自行编写的虚构论文（机器人辅助认知刺激与工作记忆的随机 pilot 研究），与评测固定案例无关；`sample_result.json` 是对它的示例输出，仅用于展示字段写法与校验流程。

示例中故意植入了 12 处可核验问题，覆盖六类检查项与四类问题：
- 摘要随机化人数 90 vs 正文/表 96（事实错误，major）
- 摘要相对改善 21% vs 7.2→8.5 实算 18.1%（事实错误，moderate）
- 摘要保留率 91% vs 43/48=89.6%（事实错误，moderate）
- “32 of 43 (72.1%)” 百分比算错（事实错误，moderate）
- p=0.052 被写成 significant（统计报告，moderate）
- 讨论 9.6-point / “adjusted for baseline age” 与结果 1.3 pp、方法无校正分析矛盾（事实错误，major）
- 引文 [1] 被写成“逆转 80% 痴呆”，与引言 P007、讨论 P025 对同一文献的描述矛盾（引用支持，major）
- 引文 [2] 题录为 RCT，却用于“工作记忆下降预测功能丧失”（引用支持，moderate，needs_review）
- 从 pilot、n=84、未设盲直接跳到“effective treatment”（论证链，major）
- 参考文献 [3] 从未被正文引用（规范问题，minor）
- 缺数据可得性/利益冲突/资助声明（规范问题，moderate）
- 次要终点未校正多重比较且未标探索性（建议，suggestion）
反例守卫：Methods 与 Discussion 已明确承认“small sample size / lack of blinded outcome assessment”，未重复计为缺陷。

校验结果：`check_quotes` 24/24 verified；`validate_result` 0 issues；`render_report` 正常生成 report.md。坏样例（伪造 quote、空话建议、删去 method_design 覆盖、删去 outer evidence）被 `validate_result` 报出 6 issues，证明校验有效。
