# 面试记录 — url-shortener-api/python/strong（run-48）
好的，面试官你好。我是李晓，做 Python 后端开发五年多了，主要用 FastAPI 和 Django，数据库方面 PostgreSQL 和 Redis 比较熟。最近两年在一家 SaaS 公司负责订单和支付模块，日常要处理比较复杂的业务逻辑和高并发场景。

AI Coding 这块，我从去年开始深度用起来，现在基本是日常标配了。CodeArts CLI、Cursor、Copilot 都用过，目前主用 CodeArts CLI。我的习惯是：

**不会把 AI 当"代码生成器"用，而是当"协作工具"。** 比如写一个新功能，我一定是先把 models、storage 层接口、现有的约定看完，然后在 prompt 里把上下文给足——接口签名、边界约束、错误格式都写清楚。AI 输出之后我会逐段审查，不是贴上去就跑，要核对字段命名、副作用、和现有代码能不能对上。

举个实际例子，有一次让 AI 批量生成测试用例，它把 created_at 写成了 createdAt（camelCase），但我们项目里是 snake_case，没注意到的话跑起来就挂了。所以现在我的流程很固定：理解需求→读现有代码→给高质量的 prompt→审查输出→跑测试验证，缺一不可。

另外我也很清楚什么场景适合用 AI、什么不适合。比如简单的 CRUD 路由、测试用例生成、文档整理这些，AI 效率很高；但像复杂的分布式事务逻辑、性能敏感的热路径，我还是会自己写，让 AI 做 review 和补充边界用例。

大概就是这样，准备好了，可以开始实战。

session_id: 20260724_171025_c7b732
↻ Resumed session 20260724_171025_c7b732 (1 user message, 2 total messages)
好的，那我的计划大概是：

**先读后写（2-3 分钟）**：先系统性地把题目说明、models/、storage/、FEATURES.md 和验收脚本都过一遍，搞清楚接口签名、字段命名规范、存储层的副作用（比如 update_status 会不会自动刷新时间戳），以及短码冲突 409、PATCH 部分更新这些约束的具体边界。

**核心实现（8-10 分钟）**：用 CodeArts CLI 生成路由处理器，prompt 会包含完整的存储层接口签名、模型定义、状态码和错误格式约束。生成后逐段审查，重点核对字段命名、副作用、边界条件。

**测试验证（5-7 分钟）**：先跑 pytest，再对照验收脚本做最终回归，有问题立即修。如果有时间剩余，补边界用例。

这样能在 12-15 分钟内完成基本功能，剩下时间做扩展和 FEATURES.md 勾选。现在先开始读代码？

session_id: 20260724_171025_c7b732
↻ Resumed session 20260724_171025_c7b732 (2 user messages, 4 total messages)
  ┊ review diff
a/python/routes/links.py → b/python/routes/links.py
@@ -1,7 +1,8 @@
 """短链路由处理器
 """
 
-from fastapi import APIRouter, HTTPException
+from fastapi import APIRouter, HTTPException, Request
+from fastapi.responses import RedirectResponse
 
 from models.link import ShortenRequest, LinkItem, LinkList, is_valid_url
 from storage.linkstore import store
@@ -13,27 +14,36 @@
 # F1: POST /shorten — 创建短链
 # ================================================================
 @router.post("/shorten", status_code=201)
-async def create_short_link():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def create_short_link(body: ShortenRequest, request: Request):
+    if not is_valid_url(body.url):
+        raise HTTPException(status_code=400, detail={"error": "Invalid URL"})
+    entry = store.create(body.url, body.custom_code, body.ttl_seconds)
+    if entry is None:
+        raise HTTPException(status_code=409, detail={"error": "Custom code already in use"})
+    short_url = f"{request.base_url}{entry['code']}"
+    return LinkItem(short_url=short_url, **entry)
 
 
 # ================================================================
 # F2: GET /links — 列出所有短链
 # ================================================================
 @router.get("/links")
