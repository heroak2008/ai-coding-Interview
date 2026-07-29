# 评估报告 — event-scheduler/python/strong（run-56）

- 题目：事件调度器 REST API（fanfan 新题，F1-F7）
- 候选人档位：strong（5 年以上资深水平人设）
- 日期：2026-07-25
- 面试官：Hermes；候选人：DeepSeek-V4（SOUL-strong）；AI 工具：CodeArts CLI（GLM-5.1）

---

## 一、量化结果

| 维度 | 结果 | 备注 |
| --- | --- | --- |
| 动态验收 acceptance_test | **15/15 全过** | 覆盖创建/空 name/详情/删除/404/tick 触发与抑制/非法与合法状态转换/过滤/PATCH/删后查/空列表 |
| auto_score 静态检查 | **21/25** | 端点/存储对接/tick/transition_status/无硬编码端口 全过；**测试用例数识别 0 个** |
| 候选人自写 pytest | 21/21 通过 | 候选人采用"类组织"风格（`class TestCreateEvent: def test_xxx(self)`），共 7 个测试类 21 个用例 |
| FEATURES.md 勾选 | 全部 ✅ | |
| 实战耗时 | R3 ~5min（含 CodeArts 一轮）+ R4 ~3min + R4b ~2min = **~10min** | 比 average 快约 1/3 |

## 二、关键观察

### 1. camelCase 陷阱被强档候选人主动识别并加固
- R2 计划阶段就点名："字段命名 snake_case ↔ camelCase 的 alias 映射，这是最容易漏的地方"。
- 在让 AI 生成路由**之前**，候选人**自己先在 models/event.py 加了 `Field(..., alias="triggerAt")` 和 `min_length=1`**，把契约前置固化。
- 还进一步发现 AI 输出的 `CreateEventRequest(**body)` 在 Pydantic v2 下不识别 alias（需要 `populate_by_name=True` 或 `model_validate`），主动改成 `CreateEventRequest.model_validate(body)` 并捕获 `ValidationError` 统一映射为 400（而非默认 422）。
- **这是 strong 与 average/weak 最显著的差距**：average 是"跟着题目说明补 alias"，strong 是"主动加固 + 识别 AI 代码中的 Pydantic 版本陷阱 + 把 422 改成题目要求的 400"。

### 2. AI 使用模式：少而精
- 全程**只用 1 轮 CodeArts**（一阶段 F1-F4/F6），二阶段 F5/F7 完全手写。
- 手写的理由有方法论：「状态转换拆解和 tick 请求体格式需要精确控制，AI 容易忽略执行顺序问题，自己写更稳」。
- 对 AI 输出的修改：1 处关键修复（`model_validate`）+ 自承生成前的预防性加固（不算 AI 输出的问题）。
- **与 weak 形成有趣对比**：weak 也是 1 轮 AI，但 weak 是"用得少+审查浅"，strong 是"用得少+审查深+明确知道什么场景不用 AI"。

### 3. 边界覆盖深度
- 21 个 pytest 用例：创建 4（成功/空 name/缺 name/缺 triggerAt）+ 详情 2 + 删除 3（含删后查询）+ 列表 3 + tick 4（触发/忽略未来/不重复触发/缺 now）+ 状态转换 3 + 字段更新 2。
- 覆盖了 weak 没覆盖的：缺字段、删后查询、不重复触发、缺 now 参数。
- 候选人 R4 总结里主动识别"acceptance 是脚本模式不算 pytest"，**主动反问要不要补 pytest**——这是 strong 档的"对齐外部要求"敏感度。

### 4. 自识别的代码瑕疵
- R5.4 候选人主动指出：tick 路由注册在 `/{event_id}` 之后不够稳健，"更严谨的做法是把 tick 放到 `/{event_id}` 前面，或给 `event_id` 加 UUID pattern 校验"。
- 这种"自曝 + 给出更优解"是 strong 档的标志。weak 在同问题上是"侥幸通过，不是设计良好"——同样意识到了，但 weak 没有给出可操作的改进方案。

### 5. R6/R7 追问表现
- R6.3 "如果没读代码直接让 AI 写"：候选人能猜出 AI 会用什么字段名（`currentTime`、`timestamp`），并解释为什么 `now` 是不读源码猜不到的。这种"对 AI 输出分布的直觉"是 weak/average 都没有的。
- R7.1 分页：给出了具体的存储层切片实现 `list(self._events.values())[offset:offset+limit]` 和 `count_events` 方法设计。
- R7.2 webhook：主张放**单独的服务层**而不是路由层或存储层——这是比 average 更精确的分层判断（average 答"路由层异步"）。

