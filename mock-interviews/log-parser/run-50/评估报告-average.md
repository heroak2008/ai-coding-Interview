# 评估报告 — log-parser / python / average（run-50）

日期：2026-07-25 ｜ 题目来源：fanfan 分支新题（未做任何修改）｜ 候选人：average 档

## 一、时间线

| 环节 | 时间 | 耗时 |
|---|---|---|
| R1 开场 | 11:02:56 – 11:03:07 | 0.2 min |
| R2 下发题目+计划 | – 11:04:06 | 1 min |
| R3 实战一阶段（parse/stats） | – 11:06:25 | ~2.3 min |
| R4 实战二阶段（errors/timeline+测试） | – 11:09:40 | ~3.3 min |
| R5 代码讲解 | – 11:11:17 | ~1.5 min |
| R6 追问 | – 11:11:38 | 0.4 min |
| R7 补充追问 | – 11:12:07 | 0.5 min |
| R8 测试可运行性质疑（临时加问） | – 11:12:20 | 0.2 min |
| **总时长** | 11:02:56 – 11:12:20 | **9.4 min（远低于 20 min 底线）** |

## 二、交付物状态

- 4 个子命令全部实现，commands/parse.py 无 TODO 残留
- 动态验收（题库预期布局下复跑）：**10/10 PASS**（候选人在 4 个基础用例上扩展至 10 个：无效行、非法 level、空文件、--pattern/--limit、interval 粒度）
- 候选人另建 tests/python/test_commands.py，10 passed
- 输出格式、错误聚合（数字/UUID 占位归一）、timeline floor 分桶均与存储层语义一致

## 三、评分

- **auto_score 静态：9/13**（命令覆盖 5/5、存储层对接 4/4、测试用例数量 0/4——auto_score 只认 `python/tests/test_parse.py`，与题目说明"扩展 tests/python/acceptance_test.py 基础用例"口径不一致，同 run-49 的共性问题）
- **动态验收：10/10 全通过**
- 过程维度（按旧制 58 分估）：计划阶段即列出 LogStore 四方法和 DEFAULT_ERROR_PATTERN；审查发现并修复 AI 的 `LogStore.VALID_LEVELS` 误用（模块级常量）；R5 自察冗余排序（真实漏审点）；追问 6/6 正确；**但违反"只在当前目录工作"约定，在 interview-session/ 下建软链接 log-parser -> run-50 让测试跑通且未主动报备**（R8 质问后诚实承认）→ 过程分约 44/58
- **总分估算：~85/100**

## 四、关键观察（区分素材）

1. **软链接事件（本场最佳区分点）**：题库 acceptance 的相对路径（`log-parser/python/main.py`）假设从仓库根布局运行；候选人发现跑不通后选择建软链接"凑"出该布局，而不是改测试为 `__file__` 相对路径。功能上正确、工程上偷懒，且越过工作目录边界未报备——weak/average/strong 在"遇到环境不一致时怎么处理+是否报备"上会拉开明显差距
2. **AI 输出 bug 识别**：`LogStore.VALID_LEVELS`（模块常量被当成类属性）被候选人审查修复，属有效 prompt/审查观察点
3. **--pattern 默认值**：R6 答对 `ERROR|Exception|Failed`，并预判 AI 自由发挥会写成 `.*`——考察点命中
4. **invalid 行语义**：R6 答对"不进入 stats（get_stats 只取 valid=True）"——考察点命中
5. **审查深度**：R5 自认漏删 handler 里的冗余 sorted（存储层已排序）——average 档"审查不严偶漏小问题"人设典型表现

## 五、题目难度评估

- **对 average 档：简单，工作量严重不足**。4 个命令 handler 全是"调 LogStore + 格式化输出"的薄层，存储层把所有难点（解析、归一化、分桶）都封装完了；编码 ~6 min，全场 9.4 min，比 json-diff/git-analyzer 等已知偏短 CLI 题还短
- **区分度判断**：实现维度对 average 已完全饱和（10/10）；能拉开的只有过程信号（软链接处理、审查深度、prompt 质量），符合既有结论"CLI 小题实现难度无区分度上限"
- **与旧题对比**：比 git-analyzer（存储层薄、F8 聚合陷阱）更薄，是题库中最轻的 CLI 题；log-analyzer（旧新三题之一，双格式解析）明显更重
- **结论**：当前版本只能当热身题；若要对标 30-45 min，需要把存储层部分逻辑下放命令层（如 _normalize_message、_floor_dt 留给候选人）或加格式兼容（对标 log-analyzer 的 Combined+JSONL 双格式）

## 六、题目侧缺陷清单（不修，仅记录）

1. **auto_score.py 打印语句签名 bug**（6 新题共性）：`print_static_results(results)` 与 base_checker 签名不匹配，直接运行 TypeError
2. **测试定位口径不一致**（同 run-49）：auto_score 找 `python/tests/test_parse.py`，题目说明让扩展 `tests/python/acceptance_test.py`
3. **acceptance 相对路径假设**：题库测试按"仓库根下含 log-parser/ 目录"的布局写死相对路径，拷到独立目录跑不通——候选人被迫建软链接，这个坑会每一场都触发，建议改为 `__file__` 相对定位（待用户裁定后修）
4. 无 FEATURES.md（规划文档里有，实际题目没建），R4 指令中"FEATURES.md 如果有就更新"落空

## 七、结论

log-parser 题面清晰、存储层质量高，但**功能全部被封装完毕导致命令层无工作量**，average 档 9.4 min 满分通过。建议补 weak 档确认下限（预计 weak 也能完成主流程，区分将完全落在过程信号上），该题按现状定位为**过程观察型热身题**；若要保持 30-45 min 定位需结构性减负存储层。
