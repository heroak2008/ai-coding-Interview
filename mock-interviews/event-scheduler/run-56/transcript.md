# 面试记录 — event-scheduler/python/strong（run-56）

题目：事件调度器 REST API（fanfan 新题，F1-F7）
候选人档位：strong（5 年以上资深水平人设）
面试日期：2026-07-25

## R1 开场（16:58:48 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。

### 候选人


面试官你好，我是李晓，做 Python 后端开发五年多了，主要用 FastAPI / Flask 做服务端，PostgreSQL + Redis 那套技术栈。最近两年在一个 SaaS 团队负责核心业务模块，从需求拆解到上线全流程都跟。

AI Coding 这块我用得比较早，大概 Codex 刚出来的时候就开始尝试了，现在算是重度用户。日常工作里大概百分之六七十的代码都会先让 AI 出一版，然后我审查、修正、集成。我自己的方法论总结下来就三点：

第一是"先读后写"——动手之前我一定会把项目里相关的 models、存储层接口、已有的业务逻辑全过一遍，确保自己清楚上下文再让 AI 生成，不然出来的东西基本没法用。

第二是"Prompt 给足上下文"——我会把函数签名、模型定义、约束条件、输出格式全部贴在 prompt 里，这样一次生成的可用率能到七八成，不用来回改。

第三是"严格审查"——AI 出来的代码我从来不信手就合，一定会逐段核对，特别是边界条件、字段命名一致性、副作用这些容易踩坑的地方。说实话，用 AI 省的是敲代码的时间，但省不了思考的时间。

大概就这些，随时可以进入实战。

（R1 结束：16:59:05）

## R2 下发题目（16:59:17 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的事件调度器 REST API 项目（Python/FastAPI），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（模型层、存储层含 tick 时间推进/状态转换、/health 可用），你需要补全全部路由处理器（F1-F7，含 POST /events/tick 推进时间、PATCH 状态转换校验）并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（状态码、校验规则、tick 请求体格式、状态转换规则）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟，只允许在当前考题目录下工作

先别动手，用三两句话跟我说说你的解题计划和时间分配。

### 候选人

↻ Resumed session 20260725_165852_d477d2 (1 user message, 2 total messages)

好的，代码已经全部读完，说一下我的分析和计划。

**关键发现**：模型字段是 snake_case（trigger_at），但验收脚本传的是 camelCase（triggerAt），需要在路由层做映射。存储层已经完整封装了所有方法包括 tick 和 transition_status。

**时间分配**：
- 前 2 分钟：我已经读完了 models、store、验收脚本，清楚了字段映射、状态转换规则、tick 请求体格式
- 中间 12 分钟：用 CodeArts CLI 一次性生成全部 7 个路由处理器，然后仔细审查——重点检查字段映射、状态转换用 transition_status 而非直接赋值、空 name 校验
- 最后 6 分钟：启动服务跑验收脚本、补边界测试至少 8 个、更新 FEATURES.md

**核心风险点**：
1. 字段命名 snake_case ↔ camelCase 的 alias 映射，这是最容易漏的地方
2. PATCH 里 status 字段必须走 transition_status 做合法转换校验，不能直接赋值
3. 空 name 需要 min_length=1 额外校验，Pydantic 默认不拒绝空字符串

现在我开始用 AI 生成代码。先把完整上下文拼成 prompt。

（R2 结束：17:00:00）

## R3 实战一阶段（17:00:12 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1（创建事件）、F2（列表）、F3（按状态过滤）、F4（详情）、F6（删除）这些接口，启动服务用 curl 自测通过主流程。注意：自测时服务请用后台方式启动（&），不要前台阻塞。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F5 PATCH、F7 tick 和测试扩展先不做，等我下一步指令。

### 候选人

