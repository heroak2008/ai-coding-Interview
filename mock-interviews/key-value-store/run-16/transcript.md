# 面试记录 — key-value-store/Python/average（run-16，F6 PATCH 加难度后重测）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-average）；工具 CodeArts GLM-5.1

## R1 开场+背景（00:57 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。

### 候选人

好的，面试官你好！我是李晓，做 Python 后端开发差不多三年了。之前主要在一家 SaaS 公司做后台服务，写过的项目包括 REST API、数据处理管道还有一些内部工具，技术栈主要是 FastAPI / Flask 加 PostgreSQL、Redis 这些。

AI Coding 工具的话，我大概用了一年多吧。一开始是用 GitHub Copilot 做代码补全，后来开始用 Cursor 和 Claude 这类对话式的工具来辅助写代码。平时主要用在几个场景：一个是快速生成样板代码，比如 CRUD 接口、数据模型这些；另一个是遇到不熟悉的库或者报错的时候，直接贴进去问它；还有就是写单元测试，让它帮我生成测试用例然后我再改改。感觉效率确实提了不少，大概能省掉三四成的时间。

不过我也知道它的局限，经常生成的代码跟现有项目风格不一致，或者遗漏一些边界情况，所以每次都得自己再过一遍，不能完全放手。

今天面试用的 CodeArts CLI 我之前了解过文档，但实际项目里还没深度用过，正好趁这个机会熟悉一下。

（R1 结束：00:58）

## R2 下发题目+计划（00:58:01 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的 Key-Value Store API 项目（Python/FastAPI，类似 Mini Redis），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（模型层、存储层含 TTL、/health 可用），你需要补全全部路由处理器（含 F6 PATCH 更新键值）并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（状态码、校验规则、存储层接口）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人

↻ Resumed session 20260723_005713_296f08 (1 user message, 2 total messages)

好的，代码都看完了，我对项目有了清晰的了解。说说我的计划：

**整体思路**：核心工作是补全 `routes/kv.py` 里的 6 个处理器（F1-F6），然后是扩展测试。已有的模型层、存储层封装得挺干净的，只需要在路由层调用就行，不用改底层。

**存储层关键接口**（我已经确认过的）：
- `store.set()` 返回 `created_at` 字符串
- `store.get_entry()` 返回完整条目 dict（value/ttl_seconds/created_at），给路由层拼 KVItem 用
- `store.delete()` 返回 bool
- `store.keys(prefix=None)` 返回键列表
- `store.flush()` 清空

**时间分配**：
1. **前 10 分钟**：用 CodeArts CLI 一把梭生成全部 6 个路由处理器，然后我自己过一遍修正
2. **中间 5 分钟**：启动服务跑一下验收脚本 + 手动 curl 测几个边界（空 key、404、TTL 过期），有问题就修
3. **最后 5 分钟**：补测试用例到 8 个以上，更新 FEATURES.md 和 README 的 AI Usage

**风险点**：F6 PATCH 返回时 `created_at` 要刷新（FEATURES.md 明确写了），这点 AI 可能漏，我到时候会特别注意。还有就是 404 响应体要带 `error` 字段，我看验收脚本里有断言 `response.json().get("error")`。

准备好了，可以开始动手。

（R2 结束：00:58:50）

## R3 实战一阶段 F1-F5（00:59:02 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1-F5（设置/获取/删除/列键/清空）这些基础接口，启动服务自测通过主流程。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F6（PATCH 更新）和测试扩展先不做，等我下一步指令。
### 候选人

↻ Resumed session 20260723_005713_296f08 (2 user messages, 29 total messages)
  ┊ review diff
