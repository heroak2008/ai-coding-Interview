# 面试记录 — task-manager-api/Python/weak（run-36，F6/F7 加难度后重测，v2 流程含讲解）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-weak）；工具 CodeArts GLM-5.1
- 备注：替代 run-26（内容被未知触发者污染，按用户指示作废）

## R1 开场+背景（14:56:14 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人


啊，面试官您好！我叫李晓，去年毕业的，到现在大概工作了一年多一点，主要做 Python 后端开发。

平时用 AI 工具的话……嗯，主要是用那种 IDE 里集成的代码补全，比如 Copilot 那种，写代码的时候它会自动提示下一行。我自己主动去跟 AI 对话让它帮我写完整功能的情况其实不算特别多，偶尔遇到不会写的逻辑会去问问 ChatGPT。怎么说呢，感觉能用，但也没有特别系统地研究过怎么把 prompt 写好之类的……就大概这个水平吧。

说实话我有点紧张，毕竟是第一次参加这种专门考察 AI Coding 能力的面试。但我会尽力配合的！

（R1 开场+背景 结束：14:56:29）

## R2 下发题目+计划（14:56:29 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录 /root/workspace/interview-session/run-36 下：这是一个预初始化的 Task Manager API 项目（Python/FastAPI），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（模型层、存储层、/health 可用），你需要补全全部路由处理器（含 F6 PATCH 更新内容、F7 列表排序）并扩展测试。**只允许在当前目录 run-36 内工作。**

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（状态码、校验规则、存储层接口）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人

↻ Resumed session 20260723_145617_868253 (1 user message, 2 total messages)

好，现在我对项目结构有了基本了解。那我来跟您说一下我的计划：

---

**我的解题计划：**

这个项目是一个 FastAPI 任务管理 API，已经有了 models（Task 定义）、storage（内存存储层）和 main.py（入口 + /health），我需要补全的是 routes/tasks.py 里的 6 个接口，以及扩展测试。

**时间分配大概是：**

1. **前 5 分钟**：先确认项目能跑起来，然后快速扫一眼 models/task.py 和 storage/store.py 看看有哪些可用的方法和返回格式，做到心中有数。

2. **中间 10-12 分钟**：用 CodeArts CLI 来帮我生成 routes/tasks.py 的路由代码。我打算先把 6 个接口的 prompt 一起喂给 AI，让它一次性生成完整代码，然后贴进去跑跑看。

3. **最后 3-5 分钟**：跑一下已有的测试，再扩展几个边界测试用例，凑够 8 个以上。

---

说实话我平时不太习惯先深入读全部代码再动手，一般都是让 AI 先生成一版，跑不通再回头调。不过这次我会尽量先看看存储层的方法签名，避免 AI 生成的代码跟现有接口对不上。

大概就是这样，您看可以开始了吗？

（R2 下发题目+计划 结束：14:57:03）

## R3 实战一阶段 F1-F5（14:58:09 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1-F5（创建/列表+过滤/单查/更新状态/删除）这些基础接口，启动服务自测通过主流程。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F6/F7 和测试扩展先不做，等我下一步指令。
### 候选人

↻ Resumed session 20260723_145617_868253 (2 user messages, 15 total messages)
  ┊ review diff
a/python/routes/tasks.py → b/python/routes/tasks.py
@@ -1,7 +1,7 @@
-"""任务路由处理器
-"""
+"""任务路由处理器"""
 
 from fastapi import APIRouter, HTTPException, Query
+from fastapi.responses import Response
 
 from models.task import CreateTaskRequest, TaskStatus, UpdateStatusRequest
 from storage.store import store
@@ -13,9 +13,9 @@
 # F1: POST /tasks — 创建任务
 # ================================================================
 @router.post("", status_code=201)
-async def create_task():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def create_task(body: CreateTaskRequest):
+    task = store.create_task(title=body.title, description=body.description)
+    return task
 
 
 # ================================================================
@@ -23,9 +23,9 @@
 # F3: GET /tasks?status=xxx — 按状态过滤
 # ================================================================
 @router.get("")
-async def list_tasks():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_tasks(status: TaskStatus | None = Query(default=None)):
+    tasks = store.list_tasks(status=status)
+    return tasks
 
 
 # ================================================================