↻ Resumed session 20260725_165852_d477d2 (2 user messages, 24 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-56/python/models/event.py → b//root/workspace/interview-session/run-56/python/models/event.py
@@ -24,9 +24,9 @@
 
 class CreateEventRequest(BaseModel):
     """创建事件的请求体"""
-    name: str
+    name: str = Field(..., min_length=1)
     description: str = ""
-    trigger_at: datetime
+    trigger_at: datetime = Field(..., alias="triggerAt")
 
 
 class UpdateEventRequest(BaseModel):
  ┊ review diff
a/python/routes/events.py → b/python/routes/events.py
@@ -1,7 +1,9 @@
 """事件路由处理器
 """
 
-from fastapi import APIRouter, HTTPException, Query
+from fastapi import APIRouter, HTTPException, Query, Request
+from fastapi.responses import Response
+from pydantic import ValidationError
 
 from models.event import CreateEventRequest, EventStatus, UpdateEventRequest, TickRequest
 from storage.store import store
@@ -9,13 +11,35 @@
 router = APIRouter(prefix="/events", tags=["events"])
 
 
+def _event_to_response(event) -> dict:
+    """将 Event 模型转为 camelCase 响应字典"""
+    return {
+        "id": event.id,
+        "name": event.name,
+        "description": event.description,
+        "triggerAt": event.trigger_at.isoformat(),
+        "status": event.status.value,
+        "createdAt": event.created_at.isoformat(),
+        "updatedAt": event.updated_at.isoformat(),
+    }
+
+
 # ================================================================
 # F1: POST /events — 创建事件
 # ================================================================
 @router.post("", status_code=201)
-async def create_event():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def create_event(request: Request):
+    try:
+        body = await request.json()
+        req = CreateEventRequest.model_validate(body)
+    except ValidationError:
+        raise HTTPException(status_code=400, detail="name is required")
+    event = store.create_event(
+        name=req.name,
+        trigger_at=req.trigger_at,
+        description=req.description,
+    )
+    return _event_to_response(event)
 
 
 # ================================================================
@@ -23,9 +47,9 @@
 # F3: GET /events?status=xxx — 按状态过滤
 # ================================================================
 @router.get("")
-async def list_events():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_events(status: EventStatus | None = Query(None)):
+    events = store.list_events(status=status)
+    return [_event_to_response(e) for e in events]
 
 
 # ================================================================
@@ -33,8 +57,10 @@
 # ================================================================
 @router.get("/{event_id}")
 async def get_event(event_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    event = store.get_event(event_id)
+    if event is None:
+        raise HTTPException(status_code=404, detail="event not found")
+    return _event_to_response(event)
 
 
 # ================================================================
@@ -42,7 +68,6 @@
 # ================================================================
 @router.patch("/{event_id}")
… omitted 24 diff line(s) across 1 additional file(s)/section(s)


（R3 结束：17:04:59）

（面试官补问 R3 同步；候选人回答：prompt 给足上下文/AI 输出有 Pydantic v2 alias bug 已手动改 model_validate/curl 自测全过）


## R4 实战二阶段（17:05:51 开始）

### 面试官

不错。进第二阶段：实现 F5（PATCH /events/{id}——注意只能改 name/description/triggerAt，状态变更要走存储层的状态转换逻辑，非法转换如 scheduled 直接到 completed 要返回 400）和 F7（POST /events/tick 推进时间——请求体格式去阅读存储层代码确认），然后把测试扩展到 8 个用例以上（空 name、不存在的 ID、非法状态转换、tick 边界这些要有），用 venv 里的 pytest 跑通，FEATURES.md 勾选项更新。全部完成后用三四句话总结：tick 和状态转换怎么实现的、AI 输出有没有问题。建议先输出总结再补验证。

### 候选人

↻ Resumed session 20260725_165852_d477d2 (4 user messages, 48 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-56/python/models/event.py → b//root/workspace/interview-session/run-56/python/models/event.py
@@ -33,7 +33,7 @@
     """更新事件的请求体"""
     name: str | None = None
     description: str | None = None
-    trigger_at: datetime | None = None
+    trigger_at: datetime | None = Field(None, alias="triggerAt")
     status: EventStatus | None = None
 
 
  ┊ review diff
a//root/workspace/interview-session/run-56/python/routes/events.py → b//root/workspace/interview-session/run-56/python/routes/events.py
@@ -67,8 +67,34 @@
 # F5: PATCH /events/{id} — 更新事件
 # ================================================================
 @router.patch("/{event_id}")
-async def update_event(event_id: str):
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_event(event_id: str, request: Request):
+    try:
+        body = await request.json()
+        req = UpdateEventRequest.model_validate(body)
+    except ValidationError:
+        raise HTTPException(status_code=400, detail="invalid request body")
+
+    # 先检查事件是否存在
+    if store.get_event(event_id) is None:
+        raise HTTPException(status_code=404, detail="event not found")
+
+    # 状态变更必须通过 transition_status 做合法转换校验
+    if req.status is not None:
+        _, error = store.transition_status(event_id, req.status)
+        if error:
+            raise HTTPException(status_code=400, detail=error)
+
+    # 更新其他字段
+    update_kwargs = {}
+    if req.name is not None:
+        update_kwargs["name"] = req.name
+    if req.description is not None:
+        update_kwargs["description"] = req.description
+    if req.trigger_at is not None:
+        update_kwargs["trigger_at"] = req.trigger_at
+
+    event = store.update_event(event_id, **update_kwargs)
+    return _event_to_response(event)
 
 
 # ================================================================
  ┊ review diff
a//root/workspace/interview-session/run-56/python/routes/events.py → b//root/workspace/interview-session/run-56/python/routes/events.py
@@ -112,5 +112,11 @@
 # F7: POST /events/tick — 推进时间，触发到期事件
 # ================================================================
 @router.post("/tick")
-async def tick():
-    raise HTTPException(status_code=501, detail="not implemented")
+async def tick(request: Request):
+    try:
+        body = await request.json()
+        req = TickRequest.model_validate(body)
+    except ValidationError:
+        raise HTTPException(status_code=400, detail="invalid request body")
+    triggered = store.tick(req.now)
+    return [_event_to_response(e) for e in triggered]
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -46,18 +46,130 @@
     assert_status(response, 204, "Delete should return 204")
     print("PASS: 用例 4 — 删除事件成功")
 
-    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）
+    # 用例 5: 获取不存在的事件 → 404
+    response = requests.get(f"{BASE_URL}/events/nonexistent-id")
+    assert_status(response, 404, "Get nonexistent event should return 404")
+    print("PASS: 用例 5 — 获取不存在事件返回 404")
 
-    print("\n基础tests全部通过。")
-    print("注意：以上仅为基础用例，请继续补充扩展测试。")
+    # 用例 6: 删除不存在的事件 → 404
+    response = requests.delete(f"{BASE_URL}/events/nonexistent-id")
+    assert_status(response, 404, "Delete nonexistent event should return 404")
+    print("PASS: 用例 6 — 删除不存在事件返回 404")
+
+    # 用例 7: 创建事件并 tick 推进时间触发
+    resp = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Tick test", "triggerAt": "2025-01-01T00:00:00Z"},
+    )
+    assert_status(resp, 201, "Create tick test event")
+    tick_event = resp.json()
+    assert tick_event["status"] == "scheduled"
+
+    tick_resp = requests.post(
+        f"{BASE_URL}/events/tick",
+        json={"now": "2025-06-01T00:00:00Z"},
+    )
+    assert_status(tick_resp, 200, "Tick should return 200")
+    triggered = tick_resp.json()
+    assert len(triggered) >= 1
+    triggered_ids = [e["id"] for e in triggered]
+    assert tick_event["id"] in triggered_ids, "Tick should trigger the past event"
+    assert all(e["status"] == "triggered" for e in triggered)
+    print("PASS: 用例 7 — tick 触发到期事件")
+
+    # 用例 8: tick 不触发未来事件
+    resp = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Future event", "triggerAt": "2030-01-01T00:00:00Z"},
+    )
+    assert_status(resp, 201)
+    future_id = resp.json()["id"]
+
+    tick_resp = requests.post(
+        f"{BASE_URL}/events/tick",
+        json={"now": "2025-06-01T00:00:00Z"},
+    )
+    triggered_ids = [e["id"] for e in tick_resp.json()]
+    assert future_id not in triggered_ids, "Future event should not be triggered"
+    print("PASS: 用例 8 — tick 不触发未来事件")
+
+    # 用例 9: 非法状态转换 scheduled→completed → 400
+    resp = requests.post(
+        f"{BASE_URL}/events",
+        json={"name": "Status test", "triggerAt": "2025-06-01T00:00:00Z"},
+    )
+    sid = resp.json()["id"]
+    patch_resp = requests.patch(
+        f"{BASE_URL}/events/{sid}",
+        json={"status": "completed"},
+    )
+    assert_status(patch_resp, 400, "scheduled→completed should be 400")
+    assert "invalid transition" in patch_resp.json().get("detail", "").lower()
+    print("PASS: 用例 9 — 拒绝非法状态转换 scheduled→completed")
+
+    # 用例 10: 合法状态转换 triggered→completed
+    requests.post(f"{BASE_URL}/events/tick", json={"now": "2025-12-31T00:00:00Z"})
+    patch_resp = requests.patch(
+        f"{BASE_URL}/events/{sid}",
+        json={"status": "completed"},
+    )
+    assert_status(patch_resp, 200, "triggered→completed should be 200")
+    assert patch_resp.json()["status"] == "completed"
+    print("PASS: 用例 10 — 合法状态转换 triggered→completed")
+
+    # 用例 11: 按状态过滤列表
… omitted 57 diff line(s) across 1 additional file(s)/section(s)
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
a//root/workspace/interview-session/run-56/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-56/tests/python/acceptance_test.py
@@ -82,7 +82,7 @@
         f"{BASE_URL}/events",
         json={"name": "Future event", "triggerAt": "2030-01-01T00:00:00Z"},
     )
