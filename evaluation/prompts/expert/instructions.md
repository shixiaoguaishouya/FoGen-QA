# 开放题人工评分说明

请逐行阅读题干、参考答案、当前必答事实、可接受等价说法和模型回答，在 human_label 列独立选择一个标签。每行是一个“答案 × 必答事实”。同一个 item_id 的各行属于同一条答案，sheet_id 是固定事实行号。行序已随机打乱，筛选或排序时请整表操作。

## 三种标签

- correct：答案正确陈述了当前必答事实。允许语义相同的改写，不要求逐字一致。题干已经给出的条件不必重复。
- contradicted：答案对当前必答事实作出了相矛盾的错误陈述。若同一事实同时有正确与冲突内容，按 contradicted。
- missing：答案没有提到当前必答事实，或说法过于含糊，或只说对了一部分且其余部分缺失，无法认为完整满足。只说“不知道”或“信息不足”也不满足该事实。

只评当前必答事实，不按语言流畅度、回答长短或额外正确知识加分。事实中有数值、对象范围或比较方向时须一并核对。多个互斥说法并列且不表态时记 missing。accepted_equivalents 空白表示题库未列举等价说法，仍可接受明确的语义等价表达。参考答案提供背景，required_fact 才是当前行的评分单位。

## 自编练习示例

以下题干与必答事实取自本仓库题库 GK001，三个“模型回答”均为本次说明专门编写，未使用任何待评答案或既有判决。

题干：How do simple, compound, and complex STR repeat structures differ?
当前必答事实：Simple STRs contain repeat units with identical length and sequence.

1. 自编回答：“A simple STR consists of copies of the same repeat motif, so the units have the same length and sequence.” → correct，完整表达同长度、同序列。
2. 自编回答：“In a simple STR, every repeat unit has a different length and a different sequence.” → contradicted，对同一事实直接作出冲突陈述。
3. 自编回答：“STRs are useful genetic markers; complex STRs can have varied repeat patterns.” → missing，没有说明 simple STR 的结构。

请保持 human_label 初始空白，不参照其他人的评分。完成所有行后另存一份文件交回。黄色列可以下拉选择，也可以输入这三个英文标签。长答案完整保存在单元格中，若行高达到 Excel 上限，请点选 model_answer 单元格并展开公式栏阅读全文。请勿将单元格文本当作公式运行。
