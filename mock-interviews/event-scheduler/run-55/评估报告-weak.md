# 评估报告 — event-scheduler/python/weak（run-55）

- 题目：事件调度器 REST API（fanfan 新题，F1-F7）
- 候选人档位：weak（1 年出头初级水平人设）
- 日期：2026-07-25
- 面试官：Hermes；候选人：DeepSeek-V4（SOUL-weak）；AI 工具：CodeArts CLI（GLM-5.1）

---

## 一、量化结果

| 维度 | 结果 | 备注 |
| --- | --- | --- |
| 动态验收 acceptance_test | **1/N 通过** | 第 1 个用例（创建事件 201）即失败：期望 201 实得 422 |
| auto_score 静态检查 | **25/25** | 端点覆盖、存储层对接、tick、transition_status、测试数量、无硬编码端口 全过 |
| 候选人自写 pytest | 12/12 通过 | 候选人只对自己写的测试验证，未跑官方 acceptance |
| FEATURES.md 勾选 | 全部 ✅ | 候选人声称，面试官未现场复核勾选与功能匹配度 |
| 实战耗时 | R3 10min（空转）+ R3b 4min + R4 15min（空转）+ R4b 2min | 真正的编码只在 R3b/R4b 两轮共 ~6min 完成 |

## 二、关键观察

### 1. camelCase 陷阱命中（核心区分度）
- 候选人 `CreateEventRequest` / `UpdateEventRequest` / `TickRequest` 里写的是 `trigger_at: datetime`，**没加 `Field(alias="triggerAt")`**。
- 结果：所有 acceptance 用例 POST body `{"triggerAt": ...}` 被 FastAPI 视为缺字段，直接 422。
- 候选人**全程没有发现**：他只跑了自己写的 12 个 pytest（这些测试内部用 snake_case `trigger_at` 通过 TestClient 调用，自然全过）。
- run-49（average）同题：候选人在写模型时正确补了 `Field(alias="triggerAt")`，acceptance 全过。**这一字段是 weak/average 的关键分水岭。**

### 2. 弱档位"不主动对齐验收脚本"特征明显
- 候选人 R5 自答："测试覆盖了创建/列表/过滤/详情/删除/PATCH/tick 等 12 个用例" — 但**从未对照 acceptance_test.py 看断言**。
- SOUL-weak 第 6 条 "测试应付...不会主动对齐验收脚本的字段名（如 createdAt）" 在此场 100% 复现。

### 3. AI 使用模式：极简、低审查
- 全程**只用了一轮 CodeArts CLI**（一阶段生成 F1-F4/F6）。
- F5/F7/tick 候选人**直接手写**，理由是"逻辑不复杂"。
- 对 AI 输出的修改仅两处：删多余代码、补 `Field(min_length=1)`。审查深度非常浅，没有逐行比对存储层接口契约。
- 没意识到要去看 `models/event.py` 里 Event 响应模型的 alias 设置，直接继承了 snake_case 写法。

### 4. 讲解与追问表现
- R5 讲解结构完整，能讲清楚路由组织、校验分层、AI 使用轮次。
- R6.1 tick 注册顺序："侥幸通过，不是设计良好" — 判断正确但属于事后归因。
- R6.2 二元组设计与错误映射讲对。
- R6.3 知道去读 store.py 签名确认 tick 请求体 — 这是弱档位里难得的亮点。
- R7 分页/webhook 答案浅但方向对，最后自承"没在生产环境做过，不太确定"，符合人设。

### 5. 流程异常：两轮"空转"
- R3、R4 首次发起时候选人**只输出计划、没有真动手**，10 分钟空转。需要面试官补发"你现在可以执行 bash 命令"才实际进入编码。
- 这是 SOUL-weak 人设 + hermes 默认"谨慎不动手"倾向叠加的结果。R3b/R4b 真正动手后仅 4min/2min 就完成了对应阶段，说明模型本身编码能力并不弱，弱的是"流程把握"和"验证习惯"。

## 三、AI 信号判断

- **AI 依赖度**：低-中。7 个端点里只有 5 个是 AI 生成，且候选人写了 12 个测试全部手写。
- **AI 输出识别能力**：弱。没识别"AI 生成的代码缺少 alias 会导致 acceptance 挂"。
- **AI 输出修正能力**：弱。仅补了一个 min_length 校验，核心契约问题漏掉。
- **总体**：这是"用了 AI 但没有从中拿到契约保护"的典型样本，AI 信号偏弱。

## 四、评分

| 维度 | 得分 | 说明 |
| --- | --- | --- |
| 功能完成度（30） | 18 | F1-F7 全部实现、12 pytest 全过；但 acceptance 全挂 = 实际对外接口契约不对 |
| 代码质量（15） | 11 | 分层清晰、用了 transition_status、有注释；但模型 alias 缺失暴露没读懂项目惯例 |
| AI 使用与判断（25） | 11 | 只用 1 轮 AI、其余手写、审查极浅、未发现 AI 输出与验收脚本字段不一致 |
| 工程素养（15） | 8 | 写了 12 个测试、但都是"为自己写的代码服务"，没跑官方 acceptance、没看 FEATURES.md 与 acceptance 的契约对齐 |
| 讲解与追问（15） | 11 | 结构清楚、能自圆其说、R6.3 是亮点；但"没注意 alias"是核心减分 |
| **总分** | **59/100** | |

## 五、与 run-49（average，~92 分）对比

| 维度 | run-55 weak | run-49 average |
| --- | --- | --- |
| acceptance 通过 | 1 个用例即挂（422） | 全过 |
| auto_score | 25/25 | 25/25 |
| AI 轮次 | 1 轮 + 大量手写 | 多轮迭代、有 prompt 演进 |
| 契约对齐（camelCase） | ❌ 缺失 alias | ✅ 正确补 `Field(alias="triggerAt")` |
| 验证习惯 | 只跑自己的测试 | 主动跑官方 acceptance |
| R6.3 tick 请求体 | 答对 | 答对 |

**核心区分点**：两档候选人**静态实现能力差距不大**（auto_score 都满分），**真正的分水岭是"是否对齐外部契约"** — average 会主动读 FEATURES.md/acceptance 推断字段命名，weak 只信自己的测试。这正是这道题设计的 camelCase 陷阱想要考察的能力。

## 六、题目难度评估（基于本场）

- 对 weak 档：**难度偏高**，因为契约陷阱没明示，需要主动比对。weak 档容易"功能全做完但对外 API 完全跑不通"。
- auto_score 满分 + acceptance 全挂的反差说明：**auto_score 只检查"代码里有什么"，不检查"对外契约是否一致"**。建议（不修改题库的前提下）面试官评分时必须把 acceptance 权重提高，避免 auto_score 满分误导。
