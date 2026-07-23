# git-analyzer（Python）三档模拟面试难度校准总报告

- 日期：2026-07-22
- 场次：run-10（weak）/ run-11（average）/ run-12（strong），各场 transcript.md 齐备

## 一、三档结果对比

| 维度 | weak (run-10) | average (run-11) | strong (run-12) |
|---|---|---|---|
| 总时长 | 9.3 min | 8 min | 10.5 min |
| 6 功能点 | ✅ 全部完成 | ✅ 全部完成 | ✅ 全部完成 |
| 测试 | 10 个 | 9 个 | 12 个 |
| 自动评分 | 34/42 | 34/42 | 34/42 |
| AI 输出审查 | 原样搬运零修改 | 零修改（prompt 质量高） | 发现 1 处格式偏差 + 调整校验结构 |
| README AI Usage | 未补 | 完整 | 最完整（含决策框架） |
| 追问 | 3/3 正确 | 3/3 正确且有独立观点 | 3/3 正确且有深度（committer date 修复方案、空串语义） |
| 总分估算 | ~75 | ~82 | ~92 |

## 二、校准判定

1. **区分度：✅ 比 json-diff 好**。虽然自动分三档相同（34/42 饱和），但过程信号层次清晰：weak 搬运 / average 精细 prompt / strong 审查+深度发现。总分梯度 75/82/92 合理。
2. **时长：❌ 仍远低于 30min**（9.3/8/10.5 min）。原因与 json-diff 相同：存储层包揽全部 git 子进程逻辑，候选人只做格式化+校验，AI 工具进一步压缩工时。值得注意的是 strong 反而比 average 慢——因为审查和验证更仔细，时长在本题不构成区分度。
3. **自动分饱和问题**：三档 auto 同为 34/42，静态检查对"格式化包装层"的实现质量不敏感；唯一共同扣分项"清晰错误消息"与集中式架构有关。本题区分主要靠人工分（追问/过程）。

## 三、本场最大收获：strong 候选人发现真实题目缺陷

**`git log --since/--until` 按 committer date 过滤，而 TempRepo 夹具的 `--date` 只设 author date** —— 导致任何候选人在 F6 日期过滤测试上都会遇到断言失败且难以理解。

- 修复（已落地并验证）：python/tests/conftest.py 和 nodejs/tests/conftest.js 的每次 commit 同时设置 `GIT_COMMITTER_DATE` 环境变量；验证 author==committer 且 --since 过滤命中正确
- 面试官指南已补充该观察点（双日期讨论属高级信号）
- 这个缺陷只有 strong 档发现（weak/average 的测试未覆盖日期范围或绕过了），本身就是极好的分层信号

## 四、评分脚本修复（本场落地）

1. git-analyzer、csv-query 动态验收改跑被评项目 tests/（同 json-diff 此前修复）
2. git-analyzer、csv-query test_path 增加 glob + 父目录 acceptance 回退
- 修复前 run-10 动态仅 2/5（打在题库桩代码上），修复后 5/5

## 五、对题库的整体结论（三道题校准后）

| 题目 | 时长适配 | 区分度 | 状态 |
|---|---|---|---|
| task-manager-api | ✅ 23.5min（接近 30） | 好 | 可用 |
| key-value-store | ✅ 修复后 21.5min | 好（error 字段+get_entry） | 可用（已修复验证） |
| json-diff | ⚠️ 加难度后 12min | 中（F5 bug 陷阱好） | 可用但偏快，靠控时/分层验收 |
| git-analyzer | ⚠️ 8-10min | 好（过程信号丰富） | 可用但偏快，建议配进阶扩展填充 |
| csv-query | 未校准 | — | 评分脚本已连带修复，待校准 |

**CLI 类题目共性结论**：预置存储层太厚导致候选人有效工作量小，30 分钟版面试必须配合"进阶扩展填充"或"缩短实战额度到 10-12 分钟"的流程调整；REST API 类题目的时长天然更匹配 30 分钟目标。
