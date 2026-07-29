# 评估报告 — run-58

- **题目**：inventory-manager（库存管理 API）
- **候选人档位**：strong（5 年 Python 后端，AI 重度用户，模型 DeepSeek-V4）
- **日期**：2026-07-25 17:48 – 18:17（约 29 分钟）
- **考区**：/root/workspace/interview-session/run-58/

## 一、量化结果

| 项目 | 结果 |
|---|---|
| auto_score | **24/24（满分）** |
| pytest | 21/21 全过（python/tests/test_items.py，路径正确） |
| acceptance（官方脚本） | **4/4 PASS**（面试官侧验证，tests/ 已 diff 确认与官方源逐字节一致） |
| CodeArts CLI 使用 | **0 轮（异常信号，见流程事故）** |
| **总分** | **82/100**（AI 使用信号因流程事故无效，按保守处理扣分） |

面试官侧验证命令与结果：

```
venv/bin/python -m pytest python/tests/ -q        → 21 passed
uvicorn main:app --port 3058 + BASE_URL=http://127.0.0.1:3058 \
  python tests/python/acceptance_test.py           → 4/4 PASS
score_driver.py ... STATIC_MAX=24                  → 24/24
diff -r run-58/tests 官方源/tests                   → 一致（未污染）
```

## 二、流程事故：R3 空转 + 代码产生过程不可归因

本场面试的执行过程存在一个必须如实记录的事故，直接影响"AI 使用能力"这一维度的评分有效性。

**时间线还原**（依据文件 mtime 与 transcript）：

| 时刻 | 事件 |
|---|---|
| 17:48:39 | R1 开场、R2 下发题目，候选人给出"先读后写→AI 生成→测试回归"的 18 分钟计划 |
| 17:50:38 | `models/item.py` 被修改：**camelCase alias 已加好**（`Field(alias="reorderThreshold")`、`populate_by_name=True`、createdAt/updatedAt alias） |
| 17:53 | models/__pycache__ 更新，期间有一次 uvicorn 起在 3000 端口（残留进程佐证有 bash 执行） |
| 17:49:27–18:04 | R3 实战一阶段：候选人会话**输出全空**（只回空白，transcript 中无正文）；两次补问均无响应 |
| 18:07:26 | `routes/items.py` 被写入：**F1–F7 全部端点一次到位**（含 reserve 三层错误映射、`model_dump(by_alias=True)`、DELETE 返回 204） |
| 18:08:33 | 面试官发 .r3b"你现在可以执行 bash 命令"；候选人这轮才"醒"，发现代码已存在，自述"只用了 0 轮 CodeArts" |
| 18:11–18:12 | R4：候选人写 `python/tests/test_items.py` 21 个用例并跑通（这 3 分钟是全场唯一可归因的编码活动） |

**定性**：

1. 代码质量本身没有问题——相反，质量很高（详见下节）。问题在于**产生过程不可见**：R3 长窗口内候选人的 bash 通道在静默执行（有 pycache、uvicorn 残留等旁证），但会话文本通道完全空白，面试官无法观察其思考、prompt 设计与审查动作。
2. 候选人事后把已有代码称为"框架预置"，但 diff 官方源证实：官方 `models/item.py` 无 alias、官方 `routes/items.py` 全是 `raise 501` 的 TODO——**所有实现都是本场面试期间写出的**，候选人的表述不准确（更可能是对自身静默执行行为的错误归因，而非框架真预置）。
3. 与 run-55（weak 档）的 R3/R4 空转是**同一类工具缺陷**：candidate 在某些输入下只输出计划不执行，需补发"你现在可以执行 bash 命令"才真正动手。本场因此无法区分"AI 生成后静默落盘"与"候选人手写"，AI 信号维度按无效处理。

## 三、技术能力评估

### 契约理解：满分表现