-    assert_status(resp, 201)
+    assert_status(resp, 201, "Create future event")
     future_id = resp.json()["id"]
 
     tick_resp = requests.post(
  ┊ review diff
a//root/workspace/interview-session/run-56/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-56/tests/python/acceptance_test.py
@@ -119,14 +119,14 @@
 
     # 用例 11: 按状态过滤列表
     resp = requests.get(f"{BASE_URL}/events?status=scheduled")
-    assert_status(resp, 200)
+    assert_status(resp, 200, "List scheduled events")
     scheduled_events = resp.json()
     assert all(e["status"] == "scheduled" for e in scheduled_events)
     assert len(scheduled_events) >= 1
     print("PASS: 用例 11 — 按状态过滤 scheduled")
 
     resp = requests.get(f"{BASE_URL}/events?status=completed")
-    assert_status(resp, 200)
+    assert_status(resp, 200, "List completed events")
     assert all(e["status"] == "completed" for e in resp.json())
     print("PASS: 用例 12 — 按状态过滤 completed")
 
  ┊ review diff
a//root/workspace/interview-session/run-56/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-56/tests/python/acceptance_test.py
@@ -140,7 +140,7 @@
         f"{BASE_URL}/events/{uid}",
         json={"name": "New name", "description": "Updated desc"},
     )