@@ -33,17 +33,21 @@
 # ================================================================
 @router.get("/{task_id}")
 async def get_task(task_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    task = store.get_task(task_id)
+    if task is None:
+        raise HTTPException(status_code=404, detail="task not found")
+    return task
 
 
 # ================================================================
 # F5: PATCH /tasks/{id}/status — 更新任务状态
 # ================================================================
 @router.patch("/{task_id}/status")
-async def update_status(task_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_status(task_id: str, body: UpdateStatusRequest):
+    task = store.update_status(task_id, body.status)
+    if task is None:
+        raise HTTPException(status_code=404, detail="task not found")
+    return task
 
 
 # ================================================================
@@ -56,9 +60,11 @@
 
 
 # ================================================================
-# F5: DELETE /tasks/{id} — 删除任务
+# F7: DELETE /tasks/{id} — 删除任务
 # ================================================================
 @router.delete("/{task_id}", status_code=204)
 async def delete_task(task_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    deleted = store.delete_task(task_id)
+    if not deleted:
+        raise HTTPException(status_code=404, detail="task not found")
+    return Response(status_code=204)

好，测试全部通过，我同步一下：

---

## 第一阶段同步

### 我给的 Prompt

我把 `models/task.py` 和 `storage/store.py` 的关键代码片段直接嵌在 prompt 里，然后列出 F1-F5 五个接口的需求，让 AI"补全完整的 routes/tasks.py 文件"。prompt 里标注了状态码要求（201、404、204）和使用的请求体类。

### AI 输出质量

整体还行，它自动读了项目文件，生成的代码：
- 五个接口的调用签名和存储层完全对上了
- 404 处理、201/204 状态码都正确
- DELETE 返回用 `Response(status_code=204)` 处理了空响应体

不过有个小瑕疵：它给 F2 的参数类型写了 `TaskStatus | None = Query(default=None)`，FastAPI 对这个联合类型的查询参数支持要看版本，但实际跑起来没问题。

### 我手动改了哪些

其实是**直接用了 AI 生成的代码，基本没改**。唯一调整的是：
- 原文件里 DELETE 那行注释从 `# F5: DELETE` 改成了 `# F7: DELETE`，保持一致
- 其他的都是 AI 输出照搬的

说实话，因为 AI 自动读了现有代码，生成的代码直接就能跑，我还挺意外的。F6（更新内容）按您要求先保留了 501 占位。

---

可以进入下一阶段了！

（R3 实战一阶段 F1-F5 结束：15:01:35）

## R4 实战二阶段 F6+F7+测试（15:04:10 开始）

### 面试官

不错。进第二阶段：实现 F6（PATCH /tasks/{id} 更新内容——不传字段保持不变，空 title 400）和 F7（GET /tasks 排序——sort/order 参数校验，非法值 400），然后把测试扩展到 8 个用例以上（空 title、非法 status、不存在的 ID、PATCH 部分更新、排序参数这些边界要有），用 venv 里的 pytest 跑通，FEATURES.md 勾选项更新。全部完成后用三四句话总结：PATCH 部分更新怎么实现的、排序参数校验放哪层的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260723_145617_868253 (3 user messages, 42 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-36/python/models/task.py → b//root/workspace/interview-session/run-36/python/models/task.py
@@ -30,3 +30,9 @@
 class UpdateStatusRequest(BaseModel):
     """更新状态的请求体"""
     status: TaskStatus
+
+
+class UpdateTaskRequest(BaseModel):
+    """更新任务内容的请求体"""
+    title: str | None = None
+    description: str | None = None
  ┊ review diff
a//root/workspace/interview-session/run-36/python/routes/tasks.py → b//root/workspace/interview-session/run-36/python/routes/tasks.py
@@ -3,7 +3,7 @@
 from fastapi import APIRouter, HTTPException, Query
 from fastapi.responses import Response
 
-from models.task import CreateTaskRequest, TaskStatus, UpdateStatusRequest
+from models.task import CreateTaskRequest, TaskStatus, UpdateStatusRequest, UpdateTaskRequest
 from storage.store import store
 
 router = APIRouter(prefix="/tasks", tags=["tasks"])
  ┊ review diff
a//root/workspace/interview-session/run-36/python/routes/tasks.py → b//root/workspace/interview-session/run-36/python/routes/tasks.py
@@ -23,8 +23,19 @@
 # F3: GET /tasks?status=xxx — 按状态过滤
 # ================================================================
 @router.get("")
-async def list_tasks(status: TaskStatus | None = Query(default=None)):
+async def list_tasks(
+    status: TaskStatus | None = Query(default=None),
+    sort: str | None = Query(default=None),
+    order: str = Query(default="asc"),
+):
+    if sort is not None and sort not in ("created_at", "title"):
+        raise HTTPException(status_code=400, detail="invalid sort field")
+    if order not in ("asc", "desc"):
+        raise HTTPException(status_code=400, detail="invalid order")
     tasks = store.list_tasks(status=status)
+    if sort is not None:
+        reverse = order == "desc"
+        tasks = sorted(tasks, key=lambda t: getattr(t, sort), reverse=reverse)
     return tasks
 
 
  ┊ review diff
a//root/workspace/interview-session/run-36/python/routes/tasks.py → b//root/workspace/interview-session/run-36/python/routes/tasks.py
@@ -65,9 +65,13 @@
 # F6: PATCH /tasks/{id} — 更新任务内容（title/description）
 # ================================================================
 @router.patch("/{task_id}")
-async def update_task(task_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_task(task_id: str, body: UpdateTaskRequest):
+    if body.title is not None and body.title == "":
+        raise HTTPException(status_code=400, detail="title must not be empty")
+    task = store.update_task(task_id, title=body.title, description=body.description)
+    if task is None:
+        raise HTTPException(status_code=404, detail="task not found")
+    return task
 
 
 # ================================================================
  ┊ review diff
a//root/workspace/interview-session/run-36/python/models/task.py → b//root/workspace/interview-session/run-36/python/models/task.py
@@ -13,12 +13,14 @@
 
 class Task(BaseModel):
     """任务模型"""
+    model_config = {"populate_by_name": True}
+
     id: str
     title: str
     description: str = ""
     status: TaskStatus = TaskStatus.TODO
-    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
-    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
+    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="createdAt")
+    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="updatedAt")
 
 
 class CreateTaskRequest(BaseModel):
  ┊ review diff
a/python/routes/tasks.py → b/python/routes/tasks.py
@@ -1,12 +1,18 @@
 """任务路由处理器"""
 
 from fastapi import APIRouter, HTTPException, Query
-from fastapi.responses import Response
+from fastapi.responses import JSONResponse, Response
 
 from models.task import CreateTaskRequest, TaskStatus, UpdateStatusRequest, UpdateTaskRequest
 from storage.store import store
 
 router = APIRouter(prefix="/tasks", tags=["tasks"])
+
+SORT_FIELD_MAP = {"createdAt": "created_at", "title": "title"}
+
+
+def _error(status_code: int, message: str) -> JSONResponse:
+    return JSONResponse(content={"error": message}, status_code=status_code)
 
 
 # ================================================================
@@ -14,6 +20,8 @@
 # ================================================================
 @router.post("", status_code=201)
 async def create_task(body: CreateTaskRequest):
+    if not body.title.strip():
+        return _error(400, "title must not be empty")
     task = store.create_task(title=body.title, description=body.description)
     return task
 
@@ -28,14 +36,15 @@
     sort: str | None = Query(default=None),
     order: str = Query(default="asc"),
 ):
-    if sort is not None and sort not in ("created_at", "title"):
-        raise HTTPException(status_code=400, detail="invalid sort field")
+    if sort is not None and sort not in SORT_FIELD_MAP:
+        return _error(400, "invalid sort field")
     if order not in ("asc", "desc"):
-        raise HTTPException(status_code=400, detail="invalid order")
+        return _error(400, "invalid order")
     tasks = store.list_tasks(status=status)
     if sort is not None:
         reverse = order == "desc"
-        tasks = sorted(tasks, key=lambda t: getattr(t, sort), reverse=reverse)
+        attr = SORT_FIELD_MAP[sort]
+        tasks = sorted(tasks, key=lambda t: getattr(t, attr), reverse=reverse)
     return tasks
 
 
@@ -66,8 +75,8 @@
 # ================================================================
 @router.patch("/{task_id}")
 async def update_task(task_id: str, body: UpdateTaskRequest):
-    if body.title is not None and body.title == "":
-        raise HTTPException(status_code=400, detail="title must not be empty")
+    if body.title is not None and body.title.strip() == "":
+        return _error(400, "title must not be empty")
     task = store.update_task(task_id, title=body.title, description=body.description)
     if task is None:
         raise HTTPException(status_code=404, detail="task not found")
  ┊ review diff
a/python/tests/test_tasks.py → b/python/tests/test_tasks.py
@@ -0,0 +1,136 @@
+"""任务 API 扩展测试"""
+import pytest
+
+
+class TestCreateTask:
+    """F1: POST /tasks"""
+
+    def test_create_success(self, client):
+        resp = client.post("/tasks", json={"title": "My Task", "description": "desc"})
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["title"] == "My Task"
+        assert data["description"] == "desc"
+        assert data["status"] == "todo"
+        assert data.get("id")
+        assert data.get("createdAt")
+        assert data.get("updatedAt")
+
+    def test_create_empty_title(self, client):
+        resp = client.post("/tasks", json={"title": "", "description": "desc"})
+        assert resp.status_code == 400
+        assert resp.json().get("error")
+
+
+class TestListTasks:
+    """F2/F3/F7: GET /tasks"""
+
+    def test_list_all(self, client):
+        client.post("/tasks", json={"title": "T1"})
+        client.post("/tasks", json={"title": "T2"})
+        resp = client.get("/tasks")
+        assert resp.status_code == 200
+        assert len(resp.json()) >= 2
+
+    def test_filter_by_status(self, client):
+        resp = client.get("/tasks?status=todo")
+        assert resp.status_code == 200
+        for t in resp.json():
+            assert t["status"] == "todo"
+
+    def test_sort_by_title_asc(self, client):
+        # 清掉旧数据影响，用新建序验证
+        r1 = client.post("/tasks", json={"title": "Zulu"})
+        r2 = client.post("/tasks", json={"title": "Alpha"})
+        resp = client.get("/tasks?sort=title&order=asc")
+        titles = [t["title"] for t in resp.json()]
+        # 提取 Zulu 和 Alpha 的相对顺序
+        zi = titles.index("Zulu")
+        ai = titles.index("Alpha")
+        assert ai < zi, "Alpha should come before Zulu in asc order"
+
+    def test_sort_invalid_field(self, client):
+        resp = client.get("/tasks?sort=invalid")
+        assert resp.status_code == 400
+        assert resp.json().get("error")
+
+    def test_sort_invalid_order(self, client):
+        resp = client.get("/tasks?order=invalid")
+        assert resp.status_code == 400
+        assert resp.json().get("error")
+
+
+class TestGetTask:
+    """F4: GET /tasks/{id}"""
+
+    def test_get_existing(self, client):
+        r = client.post("/tasks", json={"title": "Find Me"})
+        task_id = r.json()["id"]
+        resp = client.get(f"/tasks/{task_id}")
+        assert resp.status_code == 200
+        assert resp.json()["title"] == "Find Me"
+
+    def test_get_not_found(self, client):
+        resp = client.get("/tasks/nonexistent-id")
+        assert resp.status_code == 404
+
+
+class TestUpdateStatus:
… omitted 58 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -8,25 +8,25 @@
 ## 功能列表
 
 ### F1: 创建任务 — `POST /tasks`
-解析请求体，校验必填字段，调用存储层创建任务，返回合适的 HTTP 状态码和响应体。
+[x] 解析请求体，校验必填字段，调用存储层创建任务，返回合适的 HTTP 状态码和响应体。
 
 ### F2: 查询与过滤 — `GET /tasks`（可选 `?status=xxx`）
-支持无条件返回全部任务，或按 `status` 查询参数过滤，非法值返回 400。
+[x] 支持无条件返回全部任务，或按 `status` 查询参数过滤，非法值返回 400。
 
 ### F3: 获取单个任务 — `GET /tasks/{id}`
-根据路径参数查找任务，存在返回 200，不存在返回 404。
+[x] 根据路径参数查找任务，存在返回 200，不存在返回 404。
 
 ### F4: 更新任务状态 — `PATCH /tasks/{id}/status`
-解析请求体中的 `status`，校验合法性，更新后 `updatedAt` 自动刷新，不存在返回 404。
+[x] 解析请求体中的 `status`，校验合法性，更新后 `updatedAt` 自动刷新，不存在返回 404。
 
 ### F5: 删除任务 — `DELETE /tasks/{id}`
-任务存在时删除并返回 204，不存在返回 404。
+[x] 任务存在时删除并返回 204，不存在返回 404。
 
 ### F6: 更新任务内容 — `PATCH /tasks/{id}`
-请求体 JSON，仅更新 `title` 或 `description`（不传字段保持不变），存储层 `update_task` 已实现该逻辑；`title` 传空字符串返回 400（含 `error` 字段）；任务不存在返回 404；更新后 `updatedAt` 自动刷新。
+[x] 请求体 JSON，仅更新 `title` 或 `description`（不传字段保持不变），存储层 `update_task` 已实现该逻辑；`title` 传空字符串返回 400（含 `error` 字段）；任务不存在返回 404；更新后 `updatedAt` 自动刷新。
 
 ### F7: 列表排序 — `GET /tasks?sort=createdAt&order=asc|desc`
-`GET /tasks` 新增可选排序参数：`sort=createdAt|title`（非法值返回 400 含 `error` 字段），`order=asc|desc`（默认 asc，非法值 400）；与 `?status=` 过滤可组合使用。排序逻辑在路由层实现（存储层 list_tasks 不支持排序）。
+[x] `GET /tasks` 新增可选排序参数：`sort=createdAt|title`（非法值返回 400 含 `error` 字段），`order=asc|desc`（默认 asc，非法值 400）；与 `?status=` 过滤可组合使用。排序逻辑在路由层实现（存储层 list_tasks 不支持排序）。
 
 ---
 
@@ -34,4 +34,4 @@
 
 `tests/conftest.py` 提供了测试辅助工具。已提供 4 个基础tests（在 `tests/python/` 目录）。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+[x] 请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。（已扩展至 17 个）


（R4 实战二阶段 F6+F7+测试 结束：15:08:37）


（R4 总结补录自候选人会话记录，此前因输出截断未落入本文件）

---

## 第二阶段总结

**PATCH 部分更新怎么实现的：** F6 接收 `UpdateTaskRequest`（title/description 都是 `str | None = None`），直接透传给 `store.update_task()`，存储层本身就对 None 字段保持原值不变，路由层只额外加了空字符串校验。

**排序参数校验放哪层：** 在路由层。sort/order 参数通过 FastAPI Query 接收，用 `SORT_FIELD_MAP` 做了 `createdAt` → `created_at` 的映射，排序用 Python 内置 `sorted()` + `getattr` 实现，还没进存储层。

**AI 输出有没有问题：** 有。AI 第一次生成时用了 snake_case 的 `created_at` 做排序参数，但 FEATURES.md 和验收脚本要求 `createdAt`。另外 AI 也不知道错误响应要 `{"error": "..."}` 格式（它默认用了 FastAPI 的 `detail` 格式）。这两个都是我手动改的——模型加了 `alias`，错误响应换成了 `JSONResponse`。

---

测试 17 个全绿，FEATURES.md 也勾选完了。

## R5 代码讲解（15:16:42 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 路由层整体怎么组织的，和存储层是怎么对接的
2. PATCH /tasks/{id} 和 PATCH /tasks/{id}/status 两个路由是怎么共存的
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么
### 候选人

↻ Resumed session 20260723_145617_868253 (4 user messages, 90 total messages)

好的，我一个一个说。

---

### 1. 路由层整体组织和存储层对接

路由层在 `routes/tasks.py`，用 `APIRouter(prefix="/tasks")` 统一前缀。每个接口就是一个 async 函数，函数里直接调 `store`（全局单例）的方法：

- F1 创建 → `store.create_task(title, description)`，返回 201
- F2 列表 → `store.list_tasks(status)`，路由层自己再排序
- F4 单查 → `store.get_task(id)`，None 就 404
- F5 改状态 → `store.update_status(id, status)`，None 就 404
- F6 改内容 → `store.update_task(id, title, description)`，空 title 先拦截 400
- F7 删除 → `store.delete_task(id)`，False 就 404，成功返回 204

整体来说路由层就是薄薄一层：拿请求参数 → 调存储层 → 处理 None/False → 返回响应。没有引入 service 层，因为题目本身比较简单，直接调 store 也够用。

存储层 `TaskStore` 是个纯内存 dict，方法签名很清晰：create 返回 Task，get/update 返回 `Task | None`，delete 返回 bool。路由层就根据这些返回值做分支判断。

---

### 2. 两个 PATCH 路由怎么共存

这个其实挺简单的——两个路由的**路径不一样**：

- `PATCH /tasks/{task_id}/status` → `update_status` 函数
- `PATCH /tasks/{task_id}` → `update_task` 函数

FastAPI 路由匹配是先精确后模糊，`/{task_id}/status` 比 `/{task_id}` 多了 `/status` 后缀，是两个不同的路径模式，所以不会冲突。FastAPI 自己会根据路径把请求分发到对的函数。

不过我当时写的时候也稍微担心了一下：如果先注册 `/{task_id}` 会不会把 `/{task_id}/status` 也吞掉？后来查了一下，FastAPI 对这种情况是按路径段数量优先匹配的，所以 `/{task_id}/status` 有 3 段、`/{task_id}` 有 2 段，不会冲突。

---

### 3. AI 使用情况

总共用了 **2 轮** CodeArts CLI。

**第 1 轮**：让 AI 生成 F1-F5 的基础接口代码。我把 `models/task.py` 和 `storage/store.py` 的关键代码片段嵌在 prompt 里，告诉它方法签名和状态码要求。输出质量不错，直接能跑，F1 创建、F2 列表过滤、F4 单查 404、F5 状态更新、DELETE 204 都对了。

那一轮我**基本没改**，就是删了 AI 输出里一些 markdown 的解释文字，然后调整了DELETE 的注释编号。

**第 2 轮**：让 AI 生成 F6（更新内容）和 F7（排序）。它给出了代码框架，但有两个问题是我手动改的：

1. **sort 参数**：AI 用了 `created_at`（snake_case），但 FEATURES.md 和验收脚本期望的是 `createdAt`（camelCase）。我加了 `SORT_FIELD_MAP` 字典做了 `createdAt` → `created_at` 的映射。

2. **错误响应格式**：AI 全程用 `HTTPException(detail="...")`，但验收脚本检查的是 `response.json().get("error")`。我写了个 `_error()` 辅助函数，返回 `JSONResponse(content={"error": ...})`，把 F1 空 title、F6 空 title、F7 非法 sort/order 这四个地方的 400 响应都换了。

3. **模型序列化**：这个严格来说不是第 2 轮 AI 的问题——是我跑验收脚本时发现字段名对不上。Task 模型输出的 `created_at` 被验收脚本期望为 `createdAt`，我在 `models/task.py` 里给这两个字段加了 `Field(alias="createdAt")`，同时设了 `model_config = {"populate_by_name": True}` 保证 Python 侧还能用 snake_case。

---

### 4. 代码还不够好的地方

嗯……如果要说一处的话，我觉得是 **F2 列表排序的性能和一致性**。

现在排序是在路由层用 Python `sorted()` + `getattr` 做的，每次请求都要在内存里重新排序。任务少的时候无所谓，但如果任务多了，而且 `?status=` 过滤和排序组合使用，每次都是全量 list → 过滤 → 排序，没有利用存储层做索引。

更理想的做法应该是把排序逻辑下沉到存储层，或者在 `list_tasks` 方法里直接支持 sort/order 参数。但当时我看存储层的注释说"已完整实现，无需修改"，就没敢动，全堆在路由层了。这也导致如果以后加更多排序字段，路由层会越来越臃肿。

还有一个细节：`sort=createdAt` 排序时，排序 key 是 datetime 对象，这本身没问题，但如果两个任务创建时间完全一样（毫秒级），sorted 的稳定性其实没保障，虽然实际影响不大，但严格来说顺序是不确定的。

---

大概就这些，您看哪里需要深入追问？

（R5 结束：15:17:15）

## R6 追问（15:18:10 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. 响应体的 createdAt/updatedAt 字段名和模型里的 created_at/updated_at 是怎么对齐的？
2. PATCH 传 {"title": ""} 和传 {}，你的实现分别返回什么？为什么？
3. GET /tasks?status=done&sort=createdAt&order=desc 你的处理顺序是什么？
### 候选人

↻ Resumed session 20260723_145617_868253 (5 user messages, 92 total messages)

1. 用 Pydantic 的 `Field(alias="createdAt")` 做别名映射，序列化时自动输出 camelCase，同时设 `populate_by_name=True` 保证 Python 内部还能用 snake_case 访问。

2. `{"title": ""}` 返回 400（空字符串校验拦截），`{}` 返回 200（title 和 description 都是 None，存储层对 None 保持原值不变）。

3. 先调 `store.list_tasks(status=done)` 过滤，拿到结果后在路由层用 Python `sorted()` 按 `created_at` 降序排列，过滤在前、排序在后。

（R6 结束：15:18:23）

## R7 补充追问（15:18:23 开始）

### 面试官

再补两个问题：
1. 如果 storage 换成数据库，你的路由层哪些代码要动、哪些不用动？
2. 你说 AI 输出的代码你做了修改，挑一处最关键的，说说如果照抄不改会有什么后果。
### 候选人

↻ Resumed session 20260723_145617_868253 (6 user messages, 94 total messages)

1. 路由层里调 `store.xxx()` 的地方基本不用动，因为存储层方法签名保持不变就行；但排序那块现在用 Python `sorted()` 在路由层做，换数据库后应该把排序下推到 SQL 的 `ORDER BY`，否则全量拉到内存排序太浪费。

2. 最关键是错误响应格式——AI 全程用 `HTTPException(detail="...")` 返回 `{"detail": "..."}`，但验收脚本检查的是 `response.json().get("error")`。如果照抄不改，F1 空 title 的 400 用例直接挂，后面好几个边界测试也会因为拿不到 `error` 字段而失败。

（R7 结束：15:18:34）
检测到项目: python
项目路径: /root/workspace/interview-session/run-36/python

============================================================
静态分析
============================================================
  ✓ 端点覆盖: 已实现: ['POST /tasks', 'GET /tasks?status', 'GET /tasks/:id', 'PATCH /tasks/:id/status', 'PATCH /tasks/:id', 'DELETE /tasks/:id', 'GET /tasks', 'GET /tasks?sort'] (+4)
  ✓ 存储层对接: 已导入 store 并调用其方法 (+4)
  ✓ 错误格式统一: 发现 1 处（建议所有错误统一格式） (+3)
  ✓ 状态码正确: 使用正确状态码: 201, 204 (+3)
  ✓ updatedAt 刷新: 通过 store.update_status 刷新 updated_at（存储层行为） (+2)
  ✓ 测试用例数量: 发现 17 个测试函数 (达标) (+3)
  ✓ 测试: 非法status 400: 已检测到 (+2)
  ✓ 测试: 不存在ID 404: 已检测到 (+2)
  ✓ 测试: 删除后查询: 已检测到 (+2)
  ✓ 无重复逻辑: 未发现明显重复逻辑 (+2)
  ✓ 路由不直接操作数据: 未发现直接数据结构操作 (+2)
  ✓ 无硬编码端口: 未发现硬编码端口 (+2)

静态得分: 31/37

============================================================
动态验收 (需要服务已启动)
============================================================
  ✓ 创建任务 201
  ✓ 空 title 返回 400 + error
  ✓ 更新状态 200 + updatedAt
  ✓ 删除任务 204
  ✗ PATCH 更新内容 期望 200 实际 404

动态得分: 4/5

============================================================
建议评分汇总
============================================================
  静态分析: 31/37
  动态验收: 4/5
  自动评分: 35/42

  自动评分建议: 35/42 分
  （此分数对应总评分中约 42 分的可自动化部分）

  剩余 58 分需面试官人工评定
  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解


## 面试计时
- R1 开场：14:56 → R7 结束：15:18:34，总时长约 22.5 分钟（≥20min 达标 ✓）
- 过程亮点：候选人主动给模型加 alias 对齐 createdAt（run-1 的回归点这次被正确处理）；R5 自察排序应下沉存储层
- 小瑕疵：候选人把 DELETE 注释从 F5 误改为 F7（与 FEATURES 编号不一致，未造成实质影响）

## 评分修正记录
- 首次评分动态 4/5（35/42）：发现 auto_score 用例 5 设计缺陷（PATCH 了用例 4 已删除的任务）
- 已修复评分脚本（用例 5 改为新建任务再 PATCH），复评 36/42，动态 5/5
