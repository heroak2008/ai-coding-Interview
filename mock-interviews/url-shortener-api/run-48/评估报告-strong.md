# 评估报告 — url-shortener-api/python/strong（run-48）

- 日期：2026-07-24
- 题目：url-shortener-api（考题 8）
- 层级：strong（soul-strong.md）
- 总时长：17:10:22 – 17:49:04，约 39 分钟（含 R3 停滞事故约 29min 恢复开销；
  纯面试内容约 10-12min，为 strong 档典型速度）

## 完成度与评分

- F1-F6 全部完成，测试 22 个全过（含 TTL 过期、点击数不泄漏等深边界），
  FEATURES.md 全勾选，README 补了 AI Usage 说明
- 自动评分：静态 33/37 + 动态 5/5 = 38/42
- **error 字段陷阱 0/3 全避开**：候选人第一轮即发现 AI 惯性使用
  HTTPException(detail=...)，主动全部改为 JSONResponse(content={"error":...})——
  并在 R5 给出根因分析（"AI 训练数据里 HTTPException 是高频模式，
  审查阶段必须核对"）
- 静态失分约 4 分（个别格式/输出类小项）
- 人工评分：约 50/58
  - 需求拆解：先读后写，系统性过 models/storage/FEATURES/验收脚本，
    prompt 带全约束（存储层签名+模型+状态码+error 格式+F6 注册顺序），14/15
  - AI 使用过程：1 轮高质量 prompt 生成骨架 + 逐行审查纠偏 error 格式；
    F4 和测试主动选择手写（"分支密的场景给 AI 反而有风险"），11/12
  - 调试过程：R3 中断后准确核对状态续接，7/8
  - 沟通表达/讲解：出色——指出 AI 的 FastAPI 惯性、TTL 测试用 time.sleep
    的可靠性问题并给出 _force_expire 重构建议（同时尊重"存储层无需修改"
    约束选择保守方案），9/10
  - 追问：5 题全对且答出 ProxyHeadersMiddleware（weak 答环境变量、
    average 答 X-Forwarded 头，梯度清晰），9/13
- 总分估计：38 + 50 = 88/100

## url-shortener-api 三档校准汇总（最终）

| 层级 | run | 纯内容时长 | 自动分 | error 陷阱 | 总分估计 |
|---|---|---|---|---|---|
| weak | 47 | ~15min | 33/42（31静+2动） | 3/3 踩（自察未改） | ~66 |
| average | 42 | 14min | 36/42（33静+3动，旧 409 口径） | 2/3 踩（未自察） | ~80 |
| strong | 48 | ~11min | 38/42（33静+5动） | 0/3 踩（主动纠偏） | ~88 |

- **区分度完整成立**：自动分 33→36→38，动态分 2→3→5 阶梯，
  总分 66→80→88 与原 5 题校准区间（weak 72-75/avg 80-82/strong 88-92）
  基本一致（weak 略低于区间，可接受——陷阱密度更高）
- 时长梯度正确（weak>avg>strong）；纯内容时长均低于 20min 硬指标，
  与 REST 类存量题一致，靠完整流程+追问补
- **校准结论：url-shortener-api 三档区分度验证通过，可交付正式使用**

## 追问素材库新增（真实出现）

- 反代 BASE_URL 三档梯度：weak=环境变量写死 / average=X-Forwarded 头 /
  strong=ProxyHeadersMiddleware（Starlette 自带）
- error 字段三档行为：weak 自察未改 / average 未自察 / strong 主动纠偏
  并能讲出 AI 训练数据惯性根因
- 分页设计：weak/strong 答"动存储层"，average 答"命令层切片即可"——
  反向梯度，average 答案在数据量小时更务实，均可接受

## 事故记录

- R3 再次停滞 29min（与 run-47 同模式：候选人自测 uvicorn 占 3000 端口
  + agent loop 无输出）。REST 题两场校准各发生一次，疑似 strong/weak
  候选人在 R3 自测阶段启动前台 uvicorn 阻塞 agent loop。建议后续 REST 场
  R3 消息中加一句"自测时服务请用后台方式启动（nohup/&），不要前台阻塞"。
