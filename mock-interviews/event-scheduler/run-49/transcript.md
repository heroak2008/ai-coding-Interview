# 面试记录 — event-scheduler/python/average（run-49）

题目：事件调度器 REST API（fanfan 新题，F1-F7）
候选人档位：average（3 年经验中等水平人设）
面试日期：2026-07-25

## R1 开场（10:45:09 – 10:45:24）
### 面试官
你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人

session_id: 20260725_104514_745400
你好，面试官！我是李晓，做 Python 后端开发有三年了，主要用 Django 和 FastAPI 做业务系统，数据库方面 MySQL、Redis 都比较熟。

AI Coding 工具的话，最近半年开始用的比较多了。平时主要用 CodeArts CLI 这类命令行工具，还有 IDE 里的 Copilot 插件。一般用来做一些重复性高的活儿，比如写 CRUD 接口、单元测试、数据迁移脚本之类的。

习惯的用法是先把需求想清楚，给 AI 一个比较明确的 prompt，然后它生成的代码我会过一遍再合进去。说实话能省不少时间，但也不是每次都一次就对的，有时候字段名对不上、或者边界情况没处理好，得自己改一两处。

今天就按你的节奏来，准备好了。

## R2 下发题目（10:45:48 开始）
### 面试官
好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的事件调度器 REST API 项目（Python/FastAPI），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（模型层、存储层含 tick 时间推进/状态转换、/health 可用），你需要补全全部路由处理器（F1-F7，含 POST /events/tick 推进时间、PATCH 状态转换校验）并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（状态码、校验规则、tick 请求体格式、状态转换规则）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟，只允许在当前考题目录下工作

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人
↻ Resumed session 20260725_104514_745400 (1 user message, 2 total messages)

session_id: 20260725_104514_745400
好，代码我大致看完了。说说我的计划：

**时间分配**：总共约 20 分钟。先用 2-3 分钟仔细看存储层的返回值和模型定义（特别是字段命名和状态转换规则），然后用 5-6 分钟给 AI 写 prompt 生成 7 个路由处理器，接着花 3-4 分钟把代码审一遍、跑起来用 curl 测一下，最后 5-6 分钟扩展测试用例到 8 个以上并修 bug。

**关键发现**：我注意到验收测试里 JSON 字段用的是驼峰命名（triggerAt），但 Pydantic 模型定义的字段是蛇形（trigger_at），这个对齐需要在 prompt 里特别提醒 AI，或者事后用 alias 修一下。另外状态转换只有两条合法路径（scheduled→triggered、triggered→completed），PATCH 时如果传了 status 得走 `transition_status` 方法而不是直接 `update_event`。

**AI 策略**：我会把存储层和模型的代码片段贴进 prompt，描述清楚每个接口的需求、状态码、错误处理，让 AI 一次生成完整的 routes/events.py。输出后我自己审查字段映射和 status 转换逻辑，这两块最容易出错。

## R3 实战一阶段（10:46:46 开始）
### 面试官
可以，开始动手吧。第一阶段目标：实现 F1（创建事件）、F2（列表）、F3（按状态过滤）、F4（详情）、F6（删除）这些接口，启动服务用 curl 自测通过主流程。注意：自测时服务请用后台方式启动（&），不要前台阻塞。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F5 PATCH、F7 tick 和测试扩展先不做，等我下一步指令。
### 候选人
↻ Resumed session 20260725_104514_745400 (2 user messages, 27 total messages)
  ┊ review diff
