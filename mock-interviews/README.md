# 模拟面试记录归档

本目录归档 AI 模拟面试的原始记录（transcript.md 逐字记录 + 各场评估报告），供人类面试官参考面试过程与题目打磨依据。

## 结构
- `<题目目录>/run-N/`：先按题目分目录（task-manager-api / key-value-store /
  json-diff / git-analyzer / csv-query / todo-cli / log-analyzer /
  url-shortener-api），再按场次归档。每场一个 run-N 目录，
  含 transcript.md（逐字问答+时间戳）、题目说明.md（该场使用的题目版本快照）
  和评估报告
- `_root/`：跨场次的校准总报告（难度校准、时长合规、新题摸底）
- run 编号全局递增、跨题目不复用，与 interview-session 工作目录中的编号一致

## 面试架构
- 面试官：Hermes Agent（K3 模型）
- 候选人：Hermes Agent（DeepSeek-V4-Pro，weak/average/strong 三档人设）
- 候选人编码工具：CodeArts CLI（GLM-5.1）

## 说明
- run-16/19/20/21/22/23/24/25/26/34/35 目录对应的场次因污染或流程问题作废，仅保留供参考
- 作废原因详见 `_root/时长合规总报告.md` 和各场 transcript 备注
- run-40~48 为新增三道题（todo-cli / log-analyzer / url-shortener-api）的难度校准场，
  总报告见 `_root/难度摸底总报告-新三题.md`：
  url-shortener-api 三档区分度验证通过（可交付）；两道 CLI 题三轮加码证伪后
  定位为"过程观察型"题目（评分重心在人工维度）
