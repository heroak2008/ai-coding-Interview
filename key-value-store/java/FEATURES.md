# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器（`routes/KvController.java`）。
> 每完成一项请勾选 `[x]`。

---

## 通用约定

- **TTL 过期语义**：当前时间**到达或超过**过期时刻（`now >= expires_at`）即视为已过期。过期键 GET 返回 404，且不出现在键列表中。
- **错误响应**：统一使用 `{ "error": "..." }` 格式。注意：Spring 默认错误体不是该格式，需自行处理。
- **测试时钟注入**：存储层的"当前时间"可通过 `KV_CLOCK` 环境变量注入（Unix 秒，启动时读取）。运行中的服务可通过预置端点 `PUT /__test__/clock`（body `{"time": 100}` 设置、`{"time": null}` 恢复真实时钟）调整。TTL 测试请使用该机制精确控制时间，不要依赖 `sleep`。单元测试可直接调用 `KvStore.setClockOverride(100.0)`。

---

## 功能列表

### F1: 设置键值 — `POST /kv`
解析请求体中的 `key`、`value` 和可选 `ttl_seconds`，调用存储层设置键值，返回 201 及完整键值对象（`KvItem`）；key 为空时返回 400（含 `error` 字段）。

### F2: 获取键值 — `GET /kv/{key}`
根据路径参数查找键值，存在且未过期返回 200 及键值对象，不存在或已过期返回 404。TTL 过期由存储层惰性处理，过期键不出现在列表中。

### F3: 删除键 — `DELETE /kv/{key}`
键存在时删除并返回 204，不存在返回 404。

### F4: 列出所有键 — `GET /kv`（支持 `?prefix=xxx`）
返回未过期键列表及数量（`KeyList`），支持可选 `?prefix` 查询参数进行前缀过滤。

### F5: 清空所有键 — `DELETE /kv`
清除所有键值数据，返回 204。

### F6: 更新键值 — `PATCH /kv/{key}`
仅更新 `value` 或 `ttl_seconds`（请求体 JSON，字段不传则保持不变），更新后 `created_at` 刷新为新时间；键不存在返回 404（含 `error` 字段）；请求体两个字段都不传时返回 400。

### F7: 批量设置 — `POST /kv/batch`
请求体为 JSON 数组，每项含 `key`/`value`/可选 `ttl_seconds`；逐项校验（空 key、非法 ttl），**部分失败不影响其他项**；返回 200 及每项结果数组（成功项含完整 KVItem，失败项含 key 和 error）。空数组返回 400。

### F8: 键元数据 — `GET /kv/{key}/meta`
返回 200 及键的元数据对象（模型已预置为 `KeyMeta`）：

| 字段 | 说明 |
|---|---|
| `key` | 键名 |
| `created_at` | 创建时间（ISO 8601） |
| `ttl_seconds` | 设置的 TTL 秒数，无 TTL 为 `null` |
| `remaining_ttl_seconds` | 剩余 TTL 秒数，无 TTL 为 `null` |
| `size_bytes` | `value` 的 UTF-8 字节数 |

键不存在或已过期返回 404（含 `error` 字段）。

---

## 测试扩展

`src/test/java/.../KvTestSupport.java` 提供了测试辅助工具（随机端口 + TestRestTemplate + 自动清空存储）。已提供 7 个基础验收用例（在 `tests/java/` 目录的验收脚本中，含 TTL 过期边界用例）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
