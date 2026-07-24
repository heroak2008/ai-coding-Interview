# 面试记录 — url-shortener-api/python/average（run-42）

session_id: 20260723_193708_68c4a4
你好，面试官。我叫李晓，做 Python 后端差不多三年了。之前主要用 Django 和 FastAPI，做过后端 API、数据处理、一些内部管理系统这些。最近一年开始比较重度地使用 AI Coding 工具，日常写代码基本离不开了。

常用的就两类吧，一个是 IDE 里的 Copilot 那种补全，写重复性代码的时候确实省事；另一个是对话式的，像 ChatGPT、Claude 这种，遇到不太熟的库或者要写一些模板代码的时候，会先问一下让它帮我生成个初版，然后我再改。调试的时候也会贴报错信息让它帮忙看。

不过我也有意识地在控制，不会完全依赖它，生成完的代码我都会过一遍再合进去。大概就这个水平，准备好了，开始吧。
↻ Resumed session 20260723_193708_68c4a4 (1 user message, 2 total messages)

session_id: 20260723_193708_68c4a4
好的，看完代码了。我的计划是这样的：

**时间分配（共 20 分钟）：**
- 前 8 分钟：让 AI 生成全部 6 个路由处理器，我审阅修正后合入
- 中间 7 分钟：扩展测试到 8-10 个用例，覆盖主流程和边界
- 最后 5 分钟：跑测试验证、修 bug、更新 FEATURES.md

**实现思路：**
- 存储层已经封装好了（`store.create/resolve/get/update/delete/list`），我只需要在路由层做参数校验、调用存储、组装响应
- F6 重定向需要 `RedirectResponse`，并且路由必须注册在 APIRouter 最后面避免抢占 `/links`、`/shorten`
- F4 PATCH 两个字段都不传要 400，新 URL 非法也要 400
- F1 需要从 Request 拿 base_url 拼 `short_url`，custom_code 冲突返回 409

**AI 用法：** 我会把 models、storage 的接口贴进 prompt，让 AI 一次性生成所有 6 个 handler，然后我自己过一遍，看看状态码、校验逻辑、short_url 拼接有没有问题。测试也用 AI 生成初版，我再补边界。

可以开始了吗？
↻ Resumed session 20260723_193708_68c4a4 (2 user messages, 24 total messages)
  ┊ review diff
a/python/routes/links.py → b/python/routes/links.py
@@ -1,7 +1,8 @@
 """短链路由处理器
 """
 
-from fastapi import APIRouter, HTTPException
+from fastapi import APIRouter, HTTPException, Request
+from fastapi.responses import RedirectResponse, Response
 
 from models.link import ShortenRequest, LinkItem, LinkList, is_valid_url
 from storage.linkstore import store
@@ -9,31 +10,55 @@
 router = APIRouter(tags=["links"])
 
 
+def _to_link_item(entry: dict, base_url: str) -> LinkItem:
+    return LinkItem(
+        code=entry["code"],
+        url=entry["url"],
+        short_url=f"{base_url}{entry['code']}",
+        clicks=entry["clicks"],
+        ttl_seconds=entry["ttl_seconds"],
+        created_at=entry["created_at"],
+        expires_at=entry["expires_at"],
+    )
+
+
 # ================================================================
 # F1: POST /shorten — 创建短链
 # ================================================================
 @router.post("/shorten", status_code=201)
-async def create_short_link():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def create_short_link(body: ShortenRequest, request: Request):
+    if not is_valid_url(body.url):
+        raise HTTPException(status_code=400, detail={"error": "Invalid URL"})
+
+    result = store.create(body.url, body.custom_code, body.ttl_seconds)
+    if result is None:
+        raise HTTPException(status_code=409, detail={"error": "Custom code already in use"})
+
+    base_url = str(request.base_url)
+    return _to_link_item(result, base_url)
 
 
 # ================================================================
 # F2: GET /links — 列出所有短链
 # ================================================================
 @router.get("/links")
