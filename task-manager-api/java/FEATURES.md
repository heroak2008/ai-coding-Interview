# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器（`routes/TasksController.java`）。
> 每完成一项请勾选 `[x]`。

---

## 通用约定

- **任务状态机**：`todo` ⇄ `in_progress`，二者均可 → `done`；**`done` 为终态，不允许再次流转**（`done → in_progress`、`done → todo` 均为非法跃迁）。非法跃迁返回 **409 Conflict**（含 `error` 字段）；同状态幂等更新（如 `todo → todo`）合法，返回 200。约束定义见 `storage/TaskStore.java` 的 `ValidTransitions` 与 `canTransition()`。
- **错误响应**：统一使用 `{ "error": "..." }` 格式。注意：Spring 默认错误体不是该格式，需自行处理。
- **查询参数组合**：`keyword` / `status` / `sort` / `order` / `page` / `pageSize` 之间可自由组合，先过滤后排序，最后分页。
- **时间字段**：`createdAt` / `updatedAt` 由存储层自动维护（ISO 8601 UTC）。

---

## 功能列表

### F1: 创建任务 — `POST /tasks`
解析请求体，校验必填字段（`title` 非空），调用存储层创建任务，返回 201 及完整任务对象；`title` 为空或缺失返回 400（含 `error` 字段）。

### F2: 查询与过滤 — `GET /tasks`（可选 `?status=xxx`）
支持无条件返回全部任务，或按 `status` 查询参数过滤，非法值返回 400（含 `error` 字段）。`status` 解析可用 `TaskStatus.fromValue()`。

### F3: 获取单个任务 — `GET /tasks/{id}`
根据路径参数查找任务，存在返回 200，不存在返回 404（含 `error` 字段）。

### F4: 更新任务状态 — `PATCH /tasks/{id}/status`
解析请求体中的 `status`，校验枚举合法性（非法值 400 含 `error` 字段），更新后 `updatedAt` 自动刷新，不存在返回 404。**状态机约束见通用约定**：非法跃迁返回 409，路由层需正确处理存储层抛出的 `IllegalArgumentException`。

### F5: 删除任务 — `DELETE /tasks/{id}`
任务存在时删除并返回 204，不存在返回 404。

### F6: 更新任务内容 — `PATCH /tasks/{id}`
请求体 JSON，仅更新 `title` 或 `description`（不传字段保持不变），存储层 `updateTask` 已实现该逻辑；`title` 传空字符串返回 400（含 `error` 字段）；任务不存在返回 404；更新后 `updatedAt` 自动刷新。

### F7: 列表排序 — `GET /tasks?sort=createdAt&order=asc|desc`
`GET /tasks` 新增可选排序参数：`sort=createdAt|title`（非法值返回 400 含 `error` 字段），`order=asc|desc`（默认 asc，非法值 400）；与 `?status=`、`?keyword=` 过滤可组合使用。排序逻辑在路由层实现（存储层 `listTasks` 不支持排序）。

### F8: 关键词搜索 — `GET /tasks?keyword=xxx`
同时匹配 `title` 和 `description`，**大小写不敏感**（子串包含即命中）；可与 `?status=`、`?sort=` 组合使用。`keyword` 为空字符串或未传时不过滤。存储层 `listTasks` 不支持关键词，过滤逻辑在路由层实现。

### F9: 分页查询 — `GET /tasks?page=1&pageSize=10`
`GET /tasks` 新增可选分页参数，**在过滤、搜索、排序之后应用**：

- `page` 默认 `1`，`pageSize` 默认 `10`，必须是正整数（非法值返回 400 含 `error` 字段）
- 传了分页参数时响应为 `{ "items": [...], "pagination": { "page": 1, "pageSize": 10, "total": 25, "totalPages": 3 } }`；`total` / `totalPages` 按**分页前**的过滤结果总数计算
- 未传分页参数时保持返回任务数组（与 F2 兼容），是否启用对象包裹由是否携带 `page` / `pageSize` 判定
- 与 `?status=`、`?keyword=`、`?sort=` 可自由组合

---

## 测试扩展

`src/test/java/.../TaskTestSupport.java` 提供了测试辅助工具（随机端口 + TestRestTemplate + 自动清空存储）。已提供 7 个基础验收用例（在 `tests/java/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
