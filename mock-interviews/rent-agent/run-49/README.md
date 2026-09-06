# 租房 Agent 题目实操验收 · run-49

本目录记录同一 AI 顺序模拟考生、面试官的实操验收，不是独立盲测或真实招聘结论。
候选人代码保存在 `candidate/`；母版仅作为题面及隐藏评分来源，不写入答案。

## 交付

- [题目验收报告](D:/code/ai_interview/ai-coding-Interview/mock-interviews/rent-agent/run-49/题目验收报告.md)：实操结果、25–30 分钟流程、优点、改进点及面试官提问。
- [双角色过程记录](D:/code/ai_interview/ai-coding-Interview/mock-interviews/rent-agent/run-49/transcript.md)：真实步骤与结果、角色化表述及其限制。
- `candidate/`：已冻结的模拟考生实现，原题库源码未写入答案。
- `evidence/`：原始自动评分、命令记录及补充验收输出。
- `interviewer_checks.py`：独立加验，复现 HTTP 失败路径、金额不一致和隐藏 Token 用例覆盖缺口。

结果：候选人 23/23 测试通过，自动 42/42；评分器自身 17 项回归通过。补充加验 3 项 PASS、2 项 FINDING。人工分不由同一 AI 的角色示范伪造。

当前补充加验退出 1 表示预期复现了报告中的发现，不是考生自动评分失败。