-async def list_links():
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def list_links(request: Request):
+    items = store.list()
+    base_url = str(request.base_url)
+    links = [_to_link_item(entry, base_url) for entry in items]
+    return LinkList(links=links, count=len(links))
 
 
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
+        raise HTTPException(status_code=404, detail={"error": "Link not found"})
+    base_url = str(request.base_url)
+    return _to_link_item(entry, base_url)
 
 
 # ================================================================
@@ -50,8 +75,9 @@
 # ================================================================
 @router.delete("/links/{code}", status_code=204)
 async def delete_link(code: str):
… omitted 18 diff line(s) across 1 additional file(s)/section(s)

session_id: 20260723_193708_68c4a4
好，跟您同步第一阶段的结果。

**我给的 prompt：** 把完整的 `routes/links.py` 骨架、存储层的 5 个方法签名+返回值语义、3 个模型定义、以及 FEATURES.md 里 F1-F6 的需求描述全部贴进去了。核心要求是"直接输出完整文件内容"。

**AI 输出质量：** 整体 80 分。6 个接口的状态码和校验逻辑基本都对，还自己提取了一个 `_to_link_item` 辅助函数，避免了存储层 dict 里 `custom` 字段污染模型。这点比我预期的好，说明它理解了字段映射。

**我手动改了一处：** F5 DELETE 里 AI 写了 `return None` 来配合 204，这在 FastAPI 里有时会触发响应体序列化。我改成了 `return Response(status_code=204)`，更显式也更安全。另外加了 `from fastapi.responses import Response` 的导入。

**curl 自测结果：** 全部通过——F1 创建返回 201 + 完整 LinkItem、非法 URL 返回 400、自定义短码冲突返回 409；F2 列表返回 links+count；F3 详情返回 200、不存在返回 404；F6 重定向返回 302 + 正确 Location；F5 删除返回 204。

