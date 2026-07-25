# 评估报告 — inventory-manager / python / average（run-52）

日期：2026-07-25 ｜ 题目来源：fanfan 分支新题（未做任何修改）｜ 候选人：average 档（3 年经验人设）

## 一、时间线

| 环节 | 时间 | 耗时 |
|---|---|---|
| R1 开场 | 11:29:22 – | ~0.5 min |
| R2 下发题目+计划 | – 11:29:37+ | ~1 min |
| R3 实战一阶段（F1-F4/F7） | – ~11:32 | ~3 min |
| R4 实战二阶段（F5/F6+测试） | – 11:37:37 | ~5 min |
| R5 代码讲解 | 11:49:58 – | ~2 min（R4→R5 间隔约 12 min 为面试官侧中断，不计入） |
| R6 追问 | 11:50:33 – | 0.4 min |
| R7 补充追问 | 11:50:56 – | 0.5 min |
| **纯内容总时长** | 11:29 – 11:51 | **约 10-12 min（远低于 20 min 底线）** |

## 二、交付物状态

- F1-F7 全部实现，`routes/items.py` 无 TODO 残留，FEATURES.md 已勾 ✅
- 候选人自测：`python/test_items.py` 14 个用例全部通过（TestClient 进程内测试，覆盖创建/列表过滤/详情 404/删除/预留三类错误/补货/状态自动变化）
- 存储层对接正确：路由层薄适配，`(item, error)` 三元组 → 404/422 映射全部正确
- **但题库验收脚本 4 个用例全失败**（详见三）

## 三、评分

- **auto_score 静态：20/24**
  - 端点覆盖 5/5、存储层对接 4/4、reserve 实现 5/5、restock 实现 4/4、无硬编码端口 2/2
  - 测试用例数量 0/4 —— 6 新题共性口径问题：auto_score 只认 `python/tests/test_items.py`，候选人文件在 `python/test_items.py`（14 个真实用例被误判 0 分）
- **动态验收：0/4（题库 acceptance_test.py 原始口径，真实扣分）**
  - 4 个用例全部在用例 1 即失败：acceptance 请求体用 camelCase（`{"reorderThreshold": 20}`），而候选人 `CreateItemRequest` 只有 snake_case `reorder_threshold` 字段，FastAPI 返回 422 Field required
  - 题目说明.md 数据模型明确写 camelCase（`reorderThreshold`/`createdAt`/`updatedAt`），模型层代码是 snake_case——这是 KV/task-manager/event-scheduler 同款 **camelCase 陷阱**，候选人未做 alias 兼容（run-49 event-scheduler 候选人同场识破了同款陷阱，run-52 未识破）
- 过程维度（按旧制 58 分估）：计划阶段即读全 store 三方法签名和错误分类（好）；prompt 带完整上下文（好）；审查纠偏 1 处（AI 的类型注解语法 bug）；R5 讲解完整真实、自察 store 单例测试污染（好）；R6/R7 追问 5/5 正确（状态边界、并发超卖、两阶段预留设计都答得很准）；**但全程未跑题库验收脚本、未对照题目说明核对 wire 格式，踩中 camelCase 陷阱不自察**（重大过程缺陷）→ 过程分约 40/58
- **总分估算：~76/100**（静态 20 + 动态按 4 用例 0 分折算 + 过程 40；average 档中偏低，首次在 fanfan 新题上拉开真实差距）

## 四、关键观察（区分素材）

1. **camelCase 陷阱首次在 fanfan 新题真实命中**：run-49（event-scheduler）候选人计划阶段识破同款陷阱并主动加 `Field(alias=)`；run-52 候选人计划阶段读了 store 签名但**没核对题目说明的 wire 格式与模型层字段名差异**，全程不自察。同一陷阱两题两档表现相反，是极佳的对比素材
2. **验收脚本缺失闭环**：候选人自建 14 个 TestClient 测试全绿，但从未运行题库 `tests/python/acceptance_test.py`——"测试全过 ≠ 验收通过"的经典案例，average 档"验证闭环不完整"人设的典型表现
3. **AI 语法 bug 识别**：第一轮 CodeArts 输出 `status: ItemStatus, None = Query(default=None)`（联合类型 `|` 写成逗号）被候选人审查修复——有效审查观察点
4. **追问质量高**：并发超卖（asyncio.Lock / 数据库原子行锁）、两阶段 reserve（reserved_quantity 冻结模型 + confirm/release 接口 + _compute_status 基于可售量）答得完整准确——该候选人的"口头工程理解"明显强于其"动手验证严谨性"，这种错位本身有区分价值
5. **工具噪音**：CodeArts 两轮都因文件写入权限被拦，候选人手动搬运输出——与题目无关的场外因素，约占 R3/R4 各 1-2 min

## 五、题目难度评估

- **对 average 档：难度合适，是 fanfan 新 6 题中首个实现维度未饱和的 REST 题**。总分 ~76 落在校准区间下沿，与 url-shortener-api（avg 80）接近；工作量 10-12 min 仍偏短，但 camelCase 陷阱提供了真实扣分点
- **与 run-49 event-scheduler 对比**：同为 6-7 接口 REST 题，event-scheduler 候选人识破陷阱 ~92 分、本题未识破 ~76 分——说明"分数饱和"问题部分出在候选人档位波动上，题目本身有区分潜力，**建议尽快跑 weak 档（预期 camelCase + reserve 错误映射双踩）和 strong 档（预期提前预防）验证三档梯度**
- **在 fanfan 新 6 题中的定位**：REST 结果区分型（与 event-scheduler 一起），CLI 三题（log-parser/json-transformer）为过程观察型热身题

## 六、题目侧缺陷清单（不修，仅记录）

1. **auto_score.py 打印语句签名 bug**（6 新题共性）：直接运行 TypeError，本次用 /tmp/score_driver.py 只读驱动
2. **测试定位口径不一致**（6 新题共性）：auto_score 找 `python/tests/test_items.py`，题目说明让扩展 `tests/python/acceptance_test.py`，候选人两处都放了测试文件仍被误判 0/4
3. **acceptance_test.py 与 4 个基础用例的覆盖度**：acceptance 只有 4 用例且第 1 个失败即中止（`tests失败` 退出），弱于 url-shortener 的逐用例计分——建议改为逐用例 PASS/FAIL 输出，便于部分计分