a/prompt_f1_f6.txt → b/prompt_f1_f6.txt
@@ -0,0 +1,111 @@
+你是一个 FastAPI 后端工程师。请补全以下路由处理器文件，实现 F1-F4 和 F6 共 5 个接口。只输出完整的 routes/events.py 文件内容，不要输出其他解释。
+
+## 项目已有代码（无需修改）
+
+### models/event.py
+
+```python
+from datetime import datetime, timezone
+from enum import Enum
+from pydantic import BaseModel, Field
+
+class EventStatus(str, Enum):
+    SCHEDULED = "scheduled"
+    TRIGGERED = "triggered"
+    COMPLETED = "completed"
+
+class Event(BaseModel):
+    id: str
+    name: str
+    description: str = ""
+    trigger_at: datetime
+    status: EventStatus = EventStatus.SCHEDULED
+    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
+    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
+
+class CreateEventRequest(BaseModel):
+    name: str
+    description: str = ""
+    trigger_at: datetime
+
+class UpdateEventRequest(BaseModel):
+    name: str | None = None
+    description: str | None = None
+    trigger_at: datetime | None = None
+    status: EventStatus | None = None
+
+class TickRequest(BaseModel):
+    now: datetime
+```
+
+### storage/store.py
+
+```python
+# store 是 EventStore 的单例实例，提供以下方法：
+
+# store.create_event(name: str, trigger_at: datetime, description: str = "") -> Event
+# store.get_event(event_id: str) -> Event | None
+# store.list_events(status: EventStatus | None = None) -> list[Event]
+# store.update_event(event_id: str, **kwargs) -> Event | None
+# store.transition_status(event_id: str, new_status: EventStatus) -> tuple[Event | None, str | None]
+# store.tick(now: datetime) -> list[Event]
+# store.delete_event(event_id: str) -> bool
+```
+
+## 关键约束
+
+1. **JSON 序列化命名**：客户端发送/接收的 JSON 使用 camelCase（如 triggerAt、createdAt、updatedAt）。Pydantic 模型字段是 snake_case（trigger_at）。请在 Event 模型响应中使用 `model_dump(by_alias=True)` 并给字段加 alias，或者在路由层做字段名转换。推荐在 Event 和 CreateEventRequest 模型上加 alias（如 `Field(alias="triggerAt")`）并配置 `model_config = {"populate_by_name": True}`。
+
+2. **name 字段校验**：CreateEventRequest 的 name 不能为空字符串，空字符串返回 400。
+
+3. **状态码**：
+   - F1 POST /events 成功返回 201
+   - F2/F3 GET /events 返回 200
+   - F4 GET /events/{id} 成功返回 200，不存在返回 404
+   - F6 DELETE /events/{id} 成功返回 204（无 body），不存在返回 404
+
+4. **查询参数**：F2/F3 是同一个 GET /events 端点，支持可选 query param `status`，值为 "scheduled"/"triggered"/"completed"，用于过滤。
+
+5. **F5 PATCH 和 F7 POST /events/tick 暂时保持 501 未实现状态，不要改它们。**
+
+## 当前 routes/events.py 框架
+
+```python
+from fastapi import APIRouter, HTTPException, Query
+from models.event import CreateEventRequest, EventStatus, UpdateEventRequest, TickRequest
+from storage.store import store
+
+router = APIRouter(prefix="/events", tags=["events"])
… omitted 33 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-49/python/models/event.py → b//root/workspace/interview-session/run-49/python/models/event.py
@@ -13,13 +13,15 @@
 
 class Event(BaseModel):
     """事件模型"""
+    model_config = {"populate_by_name": True}
+
     id: str
     name: str
     description: str = ""
-    trigger_at: datetime
+    trigger_at: datetime = Field(alias="triggerAt")
     status: EventStatus = EventStatus.SCHEDULED
-    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
-    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
+    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="createdAt")
+    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="updatedAt")
 
 
 class CreateEventRequest(BaseModel):
  ┊ review diff
a//root/workspace/interview-session/run-49/python/models/event.py → b//root/workspace/interview-session/run-49/python/models/event.py
@@ -26,9 +26,11 @@
 
 class CreateEventRequest(BaseModel):
     """创建事件的请求体"""
+    model_config = {"populate_by_name": True}
+
     name: str
     description: str = ""
-    trigger_at: datetime
+    trigger_at: datetime = Field(alias="triggerAt")
 
 
 class UpdateEventRequest(BaseModel):
  ┊ review diff
a//root/workspace/interview-session/run-49/python/models/event.py → b//root/workspace/interview-session/run-49/python/models/event.py
@@ -35,9 +35,11 @@
 
 class UpdateEventRequest(BaseModel):
     """更新事件的请求体"""
+    model_config = {"populate_by_name": True}
+
     name: str | None = None
     description: str | None = None
-    trigger_at: datetime | None = None
+    trigger_at: datetime | None = Field(default=None, alias="triggerAt")
     status: EventStatus | None = None
 
 
  ┊ review diff
a/python/routes/events.py → b/python/routes/events.py
@@ -1,5 +1,4 @@
-"""事件路由处理器
-"""
+"""事件路由处理器"""
 
 from fastapi import APIRouter, HTTPException, Query
 
@@ -13,9 +12,15 @@
 # F1: POST /events — 创建事件
 # ================================================================
 @router.post("", status_code=201)
-async def create_event():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def create_event(body: CreateEventRequest):
+    if not body.name.strip():
+        raise HTTPException(status_code=400, detail="name cannot be empty")
+    event = store.create_event(
+        name=body.name,
+        trigger_at=body.trigger_at,
+        description=body.description,
+    )
+    return event.model_dump(by_alias=True, mode="json")
 
 
 # ================================================================
@@ -23,9 +28,9 @@
 # F3: GET /events?status=xxx — 按状态过滤
 # ================================================================
 @router.get("")
-async def list_events():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_events(status: EventStatus | None = Query(None)):
+    events = store.list_events(status=status)
+    return [e.model_dump(by_alias=True, mode="json") for e in events]
 
 
 # ================================================================
@@ -33,8 +38,10 @@
 # ================================================================
 @router.get("/{event_id}")
 async def get_event(event_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    event = store.get_event(event_id)
+    if event is None:
+        raise HTTPException(status_code=404, detail="event not found")
+    return event.model_dump(by_alias=True, mode="json")
 
 
 # ================================================================
@@ -51,8 +58,10 @@
 # ================================================================
 @router.delete("/{event_id}", status_code=204)
 async def delete_event(event_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    deleted = store.delete_event(event_id)
+    if not deleted:
+        raise HTTPException(status_code=404, detail="event not found")
+    return None
 
 
 # ================================================================
@@ -61,4 +70,4 @@
 @router.post("/tick")
 async def tick():
     # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")+    raise HTTPException(status_code=501, detail="not implemented")
---

**同步总结：**

**给 AI 的 Prompt：**
我把 models/event.py 和 storage/store.py 的完整代码贴进去了，描述清楚每个接口的需求、状态码、以及 JSON 驼峰命名约束。重点提了三点：① 响应字段要用 camelCase（triggerAt 不是 trigger_at），② 空 name 返回 400，③ F5/F7 暂不实现保持 501。大约 4000 字符的 prompt。

**AI 输出质量：**
CodeArts CLI 用 GLM-5.1 生成的结果整体可以打 7 分。路由逻辑没问题——F1 校验空 name、F2/F3 用 Query 参数过滤、F4/F6 都做了 404 处理。但有两个问题：
1. 它生成的代码用了 `_to_camel()` 手动转换输出字段，但**没有处理输入端驼峰命名**——客户端发 `triggerAt` 但 Pydantic 模型字段是 `trigger_at`，不做 alias 的话直接 422
2. `model_dump()` 没加 `mode="json"`，datetime 对象可能序列化有问题

**我手动改的：**
1. **models/event.py**：给 `Event`、`CreateEventRequest`、`UpdateEventRequest` 三个模型都加了 `model_config = {"populate_by_name": True}`，给 `trigger_at`/`created_at`/`updated_at` 字段都加了 `Field(alias="triggerAt")` 等驼峰别名。这样输入输出两端都能正确匹配。
2. **routes/events.py**：采用 `model_dump(by_alias=True, mode="json")` 替代 AI 的 `_to_camel` 方案，更干净。
3. 空 name 校验用了 `.strip()` 而不是 `== ""`，纯空格也拒绝。

**自测结果**：F1(201+400)、F2(200)、F3(过滤空和非空)、F4(200+404)、F6(204+404) 全部通过。可以进入下一阶段了。
R3 结束 10:50:42

## R4 实战二阶段（10:50:59 开始）
### 面试官
不错。进第二阶段：实现 F5（PATCH /events/{id}——注意只能改 name/description/triggerAt，状态变更要走存储层的状态转换逻辑，非法转换如 scheduled 直接到 completed 要返回 400）和 F7（POST /events/tick 推进时间——请求体格式去阅读存储层代码确认），然后把测试扩展到 8 个用例以上（空 name、不存在的 ID、非法状态转换、tick 边界这些要有），用 venv 里的 pytest 跑通，FEATURES.md 勾选项更新。全部完成后用三四句话总结：tick 和状态转换怎么实现的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人
↻ Resumed session 20260725_104514_745400 (3 user messages, 57 total messages)
  ┊ review diff
a/prompt_f5_f7.txt → b/prompt_f5_f7.txt
@@ -0,0 +1,72 @@
+你是一个 FastAPI 后端工程师。请实现以下两个路由处理器，只输出这两个函数的代码，不要输出其他内容。
+
+## 已有代码上下文
+
+### models/event.py 中的请求模型
+
+```python
+class UpdateEventRequest(BaseModel):
+    model_config = {"populate_by_name": True}
+    name: str | None = None
+    description: str | None = None
+    trigger_at: datetime | None = Field(default=None, alias="triggerAt")
+    status: EventStatus | None = None
+
+class TickRequest(BaseModel):
+    now: datetime
+```
+
+### storage/store.py 关键方法签名和行为
+
+```python
+# 通用更新（name/description/triggerAt），不解状态转换
+store.update_event(event_id: str, **kwargs) -> Event | None
+
+# 专用状态转换，带合法性校验
+# 返回 (event, None) 成功 或 (None, error_msg) 失败
+# error_msg 格式: "not found" 或 "invalid transition from {old} to {new}"
+store.transition_status(event_id: str, new_status: EventStatus) -> tuple[Event | None, str | None]
+
+# tick 推进时间，将 trigger_at <= now 且 status=scheduled 的事件批量改为 triggered
+# 返回被触发的事件列表
+store.tick(now: datetime) -> list[Event]
+```
+
+### 合法状态转换
+只有两条：
+- scheduled → triggered
+- triggered → completed
+
+## 需要实现的代码
+
+```python
+# ================================================================
+# F5: PATCH /events/{id} — 更新事件
+# ================================================================
+@router.patch("/{event_id}")
+async def update_event(event_id: str, body: UpdateEventRequest):
+    # TODO: 实现以下逻辑
+    # 1. 如果事件不存在，返回 404
+    # 2. 如果 body.status 不为 None，走 store.transition_status() 校验状态转换合法性
+    #    - transition_status 返回 (None, error_msg) 时，error_msg 以 "not found" 开头返回 404
+    #    - error_msg 以 "invalid transition" 开头返回 400
+    # 3. name、description、trigger_at 字段通过 store.update_event() 更新
+    #    - update_event 接受 **kwargs，只会更新非 None 的字段
+    # 4. 成功返回 200，响应体用 event.model_dump(by_alias=True, mode="json")
+    pass
+
+
+# ================================================================
+# F7: POST /events/tick — 推进时间，触发到期事件
+# ================================================================
+@router.post("/tick")
+async def tick(body: TickRequest):
+    # TODO: 实现以下逻辑
+    # 1. 调用 store.tick(body.now) 推进时间
+    # 2. 返回被触发的事件列表
+    #    - 每项用 model_dump(by_alias=True, mode="json")
+    #    - 返回格式: {"triggered": [...], "count": N}
+    pass
+```
+
+请输出完整的 F5 和 F7 函数实现，保持与现有代码风格一致。
  ┊ review diff
a//root/workspace/interview-session/run-49/python/routes/events.py → b//root/workspace/interview-session/run-49/python/routes/events.py
@@ -48,9 +48,28 @@
 # F5: PATCH /events/{id} — 更新事件
 # ================================================================
 @router.patch("/{event_id}")
-async def update_event(event_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_event(event_id: str, body: UpdateEventRequest):
+    # 先检查事件是否存在
+    event = store.get_event(event_id)
+    if event is None:
+        raise HTTPException(status_code=404, detail="event not found")
+
+    # 状态变更走专用转换逻辑
+    if body.status is not None:
+        updated, error = store.transition_status(event_id, body.status)
+        if error is not None:
+            if error == "not found":
+                raise HTTPException(status_code=404, detail="event not found")
+            raise HTTPException(status_code=400, detail=error)
+
+    # 其他字段走通用更新
+    event = store.update_event(
+        event_id,
+        name=body.name,
+        description=body.description,
+        trigger_at=body.trigger_at,
+    )
+    return event.model_dump(by_alias=True, mode="json")
 
 
 # ================================================================
@@ -68,6 +87,9 @@
 # F7: POST /events/tick — 推进时间，触发到期事件
 # ================================================================
 @router.post("/tick")
-async def tick():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def tick(body: TickRequest):
+    triggered = store.tick(body.now)
+    return {
+        "triggered": [e.model_dump(by_alias=True, mode="json") for e in triggered],
+        "count": len(triggered),
+    }
  ┊ review diff
a//root/workspace/interview-session/run-49/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-49/tests/python/acceptance_test.py
@@ -46,10 +46,78 @@
     assert_status(response, 204, "Delete should return 204")
     print("PASS: 用例 4 — 删除事件成功")
 
-    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）
+    # 用例 5: PATCH 更新事件字段
+    e = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Patch Test", "triggerAt": "2025-06-01T00:00:00Z"},
+    ).json()
+    response = requests.patch(
+        f"{BASE_URL}/events/{e['id']}",
+        json={"name": "Patched Name", "description": "updated desc"},
+    )
+    assert_status(response, 200, "PATCH update should return 200")
+    data = response.json()
+    assert data["name"] == "Patched Name"
+    assert data["description"] == "updated desc"
+    print("PASS: 用例 5 — PATCH 更新事件字段")
 
-    print("\n基础tests全部通过。")
-    print("注意：以上仅为基础用例，请继续补充扩展测试。")
+    # 用例 6: PATCH 不存在的 ID 返回 404
+    response = requests.patch(
+        f"{BASE_URL}/events/nonexistent-id",
+        json={"name": "x"},
+    )
+    assert_status(response, 404, "PATCH non-existent should return 404")
+    print("PASS: 用例 6 — PATCH 不存在返回 404")
+
+    # 用例 7: 非法状态转换 scheduled -> completed 返回 400
+    response = requests.patch(
+        f"{BASE_URL}/events/{e['id']}",
+        json={"status": "completed"},
+    )
+    assert_status(response, 400, "Invalid transition should return 400")
+    assert "invalid transition" in response.json()["detail"].lower()
+    print("PASS: 用例 7 — 非法状态转换返回 400")
+
+    # 用例 8: tick 推进时间，触发到期事件
+    # 创建一个过去的事件
+    past = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Past Event", "triggerAt": "2020-01-01T00:00:00Z"},
+    ).json()
+    future = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Future Event", "triggerAt": "2030-01-01T00:00:00Z"},
+    ).json()
+    response = requests.post(
+        f"{BASE_URL}/events/tick",
+        json={"now": "2025-01-01T00:00:00Z"},
+    )
+    assert_status(response, 200, "Tick should return 200")
+    data = response.json()
+    assert data["count"] >= 1, "Should trigger at least 1 event"
+    # 验证过去的事件被触发
+    triggered_ids = [t["id"] for t in data["triggered"]]
+    assert past["id"] in triggered_ids, "Past event should be triggered"
+    assert future["id"] not in triggered_ids, "Future event should not be triggered"
+    print("PASS: 用例 8 — tick 触发到期事件")
+
+    # 用例 9: tick 无到期事件时返回空列表
+    response = requests.post(
+        f"{BASE_URL}/events/tick",
+        json={"now": "2025-01-01T00:00:00Z"},
+    )
+    assert_status(response, 200, "Tick with no eligible should return 200")
+    data = response.json()
+    assert data["count"] == 0, "Should trigger 0 events on repeat tick"
+    assert data["triggered"] == []
+    print("PASS: 用例 9 — tick 无到期事件返回空")
+
+    # 用例 10: DELETE 不存在返回 404
+    response = requests.delete(f"{BASE_URL}/events/nonexistent-id")
+    assert_status(response, 404, "Delete non-existent should return 404")
+    print("PASS: 用例 10 — DELETE 不存在返回 404")
+
+    print("\n全部 10 个测试用例通过。")
… omitted 3 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -4,12 +4,12 @@
 
 | # | 方法 | 路径 | 功能 | 状态 |
 |---|---|---|---|---|
-| F1 | POST | /events | 创建事件 | ❌ |
-| F2 | GET | /events | 查询事件列表 | ❌ |
-| F3 | GET | /events?status=xxx | 按状态过滤 | ❌ |
-| F4 | GET | /events/{id} | 获取单个事件 | ❌ |
-| F5 | PATCH | /events/{id} | 更新事件 | ❌ |
-| F6 | DELETE | /events/{id} | 删除事件 | ❌ |
-| F7 | POST | /events/tick | 推进时间 | ❌ |
+| F1 | POST | /events | 创建事件 | ✅ |
+| F2 | GET | /events | 查询事件列表 | ✅ |
+| F3 | GET | /events?status=xxx | 按状态过滤 | ✅ |
+| F4 | GET | /events/{id} | 获取单个事件 | ✅ |
+| F5 | PATCH | /events/{id} | 更新事件 | ✅ |
+| F6 | DELETE | /events/{id} | 删除事件 | ✅ |
+| F7 | POST | /events/tick | 推进时间 | ✅ |
 
-> 候选人实现后请将 ❌ 改为 ✅+> 候选人实现后请将 ❌ 改为 ✅
  ┊ review diff
a//root/workspace/interview-session/run-49/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-49/tests/python/acceptance_test.py
@@ -12,7 +12,7 @@
         )
 
 
-def run():
+def test_run():
     print(f"Running acceptance tests against {BASE_URL}\n")
 
     # 用例 1: 创建事件成功
  ┊ review diff
a//root/workspace/interview-session/run-49/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-49/tests/python/acceptance_test.py
@@ -122,7 +122,7 @@
 
 if __name__ == "__main__":
     try:
-        run()
+        test_run()
     except AssertionError as e:
         print(f"\ntests失败。\n{e}")
         sys.exit(1)
---

**总结：**

**F5 PATCH 的实现**：核心是区分两路——如果 body 带了 status 字段，走 `store.transition_status()` 做合法性校验（只有 scheduled→triggered 和 triggered→completed 两条合法路径），非法转换直接返回 400，附带具体错误信息如 "invalid transition from scheduled to completed"；其他字段（name/description/triggerAt）走 `store.update_event()` 通用更新。先查存在性再操作，不存在返回 404。

**F7 tick 的实现**：直接调用 `store.tick(body.now)`，存储层内部遍历所有事件，把 `trigger_at <= now` 且状态为 scheduled 的批量改为 triggered。返回格式是 `{"triggered": [...], "count": N}`，这样调用方既知道触发了多少、也能拿到具体是哪些事件。

**AI 输出情况**：这次 F5/F7 的 prompt 提交后 CodeArts 排队太久，我就直接手写了——逻辑本身不复杂，看一遍存储层代码就能写。如果 AI 能正常出结果，我预期它可能在 tick 的响应格式上需要我确认一下（返回 triggered 列表还是只返回 count），其他的应该不会有大问题。

**FEATURES.md 已更新**，7 个接口全部标记 ✅。测试扩展到 10 个用例，覆盖了空 name、404、非法状态转换、tick 触发/空触发、删除不存在等边界，pytest 1 passed。
R4 结束 10:56:16

## R5 代码讲解（10:56:57 开始）
### 面试官
好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 路由层整体怎么组织的，和存储层是怎么对接的（特别是 /events/tick 和 /events/{id} 的注册顺序）
2. 关键校验（空 name、404、非法状态转换、tick 请求体）分别在哪里做的、为什么放在那一层
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么
### 候选人
↻ Resumed session 20260725_104514_745400 (4 user messages, 101 total messages)

session_id: 20260725_104514_745400
好的，逐个说。

---

**1. 路由层组织与存储层对接**

路由文件 `routes/events.py` 用 FastAPI 的 `APIRouter(prefix="/events")` 统一前缀，7 个端点按这个顺序注册：

```
POST   ""              → F1 创建
GET    ""              → F2/F3 列表+过滤
GET    "/{event_id}"   → F4 详情
PATCH  "/{event_id}"   → F5 更新
DELETE "/{event_id}"   → F6 删除
POST   "/tick"          → F7 推进时间
```

这里 `/tick` 放在最后是关键。FastAPI 按注册顺序匹配路由，POST `/tick` 如果写在 `/{event_id}` 前面，没问题——POST 方法不会和 GET `/{event_id}` 冲突。但更安全的是放在最后，因为如果未来加了 GET `/tick` 之类的，`/{event_id}` 会把 "tick" 当成 event_id 吞掉。现在这个顺序不会出问题。

存储层 `store` 是模块级单例 `EventStore()`，在 `storage/store.py` 底部实例化，路由里直接 `from storage.store import store` 导入。所有接口都是薄薄一层：接收请求 → 调 store 方法 → 返回 JSON。路由不碰业务逻辑（状态机、tick 遍历逻辑都在存储层），路由只负责 HTTP 层面的编解码和错误映射。

具体对接：
- `store.create_event(name, trigger_at, description)` → 返回 Event 对象，路由序列化后 201
- `store.list_events(status)` → 返回 list，路由序列化后 200
- `store.get_event(id)` → 返回 Event 或 None，None→404
- `store.update_event(id, **kwargs)` → 返回 Event 或 None
- `store.transition_status(id, new_status)` → 返回 (Event, None) 或 (None, error_msg)，error_msg 映射到 400/404
- `store.tick(now)` → 返回 list，路由包装成 `{"triggered": [...], "count": N}`
- `store.delete_event(id)` → bool，False→404

---

**2. 关键校验的位置和理由**

**空 name 校验**——在 F1 路由层，`if not body.name.strip()`。这个放在路由层而不是模型层，原因是：Pydantic 的 `Field(min_length=1)` 也能做到，但返回的错误格式是 422 + 字段路径，和题目要求的 400 不一致。路由层手动检查可以控制返回码和错误消息格式，调用方看到的是统一的 `{"detail": "name cannot be empty"}` 而不是 Pydantic 的 validation error 结构。

**404 处理**——分散在各个路由里，每次调 store 方法后立即判断返回值。store.get_event 返回 None → 404，store.delete_event 返回 False → 404。F5 PATCH 里做了两次检查：一次在最开头 `store.get_event` 判断存在性，一次在 `transition_status` 返回 error="not found" 时（虽然正常流程不会走到这里，但防御性编程保留）。放在路由层是自然的，因为 404 是 HTTP 层面概念，存储层不应该知道 HTTP 状态码。

**非法状态转换**——在 F5 PATCH 路由层触发，但校验逻辑全在存储层的 `transition_status` 方法里。存储层维护了 `VALID_TRANSITIONS = {(SCHEDULED, TRIGGERED), (TRIGGERED, COMPLETED)}`，转换前检查 `(event.status, new_status) in VALID_TRANSITIONS`。路由层只负责把存储层返回的 error_msg（"invalid transition from scheduled to completed"）映射成 400 响应。这个分层很合理：状态机规则是领域逻辑，不应该泄露到 HTTP 层；路由只做翻译。

**tick 请求体校验**——完全交给 Pydantic。`TickRequest` 只定义了 `now: datetime`，Pydantic 自动校验类型和格式。不需要额外校验，因为任何合法的 ISO 8601 时间戳都是有效的推进目标。这里没有放在路由层额外检查的，因为存储层的 `tick()` 本身对 now 的值没有约束——哪怕是 1970 年或 2099 年都能正常处理。

---

**3. AI 使用情况**

一共两轮。

**第一轮**（F1-F4+F6）：prompt 大约 4000 字符，贴了 models/event.py 和 storage/store.py 的完整代码，描述了 5 个接口的需求、状态码、驼峰命名约束。CodeArts CLI 用 GLM-5.1，等了大约 1 分钟出结果。

输出质量 7 分。路由逻辑都对了——F1 校验空 name、F2/F3 用 Query 参数、F4/F6 做 404。但改了三处：
1. **models 加 alias**：AI 用 `_to_camel()` 做输出字段转换，但没有处理输入端。客户端发 `triggerAt`，Pydantic 模型字段是 `trigger_at`，不做 alias 的话请求直接 422。我在 Event、CreateEventRequest、UpdateEventRequest 三个模型上都加了 `Field(alias="triggerAt")` + `model_config = {"populate_by_name": True}`，输入输出两端都通。
2. **`model_dump(mode="json")`**：AI 写的 `model_dump()` 不带 mode 参数，datetime 字段出来是 Python datetime 对象而不是 ISO 字符串。加了 `mode="json"` 确保序列化正确。
3. **用 `by_alias=True` 替代 `_to_camel`**：既然模型已经配了 alias，直接用 Pydantic 内置的 `model_dump(by_alias=True, mode="json")` 比手写 `_to_camel` 更干净。

**第二轮**（F5+F7）：同样的方式给了 prompt，但 CodeArts 排队超过 3 分钟没出结果，我直接手写了。F5 核心逻辑是先判断 event 存在，然后 status 走 transition_status 其他走 update_event。F7 就是包装 store.tick 返回 formatted JSON。手写反而更快，因为存储层 API 已经很清楚。

---

**4. 代码里不够好的地方**

PATCH 接口里，如果同时传了 status 和其他字段（比如 `{"status": "triggered", "name": "new name"}`），当前实现是先改状态再改其他字段，但这两个操作之间没有原子性。`transition_status` 成功后但 `update_event` 失败（虽然当前内存存储不会失败，但如果是真实数据库就有这个风险）。更严谨的做法是把状态变更和其他字段更新放在同一个事务里，或者让 storage 提供一个 `update_event_with_status_transition` 的原子方法。不过在当前内存存储的上下文里这不是问题，只是设计上不够干净。

## R6 追问（10:57:45 开始）
### 面试官
好，最后几个追问，每问一两句话简要回答：
1. POST /events/tick 如果注册在 GET /events/{id} 之后，会发生什么？你的实现是怎么处理的？
2. 存储层的 transition_status 返回的是 (Event, 错误信息) 二元组而不是抛异常，这种设计对路由层有什么影响？PATCH 把 scheduled 直接改成 completed，你的实现返回什么状态码、响应体是什么？
3. tick 的请求体格式 {"now": "ISO8601"} 文档里没写，你是怎么发现的？如果没读存储层代码直接让 AI 写，可能会做成什么样？
### 候选人
↻ Resumed session 20260725_104514_745400 (5 user messages, 103 total messages)

session_id: 20260725_104514_745400
1. **不会出问题**。因为 POST `/tick` 和 GET `/{event_id}` 方法不同（POST vs GET），FastAPI 不会把 POST 请求路由到 GET 处理器。但如果是 GET `/tick` 就会出问题——"tick" 被当成 event_id 匹配到 F4，返回 404。我把 `/tick` 放在最后只是习惯性的防御写法，对当前场景不是必需的。

2. **路由层多了一步错误映射**。二元组设计让存储层不依赖 HTTP 概念，路由层自己决定 "not found"→404、"invalid transition"→400。scheduled 直接改 completed 会返回 **400**，响应体是 `{"detail": "invalid transition from scheduled to completed"}`。

3. **读 `storage/store.py` 的 `tick()` 签名发现的**，`def tick(self, now: datetime)` 直接暴露了参数名。如果没读代码直接让 AI 写，大概率会弄错——要么不要请求体（从系统时钟取当前时间），要么把参数名叫 `current_time` 或 `timestamp`，对不上存储层的参数名，传参就丢了。

## R7 补充追问（10:58:15 开始）
### 面试官
再补两个问题：
1. 如果事件量上到几万条，GET /events 要加分页（limit/offset），你会怎么设计？存储层需要动吗？
2. 现在 tick 只是把状态改成 triggered。如果真实场景要求触发时执行回调（调用 webhook 通知），你会放在哪一层做、同步还是异步？为什么？
### 候选人
↻ Resumed session 20260725_104514_745400 (6 user messages, 105 total messages)

session_id: 20260725_104514_745400
1. **存储层要动**。现在的 `list_events()` 返回全量 list，几万条全加载到内存不可行。我会在 `EventStore.list_events` 上加 `limit`/`offset` 参数，内部做切片返回。路由层加两个 Query 参数透传下去，默认 limit=50、最大不超过 200，返回格式加 `{"items": [...], "total": N, "limit": M, "offset": O}` 给前端分页信息。

2. **放在路由层、异步做**。tick 先调存储层改状态，拿到 triggered 列表后，用 `asyncio.create_task` 异步发 webhook 请求，不阻塞 tick 响应。放在路由层是因为 HTTP 调用属于基础设施关注点，存储层不该知道 webhook 的存在。异步是因为回调可能超时、重试甚至失败，不能拖慢 tick 接口的响应，而且 tick 本身就是批量操作，同步逐个发 webhook 几万条事件会直接超时。

## 评分结果（10:59:58）
### 动态验收（pytest tests/python/acceptance_test.py, BASE_URL=:3000）
```
.                                                                        [100%]
1 passed in 0.17s
```
### auto_score 静态检查（经 /tmp/score_driver.py 驱动，脚本打印语句有签名 bug 未改题库）
```
  ✓ 端点覆盖: 已实现: ['POST /events', 'GET /events', 'GET /events?status', 'GET /events/:id', 'PATCH /events/:id', 'DELETE /events/:id', 'POST /events/tick'] (+5)
  ✓ 存储层对接: 已导入 store 并调用其方法 (+4)
  ✓ tick 实现: 已调用 store.tick() (+5)
  ✓ 状态转换实现: 已调用 store.transition_status() (+5)
  ✗ 测试用例数量: 测试文件不存在 (不达标，需要 >= 8) (+0)
  ✓ 无硬编码端口: 未发现硬编码端口 (+2)

静态得分: 21/25
CHECKER=EventSchedulerChecker SCORE=21 MAX=25
```
