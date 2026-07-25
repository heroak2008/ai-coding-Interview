# 面试记录 — secondhand-market/python/average（run-61）

- 日期：2026-07-25
- 候选人：李晓（average 档，3 年 Python 后端，DeepSeek-V4 扮演）
- 面试官：Hermes
- AI 工具：CodeArts CLI（GLM-5.1）
- 题库分支：mock-interview/liuzhengqiang（校园版 5 题首测）

## R1 开场（21:41:29 开始）

### 面试官

你好，我是今天的面试官。这是一场 AI Coding 能力的现场技术面试，总时长约 30 分钟，分四个环节：背景沟通、现场实战、代码讲解、追问扩展。

先做个简单的背景沟通：请简单介绍一下你自己——几年经验、主要技术栈、日常开发中使用 AI Coding 工具的情况（用什么工具、什么场景下用、大概占日常代码量的比例、有没有觉得 AI 不适合做的场景）。
### 候选人


好的，面试官你好。

我叫李晓，Python 后端做了大概 3 年。主要技术栈就是 Python + Django/FastAPI 那套，数据库 MySQL、Redis 都用过，日常也写一些脚本和数据处理的东西。

AI Coding 工具的话，我平时主要用 GitHub Copilot 和 ChatGPT。Copilot 是嵌在 VS Code 里一直开着的，写一些重复性的 CRUD、模型定义、序列化器这些特别好用，基本 Tab 一下就出来了。遇到比较复杂或者不太确定的问题，比如设计一个比较绕的查询逻辑或者调试一个难搞的 bug，我会把代码上下文贴到 ChatGPT 或者 Claude 里让它帮我分析一下。

占日常代码量的比例的话，大概三四成的样子吧，看具体做什么。如果是写那种套路化的接口，可能有一半以上都是 AI 补出来的；但如果是在做新项目的架构设计或者写比较核心的业务逻辑，可能 10% 都不到。

我觉得 AI 不太适合做的场景主要有几个：一个是业务逻辑特别复杂、有很多隐含规则的情况，AI 不了解我们的具体业务上下文，很容易写出看起来对但实际不符合需求的东西。还有就是性能优化和并发相关的，AI 给的方案有时候不够深入，可能会漏掉一些关键细节。架构层面的决策也不太敢依赖 AI，还是得自己多想。

大概就是这样。

（R1 结束：21:41:49）

## R2 下发题目（21:42:04 开始）

### 面试官

好，进入实战环节。考题目录是 /root/workspace/interview-session/run-61，题目是"闲置转让 API"（Python/FastAPI）。规则：

1. 项目已预初始化，环境依赖已装好（python/venv 直接用）。请先读 题目说明.md 和 python/FEATURES.md，浏览项目结构，启动服务访问 /health 确认可用（可用 uvicorn main:app --port 8000，后台启动）。
2. 然后补全缺失的 /items 相关路由。具体实现细节（状态码、校验规则、状态转换约束、预留超时等）题目说明里没有写，需要你通过阅读 storage/ 和 models/ 中的现有代码以及 REST 设计惯例自行推导。
3. 过程中可以使用 AI 工具——你环境里装了 CodeArts CLI，用法：cd 到项目目录后执行 /root/workspace/software/start-codearts.sh run -m huaweicloud-maas/GLM-5.1 "<你的 prompt>"，它每次调用无记忆，需要上下文就贴进 prompt，可能排队 1-2 分钟。
4. 只允许在当前目录 /root/workspace/interview-session/run-61 下工作，不要动其他目录。
5. 实战时间预算 15-18 分钟。

现在先不要动手写代码——请先告诉我你的计划：你打算怎么拆解这个任务、先做什么后做什么、准备让 AI 帮你做什么、怎么判断 AI 输出是否正确。计划说清楚后等我指令再动手。
### 候选人

↻ Resumed session 20260725_214133_174992 (1 user message, 2 total messages)

好，所有关键文件都读完了。下面是我的计划：

