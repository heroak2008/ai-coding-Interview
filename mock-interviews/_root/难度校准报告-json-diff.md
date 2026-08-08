# json-diff（Python）三档模拟面试难度校准总报告

- 日期：2026-07-22
- 场次：run-6（weak）/ run-7（average）/ run-8（strong）

## 一、三档结果对比

| 维度 | weak (run-6) | average (run-7) | strong (run-8) |
|---|---|---|---|
| 总时长 | 9 min | 11.5 min | ~15 min |
| 基本功能（4 命令） | ✅ 全部手写完成 | ✅ AI 生成+审查 | ✅ AI 生成+5处修复 |
| 测试 | 12 个（扩 acceptance） | 11 个（新文件） | 13 个（扩 acceptance） |
| 验收 4/4 | ✅ | ✅ | ✅ |
| 自动评分 | 36/42 | 36/42 | 38/42 |
| 总分估算 | ~72 | ~81 | ~91 |
| 区分性行为 | AI 工具失败直接放弃手写 | 删 AI 冗余设计、精简 prompt 重试 | 注意到 exit 规格差异、ROI 判断框架 |

## 二、校准判定：❌ 题量严重不足

| 层级 | 目标 | 实际 | 判定 |
|---|---|---|---|
| weak | 30min 勉强完成基本功能 | 9min 完成基本+12测试 | 远超目标，题目偏简单 |
| average | 基本+少许扩展 | 11.5min 全部完成 | 时间富余 60%+ |
| strong | 基本+大部分扩展 | ~15min 全部完成 | 时间富余 50% |

**核心问题**：json-diff 候选人的实际工作量只是"4 个打印包装函数"——深度对比、加载、校验全在预置 storage/models 里，候选人没有实质性的逻辑实现工作。区分度仍有（总分 72/81/91 梯度合理）但来自过程信号而非工作量，时长与 30 分钟目标严重不匹配。

## 三、难度调整方案（本次落地）

新增两个必做功能，把"实质算法工作"交还给候选人：

### F5: `diff --arrays` 数组元素级对比（+8~10 分钟工作量）
- `python main.py diff file1 file2 --arrays`：数组按索引递归对比（而非原子比较），路径格式 `tags[0]`、`users[1].name`
- 预置 loader.deep_compare 明确只支持原子比较（源码注释已声明），候选人需在 commands 层自行实现数组递归逻辑——这是本场唯一真正的算法工作
- 难度分层：weak 可能只做按索引值比较，average/strong 应处理长度不一致（新增/删除元素）和嵌套对象数组

### F6: `summary --format json` 结构化输出（+3~5 分钟工作量）
- `python main.py summary file1 file2 --format json`：以 JSON 输出统计（含 file1/file2/added/removed/changed/type_mismatches/total 字段）
- 考察 argparse 参数设计、输出格式分支、JSON 序列化规范

### 配套修改
- 题目说明.md：命令清单加 2 行、验收标准补数组对比要求
- FEATURES.md：加 F5/F6 条目
- main.py / index.js：diff 加 --arrays、summary 加 --format 参数注册（框架层只注册参数，逻辑留给候选人）
- auto_score.py：新增 F5/F6 静态检查（arrays 递归逻辑、--format json 输出），STATIC_MAX 37→42（自动部分总分 42→47，打分表按原比例折算）
- 面试官指南：json-diff 观察点补数组对比和结构化输出两项

### 调整后时长预估
- weak：~20-28 min（数组递归是硬骨头，可能只完成按索引比较）→ 回到"勉强完成基本功能"区间
- average：~18-22 min → 基本+少许扩展（F5 基础版+F6）
- strong：~18-25 min → 基本+大部分扩展（F5 完整嵌套处理+F6+文档）

## 四、本场附带修复（json-diff 评分脚本，已落地）
1. 动态验收跑题库原始脚本（外部项目永远 0/5）→ 优先被评项目同级 tests/
2. test_path 单一假设 → glob + 父目录 acceptance 回退
3. loader.load 重复阈值 3→8（4 命令×2 文件属正常）
4. 参数验证检查认可 main.py 集中式错误处理
5. 3 个 CLI 题 _count_test_cases 缩进+转义错误（早前批量补丁引入）
