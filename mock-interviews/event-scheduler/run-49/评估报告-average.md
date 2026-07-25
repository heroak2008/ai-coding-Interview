# 评估报告 — event-scheduler / python / average（run-49）

日期：2026-07-25 ｜ 题目来源：fanfan 分支新题（未做任何修改）｜ 候选人：average 档（3 年经验人设）

## 一、时间线

| 环节 | 时间 | 耗时 |
|---|---|---|
| R1 开场 | 10:45:09 – 10:45:24 | 0.3 min |
| R2 下发题目+计划 | 10:45:xx – 10:46:36 | 1.5 min |
| R3 实战一阶段（F1-F4/F6） | 10:47 – 10:50:42 | ~3.5 min |
| R4 实战二阶段（F5/F7+测试） | 10:51 – 10:56:16 | ~5.5 min |
| R5 代码讲解 | 10:57 – 10:57:36 | ~1 min（输出量大） |
| R6 追问 | 10:58 – 10:58:05 | 0.5 min |
| R7 补充追问 | 10:58 – 10:58:30 | 0.5 min |
| **总时长** | **10:45:09 – 10:58:30** | **13.4 min（< 20 min 底线）** |

## 二、交付物状态

- F1-F7 全部实现，routes/events.py 无 TODO 残留，FEATURES.md 已勾 ✅
- 动态验收：pytest 1 passed（候选人把 acceptance 的 4 个基础用例扩展为 10 组断言，全部通过；10 个"用例"实为 1 个 pytest 函数内的 10 段断言）
- 自测覆盖：空 name 400、404、非法状态转换 400、tick 触发/空触发、删除不存在

## 三、评分

- **auto_score 静态：21/25**
  - 端点覆盖 5/5、存储层对接 4/4、tick 实现 5/5、状态转换实现 5/5、无硬编码端口 2/2
  - 测试用例数量 0/4 —— 注意这是**口径问题**：auto_score 只认 `python/tests/test_events.py`，而题目说明写"在已有 4 个基础用例上扩展"（基础用例在 `tests/python/acceptance_test.py`），候选人按题目说明扩展了 acceptance 文件，不应全扣
- **动态验收：全通过**（等价旧制 42 分动态分全拿）
- 综合（人工按旧制 58 分过程维度估）：读码深度好（计划阶段即识别 camelCase/transition_status）、prompt 质量中高（4000 字符带完整上下文）、审查纠偏 3 处属实（alias 输入端、mode="json"、by_alias 替代 _to_camel）、讲解真实完整、追问全对 → 过程分约 50/58
- **总分估算：~92-95/100**（average 档显著偏高）

## 四、关键观察（区分素材）

1. **camelCase 陷阱**：候选人 R2 计划阶段即识破 triggerAt/trigger_at 不一致，R3 主动给 3 个模型加 `Field(alias=)` + `populate_by_name`，属于超 average 人设预期的表现（该陷阱本是设计来区分档位的）
2. **tick 请求体发现路径**：R6 答"读 store.tick(now) 签名发现"，并预判 AI 会编造成 current_time/timestamp 或无请求体 —— 观察点命中
3. **路由顺序**：R6 答对"POST /tick 不会被 GET /{id} 抢占（HTTP 方法不同）"，且承认放最后是防御习惯 —— 该追问对本题区分度有限（方法与路径双重区分，比 url-shortener 的纯路径陷阱弱）
4. **AI 使用真实性**：R4 时 CodeArts 排队 3 分钟未出结果，候选人 F5/F7 直接手写 —— 排队干扰了"AI 协作"观察维度
5. **测试口径偏差**：候选人自述"10 个用例"但实际是 1 个 pytest 函数 10 段断言，auto_score 按 `def test_` 计数只会数到 1 —— 两种口径都不匹配，属题目侧待明确项

## 五、题目难度评估

- **对 average 档：偏简单，工作量不足**。全部 7 个接口 + 测试扩展仅 ~9 min 编码，13.4 min 结束全场，距 30-45 min 设计工时差一半以上；三个考察点（tick 请求体、状态转换、路由顺序）全部被 average 档轻松识破，总分 ~92+ 没有拉开空间
- **定位判断**：符合"REST 题=结果区分型"的既有结论，但本题结果维度对 average 已饱和；预计 weak 档仍可能在 alias 输入端、transition 二元组错误映射、tick 响应格式上失分，**建议补 weak 档验证下限后再定档**
- **与旧题对比**：明显低于 task-manager-api / url-shortener-api 的工作量（5-6 接口 + 更多校验规则），接近 key-value-store 基线版

## 六、题目侧缺陷清单（不修，仅记录）

1. **auto_score.py 打印语句崩溃（6 道新题全部存在）**：调用 `print_static_results(results)` / `print_summary(score)` 与 base_checker 的 `(results, static_score, static_max)` 签名不匹配，直接运行 TypeError。本次评分用 /tmp/score_driver.py 以只读方式驱动，题库未改
2. **测试定位口径不一致**：auto_score 找 `python/tests/test_events.py`，题目说明让扩展 `tests/python/acceptance_test.py`，两者必有一个要改
3. 题目说明"验收标准 1"写"所有 7 个接口"，接口清单 6 行（F1-F6 表格）+ tick 共 7，无大碍但表格行数易误读

## 七、结论

event-scheduler 题面完整、存储层封装质量好、陷阱设计思路正确，但**当前版本对 average 档偏简单**，建议：补 weak 档（run 编号顺延）验证下限；若 weak 也能完成主流程，则需按既有套路加结构性工作量（如 tick 支持批量 dry-run、事件 recurrence、或 PATCH 乐观锁）才能达到 30-45 min 设计工时。