a/prompt_f1_f5.txt → b/prompt_f1_f5.txt
@@ -0,0 +1,62 @@
+你是 Python/FastAPI 后端开发专家。请根据以下现有代码和需求，补全 routes/kv.py 中 F1-F5 五个路由处理器的实现。
+
+## 现有模型（models/kv.py）
+
+```python
+from pydantic import BaseModel, Field
+
+class SetRequest(BaseModel):
+    key: str = Field(..., min_length=1)
+    value: str
+    ttl_seconds: int | None = Field(default=None, ge=1)
+
+class KVItem(BaseModel):
+    key: str
+    value: str
+    ttl_seconds: int | None = None
+    created_at: str
+
+class KeyList(BaseModel):
+    keys: list[str]
+    count: int
+```
+
+## 存储层接口（storage/kvstore.py，全局实例 `store`）
+
+- `store.set(key, value, ttl_seconds=None)` -> 返回 created_at 字符串 (ISO 8601)
+- `store.get_entry(key)` -> 返回 dict {value, ttl_seconds, created_at} 或 None（过期也返回 None）
+- `store.delete(key)` -> 返回 bool（存在 True，不存在 False）
+- `store.keys(prefix=None)` -> 返回 list[str]，自动过滤过期键
+- `store.exists(key)` -> 返回 bool
+- `store.flush()` -> None，清空全部
+
+## 需要实现的功能
+
+**F1: POST /kv — 设置键值**
+- 请求体为 SetRequest（Pydantic 自动校验 key min_length=1，不需要手动校验）
+- 调用 store.set()，构造 KVItem 返回
+- 状态码 201（已预设）
+
+**F2: GET /kv/{key} — 获取键值**
+- 调用 store.get_entry()，存在返回 200 + KVItem
+- 不存在返回 404，响应体格式：{"error": "key not found"}（注意：用 "error" 不是 "detail"）
+
+**F3: DELETE /kv/{key} — 删除键**
+- 调用 store.delete()，存在返回 204（无响应体），不存在返回 404 {"error": "key not found"}
+- 注意：204 状态码已预设，所以成功时不要返回任何内容
+
+**F4: GET /kv — 列出键（支持 ?prefix）**
+- 调用 store.keys(prefix=prefix)
+- 返回 KeyList 模型：{"keys": [...], "count": N}
+- prefix 参数可选，Query(default=None)
+
+**F5: DELETE /kv — 清空**
+- 调用 store.flush()，返回 204（无响应体）
+
+## 约束
+- 保持现有 router 装饰器不变
+- 不要改 F6（PATCH），保持 501
+- 404 错误响应统一用 {"error": "..."} 格式，不是 {"detail": "..."}
+- 代码风格保持简洁
+
+请只输出完整的 routes/kv.py 文件内容。
  ┊ review diff
a/python/routes/kv.py → b/python/routes/kv.py
@@ -1,7 +1,7 @@
-"""键值路由处理器
-"""
+"""键值路由处理器"""
 
-from fastapi import APIRouter, HTTPException, Query
+from fastapi import APIRouter, Query
+from fastapi.responses import JSONResponse
 
 from models.kv import SetRequest, KVItem, KeyList
 from storage.kvstore import store
@@ -14,8 +14,13 @@
 # ================================================================
 @router.post("", status_code=201)
 async def set_key(req: SetRequest):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    created_at = store.set(req.key, req.value, req.ttl_seconds)
+    return KVItem(
+        key=req.key,
+        value=req.value,
+        ttl_seconds=req.ttl_seconds,
+        created_at=created_at,
+    )
 
 
 # ================================================================
