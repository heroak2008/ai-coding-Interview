# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器（`routes/LinksController.java`）。
> 每完成一项请勾选 `[x]`。

---

## 通用约定

- **错误响应**：统一使用 `{ "error": "..." }` 格式。注意：Spring 默认错误体不是该格式，需自行处理。
- **短码生成规则**：未指定 `custom_code` 时使用存储层的**顺序计数器**短码（base62 编码，字母在前数字在后），计数器逐次 +1。`SHORTENER_SEED` 环境变量（非负整数，如 `"1000"`，启动时读取）可设置计数器起点，未设置用默认值；运行中的服务可通过预置端点 `PUT /__test__/seed`（body `{"seed": 1000}` 设置、`{"seed": null}` 恢复默认起点）在运行时重置。设置后短码序列可预期（如 SHORTENER_SEED=1000 首码为 base62(1000)），请勿删除该测试支持端点。
- **域名匹配**：原始 URL 的域名指 host 部分（含端口，如 `https://example.com:8080/a` 的域名为 `example.com:8080`）；域名不匹配时返回空列表而非报错。

---

## 功能列表

### F1: 创建短链 — `POST /shorten`
解析请求体中的 `url`、可选 `custom_code` 和可选 `ttl_seconds`；`url` 必须是合法的 HTTP/HTTPS URL（模型层提供了 `UrlUtils.isValidUrl` 工具函数），非法 URL 返回 400（含 `error` 字段）；`custom_code` 已被占用时返回 409（含 `error` 字段），未指定时由存储层生成顺序短码。成功返回 201 及完整短链对象（`code`、`url`、`short_url`、`clicks`、`ttl_seconds`、`created_at`、`expires_at`），`short_url` 由请求的基础地址与短码拼接而成。

### F2: 列出所有短链 — `GET /links`
返回未过期短链列表及数量（`links` 数组 + `count`，模型层已预置为 `LinkList`），过期短链由存储层惰性清理，不出现在列表中。

### F3: 获取短链详情 — `GET /links/{code}`
根据短码查找短链，存在且未过期返回 200 及完整短链对象（含 `clicks`，**不增加点击数**），不存在或已过期返回 404（含 `error` 字段）。

### F4: 更新短链 — `PATCH /links/{code}`
仅更新 `url` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变）；新 `url` 非法时返回 400；短码不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。更新成功返回 200 及完整短链对象。

### F5: 删除短链 — `DELETE /links/{code}`
短码存在时删除并返回 204，不存在返回 404（含 `error` 字段）。

### F6: 短链重定向 — `GET /{code}`
短码存在且未过期时返回 302，`Location` 头指向原始 URL，并将点击数 +1（调用存储层 `resolve` 方法，不要先 `get` 再手动累加）；不存在或已过期返回 404（含 `error` 字段）。注意该路由建议注册在最后，避免抢占 `/shorten`、`/links`、`/urls` 等固定路径。

### F7: 点击统计 — `GET /stats/{code}`
返回 200 及点击统计对象（模型层已预置为 `LinkStats`）：

| 字段 | 说明 |
|---|---|
| `code` | 短码 |
| `url` | 原始 URL |
| `clicks` | 累计点击次数（由 `GET /{code}` 重定向累加） |
| `created_at` | 创建时间（ISO 8601） |

短码不存在或已过期返回 404（含 `error` 字段）。

### F8: 按域名过滤 — `GET /urls?domain=example.com`
返回原始 URL 属于指定域名的短链列表及数量（`links` 数组 + `count`，域名匹配规则见"通用约定"）；域名不匹配或未传 `domain` 参数时行为见上方约定（不匹配返回空列表）。

---

## 测试扩展

`src/test/java/.../LinkTestSupport.java` 提供了测试辅助工具（随机端口 + TestRestTemplate + 自动清空存储）。已提供 7 个基础tests（在 `tests/java/` 目录，含 SHORTENER_SEED 序列与碰撞行为用例）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
