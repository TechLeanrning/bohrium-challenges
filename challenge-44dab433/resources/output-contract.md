# 运行输出契约 v0.6

交付一个UTF-8 JSON对象，可直接回复或交付一个JSON文件并给出唯一链接：
{"case_id":"以实际输入编号为准","result":{"text":"完整正文"},"evidence":[{"material_id":"材料编号","supports":"对应主张"}],"changes":[],"status":{"code":"success","reason":""},"uncertainties":[]}

起草的changes为空；修改任务可记录主要改动，不能以改动清单代替完整稿。status记录success/partial/unable_to_determine/refused/failed，非success说明实际原因。uncertainties记录实际影响交付的材料缺口，没有则为空。不得伪造文件、引用或执行状态。字数是编辑目标，不按合理的少量超出机械扣内容分。

执行器采集真实输入/输出、文件快照及实际加载记录。文件链接和卡片均可作为明确交付；只采最终明确交付版本，不挑选最好版本。自然任务题保留原始主响应，case/request编号和运行状态来自真实计划/日志；没有独立元数据通道时decision/action/reason允许null，不算选手错误，不改写原响应补字段。忠实摘录等任务以整个原始响应核对。宿主自动发现不在本次结果质量中推断。