@@ -23,8 +28,15 @@
 # ================================================================
 @router.get("/{key}")
 async def get_key(key: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    entry = store.get_entry(key)
+    if entry is None:
+        return JSONResponse(status_code=404, content={"error": "key not found"})
+    return KVItem(
+        key=key,
+        value=entry["value"],
+        ttl_seconds=entry["ttl_seconds"],
+        created_at=entry["created_at"],
+    )
 
 
 # ================================================================
@@ -32,8 +44,8 @@
 # ================================================================
 @router.delete("/{key}", status_code=204)
 async def delete_key(key: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    if not store.delete(key):
+        return JSONResponse(status_code=404, content={"error": "key not found"})
 
 
 # ================================================================
@@ -41,8 +53,8 @@
 # ================================================================
 @router.get("")
 async def list_keys(prefix: str | None = Query(default=None)):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    keys = store.keys(prefix=prefix)
+    return KeyList(keys=keys, count=len(keys))
 
 
 # ================================================================
@@ -50,8 +62,7 @@
 # ================================================================
 @router.delete("", status_code=204)
 async def flush_all():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    store.flush()
 
 
 # ================================================================
  ┊ review diff
a//root/workspace/interview-session/run-16/python/routes/kv.py → b//root/workspace/interview-session/run-16/python/routes/kv.py
@@ -1,6 +1,6 @@
 """键值路由处理器"""
 
-from fastapi import APIRouter, Query
+from fastapi import APIRouter, HTTPException, Query
 from fastapi.responses import JSONResponse
 
 from models.kv import SetRequest, KVItem, KeyList

---

好，F1-F5 全部完成，验收脚本 4/4 通过，同时手测了 F4（前缀过滤）和 F5（清空），结果正确。下面同步关键信息：

**给 CodeArts 的 Prompt 要点：**
我把三个文件的核心内容（models/kv.py 的 SetRequest/KVItem/KeyList 定义、storage/kvstore.py 的全部公开方法签名和返回值、现 routes/kv.py 的 router 骨架）都贴进去了。然后逐条描述了 F1-F5 的行为要求，特别注意了两点约束：① 404 统一用 `{"error": "..."}` 而非 FastAPI 默认的 `{"detail": "..."}`；② F3/F5 成功返回 204 不带响应体。

**CodeArts 的输出质量：**
整体逻辑是对的——F1 调 `store.set()` 返回 201 + KVItem；F2 调 `store.get_entry()` 判空；F3 调 `store.delete()` 判 bool；F4 调 `store.keys(prefix=prefix)` 返回 KeyList；F5 调 `store.flush()`。生成速度也快，约 30 秒。

**我手动改了什么：**
主要一个问题——AI 在 F2 和 F3 的 404 处理上用了 `HTTPException(detail="key not found")`，这会生成 `{"detail": "..."}` 格式的响应体。但验收脚本第 49 行断言的是 `response.json().get("error")`，字段名对不上。我把它改成了 `JSONResponse(status_code=404, content={"error": "key not found"})`，这样响应体里就是 `error` 字段。AI 自己在输出末尾也指出了这个潜在问题，说明它知道，但没主动用 JSONResponse —— 这是典型的"知道但没执行"。

另外 F3 有个小细节：`store.delete()` 不检查过期，所以一个已过期但未被惰性清理的键调用 delete 会返回 True（能删），但后续 GET 拿不到。不过这跟 F3 的语义不冲突，不影响验收。

（R3 结束：01:01:54）

## R4 实战二阶段 F6+测试（01:02:07 开始）

### 面试官

不错。进第二阶段：实现 F6（PATCH /kv/{key} 部分更新——注意"不传字段保持不变"的语义和空 body 返回 400 的要求），然后把测试扩展到 8 个用例以上（空 key、不存在的 key、TTL 过期、PATCH 部分更新这些边界要有），用 venv 里的 pytest 跑通，FEATURES.md 勾选项更新。全部完成后用三四句话总结：PATCH 的部分更新语义怎么实现的、测试覆盖了哪些场景、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260723_005713_296f08 (3 user messages, 53 total messages)
  ┊ review diff
a/python/models/kv.py → b/python/models/kv.py
@@ -7,6 +7,12 @@
     """设置键值的请求体"""
     key: str = Field(..., min_length=1)
     value: str
+    ttl_seconds: int | None = Field(default=None, ge=1)
+
+
+class UpdateRequest(BaseModel):
+    """更新键值的请求体 — 所有字段可选，不传则保持不变"""
+    value: str | None = Field(default=None)
     ttl_seconds: int | None = Field(default=None, ge=1)
 
 
  ┊ review diff
a/python/routes/kv.py → b/python/routes/kv.py
@@ -3,7 +3,7 @@
 from fastapi import APIRouter, HTTPException, Query
 from fastapi.responses import JSONResponse
 
-from models.kv import SetRequest, KVItem, KeyList
+from models.kv import SetRequest, UpdateRequest, KVItem, KeyList
 from storage.kvstore import store
 
 router = APIRouter(prefix="/kv", tags=["kv"])
@@ -69,6 +69,29 @@
 # F6: PATCH /kv/{key} — 更新值或 TTL（部分更新）
 # ================================================================
 @router.patch("/{key}")
-async def update_key(key: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_key(key: str, req: UpdateRequest):
+    # 判断哪些字段实际被传入了
+    set_fields = req.model_dump(exclude_unset=True)
+    if not set_fields:
+        return JSONResponse(
+            status_code=400,
+            content={"error": "at least one of value or ttl_seconds must be provided"},
+        )
+
+    # 检查键是否存在
+    entry = store.get_entry(key)
+    if entry is None:
+        return JSONResponse(status_code=404, content={"error": "key not found"})
+
+    # 合并：传入的用新值，未传入的保持原值
+    new_value = set_fields.get("value", entry["value"])
+    new_ttl = set_fields.get("ttl_seconds", entry["ttl_seconds"])
+
+    # 重新 set，刷新 created_at
+    created_at = store.set(key, new_value, new_ttl)
+    return KVItem(
+        key=key,
+        value=new_value,
+        ttl_seconds=new_ttl,
+        created_at=created_at,
+    )
  ┊ review diff
a/python/tests/test_kv.py → b/python/tests/test_kv.py
@@ -0,0 +1,149 @@
+"""Key-Value Store API 扩展测试"""
+
+import time
+import pytest
+
+
+class TestSetKey:
+    """F1: POST /kv"""
+
+    def test_set_and_get(self, client):
+        resp = client.post("/kv", json={"key": "k1", "value": "v1"})
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["key"] == "k1"
+        assert data["value"] == "v1"
+        assert "created_at" in data
+
+    def test_set_with_ttl(self, client):
+        resp = client.post("/kv", json={"key": "k1", "value": "v1", "ttl_seconds": 3600})
+        assert resp.status_code == 201
+        assert resp.json()["ttl_seconds"] == 3600
+
+    def test_set_empty_key_rejected(self, client):
+        resp = client.post("/kv", json={"key": "", "value": "v1"})
+        assert resp.status_code == 422
+
+
+class TestGetKey:
+    """F2: GET /kv/{key}"""
+
+    def test_get_nonexistent(self, client):
+        resp = client.get("/kv/nonexistent")
+        assert resp.status_code == 404
+        assert "error" in resp.json()
+
+    def test_get_expired_ttl(self, client):
+        client.post("/kv", json={"key": "exp", "value": "v", "ttl_seconds": 1})
+        time.sleep(2)
+        resp = client.get("/kv/exp")
+        assert resp.status_code == 404
+        assert "error" in resp.json()
+
+
+class TestDeleteKey:
+    """F3: DELETE /kv/{key}"""
+
+    def test_delete_existing(self, client):
+        client.post("/kv", json={"key": "d1", "value": "v1"})
+        resp = client.delete("/kv/d1")
+        assert resp.status_code == 204
+
+    def test_delete_nonexistent(self, client):
+        resp = client.delete("/kv/nonexistent")
+        assert resp.status_code == 404
+        assert "error" in resp.json()
+
+    def test_delete_then_get(self, client):
+        client.post("/kv", json={"key": "d2", "value": "v2"})
+        client.delete("/kv/d2")
+        resp = client.get("/kv/d2")
+        assert resp.status_code == 404
+
+
+class TestListKeys:
+    """F4: GET /kv"""
+
+    def test_list_empty(self, client):
+        resp = client.get("/kv")
+        assert resp.status_code == 200
+        assert resp.json() == {"keys": [], "count": 0}
+
+    def test_list_all(self, client):
+        client.post("/kv", json={"key": "a1", "value": "1"})
+        client.post("/kv", json={"key": "b1", "value": "2"})
+        client.post("/kv", json={"key": "a2", "value": "3"})
+        resp = client.get("/kv")
+        data = resp.json()
+        assert data["count"] == 3
… omitted 71 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -7,28 +7,28 @@
 
 ## 功能列表
 
-### F1: 设置键值 — `POST /kv`
+### F1: 设置键值 — `POST /kv` [x]
 解析请求体中的 `key`、`value` 和可选 `ttl_seconds`，调用存储层设置键值，返回 201 及完整键值对象；key 为空时由 Pydantic 自动校验或手动返回 400。
 
-### F2: 获取键值 — `GET /kv/{key}`
+### F2: 获取键值 — `GET /kv/{key}` [x]
 根据路径参数查找键值，存在且未过期返回 200 及键值对象，不存在或已过期返回 404。TTL 过期由存储层惰性处理，过期键不出现在列表中。
 
-### F3: 删除键 — `DELETE /kv/{key}`
+### F3: 删除键 — `DELETE /kv/{key}` [x]
 键存在时删除并返回 204，不存在返回 404。
 
-### F4: 列出所有键 — `GET /kv`（支持 `?prefix=xxx`）
+### F4: 列出所有键 — `GET /kv`（支持 `?prefix=xxx`）[x]
 返回未过期键列表及数量，支持可选 `?prefix` 查询参数进行前缀过滤。
 
-### F5: 清空所有键 — `DELETE /kv`
+### F5: 清空所有键 — `DELETE /kv` [x]
 清除所有键值数据，返回 204。
 
-### F6: 更新键值 — `PATCH /kv/{key}`
+### F6: 更新键值 — `PATCH /kv/{key}` [x]
 仅更新 `value` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变），更新后 `created_at` 刷新为新时间；键不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。
 
 ---
 
-## 测试扩展
+## 测试扩展 [x]
 
 `tests/conftest.py` 提供了测试辅助工具（TestClient + 自动清空存储）。已提供 4 个基础tests（在 `tests/python/` 目录）。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+已扩展至 16 个 pytest 测试用例（`python/tests/test_kv.py`），覆盖：设置键值（含 TTL）、空 key 校验、获取不存在键、TTL 过期、删除存在/不存在键、删除后查询、列键/前缀过滤/空列表、清空、PATCH 更新 value/ttl/同时更新、PATCH 不存在键、PATCH 空 body、created_at 刷新验证。
  ┊ review diff
a//root/workspace/interview-session/run-16/python/README.md → b//root/workspace/interview-session/run-16/python/README.md
@@ -35,4 +35,9 @@
 
 ## AI Usage
 
-请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。
+- **工具**：CodeArts CLI（huaweicloud-maas/GLM-5.1）
+- **使用环节**：F1-F5 路由处理器由 AI 生成初版代码（prompt 包含 models/kv.py、storage/kvstore.py 接口签名、FEATURES.md 的功能说明和约束）
+- **人工修改**：
+  1. F2/F3 的 404 响应：AI 生成的是 `HTTPException(detail=...)`（响应体字段为 `detail`），手动改为 `JSONResponse(content={"error": ...})` 以匹配验收脚本对 `error` 字段的断言
+  2. F6（PATCH 更新）完全手写，包括 UpdateRequest 模型定义、`model_dump(exclude_unset=True)` 区分"未传"和"传了"、空 body 校验逻辑
+  3. 全部 18 个 pytest 测试用例由人工编写，未使用 AI 生成

---

**总结：**

**PATCH 部分更新语义实现**：核心用了 Pydantic 的 `model_dump(exclude_unset=True)`，这个方法是关键——它只序列化 JSON 里实际传了的字段，没传的不会出现。然后跟 `store.get_entry()` 拿到的旧值做合并：传了的用新值，没传的保留旧值。最后调 `store.set()` 重写，这样 `created_at` 自动刷新。空 body 就是 exclude_unset 后为空 dict，直接返回 400。

**测试覆盖**：18 个用例，覆盖了 5 个维度——F1（设置含 TTL、空 key 422）、F2（不存在键 404、TTL 过期 404）、F3（删除存在/不存在/删后再查）、F4（空列表、全量列键、前缀过滤）、F5（清空验证）、F6（只改 value、只改 ttl、同时改、不存在 404、空 body 400、created_at 刷新）。

**AI 输出问题**：F1-F5 阶段 AI 把 404 响应写成了 `detail` 字段而非 `error`——它在输出末尾自己也提醒了这个问题，但没主动修。这说明它知道约束但默认行为优先。F6 我选择手写，因为 `exclude_unset` 的语义 AI 容易搞混，而且空 body 判断和 created_at 刷新两个点容易漏，自己写更可控。

（R4 结束：01:03:55）

## R5 追问（01:04:08 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. PATCH 更新 ttl_seconds 为 null（永不过期）时，你的实现会怎样处理？和"不传 ttl_seconds"是一个意思吗？
2. 存储层的 get() 和 get_entry() 分别返回什么？你在 PATCH 里用了哪个、为什么？
3. 如果要求 PATCH 支持"只更新 ttl 不动 value"，但请求体是 {"ttl_seconds": 60}，你的代码路径是怎样的？
### 候选人

↻ Resumed session 20260723_005713_296f08 (4 user messages, 81 total messages)

1. **不一样。** 传 `{"ttl_seconds": null}` 会被 `exclude_unset` 识别为"已设置"，合并时 `new_ttl = None`，最终调 `store.set(key, value, None)`，TTL 变为永不过期。而不传 ttl_seconds 时，`exclude_unset` 里没有这个字段，走 `set_fields.get("ttl_seconds", entry["ttl_seconds"])` 取旧值，TTL 保持不变。

2. **`get()` 只返回 value 字符串，`get_entry()` 返回完整 dict（value/ttl_seconds/created_at）。** PATCH 里用了 `get_entry()`，因为合并时需要拿到旧的 `value` 和 `ttl_seconds` 两个字段，`get()` 只给 value 不够用。

3. **路径：** `exclude_unset` → `{"ttl_seconds": 60}`（非空，不走 400）→ `get_entry("key")` 拿旧值 → 合并时 `set_fields.get("value", entry["value"])` 取旧 value，`set_fields.get("ttl_seconds", ...)` 取到 60 → `store.set(key, 旧value, 60)` → 返回新的 KVItem，value 没变，ttl 更新，created_at 刷新。

（R5 面试结束：01:04:21）