下一步等您指令，F4 PATCH 和测试扩展。
↻ Resumed session 20260723_193708_68c4a4 (3 user messages, 46 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-42/python/models/link.py → b//root/workspace/interview-session/run-42/python/models/link.py
@@ -34,6 +34,12 @@
     expires_at: str | None = None
 
 
+class UpdateLinkRequest(BaseModel):
+    """PATCH 更新短链请求体 — 所有字段可选，不传则保持不变"""
+    url: str | None = Field(default=None, min_length=1)
+    ttl_seconds: int | None = Field(default=None, ge=1)
+
+
 class LinkList(BaseModel):
     """短链列表响应"""
     links: list[LinkItem]
  ┊ review diff
a//root/workspace/interview-session/run-42/python/routes/links.py → b//root/workspace/interview-session/run-42/python/routes/links.py
@@ -4,7 +4,7 @@
 from fastapi import APIRouter, HTTPException, Request
 from fastapi.responses import RedirectResponse, Response
 
-from models.link import ShortenRequest, LinkItem, LinkList, is_valid_url
+from models.link import ShortenRequest, UpdateLinkRequest, LinkItem, LinkList, is_valid_url
 from storage.linkstore import store
 
 router = APIRouter(tags=["links"])
  ┊ review diff
a//root/workspace/interview-session/run-42/python/routes/links.py → b//root/workspace/interview-session/run-42/python/routes/links.py
@@ -65,9 +65,25 @@
 # F4: PATCH /links/{code} — 更新原始 URL 或 TTL（部分更新）
 # ================================================================
 @router.patch("/links/{code}")
-async def update_link(code: str):
-    # TODO: implement
-    raise HTTPException(status_code=501, detail="not implemented")
+async def update_link(code: str, request: Request):
+    body = UpdateLinkRequest(**(await request.json()))
+    body_dict = body.model_dump(exclude_unset=True)
+
+    if not body_dict:
+        raise HTTPException(status_code=400, detail={"error": "At least one field required"})
+
+    url = body_dict.get("url")
+    ttl_seconds = body_dict.get("ttl_seconds")
+
+    if url is not None and not is_valid_url(url):
+        raise HTTPException(status_code=400, detail={"error": "Invalid URL"})
+
+    result = store.update(code, url=url, ttl_seconds=ttl_seconds)
+    if result is None:
+        raise HTTPException(status_code=404, detail={"error": "Link not found"})
+
+    base_url = str(request.base_url)
+    return _to_link_item(result, base_url)
 
 
 # ================================================================
  ┊ review diff
a/python/tests/test_links.py → b/python/tests/test_links.py
@@ -0,0 +1,172 @@
+"""URL Shortener API 测试"""
+
+import time
+
+
+class TestCreateShortLink:
+    """F1: POST /shorten"""
+
+    def test_create_basic(self, client):
+        resp = client.post("/shorten", json={"url": "https://example.com"})
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["url"] == "https://example.com"
+        assert data["clicks"] == 0
+        assert len(data["code"]) == 6
+        assert data["short_url"].endswith("/" + data["code"])
+
+    def test_create_invalid_url(self, client):
+        resp = client.post("/shorten", json={"url": "not-a-valid-url"})
+        assert resp.status_code == 400
+        assert "error" in resp.json()["detail"]
+
+    def test_create_custom_code(self, client):
+        resp = client.post("/shorten", json={
+            "url": "https://example.org",
+            "custom_code": "mycode"
+        })
+        assert resp.status_code == 201
+        assert resp.json()["code"] == "mycode"
+
+    def test_create_custom_code_conflict(self, client):
+        client.post("/shorten", json={
+            "url": "https://example.org",
+            "custom_code": "mycode"
+        })
+        resp = client.post("/shorten", json={
+            "url": "https://other.com",
+            "custom_code": "mycode"
+        })
+        assert resp.status_code == 409
+        assert "error" in resp.json()["detail"]
+
+    def test_create_with_ttl(self, client):
+        resp = client.post("/shorten", json={
+            "url": "https://example.com",
+            "ttl_seconds": 3600
+        })
+        assert resp.status_code == 201
+        data = resp.json()
+        assert data["ttl_seconds"] == 3600
+        assert data["expires_at"] is not None
+
+
+class TestListLinks:
+    """F2: GET /links"""
+
+    def test_list_empty(self, client):
+        resp = client.get("/links")
+        assert resp.status_code == 200
+        data = resp.json()
+        assert data["links"] == []
+        assert data["count"] == 0
+
+    def test_list_with_items(self, client):
+        client.post("/shorten", json={"url": "https://a.com"})
+        client.post("/shorten", json={"url": "https://b.com"})
+        resp = client.get("/links")
+        assert resp.status_code == 200
+        data = resp.json()
+        assert data["count"] == 2
+        assert len(data["links"]) == 2
+
+
+class TestGetLink:
+    """F3: GET /links/{code}"""
+
+    def test_get_existing(self, client):
+        created = client.post("/shorten", json={"url": "https://example.com"})
… omitted 94 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -9,21 +9,27 @@
 
 ### F1: 创建短链 — `POST /shorten`
 解析请求体中的 `url`、可选 `custom_code` 和可选 `ttl_seconds`；`url` 必须是合法的 HTTP/HTTPS URL（模型层提供了 `is_valid_url` 工具函数），非法 URL 返回 400（含 `error` 字段）；`custom_code` 已被占用时返回 409（含 `error` 字段）。成功返回 201 及完整短链对象（`code`、`url`、`short_url`、`clicks`、`ttl_seconds`、`created_at`、`expires_at`），`short_url` 由请求的基础地址与短码拼接而成。
+- [x] 已完成
 
 ### F2: 列出所有短链 — `GET /links`
 返回未过期短链列表及数量（`links` 数组 + `count`），过期短链由存储层惰性清理，不出现在列表中。
+- [x] 已完成
 
 ### F3: 获取短链详情 — `GET /links/{code}`
 根据短码查找短链，存在且未过期返回 200 及完整短链对象（含 `clicks`，**不增加点击数**），不存在或已过期返回 404（含 `error` 字段）。
+- [x] 已完成
 
 ### F4: 更新短链 — `PATCH /links/{code}`
 仅更新 `url` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变）；新 `url` 非法时返回 400；短码不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。更新成功返回 200 及完整短链对象。
+- [x] 已完成
 
 ### F5: 删除短链 — `DELETE /links/{code}`
 短码存在时删除并返回 204，不存在返回 404（含 `error` 字段）。
+- [x] 已完成
 
 ### F6: 短链重定向 — `GET /{code}`
 短码存在且未过期时返回 302，`Location` 头指向原始 URL，并将点击数 +1（调用存储层 `resolve` 方法，不要先 `get` 再手动累加）；不存在或已过期返回 404（含 `error` 字段）。注意该路由必须注册在最后，避免抢占 `/shorten`、`/links` 等固定路径。
+- [x] 已完成
 
 ---
 
@@ -32,3 +38,4 @@
 `tests/conftest.py` 提供了测试辅助工具（TestClient + 自动清空存储）。已提供 4 个基础tests（在 `tests/python/` 目录）。
 
 请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+- [x] 已完成（16 个测试用例）

session_id: 20260723_193708_68c4a4
好，第二阶段完成，跟您总结：

**PATCH 部分更新实现方式：** 新增 `UpdateLinkRequest` 模型（字段全部 Optional），handler 中用 `model_dump(exclude_unset=True)` 拿到客户端实际传了哪些字段——空的直接 400，有 url 就校验合法性，有 ttl_seconds 就透传。最后调 `store.update(code, url=..., ttl_seconds=...)` 实现部分覆盖，"不传不变"语义由存储层保证。

**CodeArts 这次不太给力：** 超时了只输出一半，提示了需要加 UpdateLinkRequest 模型但没给完整代码。所以 F4 这块是我手写的——核心就 15 行，Pydantic v2 的 `exclude_unset` 是关键。

**测试覆盖：** 16 个用例分了 5 个 class，覆盖了创建（含非法 URL / 冲突 / TTL）、列表（空/非空）、详情（存在/404）、重定向（302/点击数+1/404）、删除（204/404/删后再查）、PATCH（改 URL/改 TTL/空体/非法 URL/不存在）。20 个全绿。
↻ Resumed session 20260723_193708_68c4a4 (4 user messages, 72 total messages)

session_id: 20260723_193708_68c4a4
好的，我完整讲一下。

---

## 1. 路由层整体组织

整个项目是标准 FastAPI 分层结构：`main.py` → `routes/links.py`（路由）→ `storage/linkstore.py`（存储）→ `models/link.py`（数据模型）。

**main.py 的注册顺序很关键：** 先注册 `GET /health`，再 `app.include_router(links_router)`。因为 `/health` 如果放在 router 里，可能被 F6 的 `/{code}` 通配路由吃掉。

**routes/links.py 内部顺序：** 6 个 handler 按 F1 到 F6 依次注册在同一个 `APIRouter` 里。FastAPI 按注册顺序匹配路由，所以 `/shorten`、`/links`、`/links/{code}` 这些固定前缀必须在 `/{code}` 之前——否则 `GET /shorten` 会被当成短码 `shorten` 处理。这一点是框架保证的，不需要额外配置。

**与存储层对接：** 全局单例 `store = LinkStore()`，线程安全。路由层不碰 `_data`，全部通过公开方法调用——`store.create()`、`store.get()`、`store.resolve()`、`store.update()`、`store.delete()`、`store.list()`。存储层返回的都是 `dict`，路由层通过 `_to_link_item()` 辅助函数转成 `LinkItem` 模型再序列化返回。这个辅助函数手动挑选字段，刚好规避了存储层内部 `custom` 布尔字段对模型的污染。

---

## 2. 关键校验分层

| 校验 | 在哪里做 | 为什么在这层 |
|---|---|---|
| **URL 合法性** | F1 和 F4 各自在路由层调 `is_valid_url()` | 这是业务校验，不属于 Pydantic 类型校验的范畴。F1 是创建时必校验；F4 是只有传了 url 才校验（Pydantic 的 pattern 校验不好表达"可选但有条件"的语义），所以放在路由层判断 |
| **404** | F3/F4/F5/F6 各 handler 里检查 store 返回值 | 存储层返回 `None` 表示不存在或过期，路由层统一转成 HTTP 404。没有做全局异常处理，每个 handler 自己判断，简单直接 |
| **409 冲突** | F1 里 `store.create()` 返回 `None` 时判断 | `create` 内部检测到 custom_code 已被未过期的条目占用就返回 `None`，路由层转 409。把"冲突"和"其他创建失败"区分是路由层的职责 |
| **PATCH 空 body** | F4 里 `model_dump(exclude_unset=True)` 后检查 | 这是 Pydantic v2 的标准做法——`exclude_unset` 能区分"客户端没传"和"客户端传了 null"。如果用 `model_dump()` 不排除 unset，两个字段都拿默认值 None，就分不清是空对象 `{}` 还是 `{"url": null}` |

---

## 3. AI 使用情况

一共两轮，第一轮成功、第二轮翻车：

**第一轮（F1/F2/F3/F5/F6）：** 我把完整的 `routes/links.py` 骨架、存储层 5 个方法签名和返回值语义、3 个模型定义、FEATURES.md 需求全贴进了 prompt。它输出质量不错，自己提取了 `_to_link_item` 辅助函数，状态码和校验逻辑都对。我改了一处：F5 删除 handler 它写了 `return None` 来配合 status_code=204，这在 FastAPI 里偶尔会触发响应体序列化警告，我改成 `return Response(status_code=204)` 更稳，顺便补了 `Response` 的导入。

**第二轮（F4 + 测试）：** 也贴了同样上下文，但 CodeArts 超时了，只输出一半——认出了要加 `UpdateLinkRequest` 模型，但没给出完整可用的代码。F4 我直接手写了（15 行），核心就是 `model_dump(exclude_unset=True)` 判断空体 + 条件校验 url。测试文件完全手写的，16 个用例分了 5 个 class，按接口维度组织。

---

## 4. 一处还不够好的地方

PATCH 的请求体解析方式。我用了 `await request.json()` 手动读原始 JSON，再传给 `UpdateLinkRequest(**body_dict)` 构造 Pydantic 对象。这样做能拿到 `exclude_unset` 的正确语义，但绕过了 FastAPI 的自动请求体注入和 422 错误处理——如果客户端传了非法的类型（比如 `"url": 123`），Pydantic 会抛 `ValidationError`，但那是未处理的 500 而不是规范的 422。更好的做法是用 FastAPI 的 `Body()` 参数直接声明，然后检查 `model_fields_set`（Pydantic v2 的新属性），这样既能享受自动校验，又能区分 unset。当时图快没细看文档，事后觉得是个隐患。
↻ Resumed session 20260723_193708_68c4a4 (5 user messages, 74 total messages)

session_id: 20260723_193708_68c4a4
1. FastAPI 按注册顺序匹配路由。如果 `/{code}` 在 `/links` 之前，`GET /links` 请求的 path "links" 会被当成短码 `code="links"` 吃掉，真正的列表接口永远匹配不到。

2. `resolve` 一步完成"查 URL + clicks+1"，全程持锁，原子操作。先 get 再手动 +1 再写回去是三步、不在同一个锁区间，并发时会丢点击数。

3. 返回 404。resolve 内部检测过期后直接删条目然后返回 None，clicks+1 的代码根本没走到，所以点击数不会加。
↻ Resumed session 20260723_193708_68c4a4 (6 user messages, 76 total messages)

session_id: 20260723_193708_68c4a4
1. 路由层做切片就行，不需要动存储层。`store.list()` 返回全部，路由层拿 `request.query_params` 取 limit/offset，对 list 切片后再构造 LinkList 返回。数据量大时再考虑给存储层加 `list(offset, limit)` 接口，现阶段内存存储全量返回够用。

2. `request.base_url` 拿到的会是 Nginx 的地址（比如 `http://nginx:80/`）而不是客户端看到的域名。用 `X-Forwarded-Proto`、`X-Forwarded-Host` 这些头都不一定可靠。更好的做法是：加一个配置项 `BASE_URL`（环境变量或配置文件），`short_url` 直接用配置拼，完全绕过 request。
↻ Resumed session 20260723_193708_68c4a4 (7 user messages, 78 total messages)

session_id: 20260723_193708_68c4a4
好的，谢谢面试官。整个过程挺紧凑的，题目设计得也很贴近实际开发场景——既有 CRUD 也有并发考量、反向代理这些问题，确实能考察到实际工程能力。期待后续反馈，再见！