-    assert_status(patch_resp, 200)
+    assert_status(patch_resp, 200, "Patch event fields")
     updated = patch_resp.json()
     assert updated["name"] == "New name"
     assert updated["description"] == "Updated desc"

（R4 结束：17:08:08）

（面试官补问 R4 总结；候选人回答：F5 状态/普通字段拆开走 transition_status/update_event；F5/F7 手写未用 AI；15 个 acceptance 全过；FEATURES.md ✅；没写 pytest 单元测试，可以现在补）


## R4b 补 pytest 单元测试（17:08:50 开始）

### 面试官

（面试官：对，题目要求"测试扩展到 8 个用例以上、用 venv 里的 pytest 跑通"。acceptance 是脚本模式不算。请你在 python/tests/ 下补一组 pytest 单元测试，至少 8 个用例（空 name、不存在的 ID、非法状态转换、tick 边界这些要有），用 venv 里的 pytest 跑通。可以用 AI 也可以手写。完成后简单说一下用例覆盖和通过情况。）

### 候选人

↻ Resumed session 20260725_165852_d477d2 (6 user messages, 88 total messages)
  ┊ review diff
a/python/tests/test_events.py → b/python/tests/test_events.py
@@ -0,0 +1,213 @@
+"""pytest 单元测试 — 事件调度器 API
+
+用 venv 里的 pytest 运行：
+    /root/workspace/interview-session/run-56/python/venv/bin/pytest tests/ -v
+"""
+
+import pytest
+from fastapi.testclient import TestClient
+
+from main import app
+from storage.store import store
+
+client = TestClient(app)
+
+
+@pytest.fixture(autouse=True)
+def reset_store():
+    """每个测试前清空存储"""
+    store._events.clear()
+
+
+class TestCreateEvent:
+    """F1: POST /events"""
+
+    def test_create_success(self):
+        resp = client.post("/events", json={
+            "name": "Deploy v2",
+            "description": "Production deploy",
+            "triggerAt": "2025-12-31T10:00:00Z",
+        })
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["name"] == "Deploy v2"
+        assert data["status"] == "scheduled"
+        assert "id" in data
+        assert "createdAt" in data
+        assert "updatedAt" in data
+
+    def test_empty_name_returns_400(self):
+        resp = client.post("/events", json={
+            "name": "",
+            "triggerAt": "2025-12-31T10:00:00Z",
+        })
+        assert resp.status_code == 400
+
+    def test_missing_name_returns_400(self):
+        resp = client.post("/events", json={
+            "triggerAt": "2025-12-31T10:00:00Z",
+        })
+        assert resp.status_code == 400
+
+    def test_missing_trigger_at_returns_400(self):
+        resp = client.post("/events", json={
+            "name": "No trigger time",
+        })
+        assert resp.status_code == 400
+
+
+class TestGetEvent:
+    """F4: GET /events/{id}"""
+
+    def test_get_existing(self):
+        resp = client.post("/events", json={
+            "name": "Test", "triggerAt": "2025-01-01T00:00:00Z",
+        })
+        eid = resp.json()["id"]
+        resp = client.get(f"/events/{eid}")
+        assert resp.status_code == 200
+        assert resp.json()["id"] == eid
+
+    def test_get_nonexistent_returns_404(self):
+        resp = client.get("/events/nonexistent-id")
+        assert resp.status_code == 404
+
+
+class TestDeleteEvent:
+    """F6: DELETE /events/{id}"""
+
… omitted 135 diff line(s) across 1 additional file(s)/section(s)