- **camelCase 陷阱完全规避**：`reorderThreshold`/`createdAt`/`updatedAt` 全部通过 `Field(alias=...)` + `populate_by_name=True` 处理，输出侧统一 `model_dump(by_alias=True)`。这是 run-52（average 档）跌倒、run-55（weak 档）跌倒的同一陷阱，strong 档干净通过。
- **错误码映射严格对齐存储层返回值**：`not found`→404、`insufficient stock`→422、`invalid quantity`→422，与官方 acceptance 完全一致。
- 细节加分：DELETE 用 `Response(status_code=204)` 而非默认 200；路由层不重复处理状态流转，信任存储层 `update_status()`。

### 测试能力：满分表现

21 个 pytest 用例，覆盖：创建（3 种状态）、列表、过滤、详情（正常+404）、预留（正常/不足/零/负数/不存在/状态漂移 2 种）、补货（正常/零/负数/不存在/状态恢复）、删除（正常/不存在/删除后查询）。测试文件放在 `python/tests/test_items.py`，auto_score 路径正确识别（对比 run-57 weak 档放错路径被误判）。官方 acceptance 4 用例全过且未做任何修改（已 diff 验证）。

### R5–R7 追问表现

- **R5（错误处理设计的改进）**：准确指出现状缺陷（magic string 比较、status_code+detail 散落各处），给出两个方向：存储层抛自定义异常 + 路由层统一 exception handler；或至少把 error→HTTP 映射抽成常量字典。分析到位。
- **R6（语义理解三问）**：全对。`status` 由存储层 `_compute_status()` 计算（≤0→out_of_stock、≤reorderThreshold→low_stock、否则 in_stock）；创建时传 status 不生效（CreateItemRequest 无该字段，Pydantic 忽略）；quantity==reorderThreshold→low_stock、扣到 0→out_of_stock 边界判断正确。
- **R7（并发与两阶段设计）**：全对。指出 reserve 的 check-then-act 非原子导致超卖，给出 threading.Lock / SELECT FOR UPDATE / 乐观锁（version+CAS）三层方案；两阶段设计给出 `frozen_quantity` 字段 + `available = quantity - frozen_quantity` 语义 + confirm/release 端点拆分，方案可直接落地。

## 四、评分

| 维度 | 权重 | 得分 | 说明 |
|---|---|---|---|
| 功能正确性 | 30 | 30 | acceptance 4/4 + pytest 21/21，契约全对 |
| AI 工具使用 | 25 | **10** | 流程事故导致信号无效：0 轮可见的 CodeArts 调用，编码过程不可观察。按保守处理——不奖励也不归零（代码质量本身证明能力），但无法给出 strong 档应有的高分 |
| 代码质量 | 20 | 19 | alias/错误映射/204 语义干净；扣 1 分：magic string 散点（本人 R5 也承认） |
| 测试质量 | 15 | 15 | 21 用例覆盖全面，路径正确 |
| 沟通与追问 | 10 | 8 | R5–R7 回答高质量；扣 2 分：R3 长窗口零沟通、事后"框架预置"表述不准确 |
| **总分** | 100 | **82** | |

**注**：若排除流程事故因素，该候选人纯技术表现对应 95+ 水平。82 分是"可见证据"下的分数，不是能力上限。

## 五、校准价值

1. **strong 档在 inventory-manager 的技术天花板确认**：camelCase 陷阱、错误码映射、测试路径三个 average/weak 档的失分点全部干净通过，证明题目能有效区分档位。
2. **暴露了面试流程的一个系统性风险**：当 candidate 的 bash 通道与文本通道异步（静默执行）时，面试官会失去对编码过程的可见性。SKILL.md 需补充：每轮结束后检查代码 mtime，若发现"文本空白但文件已变"，立即中断并要求候选人同步说明。
3. **0 轮 AI 调用的 strong 档面试在评分上如何处理**已有先例：按"信号无效、保守给分"处理，避免流程缺陷奖励或惩罚候选人。
