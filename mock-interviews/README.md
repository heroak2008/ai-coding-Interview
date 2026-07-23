# 模拟面试记录归档

本目录归档 AI 模拟面试的原始记录（transcript.md 逐字记录 + 各场评估报告），供人类面试官参考面试过程与题目打磨依据。

## 结构
- `run-N/`：每场面试一个目录，含 transcript.md（逐字问答+时间戳）和评估报告
- `_root/`：跨场次的校准总报告（难度校准、时长合规）

## 面试架构
- 面试官：Hermes Agent（K3 模型）
- 候选人：Hermes Agent（DeepSeek-V4-Pro，weak/average/strong 三档人设）
- 候选人编码工具：CodeArts CLI（GLM-5.1）

## 说明
- run-16/19/20/21/22/23/24/25/26/34/35 目录对应的场次因污染或流程问题作废，仅保留供参考
- 作废原因详见 `_root/时长合规总报告.md` 和各场 transcript 备注