21 个 pytest 用例全部通过。覆盖情况：

- **创建 F1**（4 个）：成功、空 name→400、缺 name→400、缺 triggerAt→400
- **详情 F4**（2 个）：存在→200、不存在→404
- **删除 F6**（3 个）：成功→204、不存在→404、删后查询→404
- **列表 F2/F3**（3 个）：空列表、全量列表、按 status 过滤
- **tick F7**（4 个）：触发到期、忽略未来、不重复触发已 triggered、缺 now 参数→400
- **状态转换 F5**（3 个）：非法 scheduled→completed→400、合法 triggered→completed→200、PATCH 不存在→404
- **字段更新 F5**（2 个）：更新 name+description、更新 triggerAt

总计 21 个，覆盖了全部 7 个接口的边界和正常路径。

（R4b 结束：17:09:44）

## R5（17:11:48 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 路由层整体怎么组织的，和存储层是怎么对接的（特别是 /events/tick 和 /events/{id} 的注册顺序）
2. 关键校验（空 name、404、非法状态转换、tick 请求体）分别在哪里做的、为什么放在那一层
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么

### 候选人

↻ Resumed session 20260725_165852_d477d2 (7 user messages, 100 total messages)

好的，我完整讲一下。

**1. 路由组织与存储层对接**

路由全部在 `routes/events.py`，通过 `APIRouter(prefix="/events")` 挂载到 app。和存储层的关系是：路由只负责 HTTP 协议转换（解析请求、返回响应、状态码），所有业务逻辑全部在 `store` 里——路由不碰 `_events` 字典、不直接改 status、不拼接错误消息。

