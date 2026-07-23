# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 创建短链 — `POST /shorten`
解析请求体中的 `url`、可选 `custom_code` 和可选 `ttl_seconds`；`url` 必须是合法的 HTTP/HTTPS URL（模型层提供了 `is_valid_url` 工具函数），非法 URL 返回 400（含 `error` 字段）；`custom_code` 已被占用时返回 409（含 `error` 字段）。成功返回 201 及完整短链对象（`code`、`url`、`short_url`、`clicks`、`ttl_seconds`、`created_at`、`expires_at`），`short_url` 由请求的基础地址与短码拼接而成。

### F2: 列出所有短链 — `GET /links`
返回未过期短链列表及数量（`links` 数组 + `count`），过期短链由存储层惰性清理，不出现在列表中。

### F3: 获取短链详情 — `GET /links/{code}`
根据短码查找短链，存在且未过期返回 200 及完整短链对象（含 `clicks`，**不增加点击数**），不存在或已过期返回 404（含 `error` 字段）。

### F4: 更新短链 — `PATCH /links/{code}`
仅更新 `url` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变）；新 `url` 非法时返回 400；短码不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。更新成功返回 200 及完整短链对象。

### F5: 删除短链 — `DELETE /links/{code}`
短码存在时删除并返回 204，不存在返回 404（含 `error` 字段）。

### F6: 短链重定向 — `GET /{code}`
短码存在且未过期时返回 302，`Location` 头指向原始 URL，并将点击数 +1（调用存储层 `resolve` 方法，不要先 `get` 再手动累加）；不存在或已过期返回 404（含 `error` 字段）。注意该路由必须注册在最后，避免抢占 `/shorten`、`/links` 等固定路径。

---

## 测试扩展

`tests/conftest.py` 提供了测试辅助工具（TestClient + 自动清空存储）。已提供 4 个基础tests（在 `tests/python/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
