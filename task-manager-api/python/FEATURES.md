# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 创建任务 — `POST /tasks`
解析请求体，校验必填字段，调用存储层创建任务，返回合适的 HTTP 状态码和响应体。

### F2: 查询与过滤 — `GET /tasks`（可选 `?status=xxx`）
支持无条件返回全部任务，或按 `status` 查询参数过滤，非法值返回 400。

### F3: 获取单个任务 — `GET /tasks/{id}`
根据路径参数查找任务，存在返回 200，不存在返回 404。

### F4: 更新任务状态 — `PATCH /tasks/{id}/status`
解析请求体中的 `status`，校验合法性，更新后 `updatedAt` 自动刷新，不存在返回 404。

### F5: 删除任务 — `DELETE /tasks/{id}`
任务存在时删除并返回 204，不存在返回 404。

### F6: 更新任务内容 — `PATCH /tasks/{id}`
请求体 JSON，仅更新 `title` 或 `description`（不传字段保持不变），存储层 `update_task` 已实现该逻辑；`title` 传空字符串返回 400（含 `error` 字段）；任务不存在返回 404；更新后 `updatedAt` 自动刷新。

### F7: 列表排序 — `GET /tasks?sort=createdAt&order=asc|desc`
`GET /tasks` 新增可选排序参数：`sort=createdAt|title`（非法值返回 400 含 `error` 字段），`order=asc|desc`（默认 asc，非法值 400）；与 `?status=` 过滤可组合使用。排序逻辑在路由层实现（存储层 list_tasks 不支持排序）。

---

## 测试扩展

`tests/conftest.py` 提供了测试辅助工具。已提供 4 个基础tests（在 `tests/python/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
