# 合成示例说明（非固定案例答案）

`examples/synthetic_paper.md` 是为自测自行编写的虚构论文（某大学横断面睡眠-GPA 调查，30 段），与评测固定案例无关；`sample_result.json` 是示例输出，仅用于展示字段写法和校验流程。

示例故意植入的论证问题：
- 横断面关联写成因果（“longer sleep duration improves GPA by 0.6 points”，major）
- 0.6 分与结果段 3.42−3.05=0.37（95%CI 0.05–0.69）不一致（moderate）
- 无趋势检验却称 dose-response / causal effect（moderate）
- 无干预比较却称“most effective”、要求大学“must require later class start times”（critical）
- 摘要编造未测量的“reduced dropout risk”与 0.6 分（major）
- 排除 >20h 兼职者当混杂处理、调整模型仅含学年且探索模型被当主结果（moderate）
- ANOVA 仅报 omnibus p=0.048，缺事后比较/效应量/CI（suggestion）
- 1,200 邀请仅 320 返回（26.7%），无无应答偏倚分析（moderate）
- 引言用成人心血管队列[1]支撑“60% 大学生睡眠剥夺”（needs_review）
- 参考文献[3]从未在正文引用（minor）
- 引言假设只写 associated，结论升级为因果/最有效/政策强制（moderate）
- 缺伦理审批/知情同意/数据可得性声明（minor）
反例守卫：Limitations 已承认横断面、自报、单校样本，未重复将这三项本身报为新问题；只指出结论/摘要仍未降级的过度表述。

真实自测：`check_quotes` 24/24 verified；`validate_result` 0 issues；`render_report` 生成 16,979 字符 report.md；坏样例（伪造 quote、空话建议、删去 cross_section_consistency）被拦为 2 missing + 4 issues。