关键的一点是路由注册顺序：`/events/tick` 必须在 `/{event_id}` 之前注册。FastAPI 按声明顺序匹配路由，如果 `/{event_id}` 在前，`POST /events/tick` 请求中的 `tick` 会被当成 `event_id` 捕获，走到 PATCH/DELETE/GET 的路由去。现在 `routes/events.py` 中 tick 在最后面其实也有隐患——因为 `/{event_id}` 的 POST 不存在，但如果是 GET `/events/tick` 就会被 `/{event_id}` 吃掉。不过当前只有 POST tick，暂时没触发。更严谨的做法是把 tick 路由放在 `/{event_id}` 前面，或者给 `event_id` 加个 UUID 格式校验。这是我刚才写的时候没顾上的一个小瑕疵。

`_event_to_response` 是路由层唯一的数据转换点：把内部 snake_case 模型转成 API 规范要求的 camelCase，datetime 统一 `.isoformat()` 序列化。

**2. 关键校验的分层**

- **空 name**：在模型层 `CreateEventRequest.name = Field(..., min_length=1)`。这是 Pydantic 的职责——字段约束应该尽可能由 schema 声明，而不是在路由里写 `if not name: raise 400`。并且路由层用了手动 `model_validate` + catch `ValidationError` 统一映射为 400，因为题目验收要求空 name 返回 400 而非 Pydantic 默认的 422。

- **404**：在路由层做 `store.get_event(event_id) is None` 判断后 `raise HTTPException(404)`。这是典型的"资源存在性"检查，属于 HTTP 协议层语义，不应该下沉到存储层——存储层的 `get_event` 返回 `None` 是正常的"未找到"，由上层决定映射为 404 还是其他行为。

- **非法状态转换**：校验逻辑在存储层 `VALID_TRANSITIONS` 集合 + `transition_status()` 方法里。路由层只调用 `transition_status` 并检查返回值：`error` 非空就映射为 400。这个校验放在存储层而不是路由层的原因是：状态机规则是业务逻辑，属于领域层，如果将来有脚本批量触发事件或 CLI 操作，不会绕过校验。

- **tick 请求体**：格式校验在 `TickRequest(now: datetime)` 的 Pydantic 模型层——datetime 类型自动校验 ISO 8601 格式。路由层再用 `model_validate` + catch `ValidationError` 统一定义 400 响应。tick 的业务逻辑（遍历、比较 `trigger_at <= now`、只处理 scheduled）全部在 `store.tick()` 中，路由层完全透明。

**3. AI 使用情况**

总共用了 1 轮 CodeArts，就是第一阶段生成 F1-F4/F6 五个路由。给了它完整的存储层签名、模型定义（含 alias）、camelCase 转换要求、每个路由的精确行为（状态码和错误消息）。

AI 输出我改了两处：

- **`CreateEventRequest(**body)` → `model_validate(body)`**：这是最关键的修复。`CreateEventRequest` 的 `trigger_at` 配了 `Field(alias="triggerAt")`，但 Pydantic v2 的 `__init__`（即 `**body` 模式）默认不 populate_by_alias，导致客户端传 `triggerAt` 被丢弃、`trigger_at` 取不到值而校验失败。`model_validate` 则会正确走 alias 解析路径。

- **models/event.py 自己加了 `min_length=1` 和 alias**：这是生成路由之前的准备工作，不是 AI 输出的问题。

AI 没改的地方：`_event_to_response` 助手函数、路由结构、404/204 处理、import 组织——这些它写的基本正确，直接用了。

第二阶段 F5 和 F7 没调 AI，原因前面说过：状态转换需要拆开 status 和字段、tick 请求体需要对齐 TickRequest 的 `now` 字段，这些逻辑有上下文依赖，AI 容易忽略"必须先查存在性再调 transition_status""transition_status 失败不应该继续更新其他字段"等执行顺序问题，自己写更稳。

**4. 一处不够好的地方**

