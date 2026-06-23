# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 设置键值 — `POST /kv`

- [ ] 解析请求体中的 `key`、`value` 和可选 `ttl_seconds`
- [ ] 调用存储层设置键值
- [ ] 返回 `201 Created` 及 `{key, value, ttl_seconds, created_at}`
- [ ] `key` 为空时返回 `400` + `{"error": "key is required"}`

**存储层接口**：`store.set(key, value, ttlSeconds) -> created_at`

---

### F2: 获取键值 — `GET /kv/:key`

- [ ] 根据路径参数 `key` 查找键值
- [ ] 调用存储层获取值
- [ ] 存在返回 `200 OK`，响应体包含 `key`、`value`、`ttl_seconds`、`created_at`
- [ ] 不存在或已过期返回 `404` + `{"error": "key not found"}`

**存储层接口**：`store.get(key) -> value | null`

---

### F3: 删除键 — `DELETE /kv/:key`

- [ ] 键存在时删除并返回 `204 No Content`
- [ ] 键不存在返回 `404` + `{"error": "key not found"}`

**存储层接口**：`store.delete(key) -> boolean`

---

### F4: 列出所有键 — `GET /kv`（支持 `?prefix=xxx`）

- [ ] 调用存储层获取未过期键列表
- [ ] 支持可选查询参数 `?prefix=xxx` 进行前缀过滤
- [ ] 返回 `200 OK` + `{"keys": [...], "count": N}`

**存储层接口**：`store.keys(prefix) -> string[]`
（传 `null` 返回全部，传字符串返回过滤结果）

---

### F5: 清空所有键 — `DELETE /kv`

- [ ] 清除所有键值数据
- [ ] 返回 `204 No Content`

**存储层接口**：`store.flush() -> void`

---

### F6: TTL 过期处理

- [ ] 存储层已实现惰性过期（访问时检查）
- [ ] GET 过期键应返回 `404`
- [ ] 过期键不出现在 `GET /kv` 列表中

---

## 错误响应格式

所有错误响应统一格式：

```json
{ "error": "描述信息" }
```

建议的错误消息：
- `"key is required"` — key 为空
- `"key not found"` — key 不存在或已过期

---

## API 参考：存储层方法

| 方法 | 签名 | 说明 |
|------|------|------|
| `set` | `(key, value, ttlSeconds?) -> createdAt` | 设置键值 |
| `get` | `(key) -> value \| null` | 获取值，过期返回 null |
| `delete` | `(key) -> boolean` | 删除键，返回是否成功 |
| `keys` | `(prefix?) -> string[]` | 列出未过期键，可选前缀 |
| `exists` | `(key) -> boolean` | 检查键是否存在 |
| `flush` | `() -> void` | 清空所有键 |

---

## 测试扩展

已有 4 个基础tests（在 `tests/nodejs/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
