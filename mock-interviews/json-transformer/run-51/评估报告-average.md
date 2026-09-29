# 评估报告 — json-transformer / python / average（run-51）

日期：2026-07-25 ｜ 题目来源：fanfan 分支新题（未做任何修改）｜ 候选人：average 档

## 一、时间线

| 环节 | 时间 | 耗时 |
|---|---|---|
| R1 开场 | 11:15:44 – 11:15:56 | 0.2 min |
| R2 下发题目+计划 | – 11:16:45 | 0.8 min |
| R3 实战一阶段（select/filter） | – 11:23:00 | ~6.3 min（含 CodeArts 排队+shell 引号踩坑） |
| R4 实战二阶段（flatten/merge+测试） | – 11:24:38 | ~1.6 min |
| R5 代码讲解 | – 11:25:47 | 1.2 min |
| R6 追问 | – 11:26:02 | 0.3 min |
| R7 补充追问 | – 11:26:18 | 0.3 min |
| **总时长** | 11:15:44 – 11:26:18 | **10.6 min（远低于 20 min 底线）** |

## 二、交付物状态

- 4 个子命令全部实现，commands/transform.py 无 TODO 残留
- 动态验收：**11/11 PASS**（候选人在 4 个基础用例上扩展至 11 个：嵌套路径 null、!= 排除、类型推断、非数组报错、max-depth 1、merge 三种行为）
- 本题 acceptance 无 run-50 的相对路径布局坑，独立目录直接可跑

## 三、评分

- **auto_score 静态：9/13**（命令覆盖 5/5、存储层对接 4/4、测试用例数量 0/4——auto_score 只认 `python/tests/test_transform.py` 类路径，与题目说明口径不一致，6 新题共性问题）
- **动态验收：11/11 全通过**
- 过程维度（按旧制 58 分估）：计划阶段完整列出存储层 5 个方法语义；filter 类型推断、merge 递归合并、>= 解析顺序坑、递归深度防御全部答对；flatten/merge 判断"太薄不值得用 AI"直接手写体现真实工程判断；自察两处代码问题（点号路径做 key 的下游风险、函数内 import 风格）→ 过程分约 50/58
- **总分估算：~92/100**

## 四、关键观察（区分素材）

1. **merge 递归合并**：R6 答对"两个值都是 dict 时递归调自身"，并给出代码行号——考察点命中（文档只写"覆盖策略"，递归行为必须读码发现）
2. **filter 类型推断边界**：R6 答对 `age!=0` 对字符串 "0" 不排除（"0"==0 为 False → != 条件成立 → 保留）——类型推断语义理解正确
3. **>= 解析顺序坑**：R7 答对——`"age>=18"` 会被先匹配的 `=` 拆成 `field="age>"`，多字符操作符必须先检测。这是 csv-query F6 同款陷阱的翻版，候选人秒答说明该陷阱对有经验的平均档已不新鲜
4. **select 输出 key 用完整点号路径**（`"user.name": "Alice"`）：候选人自察下游依赖风险——题目未规定输出 key 格式，属规格留白，weak/strong 在处理上可能不同
5. **工具层面噪音**：CodeArts explore agent 无写文件权限需手动搬运、bash 引号吞 prompt——占用 R3 约 3 分钟，与题目难度无关的场外因素

## 五、题目难度评估

- **对 average 档：简单**。存储层把 resolve_path/parse_condition/flatten/merge 全部封装完毕，命令层是 4 个薄封装（候选人原话"几乎没业务逻辑"）；编码 ~8 min，全场 10.6 min
- **区分度判断**：实现维度饱和（11/11）；三个考察点（嵌套路径 null、类型推断、max-depth 语义）average 全部命中；过程信号（AI 使用策略、自察能力）是唯一区分维度
- **与旧题对比**：与 csv-query 基线版接近但存储层更厚；明显轻于 csv-query F5/F6 加难版
- **结论**：同 log-parser，属**过程观察型热身题**；要达标 30-45 min 需把 parse_condition/_infer_type 或 flatten 递归下放命令层

## 六、题目侧缺陷清单（不修，仅记录）

1. **auto_score.py 打印语句签名 bug**（6 新题共性）
2. **测试定位口径不一致**（6 新题共性）：auto_score 找 `python/tests/test_transform.py`，题目说明让扩展 `tests/python/acceptance_test.py`
3. 无 FEATURES.md（规划里有，题目未建）
4. select 输出 key 格式（完整路径 vs 末段）未在规格中定义，评分时无据可依——建议补进题目说明

## 七、结论

json-transformer 题面和存储层质量都不错，acceptance 布局正常，但命令层工作量过薄，average 档 10.6 min 满分通过。当前版本只能定位为过程观察型热身题；若 weak 档补测也轻松完成，建议按"parse_condition + 类型推断下放命令层"方向结构性加难（该题的类型推断是全场最有嚼头的点）。