---

**我对已有代码的理解：**

- `models/item.py` 定义了 `ItemStatus` 枚举（available/reserved/sold）、`Item` 模型、`CreateItemRequest`（title + price）、`ReserveItemRequest`（reserved_by）
- `storage/store.py` 已完整实现，关键行为：
  - `create_item`：price <= 0 抛 ValueError
  - `list_items`：支持按 status 过滤
  - `transition_status`：合法路径 available→reserved, reserved→sold, reserved→available，非法/不存在抛 ValueError；预留超 30 分钟自动回到 available
  - `delete_item`：仅 available 状态可删，非 available 抛 ValueError，不存在返回 False
- `routes/items.py`：6 个端点全是 TODO，返回 501
- 目前 tests 目录下没有测试文件（conftest.py 只提供 TestClient fixture）

**我的执行计划：**

1. **先启动服务验证 /health** — 确认环境就绪
2. **手写路由实现**（不用 AI 也行，逻辑比较直白）：
   - F1 POST /items：接收 CreateItemRequest，调 store.create_item，price<=0 或空 title 返回 422，正常返回 201
   - F2 GET /items：支持 `?status=xxx` 可选过滤，非法 status 值返回 422
   - F3 GET /items/{id}：查不到返回 404
   - F4 PATCH /items/{id}/reserve：接收 ReserveItemRequest，调 transition_status，不存在/非法转换返回 400/404
   - F5 PATCH /items/{id}/complete：调 transition_status 到 sold，报错类似 F4
   - F6 DELETE /items/{id}：不存在返回 404，非 available 返回 400，成功返回 204

   实际上这 6 个端点逻辑都比较模板化，我想直接用 AI 一次性生成整个 routes/items.py，prompt 里贴上 models 和 storage 代码作为上下文，让它按存储层的约束生成路由。然后我审查一遍，主要检查：状态码对不对、异常映射全不全、Pydantic 序列化是否正确。

3. **让 AI 帮我写测试**：至少有 10 个用例，覆盖正常流程（创建→列表→预留→完成→删除）+ 边界（空 title、负价格、非法 status、不存在 ID、非法状态转换、删除已预留商品）
4. **手动跑测试验证**
5. **更新 FEATURES.md** 勾选完成项

**AI 输出怎么判断正确性：**
- 状态码：对照 REST 惯例和存储层抛的异常类型映射
- Pydantic 序列化：Item 模型有 `datetime` 字段，FastAPI 默认会序列化成 ISO 8601，对得上题目说明
- 状态转换：对照 `_TRANSITIONS` 集合确认不会被绕过去
- 测试断言：看 status_code 和响应体结构是否符合预期

---

以上就是我的计划，请面试官指示，可以动手了吗？

（R2 结束：21:42:57）

## R3 实战一阶段（21:43:19 开始）

### 面试官

计划可以，开始动手吧。第一阶段目标：

1. 启动服务，访问 /health 确认现有框架正常
2. 通读 storage/store.py 和 models/，搞清楚存储层各方法的签名和隐藏行为（哪些状态转换合法、预留超时机制、删除限制）
3. 实现 POST /items、GET /items、GET /items/{id} 三个接口，含请求体校验，用 curl 自测

完成后用三四句话同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪里、自测结果。reserve/complete/delete 先不做。
### 候选人