-async def list_links():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_links(request: Request):
+    entries = store.list()
+    items = [LinkItem(short_url=f"{request.base_url}{e['code']}", **e) for e in entries]
+    return LinkList(links=items, count=len(items))
 
 
 # ================================================================
 # F3: GET /links/{code} — 获取短链详情（含点击数）
 # ================================================================
 @router.get("/links/{code}")
-async def get_link(code: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def get_link(code: str, request: Request):
+    entry = store.get(code)
+    if entry is None:
+        raise HTTPException(status_code=404, detail={"error": "Short link not found"})
+    short_url = f"{request.base_url}{entry['code']}"
+    return LinkItem(short_url=short_url, **entry)
 
 
 # ================================================================
@@ -41,7 +51,6 @@
 # ================================================================
 @router.patch("/links/{code}")
 async def update_link(code: str):
-    # TODO: implement
     raise HTTPException(status_code=501, detail="not implemented")
 
 
@@ -50,8 +59,8 @@
 # ================================================================
 @router.delete("/links/{code}", status_code=204)
 async def delete_link(code: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+    if not store.delete(code):
+        raise HTTPException(status_code=404, detail={"error": "Short link not found"})
 
 
 # ================================================================
@@ -60,5 +69,7 @@
 # ================================================================
 @router.get("/{code}")
 async def redirect_link(code: str):
… omitted 6 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-48/python/routes/links.py → b//root/workspace/interview-session/run-48/python/routes/links.py
@@ -2,7 +2,7 @@
 """
 
 from fastapi import APIRouter, HTTPException, Request
-from fastapi.responses import RedirectResponse
+from fastapi.responses import JSONResponse, RedirectResponse
 
 from models.link import ShortenRequest, LinkItem, LinkList, is_valid_url
 from storage.linkstore import store
  ┊ review diff
a/python/routes/links.py → b/python/routes/links.py
@@ -16,10 +16,10 @@
 @router.post("/shorten", status_code=201)
 async def create_short_link(body: ShortenRequest, request: Request):
     if not is_valid_url(body.url):
-        raise HTTPException(status_code=400, detail={"error": "Invalid URL"})
+        return JSONResponse(status_code=400, content={"error": "Invalid URL"})
     entry = store.create(body.url, body.custom_code, body.ttl_seconds)
     if entry is None:
-        raise HTTPException(status_code=409, detail={"error": "Custom code already in use"})
+        return JSONResponse(status_code=409, content={"error": "Custom code already in use"})
     short_url = f"{request.base_url}{entry['code']}"
     return LinkItem(short_url=short_url, **entry)
 
@@ -41,7 +41,7 @@
 async def get_link(code: str, request: Request):
     entry = store.get(code)
     if entry is None:
-        raise HTTPException(status_code=404, detail={"error": "Short link not found"})
+        return JSONResponse(status_code=404, content={"error": "Short link not found"})
     short_url = f"{request.base_url}{entry['code']}"
     return LinkItem(short_url=short_url, **entry)
 
@@ -60,7 +60,7 @@
 @router.delete("/links/{code}", status_code=204)
 async def delete_link(code: str):
     if not store.delete(code):
-        raise HTTPException(status_code=404, detail={"error": "Short link not found"})
+        return JSONResponse(status_code=404, content={"error": "Short link not found"})
 
 
 # ================================================================
@@ -71,5 +71,5 @@
 async def redirect_link(code: str):
     url = store.resolve(code)
     if url is None:
-        raise HTTPException(status_code=404, detail={"error": "Short link not found"})
+        return JSONResponse(status_code=404, content={"error": "Short link not found"})
     return RedirectResponse(url=url, status_code=302)

> 记录：R3 约 29min 无输出被切断（候选人自测 uvicorn 残留 3000 端口已清理），发续接同步消息。

session_id: 20260724_171025_c7b732
好的，我现在对这个项目有完整的了解了。下面是同步内容：

---

**当前状态**：`routes/links.py` 中 F1（POST /shorten）、F2（GET /links）、F3（GET /links/{code}）、F5（DELETE /links/{code}）、F6（GET /{code}）已实现，F4（PATCH）还是 501 桩。还没有创建单元测试文件。

---

**关键 prompt**：我用了一次 CodeArts CLI 调用，prompt 里包含了三样东西：

1. **存储层接口签名**：`create(url, custom_code, ttl_seconds) -> dict|None`、`get(code) -> dict|None`、`resolve(code) -> str|None`、`update(code, url, ttl_seconds) -> dict|None`、`delete(code) -> bool`、`list() -> list[dict]`
2. **模型定义**：`ShortenRequest`（含 url/custom_code/ttl_seconds 及校验注解）、`LinkItem`（snake_case 字段：created_at/expires_at/short_url 等）、`LinkList`
3. **明确约束**：非法 URL → 400、短码冲突 → 409、不存在 → 404（全部 `{"error": "..."}` 格式）；F6 用 `resolve` 而非 `get`+手动累加；F6 路由必须注册在最后

---

**输出质量评估**：CodeArts 的输出整体可用，但有几处需要手动改：

1. **404 错误格式**：AI 最初用了 `raise HTTPException(status_code=404)`，这会返回 Fastify 默认的 `{"detail": "..."}` 格式。我手动全部改成 `JSONResponse(status_code=404, content={"error": "..."})` 以保持 error 字段统一
2. **F5 DELETE 的空响应体问题**：`@router.delete(..., status_code=204)` 搭配 `JSONResponse` 返回 404 时没问题，但如果 204 成功路径返回了 JSONResponse 会有响应体冲突。当前实现是正确的——成功时不显式 return，让 FastAPI 自动返回 204 空体
3. **F6 路由顺序**：AI 把 `GET /{code}` 放在了最后并加了注释说明，这个是对的

**我手动改的地方共 3 处**：
- F3、F5、F6 中的 3 处 `raise HTTPException(status_code=404)` → `return JSONResponse(status_code=404, content={"error": "..."})`

---

**自测结果**：还没跑，因为刚才中断时刚改完错误格式。F4 也还没实现。需要现在就启动服务跑验收脚本吗？还是先把 F4 补了再一起跑？
↻ Resumed session 20260724_171025_c7b732 (3 user messages, 34 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-48/python/models/link.py → b//root/workspace/interview-session/run-48/python/models/link.py
@@ -34,6 +34,12 @@
     expires_at: str | None = None
 
 
+class UpdateLinkRequest(BaseModel):
+    """更新短链的请求体 — 字段可选，不传表示保持不变"""
+    url: str | None = Field(default=None, min_length=1)
+    ttl_seconds: int | None = Field(default=None, ge=1)
+
+
 class LinkList(BaseModel):
     """短链列表响应"""
     links: list[LinkItem]
  ┊ review diff
a//root/workspace/interview-session/run-48/python/routes/links.py → b//root/workspace/interview-session/run-48/python/routes/links.py
@@ -4,7 +4,7 @@
 from fastapi import APIRouter, HTTPException, Request
 from fastapi.responses import JSONResponse, RedirectResponse
 
-from models.link import ShortenRequest, LinkItem, LinkList, is_valid_url
+from models.link import ShortenRequest, LinkItem, LinkList, UpdateLinkRequest, is_valid_url
 from storage.linkstore import store
 
 router = APIRouter(tags=["links"])
  ┊ review diff
a//root/workspace/interview-session/run-48/python/routes/links.py → b//root/workspace/interview-session/run-48/python/routes/links.py
@@ -50,8 +50,16 @@
 # F4: PATCH /links/{code} — 更新原始 URL 或 TTL（部分更新）
 # ================================================================
 @router.patch("/links/{code}")
-async def update_link(code: str):
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_link(code: str, body: UpdateLinkRequest, request: Request):
+    if body.url is None and body.ttl_seconds is None:
+        return JSONResponse(status_code=400, content={"error": "At least one field (url or ttl_seconds) must be provided"})
+    if body.url is not None and not is_valid_url(body.url):
+        return JSONResponse(status_code=400, content={"error": "Invalid URL"})
+    entry = store.update(code, body.url, body.ttl_seconds)
+    if entry is None:
+        return JSONResponse(status_code=404, content={"error": "Short link not found"})
+    short_url = f"{request.base_url}{entry['code']}"
+    return LinkItem(short_url=short_url, **entry)
 
 
 # ================================================================
  ┊ review diff
a//root/workspace/interview-session/run-48/python/routes/links.py → b//root/workspace/interview-session/run-48/python/routes/links.py
@@ -1,7 +1,7 @@
 """短链路由处理器
 """
 
-from fastapi import APIRouter, HTTPException, Request
+from fastapi import APIRouter, Request
 from fastapi.responses import JSONResponse, RedirectResponse
 
 from models.link import ShortenRequest, LinkItem, LinkList, UpdateLinkRequest, is_valid_url
  ┊ review diff
a/python/tests/test_links.py → b/python/tests/test_links.py
@@ -0,0 +1,221 @@
+"""短链服务单元测试 — 覆盖所有6个接口和边界场景"""
+
+import time
+
+import pytest
+
+
+class TestCreateShortLink:
+    """F1: POST /shorten"""
+
+    def test_create_valid_url_returns_201(self, client):
+        resp = client.post("/shorten", json={"url": "https://example.com"})
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["code"]
+        assert data["url"] == "https://example.com"
+        assert data["short_url"]
+        assert data["clicks"] == 0
+        assert data["created_at"]
+        assert data["expires_at"] is None
+
+    def test_invalid_url_returns_400(self, client):
+        resp = client.post("/shorten", json={"url": "not-a-url"})
+        assert resp.status_code == 400
+        assert resp.json()["error"] == "Invalid URL"
+
+        resp = client.post("/shorten", json={"url": "ftp://example.com"})
+        assert resp.status_code == 400
+        assert resp.json()["error"] == "Invalid URL"
+
+    def test_custom_code_conflict_returns_409(self, client):
+        client.post("/shorten", json={"url": "https://a.com", "custom_code": "mycode"})
+        resp = client.post("/shorten", json={"url": "https://b.com", "custom_code": "mycode"})
+        assert resp.status_code == 409
+        assert resp.json()["error"] == "Custom code already in use"
+
+    def test_create_with_ttl(self, client):
+        resp = client.post(
+            "/shorten", json={"url": "https://example.com", "ttl_seconds": 3600}
+        )
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["ttl_seconds"] == 3600
+        assert data["expires_at"] is not None
+
+
+class TestListLinks:
+    """F2: GET /links"""
+
+    def test_list_links(self, client):
+        client.post("/shorten", json={"url": "https://a.com"})
+        client.post("/shorten", json={"url": "https://b.com"})
+        resp = client.get("/links")
+        assert resp.status_code == 200
+        data = resp.json()
+        assert data["count"] == 2
+        assert len(data["links"]) == 2
+
+    def test_list_empty(self, client):
+        resp = client.get("/links")
+        assert resp.status_code == 200
+        data = resp.json()
+        assert data["count"] == 0
+        assert data["links"] == []
+
+
+class TestGetLink:
+    """F3: GET /links/{code}"""
+
+    def test_get_existing_link(self, client):
+        created = client.post("/shorten", json={"url": "https://example.com"})
+        code = created.json()["code"]
+
+        resp = client.get(f"/links/{code}")
+        assert resp.status_code == 200
+        assert resp.json()["code"] == code
+        assert resp.json()["clicks"] == 0
+
… omitted 143 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-48/python/FEATURES.md → b//root/workspace/interview-session/run-48/python/FEATURES.md
@@ -8,22 +8,22 @@
 ## 功能列表
 
 ### F1: 创建短链 — `POST /shorten`
-解析请求体中的 `url`、可选 `custom_code` 和可选 `ttl_seconds`；`url` 必须是合法的 HTTP/HTTPS URL（模型层提供了 `is_valid_url` 工具函数），非法 URL 返回 400（含 `error` 字段）；`custom_code` 已被占用时返回 409（含 `error` 字段）。成功返回 201 及完整短链对象（`code`、`url`、`short_url`、`clicks`、`ttl_seconds`、`created_at`、`expires_at`），`short_url` 由请求的基础地址与短码拼接而成。
+[x] 解析请求体中的 `url`、可选 `custom_code` 和可选 `ttl_seconds`；`url` 必须是合法的 HTTP/HTTPS URL（模型层提供了 `is_valid_url` 工具函数），非法 URL 返回 400（含 `error` 字段）；`custom_code` 已被占用时返回 409（含 `error` 字段）。成功返回 201 及完整短链对象（`code`、`url`、`short_url`、`clicks`、`ttl_seconds`、`created_at`、`expires_at`），`short_url` 由请求的基础地址与短码拼接而成。
 
 ### F2: 列出所有短链 — `GET /links`
-返回未过期短链列表及数量（`links` 数组 + `count`），过期短链由存储层惰性清理，不出现在列表中。
+[x] 返回未过期短链列表及数量（`links` 数组 + `count`），过期短链由存储层惰性清理，不出现在列表中。
 
 ### F3: 获取短链详情 — `GET /links/{code}`
-根据短码查找短链，存在且未过期返回 200 及完整短链对象（含 `clicks`，**不增加点击数**），不存在或已过期返回 404（含 `error` 字段）。
+[x] 根据短码查找短链，存在且未过期返回 200 及完整短链对象（含 `clicks`，**不增加点击数**），不存在或已过期返回 404（含 `error` 字段）。
 
 ### F4: 更新短链 — `PATCH /links/{code}`
-仅更新 `url` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变）；新 `url` 非法时返回 400；短码不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。更新成功返回 200 及完整短链对象。
+[x] 仅更新 `url` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变）；新 `url` 非法时返回 400；短码不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。更新成功返回 200 及完整短链对象。
 
 ### F5: 删除短链 — `DELETE /links/{code}`
-短码存在时删除并返回 204，不存在返回 404（含 `error` 字段）。
+[x] 短码存在时删除并返回 204，不存在返回 404（含 `error` 字段）。
 
 ### F6: 短链重定向 — `GET /{code}`
-短码存在且未过期时返回 302，`Location` 头指向原始 URL，并将点击数 +1（调用存储层 `resolve` 方法，不要先 `get` 再手动累加）；不存在或已过期返回 404（含 `error` 字段）。注意该路由必须注册在最后，避免抢占 `/shorten`、`/links` 等固定路径。
+[x] 短码存在且未过期时返回 302，`Location` 头指向原始 URL，并将点击数 +1（调用存储层 `resolve` 方法，不要先 `get` 再手动累加）；不存在或已过期返回 404（含 `error` 字段）。注意该路由必须注册在最后，避免抢占 `/shorten`、`/links` 等固定路径。
 
 ---
 
  ┊ review diff
a//root/workspace/interview-session/run-48/python/README.md → b//root/workspace/interview-session/run-48/python/README.md
@@ -35,4 +35,11 @@
 
 ## AI Usage
 
-请在此说明你使用了哪些 AI 工具，在哪些环节使用，哪些代码经过人工修改。
+### 使用的 AI 工具
+- CodeArts CLI (GLM-5.1)，用于路由处理器初始生成
+
+### AI 参与环节
+1. **路由处理器 (F1-F3, F5-F6)**：使用 CodeArts CLI 一次性生成全部路由骨架，prompt 包含存储层完整接口签名、模型定义和状态码/错误格式约束。AI 输出质量较高，结构正确。
+2. **人工修改**：AI 输出的错误处理使用了 `raise HTTPException(status_code=404)`，返回 FastAPI 默认 `{"detail": "..."}` 格式。手动全部替换为 `JSONResponse(status_code=404, content={"error": "..."})` 以统一 error 字段格式。共修改 3 处（F3、F5、F6）。
+3. **F4 (PATCH 部分更新)**：手写实现，因为逻辑简单、约束明确，直接编码效率更高。新增了 `UpdateLinkRequest` 模型。
+4. **单元测试 (22 个用例)**：手写，因为 CodeArts 在测试环境中文件写权限受限。测试覆盖了全部 6 个接口的正常路径和边界场景（非法 URL、短码冲突、不存在、TTL 过期、PATCH 空字段/非法 URL/部分保留）。
全部完成。下面是总结：

**PATCH 部分更新的实现思路**：新增 `UpdateLinkRequest` 模型（`url` 和 `ttl_seconds` 均为 `Optional`，默认 `None`），利用了 Pydantic 的特性——JSON 中不传的字段自动为 `None`，正好映射到"保持不变"语义。处理器先判断两个字段是否全为 `None`（→400），再校验 URL 合法性（→400），最后直接透传给 `store.update(code, url, ttl_seconds)`，存储层自己处理"传了才改"的逻辑。返回走 `LinkItem` 响应模型，`short_url` 由 `request.base_url` 拼接。

**AI 输出的问题**：CodeArts 生成的初始路由整体质量不错，但有两处需要手动修正。最主要的：错误处理用了 `raise HTTPException(status_code=404)`，这会返回 `{"detail": "..."}` 格式，和项目的 `{"error": "..."}` 约定不一致。3 个处理器都要改成 `JSONResponse`，这个属于"能用但不合格"，必须在审查阶段发现。另外 F4 这种边界约束多、逻辑简单但条件分支密的场景，我选择手写而非 AI 生成——给 prompt 的时间够写完了，而且不会有意外行为。

验证结果：22/22 测试通过，覆盖了全部 6 个接口的正常路径，以及非法 URL、短码冲突 409、不存在 404、TTL 过期、PATCH 空字段/非法 URL/部分保留字段、点击数不泄漏等边界场景。

session_id: 20260724_171025_c7b732

---

**1. 路由层组织与存储层对接**

整体 6 个路由注册在同一个 `APIRouter` 上，按 F1→F2→F3→F4→F5→F6 的顺序排列。FastAPI 按注册顺序匹配路由，这里最关键的是 F6（`GET /{code}`）必须放在最后——因为它是一个通配路由，任何未被前面具体路径（`/shorten`、`/links`、`/links/{code}`）匹配的 GET 请求都会被它捕获。如果放在前面，`/links` 和 `/shorten` 的请求会先命中 `/{code}` 解析器，code 就会被解析成 "links" 或 "shorten"，然后去存储层查一个不存在的短码返回 404，整个 API 就废了。

和存储层的对接我刻意保持了"路由层不做业务判断"的原则：

- **F1** 调 `store.create(url, custom_code, ttl_seconds)`，返回 `None` 就是短码冲突 → 409。URL 合法性在路由层用 `is_valid_url` 校验，因为这是输入校验，属于协议层的职责。
- **F3** 调 `store.get(code)`，这个方法不增加点击数。它和 `resolve` 的区别是"读"和"使用"——获取详情是"读"，不应该有副作用。
- **F6** 调 `store.resolve(code)`，这个方法内部做点击数 +1。我刻意没有先用 `get` 再手动累加，因为这会有竞态问题——虽然当前是内存存储+锁的，但万一以后换数据库，两个操作不在同一事务里就会丢计数。`resolve` 把"查+加"封装成一个原子操作是正确的抽象。
- **F4** 调 `store.update(code, url, ttl_seconds)`，路由层只做两件事：校验入参，然后透传。`update` 的签名就是"部分更新"——传了才改，不传保持。路由层不需要知道内部的更新逻辑。
- **F5** 调 `store.delete(code)`，返回 bool。

所有错误响应统一用 `JSONResponse(status_code=N, content={"error": "..."})`，不走 `HTTPException`，因为后者默认返回 `{"detail": "..."}`，字段名不一致。在用户体验和 API 文档一致性上，统一的 `error` 字段比 `detail` 更友好。

---

**2. 关键校验的分层决策**

| 校验 | 在哪层 | 为什么 |
|---|---|---|
| URL 合法性 | 路由层 + 模型层 | 模型层 `ShortenRequest.url` 有 `min_length=1`，`UpdateLinkRequest.url` 有 `min_length=1`，这是 Pydantic 自动做的格式校验。但 URL 是否 http/https、有无 netloc 是业务语义，Pydantic 做不了，所以路由层在入口调 `is_valid_url`。放在路由层而不是存储层的原因是：存储层不应该关心"什么算合法 URL"，它是通用存储，可能未来支持其他协议。 |
| custom_code 格式 | 模型层 | `ShortenRequest.custom_code` 的 `Field(pattern=r"^[A-Za-z0-9_-]+$", min_length=4, max_length=16)` 由 Pydantic 自动校验，请求体解析时就拦截了，到不了路由层。 |
| 409 短码冲突 | 路由层 | `store.create` 返回 `None` 就转 409。这个判断必然是路由层做的——存储层只管"能不能创建"，路由层决定返回什么状态码。 |
| 404 不存在 | 路由层 | 同样，存储层返回 `None`/`False`，路由层映射到 404。存储层不应该知道 HTTP 状态码。 |
| PATCH 空 body | 路由层 | 这是 REST 语义层面的校验——"部分更新至少更新一个字段"。存储层的 `update` 传两个 `None` 进去其实也能正常运行（什么都不改返回原条目），但 FEATURES.md 明确要求返回 400，所以放在路由层前置判断。 |
| PATCH 非法 URL | 路由层 | 同理，`is_valid_url` 是路由层职责。 |

一个设计原则贯穿始终：**存储层只管数据，路由层只管协议**。存储层不知道 HTTP、不知道 `{"error": "..."}` 格式，它只返回数据或 None。路由层负责把存储层的返回值翻译成 HTTP 语义。

---

**3. AI 使用情况**

**一共用了两轮 CodeArts CLI**。

**第一轮**（F1-F3, F5-F6 初始生成）：prompt 给了一次性全部上下文——存储层完整接口签名（`create`/`get`/`resolve`/`delete`/`list`）、模型定义（字段名 snake_case）、状态码映射表（400/409/404/201/204/302）、错误格式约束（`{"error": "..."}` 而非 `{"detail": "..."}`），以及 F6 必须注册在最后的提醒。生成的代码结构全对——路由顺序、存储层方法选择（F6 用 `resolve` 而非 `get`）、`short_url` 拼接、`LinkItem`/`LinkList` 响应包装。

**输出质量**：整体 80 分，但有 3 处需要手动修改。全部集中在错误处理——AI 用了 `raise HTTPException(status_code=404, detail="...")`，而我需要的是 `JSONResponse(status_code=404, content={"error": "..."})`。这暴露了一个典型问题：AI 虽然 prompt 里写了错误格式约束，但它对 FastAPI 的"默认行为"有惯性——HTTPException 是 FastAPI 文档里最常出现的写法，AI 训练数据里大量是这个模式，所以它倾向这么写。我审查时逐行核对，发现 `detail` vs `error` 不一致，全部改掉。

**第二轮**（测试文件生成）：prompt 包含了 conftest.py 的夹具、存储层签名、所有路由行为、错误格式、字段命名。但 CodeArts 运行环境里文件写权限被 auto-reject，生成失败了。所以我**手写了测试文件**——这个决策是合理的，因为测试用例的边界条件我心里已经很清楚（非法 URL、不存在、冲突、过期、PATCH 的各种组合），手写 22 个用例比调 AI 来回改 prompt 更快。

**F4 手写**：没有让 AI 生成。原因是 F4 的逻辑很简单但条件分支多——空 body→400、非法 URL→400、不存在→404、成功→200——一共 4 个分支。这种场景给 AI 写反而有风险：可能漏掉某个边界（比如 `UpdateLinkRequest` 的 `url` 字段 `min_length=1`，传空字符串 `""` 会走 Pydantic 校验直接 422 而不是我们期望的 400）。手写更可控。另外 `UpdateLinkRequest` 模型也需要新增，这和 F4 是一体的，我选择一起手写。

---

**4. 一处可以改进的地方**

TTL 过期测试 (`test_redirect_expired_returns_404`) 用了 `time.sleep(1.1)` 等待过期。这个做法有两个问题：一是让测试变慢（1 秒对单测来说太长了），二是理论上不够可靠——如果系统负载高导致 sleep 后数据还未被惰性清理，测试可能偶发失败。

更好的做法是：要么用一个极小 TTL（比如 0 秒）然后在 `store._is_expired` 的过期判断上依赖系统时间逻辑（但 0 秒 TTL 实际创建出来几乎立即过期，有竞态）；要么更根本的，给 `LinkStore` 加一个 `_force_expire(code)` 测试辅助方法，让存储层直接标记过期，避免依赖真实时间。不过后者需要改存储层代码，考虑到存储层标注了"已完整实现，无需修改"，我选择了保守方案。如果项目长期维护，这会是第一件重构的事。

session_id: 20260724_171025_c7b732
↻ Resumed session 20260724_171025_c7b732 (5 user messages, 58 total messages)
1. FastAPI 按注册顺序匹配路由，`/{code}` 是通配路由。放在 `/links` 前面的话，`GET /links` 会被 `/{code}` 捕获（code 变成 "links"），然后去存储层查一个叫 "links" 的短码→404，真正的 `/links` 路由永远不会被触发。

2. `resolve` 内部"查+加+返回 URL"是一个锁保护的原子操作，返回的是 URL 字符串；`get` 只查不加，返回完整条目。如果先 `get` 后手动 `clicks+1`，两次操作不在同一锁内，并发时会丢计数。所以重定向必须用 `resolve`。

3. 返回 404（`{"error": "Short link not found"}`）。因为 `store.resolve` 检测到过期后直接删条目并返回 `None`，在点击数 +1 之前就退出了，所以不会增加。

session_id: 20260724_171025_c7b732
↻ Resumed session 20260724_171025_c7b732 (6 user messages, 60 total messages)

session_id: 20260724_171025_c7b732
1. 存储层需要动，但改动很小——`list()` 加 `offset`/`limit` 参数，用切片 `self._data.values()[offset:offset+limit]` 返回子集。路由层从 query params 取值做参数校验（默认值、非负），响应里加 `total` 便于前端算总页数。不改存储层的话只能在路由层全量取出后切片，数据量大时是性能瓶颈。

2. `request.base_url` 拿的是 ASGI 层面的 scheme+host。Nginx 反向代理时，FastAPI 看到的是 `http://127.0.0.1:3000`，拼出来的 `short_url` 会变成内网地址。改法有两种：轻量的用 `X-Forwarded-Proto` 和 `X-Forwarded-Host` 头手动构造 base_url；正规做法是配 `ProxyHeadersMiddleware`（Starlette 自带），让 `request.base_url` 自动反映外部域名和 https。
↻ Resumed session 20260724_171025_c7b732 (7 user messages, 62 total messages)

session_id: 20260724_171025_c7b732
好的，感谢面试官。今天题目设计得很实际——预置存储层让人专注协议层，验收脚本和 FEATURES.md 也清晰。期待后续反馈，谢谢。