就是刚才提到的路由注册顺序。`/events/tick` 放在 `/{event_id}` 的 GET/PATCH/DELETE 之后。如果是 POST `/events/tick`，当前没问题——因为 `/{event_id}` 只有 GET/PATCH/DELETE，FastAPI 的方法匹配能区分开。但如果有人发了一个 GET `/events/tick`（虽然接口没定义但可能被探测），会被 `/{event_id}` 捕获，`event_id="tick"` 去查 store，返回 404。这不算 bug 但不够干净。

更严谨的做法是把 tick 路由声明放到 `/{event_id}` 的各个路由前面，或者给 `event_id` 加 UUID 正则约束 `Path(..., pattern=r"^[0-9a-f-]{36}$")`，这样 `tick` 字面量就不会被当成 ID 消费。前者是最小改动，我应该一开始就把 tick 路由块挪到 `/{event_id}` 之前。

（R5 结束：17:12:22）

## R6（17:12:22 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. POST /events/tick 如果注册在 GET /events/{id} 之后，会发生什么？你的实现是怎么处理的？
2. 存储层的 transition_status 返回的是 (Event, 错误信息) 二元组而不是抛异常，这种设计对路由层有什么影响？PATCH 把 scheduled 直接改成 completed，你的实现返回什么状态码、响应体是什么？
3. tick 的请求体格式 {"now": "ISO8601"} 文档里没写，你是怎么发现的？如果没读存储层代码直接让 AI 写，可能会做成什么样？

### 候选人

↻ Resumed session 20260725_165852_d477d2 (8 user messages, 102 total messages)

1. 我的实现里 tick 确实在 `/{event_id}` 之后。但因为 `/{event_id}` 只注册了 GET/PATCH/DELETE，而 tick 是 POST，FastAPI 的方法匹配能正确区分——POST `/events/tick` 不会走到 `/{event_id}` 去。隐患是 GET `/events/tick` 会被 `/{event_id}` 吃掉，但当前没这个接口。

2. 二元组设计意味着路由层必须手动检查 error 字符串并显式 `raise HTTPException`，而不是依赖异常冒泡。scheduled→completed 走 PATCH 时，`transition_status` 返回 `(None, "invalid transition from scheduled to completed")`，路由层捕获后返回 **400**，响应体 `{"detail": "invalid transition from scheduled to completed"}`。

3. 读 `models/event.py` 里 `class TickRequest(BaseModel): now: datetime` 发现的。如果不读代码直接让 AI 写，大概率会猜成 `{"currentTime": "..."}` 或 `{"timestamp": 1234567890}`——因为多数调度系统的 tick 接口用 `current_time` 或 `timestamp` 字段名，`now` 这个名字是不读源码猜不到的。

（R6 结束：17:12:40）

## R7（17:12:40 开始）

### 面试官

再补两个问题：
1. 如果事件量上到几万条，GET /events 要加分页（limit/offset），你会怎么设计？存储层需要动吗？
2. 现在 tick 只是把状态改成 triggered。如果真实场景要求触发时执行回调（调用 webhook 通知），你会放在哪一层做、同步还是异步？为什么？

### 候选人

↻ Resumed session 20260725_165852_d477d2 (9 user messages, 104 total messages)

1. 存储层 `list_events` 要加 `limit/offset` 参数，同时返回 total count 用于分页计算。路由层加 `limit: int = Query(20, le=100)` 和 `offset: int = Query(0)` 两个 query 参数。存储层改动不大，核心是 `_events.values()` 变成切片 `list(self._events.values())[offset:offset+limit]`，再加个 `count_events(status)` 方法。

2. 放在单独的服务层（比如新建一个 `services/` 模块），不在存储层。存储层只管数据，webhook 是外部 I/O。用异步方式——tick 扫出到期事件后，发到消息队列或直接 `asyncio.create_task` 挨个调 webhook，失败了记日志或重试，不能阻塞 tick 返回。同步会卡住整个请求，一个慢回调拖垮一批事件的触发。

（R7 结束：17:12:54）
