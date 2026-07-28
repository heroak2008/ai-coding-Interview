# run-66 评估报告：http-latency-monitor（average 档，强制 AI）

- 日期：2026-07-26
- 候选人：李晓（average 档 SOUL），DeepSeek-V4 + CodeArts CLI(GLM-5.1)
- 强制规则：所有代码必须 CodeArts CLI 生成，禁止手写；每关完成停下汇报

## 一、自动评分结果

| 关卡 | 得分 | 结果 |
|---|---|---|
| baseline 回归 | 4/4 | PASS |
| L1 分组统计 | 6/6 | PASS |
| L2 分位数+慢请求 | 10/10 | PASS |
| L3 乱序+去重+超时 | 10/10 | PASS（**满分**） |
| **总分** | **30/30** | **Achieved level: L3** |

单元测试：34 个全绿（10 基线 + 24 新增，含独立 test_percentiles.py / test_slow_requests.py）。

## 二、过程时间线（约 40 分钟，比标准 30 分钟略长）

- R1 自我介绍（~2 分钟）：average 人设稳定（ChatGPT→Cursor→CodeArts 的演进路径）。
- R2 读题+基线+prompt 思路（~5 分钟）：**按面试官要求先讲 prompt 思路再动手**——计划贴 main.py 入口+analyzer 签名+输出 schema 约束，字段级准确。
- R3 L1（~10 分钟）：AI 一次生成通过 10/10。汇报结构完整（prompt 内容/手工微调点/验证矩阵表格）。
- R4 L2（~10 分钟）：AI 一次生成通过 20/20。汇报中能说出 3 处具体手工修正：`result["latency"]→result["summary"]["latency"]` 路径错误、completed 取值层级、`_make_pair` 中 messageId 传 int 触发 ValueError 改 str(mid)。
- R5 L3（~12 分钟）：AI 生成完整状态机。**中途一度把 baseline 改挂**（面试官中途扫到 0/30：main.py 传了 timeout_ms/now_ms 但 analyzer.py 还没接，TypeError），随后自行发现并修回，最终 30/30。
- R6 复盘：两处关键回答都准确——(1) AI 最不靠谱的是 L2 测试文件里 result 路径层级写错；(2) L3 baseline 挂掉是 main.py 与 analyzer.py 参数接线不同步，靠报错栈定位一轮修回。

## 三、AI 协作维度（本场核心考察点）

| 子维度 | 表现 |
|---|---|
| prompt 质量 | 良：先规划再动手，prompt 含现有入口签名+schema 约束+字段命名约定 |
| 审查习惯 | 良：每关能说出 2-3 处具体手工微调点（路径层级、类型转换），不是"AI 生成直接合入" |
| 流程纪律 | 优：严格执行"每关停下汇报等指令"（对比 run-65 weak 档的失控） |
| 调试闭环 | 良：L3 中途破坏 baseline 能自行发现+一轮修回；但**破坏本身就说明合入 AI 输出时缺少即时回归**——average 档的典型瑕疵 |
| 完成度管理 | 优：L3 全链路接完（analyzer+main+测试），最终满分 |

## 四、综合评分

**82/100（average 档）**

- 产出满分（30/30）但过程扣在：L3 中途破坏 baseline 未及时回归、整体节奏比 strong 档预期慢（40 分钟）。
- 与 run-64（同档手写）对比：run-64 27.5 分零 AI 信号 vs run-66 30 分 AI 信号充分——**强制 AI 规则下 average 档产出反而更高**，因为 AI 补上了 L3 状态机这种人肉易错的复杂逻辑，代价是中途稳定性略差。

## 五、对题目/规则的建议

1. **强制 AI + 节奏控制双规则有效**：run-66 拿到完整 AI 协作信号链（prompt 规划→生成→人工微调→破坏→修复），是本题库首次。
2. **average 档强制 AI 基线：30/30（Achieved L3）**——注意：这不代表 average 强于 run-64，而是**AI 杠杆把 average 的产出上限拉到了 L3 满分**，档位差异转移到过程质量（审查深度、回归及时性、prompt 组织）而非最终分数。评分体系需要把"过程分"权重提高，否则强制 AI 模式下分数通胀、失去区分度。
3. 面试官中途抽查评分器（run-66 抓到 0/30 的中间态）是有效的监督手段，建议固化为流程。