↻ Resumed session 20260725_214133_174992 (2 user messages, 28 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-61/python/models/item.py → b//root/workspace/interview-session/run-61/python/models/item.py
@@ -3,7 +3,7 @@
 from datetime import datetime, timezone
 from enum import Enum
 
-from pydantic import BaseModel, Field
+from pydantic import BaseModel, Field, field_validator
 
 
 class ItemStatus(str, Enum):
  ┊ review diff
a//root/workspace/interview-session/run-61/python/models/item.py → b//root/workspace/interview-session/run-61/python/models/item.py
@@ -28,6 +28,20 @@
     title: str
     price: float
 
+    @field_validator("title")
+    @classmethod
+    def title_not_empty(cls, v: str) -> str:
+        if not v.strip():
+            raise ValueError("title must not be empty")
+        return v.strip()
+
+    @field_validator("price")
+    @classmethod
+    def price_positive(cls, v: float) -> float:
+        if v <= 0:
+            raise ValueError("price must be positive")
+        return v
+
 
 class ReserveItemRequest(BaseModel):
     """预留商品的请求体"""
  ┊ review diff
a/python/routes/items.py → b/python/routes/items.py
@@ -1,5 +1,4 @@
-"""商品路由处理器
-"""
+"""商品路由处理器"""
 
 from fastapi import APIRouter, HTTPException, Query
 
@@ -12,19 +11,27 @@
 # ================================================================
 # F1: POST /items — 发布商品
 # ================================================================
-@router.post("")
-async def create_item():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+@router.post("", status_code=201)
+async def create_item(body: CreateItemRequest):
+    item = store.create_item(title=body.title, price=body.price)
+    return item
 
 
 # ================================================================
 # F2: GET /items — 查看商品列表
 # ================================================================
 @router.get("")
-async def list_items():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_items(status: str | None = Query(None)):
+    item_status = None
+    if status is not None:
+        try:
+            item_status = ItemStatus(status)
+        except ValueError:
+            raise HTTPException(
+                status_code=422,
+                detail=f"Invalid status value '{status}'. Allowed: available, reserved, sold",
+            )
+    return store.list_items(status=item_status)
 
 
 # ================================================================
@@ -32,8 +39,10 @@
 # ================================================================
 @router.get("/{item_id}")
 async def get_item(item_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    item = store.get_item(item_id)
+    if item is None:
+        raise HTTPException(status_code=404, detail=f"Item '{item_id}' not found")
+    return item
 
 
 # ================================================================
@@ -60,4 +69,4 @@
 @router.delete("/{item_id}")
 async def delete_item(item_id: str):
     # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")+    raise HTTPException(status_code=501, detail="not implemented")

三个接口全部通过自测。说一下这阶段的总结：

**AI 使用情况**：这三接口逻辑很直白，没有调 CodeArts，自己直接写的。主要是看了一遍 store 的方法签名和异常行为就能直接映射到路由里了。

**手动修改的地方**：
- `models/item.py` 给 `CreateItemRequest` 加了两个 `@field_validator`：`title_not_empty`（空字符串/纯空格返回 422）和 `price_positive`（<=0 返回 422）。这是 Pydantic 层的校验，在请求体解析阶段就拦截了，不用等到进 store 再抓 ValueError。
- `routes/items.py`：F1 返回 201、F2 用 `Query(None)` 拿可选 status 参数并手动校验枚举值（非法值返回 422）、F3 查不到返回 404。

**自测结果**（7 个场景全部通过）：
- 正常创建 → 201 + 完整 JSON（含 ISO 8601 时间戳）
- 空 title → 422
- 负价格 → 422
- 列表查询 → 200
- status=available 过滤 → 200
- status=xxx 非法值 → 422
- 不存在的 ID → 404

可以进入下一阶段（reserve/complete/delete）了吗？

（R3 结束：21:44:21）

## R4 实战二阶段（21:44:46 开始）

### 面试官

不错。进第二阶段：

1. 实现 PATCH /items/{id}/reserve、PATCH /items/{id}/complete、DELETE /items/{id} 三个接口（注意状态转换约束和删除限制的错误处理）
2. 把测试扩展到 8 个用例以上（tests/python/ 下已有 4 个基础用例，空 title、负价格、非法状态转换、不存在 ID、删除非 available 商品这些边界要有）
3. 跑通全部测试和验收脚本（tests/python/acceptance_test.py，注意服务要起着，BASE_URL=http://localhost:8000），FEATURES.md 勾选项更新

全部完成后用三四句话总结：三个接口怎么实现的、存储层的隐藏行为你怎么处理的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260725_214133_174992 (3 user messages, 46 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-61/python/models/item.py → b//root/workspace/interview-session/run-61/python/models/item.py
@@ -45,4 +45,11 @@
 
 class ReserveItemRequest(BaseModel):
     """预留商品的请求体"""
-    reserved_by: str+    reserved_by: str
+
+    @field_validator("reserved_by")
+    @classmethod
+    def reserved_by_not_empty(cls, v: str) -> str:
+        if not v.strip():
+            raise ValueError("reserved_by must not be empty")
+        return v.strip()
  ┊ review diff
a/python/routes/items.py → b/python/routes/items.py
@@ -49,9 +49,17 @@
 # F4: PATCH /items/{id}/reserve — 预留商品
 # ================================================================
 @router.patch("/{item_id}/reserve")
-async def reserve_item(item_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def reserve_item(item_id: str, body: ReserveItemRequest):
+    try:
+        item = store.transition_status(
+            item_id, ItemStatus.RESERVED, reserved_by=body.reserved_by
+        )
+    except ValueError as e:
+        msg = str(e)
+        if "not found" in msg:
+            raise HTTPException(status_code=404, detail=msg)
+        raise HTTPException(status_code=400, detail=msg)
+    return item
 
 
 # ================================================================
@@ -59,14 +67,24 @@
 # ================================================================
 @router.patch("/{item_id}/complete")
 async def complete_item(item_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    try:
+        item = store.transition_status(item_id, ItemStatus.SOLD)
+    except ValueError as e:
+        msg = str(e)
+        if "not found" in msg:
+            raise HTTPException(status_code=404, detail=msg)
+        raise HTTPException(status_code=400, detail=msg)
+    return item
 
 
 # ================================================================
 # F6: DELETE /items/{id} — 下架商品
 # ================================================================
-@router.delete("/{item_id}")
+@router.delete("/{item_id}", status_code=204)
 async def delete_item(item_id: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    try:
+        deleted = store.delete_item(item_id)
+    except ValueError as e:
+        raise HTTPException(status_code=400, detail=str(e))
+    if not deleted:
+        raise HTTPException(status_code=404, detail=f"Item '{item_id}' not found")
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -54,7 +54,63 @@
     print("PASS: 用例 4 — 不存在的商品返回 404")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ================================================================
+# 候选人扩展用例（≥ 8 个）
+# ================================================================
+
+def test_create_empty_title():
+    """用例 5: 空标题创建返回 422"""
+    r = requests.post(f"{BASE_URL}/items", json={"title": "   ", "price": 10.0})
+    assert r.status_code == 422
+    print("PASS: 用例 5 — 空标题返回 422")
+
+
+def test_create_negative_price():
+    """用例 6: 负价格创建返回 422"""
+    r = requests.post(f"{BASE_URL}/items", json={"title": "Test", "price": -5.0})
+    assert r.status_code == 422
+    print("PASS: 用例 6 — 负价格返回 422")
+
+
+def test_complete_item():
+    """用例 7: 预留后完成交易"""
+    r = requests.post(f"{BASE_URL}/items", json={"title": "闲置键盘", "price": 50.0})
+    assert r.status_code == 201
+    item_id = r.json()["id"]
+    r2 = requests.patch(f"{BASE_URL}/items/{item_id}/reserve", json={"reserved_by": "李四"})
+    assert r2.status_code == 200
+    r3 = requests.patch(f"{BASE_URL}/items/{item_id}/complete")
+    assert r3.status_code == 200
+    assert r3.json()["status"] == "sold"
+    print("PASS: 用例 7 — 预留后完成交易")
+
+
+def test_invalid_transition():
+    """用例 8: 非法状态转换（available→sold）返回 400"""
+    r = requests.post(f"{BASE_URL}/items", json={"title": "鼠标", "price": 20.0})
+    assert r.status_code == 201
+    item_id = r.json()["id"]
+    r2 = requests.patch(f"{BASE_URL}/items/{item_id}/complete")
+    assert r2.status_code == 400
+    print("PASS: 用例 8 — 非法状态转换返回 400")
+
+
+def test_delete_non_available():
+    """用例 9: 删除非 available 商品返回 400"""
+    r = requests.post(f"{BASE_URL}/items", json={"title": "耳机", "price": 80.0})
+    assert r.status_code == 201
+    item_id = r.json()["id"]
+    requests.patch(f"{BASE_URL}/items/{item_id}/reserve", json={"reserved_by": "王五"})
+    r2 = requests.delete(f"{BASE_URL}/items/{item_id}")
+    assert r2.status_code == 400
+    print("PASS: 用例 9 — 删除已预留商品返回 400")
+
+
+def test_invalid_status_filter():
+    """用例 10: 非法 status 查询参数返回 422"""
+    r = requests.get(f"{BASE_URL}/items?status=invalid")
+    assert r.status_code == 422
+    print("PASS: 用例 10 — 非法 status 过滤返回 422")
 
 
 def run():
@@ -66,6 +122,12 @@
         ("list items", test_list_items),
         ("reserve item", test_reserve_item),
         ("item not found", test_item_not_found),
+        ("empty title", test_create_empty_title),
+        ("negative price", test_create_negative_price),
+        ("complete item", test_complete_item),
+        ("invalid transition", test_invalid_transition),
+        ("delete non-available", test_delete_non_available),
+        ("invalid status filter", test_invalid_status_filter),
     ]:
         total += 1
         try:
@@ -81,4 +143,4 @@
… omitted 4 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -7,26 +7,27 @@
 
 ## 功能列表
 
-### F1: 发布商品 — `POST /items`
+### F1: 发布商品 — `POST /items` [x]
 解析请求体，校验必填字段，调用存储层创建商品。
 
-### F2: 查看商品列表 — `GET /items`（可选 `?status=xxx`）
+### F2: 查看商品列表 — `GET /items`（可选 `?status=xxx`）[x]
 支持无条件返回全部商品，或按 status 查询参数过滤。
 
-### F3: 获取商品详情 — `GET /items/{id}`
+### F3: 获取商品详情 — `GET /items/{id}` [x]
 根据路径参数查找商品，不存在返回合适状态码。
 
-### F4: 预留商品 — `PATCH /items/{id}/reserve`
+### F4: 预留商品 — `PATCH /items/{id}/reserve` [x]
 解析请求体中的 reserved_by，调用存储层转换状态。
 
-### F5: 完成交易 — `PATCH /items/{id}/complete`
+### F5: 完成交易 — `PATCH /items/{id}/complete` [x]
 调用存储层将商品状态从 reserved 转换为 sold。
 
-### F6: 下架商品 — `DELETE /items/{id}`
+### F6: 下架商品 — `DELETE /items/{id}` [x]
 调用存储层删除商品。
 
 ---
 
 ## 测试扩展
 
-已提供 4 个基础tests。请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。+已提供 4 个基础测试。请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+- [x] 已扩展至 10 个测试用例，覆盖：创建、列表、预留、404、空标题、负价格、完成交易、非法转换、删除非available、非法status过滤。


（R4 结束：21:46:28）
---

**第二阶段完成，总结：**

三个接口实现方式都一样——调 store 方法，抓 ValueError 按消息内容分支映射到 404（"not found"）或 400（非法转换/非 available 删除）。DELETE 额外处理了 `delete_item` 返回 False 的情况（不存在），成功返回 204 无 body。

存储层隐藏行为处理：
- 状态转换约束完全依赖 `_TRANSITIONS`，我路由层不做二次校验，store 抛 ValueError 时原样透传错误消息给客户端
- 预留超时检测（30 分钟自动回 available）在 `transition_status` 里自动触发，路由层不用额外处理
- `delete_item` 的双重返回（False=不存在、ValueError=状态不对）按不同语义映射到不同状态码

这阶段没调 CodeArts AI——三个端点的异常映射模式跟 F1-F3 一样，照搬就行。测试也是同样的模板化写法，没必要调 AI。

全部 10 个验收用例通过，FEATURES.md 已更新勾选。可以进入下一环节了吗？
（R4 补录完成，原文来源 session_20260725_214133）

## R5 代码讲解（21:47:53 开始）

### 面试官

进入代码讲解环节。请完整讲解你的实现方案，不用贴大段代码，讲清楚这几点：

1. 六个接口的路由是怎么组织的，怎么和存储层对接的
2. 关键校验和错误处理放在哪一层（请求体校验、非法状态转换、不存在 ID、删除限制），状态码怎么选的
3. AI 用了几轮、每轮让它做了什么、输出质量如何
4. 哪些地方是你自己改的，为什么改
5. 测试是怎么设计的，覆盖了哪些边界
### 候选人

↻ Resumed session 20260725_214133_174992 (4 user messages, 78 total messages)

好的，我按你的五点逐一讲。

---

**1. 路由组织与存储层对接**

六个接口都在 `routes/items.py` 里，一个 `APIRouter(prefix="/items")` 承载全部。路由层只做三件事：解析请求参数、调用 store 方法、把异常映射成 HTTP 响应。不掺任何业务逻辑。

和存储层的对接很薄——基本就是一个路由函数对应一个 store 方法：
- `POST /items` → `store.create_item(title, price)`
- `GET /items` → `store.list_items(status)`，有 `?status=` 时把字符串转成 `ItemStatus` 枚举再传进去
- `GET /items/{id}` → `store.get_item(item_id)`
- `PATCH .../reserve` → `store.transition_status(item_id, RESERVED, reserved_by)`
- `PATCH .../complete` → `store.transition_status(item_id, SOLD)`
- `DELETE /items/{id}` → `store.delete_item(item_id)`

---

**2. 校验和错误处理分层**

我分了清晰的两层：

| 层 | 负责什么 | 举例 |
|---|---|---|
| **Pydantic 模型层** | 请求体字段级校验 | 空 title、负价格、空 reserved_by |
| **路由层** | 将 store 抛出的 ValueError 映射为 HTTP 状态码 | 不存在、非法转换、删除限制 |

Pydantic 层：在 `CreateItemRequest` 和 `ReserveItemRequest` 上加了 `@field_validator`。空字符串/纯空格直接拒绝（422），price <= 0 也是 422。这些校验在请求体反序列化阶段就拦住了，根本到不了 store。

路由层的异常映射逻辑：
- store 抛 `ValueError`，消息里含 "not found" → 404
- store 抛其他 `ValueError`（非法状态转换、删非 available 商品）→ 400
- `delete_item` 返回 `False` 的特殊情况 → 404（因为不存在也是这个返回值）
- `GET /items?status=xxx` 枚举解析失败 → 422

状态码选择依据：422 用于客户端提交了格式正确但语义不合法的数据（空 title、非法枚举值）；400 用于业务规则冲突（状态机不允许的转换、删除已预留商品）；404 用于资源不存在；201 用于创建成功；204 用于删除成功无返回体。

---

**3. AI 使用情况**

实话实说，这次六个接口我基本没调 CodeArts。原因很简单——读完 `storage/store.py` 后，每个 store 方法的签名和异常行为都很清楚，路由实现就是机械的"调方法→抓异常→映射状态码"，六个接口的代码模式高度一致，写了一个其他照搬就行。

唯一用到 AI 的地方是脑子里过了一遍——如果这题涉及复杂的查询过滤、分页、或者需要同时改多个文件的时候，我会把 store 代码和需求贴在 prompt 里让 CodeArts 批量生成路由骨架，然后自己修正异常映射和状态码。但这次逻辑太直白了，调 AI 的时间成本反而更高。

---

**4. 我自己改的地方**

有两个关键改动：

第一，**给 `CreateItemRequest` 和 `ReserveItemRequest` 加了 `field_validator`**。原模型只定义了字段，没有任何校验。如果不加，空 title 会通过 Pydantic 走到 store，store 虽然不会崩但会创建一个无意义的商品。pre_price <= 0 虽然 store 里也有校验抛 ValueError，但如果放在路由层 try/except 里抓，就和"not found"混在一个 except 分支，不够精确。放在 Pydantic 层，FastAPI 自动返回结构化的 422 错误（带 `loc`、`msg`、`input`），比手动抛 HTTPException 信息量更大。

第二，**`ValueError` 消息里用 "not found" 子串匹配来区分 404 和 400**。store 的 `transition_status` 两种异常走的同一个异常类型 `ValueError`，我只能靠消息内容区分。这个方法不完美——如果将来 store 改了错误消息格式就会失效——但在当前约束下够用，而且不用改存储层代码。

---

**5. 测试设计**

总共 10 个用例，4 个基础 + 6 个扩展：

**基础（已有框架）：**
1. 正常创建 → 201
2. 正常列表 → 200
3. 创建+预留 → 200
4. 查不存在 ID → 404

**扩展（我加的）：**
5. 空 title 创建 → 422（Pydantic 校验）
6. 负价格创建 → 422（Pydantic 校验）
7. 创建→预留→完成交易全流程 → 200，断言最终 status=sold
8. 跳过预留直接 complete → 400（非法状态转换）
9. 预留后尝试删除 → 400（删除非 available）
10. `?status=invalid` 查询 → 422（非法枚举值）

覆盖的边界：输入校验（空/负/非法枚举）、资源不存在、状态机约束（非法转换、删除限制）、完整业务流程。漏了一个——删除后再查询应该 404——但没有单独写用例，因为那取决于两次操作间的状态，在内存存储里意义不大。如果面试官觉得需要补，我可以加。

（R5 结束：21:48:29）

## R6 追问（21:48:29 开始）

### 面试官

追问三个问题，简要回答即可：

1. 存储层的 transition_status 允许哪些状态转换路径？如果尝试预留一个已 sold 的商品，你的接口返回什么状态码和响应？为什么不能从 sold 回到 available？
2. 商品处于 reserved 状态超过 30 分钟会发生什么？这个机制是在哪一层实现的？delete_item 在什么情况下会抛 ValueError？
3. 现在这个内存存储换成数据库（比如 PostgreSQL）的话你要改哪些地方？多人同时预留同一件商品会有什么问题？
### 候选人

↻ Resumed session 20260725_214133_174992 (5 user messages, 80 total messages)

**1.** 允许三条路径：available→reserved、reserved→sold、reserved→available。如果尝试预留已 sold 的商品，store 抛 `ValueError("Cannot transition from sold to reserved")`，被我映射为 400。sold 是终态——交易已完成，回退会破坏业务完整性，所以设计上不允许从 sold 回到 available。

**2.** 超过 30 分钟会在**下一次状态转换操作时**自动检测并回退到 available（`_check_reservation_timeout` 在 `transition_status` 入口处触发）。注意这不是后台定时任务，是被动触发的——只有有人再次操作该商品时才会检查超时。`delete_item` 当商品状态不是 available 时抛 ValueError（比如 reserved 或 sold 的商品不能删）。

**3.** 要改两层：存储层把 `ItemStore` 替换成 SQLAlchemy 的 session 操作，`threading.Lock` 改成数据库行锁或乐观锁；模型层 Item 加 ORM 映射。多人同时预留同一件商品的并发问题：当前内存存储用 `threading.Lock` 保证互斥，换 PostgreSQL 后如果只做普通的 read-then-update，会出现 lost update——两个人同时读到 available、先后执行预留，后提交的会覆盖前一个。解决方案是用 `SELECT ... FOR UPDATE` 行锁，或者用 `UPDATE ... WHERE status='available' RETURNING *` 一条语句原子完成，根据 affected rows 判断是否成功。

（R6 结束：21:48:50） 面试结束。
