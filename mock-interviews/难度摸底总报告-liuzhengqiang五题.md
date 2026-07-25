# liuzhengqiang 校园版五题难度摸底总报告（average 档）

- 日期：2026-07-25
- 候选人：李晓（DeepSeek-V4，average 档 SOUL）；面试官：Hermes；AI 工具：CodeArts CLI（GLM-5.1）
- 分支：mock-interview/liuzhengqiang；场次：run-59 ~ run-63
- 归档：mock-interviews/<题目>/run-N/（transcript.md + 题目说明.md + 评估报告-average.md）

## 一、五场结果一览

| 场次 | 题目 | 形态 | 用时 | 总分 | auto_score(参考) | 折算修正 | 核心失分 |
|---|---|---|---|---|---|---|---|
| run-59 | habit-tracker | CLI | ~10min | 71 | 23/42 | ~85 | 动态验收题库缺陷（1/4 上限）；退出码误判 |
| run-60 | gpa-calculator | CLI | ~13min | 76 | 29/42 | ~87 | 同上；unittest 类方法测试不被计数 |
| run-61 | secondhand-market | REST | ~8min | 78 | 26/42 | ~90 | 错误格式/updated_at 检查方向错误 |
| run-62 | schedule-checker | CLI | ~21min | 72 | 22/42 | ~80 | **真实疏漏**：add 缺日期校验、test_partial_free 断言错误、FEATURES 未勾选 |
| run-63 | syllabus-parser | CLI | ~40min | 91 | 17/42 | ~91 | auto_score 动态验收跑 STUB 目录（0/4 完全失真） |

## 二、难度定档建议

| 题目 | 建议定档 | 理由 |
|---|---|---|
| habit-tracker | 低-中 | 存储层全封装、命令层纯透传，average 档 10 分钟做完，区分度不足 |
| gpa-calculator | 低-中 | 同上，13 分钟；隐藏行为（重修取最高、pass_fail 排除）全被 average 档命中 |
| secondhand-market | 中 | REST 形态自洽（唯一动态验收满分的题）；8 分钟做完但 R6 追问（被动超时、双重返回、并发原子化）有区分度 |
| schedule-checker | 中 | **average 档区分度最佳**：check/free 有真实边界，AI 生成会漏，候选人能审出；21 分钟首场达标 |
| syllabus-parser | 中-高 | 五题最佳：特有观察点（相对日期/归一化/冲突粒度）全部可考察，R4 调试实验设计精华，average 档 91 分但失分点与亮点都清晰 |

## 三、题库系统性缺陷汇总（仅记录，未修复）

### 1. CLI 题动态验收上限 1/4（habit-tracker、gpa-calculator、schedule-checker 实测确认）
官方 acceptance_test.py 用 subprocess 起新进程，但存储层是**纯内存单例**，子进程间状态不共享。除"非法输入退出码非零"类用例外，任何实现（含官方桩复跑）最多过 1/4。
**对照证据**：secondhand-market（REST）服务端常驻保状态，4/4 全过——CLI 题可照此改为起常驻进程或直接函数内调用（run-59 考区有候选人改写的 TempStore+monkey-patch 版本可参考）。
**syllabus-parser 更糟**：auto_score 硬编码跑题库 `tests/python/acceptance_test.py`（STUB 代码），连候选人交付物都不碰，动态 0/4 完全失真。

### 2. auto_score 静态检查四类系统性误判（五场连中）
- **退出码**：只认 commands 层字面 `sys.exit(2)`，不认 main.py 统一捕获 ValueError→exit(2)（五题桩结构本就如此设计）。
- **测试路径**：硬编码 `python/tests/test_<名>.py`（个别题加认 test_commands.py），与题目说明"在 tests/python/acceptance_test.py 扩展"的指引矛盾。
- **测试计数**：正则 `^def test_` 只认顶格函数式，unittest 类方法（带缩进）全漏（run-60 中 19 用例计为 0）。
- **检查方向错误**：secondhand-market 要求路由层引用存储层内部字段 updated_at、错误格式硬编码认 `"error":` 字段（题目从未约定）；syllabus-parser 要求命令层出现 normalize_date 字样（归一化本就该封在存储层）。

### 3. 交付规范约束弱
FEATURES.md 勾选项过少（schedule-checker 只有 1 项可勾），average 档出现 0 勾选交付（run-62）无约束。

## 四、对候选人能力的考察有效性

- **真实 AI 协作样本**：run-62（审出 AI 漏 start>=end 校验）与 run-63（审出 FileNotFoundError 不被 main.py 捕获）两场验证了关键假设——**题目必须制造"AI 容易错"的点**（真实边界、跨文件契约），否则 average 档全手写 0 轮 AI（run-59/60/61），AI 使用维度无料可评。
- **隐藏行为命中率**：average 档对"读存储层代码推导"类隐藏行为（streak 断天、重修取最高、相邻时段不算冲突、相对日期归一化）命中率 100%，说明这类点对 average 不构成区分，适合作为基础合格线；区分度应放在跨文件契约、调试归因、性能分析上（run-63 已验证）。
- **时长**：run-59/60/61 为 8~13 分钟远低于 20 分钟硬指标，run-62 约 21 分钟达标，run-63 约 40 分钟最饱满——题量与定档基本正相关。

## 五、建议（供题库作者参考，本轮未做任何修复）

1. CLI 题验收改为函数内调用式（参考 run-59 考区候选人改写版）或 REST 化。
2. auto_score 动态验收统一跑候选人目录下的验收脚本；测试路径认可题目说明指定的官方位置。
3. 退出码/错误处理检查改为行为级（实际跑非法输入看退出码）而非字面模式匹配。
4. 低-中档两题（habit/gpa）若要保留，建议增加持久化或并发需求把时长拉到 20 分钟；或明确用作初级筛选题。
5. FEATURES.md 每题补足功能项勾选项，纳入验收硬指标。