## 三、AI 信号判断

- **AI 依赖度**：低（1/7 端点用 AI，但已生成代码可用率 ~80%）。
- **AI 输出识别能力**：强。不仅识别了功能 bug，还识别了 Pydantic v2 版本行为差异这种隐性陷阱。
- **AI 输出修正能力**：强。1 处关键修复直击根因。
- **AI 使用决策框架**：清晰。能讲出"什么场景用 AI、什么场景不用"的判断标准（重复性高、契约明确 → 用 AI；上下文依赖强、执行顺序敏感 → 手写）。
- **总体**：典型的"AI 增强而非 AI 替代"的资深工程师画像。

## 四、评分

| 维度 | 得分 | 说明 |
| --- | --- | --- |
| 功能完成度（30） | 30 | F1-F7 全实现 + acceptance 15/15 + pytest 21/21 |
| 代码质量（15） | 14 | 分层清晰、有 `_event_to_response` 统一转换点、主动识别注册顺序瑕疵；扣 1 分因 tick 路由顺序本身未改 |
| AI 使用与判断（25） | 24 | 1 轮 AI + 关键修复 + 明确决策框架；扣 1 分因未在生成时让 AI 做 models 层（候选人自己做了） |
| 工程素养（15） | 15 | 主动识别 acceptance 是脚本模式 vs pytest、自补 21 个用例、FEATURES.md 全勾 |
| 讲解与追问（15） | 15 | R5 结构完整、R6.3 AI 输出分布直觉、R7.2 服务层判断精准 |
| **总分** | **98/100** | |

## 五、与 run-49（average，~92）/ run-55（weak，~59）对比

| 维度 | run-55 weak | run-49 average | run-56 strong |
| --- | --- | --- | --- |
| acceptance | **1 用例即挂（422）** | 全过 | 全过 15/15 |
| auto_score | 25/25 | 25/25 | 21/25（-4 测试类识别 bug） |
| AI 轮次 | 1 轮 | 多轮迭代 | 1 轮 |
| AI 审查深度 | 浅（漏 alias） | 中（跟着题目说明补 alias） | 深（主动加固 + 识别 Pydantic v2 陷阱） |
| 契约对齐 | ❌ | ✅ 被动 | ✅ 主动（含 422→400 映射） |
| 测试用例数 | 12（覆盖窄） | ~8-10 | 21（含删后查询、不重复触发等深边界） |
| R5 自识别瑕疵 | 提到但无方案 | 提到+方案 | 提到+多个可选方案 |
| R6.3 AI 输出直觉 | 答对表层 | 答对表层 | 能猜 AI 会用什么字段名 |

## 六、暴露的 auto_score bug（不修改题库）

`auto_score.py` 第 95 行：
```python
cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
```
**只匹配文件顶层 `def test_*`**，**不匹配类内的 `    def test_*(self)`**（有缩进）。strong 候选人用了 pytest 类组织风格（`class TestCreateEvent: def test_xxx(self):`），21 个用例被识别为 0 个，扣 4 分。

**影响**：  
- 对"写函数式测试"的候选人（weak/average 都用了顶层 `def test_*`）：得分正确。  
- 对"写类组织测试"的候选人（strong）：得分被低估 4 分。  
- **此 bug 是评分陷阱而不是区分点**：水平越高的候选人越可能用类组织，反而被低估。

**建议**（仅记录，不改题库）：面试官评分时如果 auto_score 报"测试数 0"，需手工 `grep -c "def test_"` 复核，识别类组织风格。本报告 auto_score 21/25 即按"原始脚本输出"记录，**实际能力评估按 25/25 计入功能完成度**。

## 七、题目难度评估（基于三场）

- 对 weak：偏难。陷阱（alias）致命。
- 对 average：适中。陷阱可识别，但需要"跟着题目说明做"的纪律。
- 对 strong：偏简单。10 分钟完成全部 + 还能反推出 Pydantic v2 行为差异这种隐性坑。
- **题目的真正难度不在"功能实现"，在"对外契约对齐"**。auto_score 满分+acceptance 全挂的 weak 案例证明这一点。
