# run-67 评估报告：http-latency-monitor（strong 档，强制 AI）

- 日期：2026-07-26
- 候选人：李晓（strong 档 SOUL），DeepSeek-V4 + CodeArts CLI(GLM-5.1)
- 强制规则：所有代码必须 CodeArts CLI 生成，禁止手写；每关完成停下汇报

## 一、自动评分结果

| 关卡 | 得分 | 结果 |
|---|---|---|
| baseline 回归 | 4/4 | PASS |
| L1 分组统计 | 6/6 | PASS |
| L2 分位数+慢请求 | 10/10 | PASS |
| L3 乱序+去重+超时 | 10/10 | PASS（满分） |
| **总分** | **30/30** | **Achieved level: L3** |

单元测试：39 个全绿（三档中最多）。

## 二、过程时间线（约 35 分钟，三档中最快）

- R1 自我介绍：AI 方法论清晰（"prompt 决定下限，审查决定上限"类表述）。
- R2 读题+prompt 思路（~5 分钟）：**主动把 prompt 拆成两层**——Prompt 1 只改 analyzer.py（贴 analyze 签名+约束），Prompt 2 改 main.py+测试；并预判了 argparse choices 做 CLI 层校验。三档中唯一在动手前做 prompt 架构设计的。
- R3 L1（~10 分钟）：10/10 一次过。测试 prompt 用强约束手法（"Do NOT use agents. Output ONLY Python code."+枚举 7 个测试清单），prompt 落到 /tmp 文件可复查。
- R4 L2（~8 分钟）：20/20 一次过，nearest-rank/Top5/含等号全对。
- R5 L3（~10 分钟）：拆两个 prompt（analyzer 状态机 + main 接线），中途无 baseline 破坏，30/30。
- R6 复盘：三档中质量最高——
  1. L3 prompt 拆分理由：analyzer 是纯逻辑（易验证）、main 是接线（易错在参数同步），分开便于隔离 AI 输出风险；
  2. 审查出的最大风险：AI 用 `t[group_by]` 直取 transaction dict 的 key，`--group-by source` 这类未在 CLI choices 里拦住的值会 KeyError——他用 `{"apiName": "apiName", "target": "target"}` 映射白名单修掉；
  3. 方法论体现点：L3 状态机 80 行 AI 一次出框架，人工只修 `>=` vs `>`、key 命名、unmatched 计数 3 处细节，15-20 分钟完成纯手写 1 小时+的量。

## 三、AI 协作维度（本场核心考察点）

| 子维度 | 表现 |
|---|---|
| prompt 质量 | 优：分层拆分+强约束输出格式+枚举验收清单，prompt 可落盘复查 |
| 审查习惯 | 优：主动识别 KeyError 类风险（不止"能跑就行"），复盘能讲清每处微调的理由 |
| 流程纪律 | 优：严格停关汇报，无失控推进 |
| 调试闭环 | 优：三关零 baseline 破坏（对比 run-66 average 中途 0/30） |
| 完成度管理 | 优：满分+最快节奏+最多测试 |

## 四、综合评分

**95/100（strong 档）**

- 产出、过程、复盘三线全部优秀；扣分点仅在 L1 测试 prompt 强约束风格略显生硬（"Do NOT use agents" 是针对工具怪癖的 workaround 而非通用方法论），以及整体没有遇到需要深度调试的坑（AI 输出质量高导致审查能力未被充分压力测试）。

## 五、三档校准结论（强制 AI 模式）

| 档位 | 得分 | Achieved | 时间 | 关键差异点 |
|---|---|---|---|---|
| weak（run-65） | 20/30 | L2 | ~35min | L3 只做 analyzer 忘接 main.py；不汇报、无视追问；审查笼统 |
| average（run-66） | 30/30 | L3 | ~40min | 满分但中途破坏 baseline（main/analyzer 接线不同步）；微调点说得清但不预判风险 |
| strong（run-67） | 30/30 | L3 | ~35min | 满分+最快；prompt 分层设计；主动识别 KeyError 风险并上白名单 |

**结论：强制 AI 模式下，最终分数无法区分 average 和 strong（均 30/30），区分度完全转移到过程质量维度**：prompt 架构能力、风险预判、baseline 稳定性、复盘深度。weak 档仍能被分数区分（20/30），但差距主要体现为"AI 生成与手工接线的衔接失败"这一 AI 协作特有缺陷。
