# 待实现功能清单

> 请阅读现有代码后，按以下需求补全路由处理器。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 创建任务 — `POST /tasks`

- [ ] 解析请求体中的 `title` 和 `description`
- [ ] 调用存储层创建任务
- [ ] 返回 `201 Created` 及完整 Task JSON
- [ ] `title` 为空或缺失时返回 `400`

**存储层接口**：`store.create_task(title, description) -> Task`

---

### F2: 查询任务列表 — `GET /tasks`

- [ ] 返回全部任务数组
- [ ] 返回 `200 OK`

**存储层接口**：`store.list_tasks(status=None) -> list[Task]`

---

### F3: 按状态过滤 — `GET /tasks?status=xxx`

- [ ] 从查询参数读取 `status`
- [ ] 调用存储层过滤查询
- [ ] 非法 `status` 值返回 `400`

**存储层接口**：`store.list_tasks(status="todo") -> list[Task]`

---

### F4: 获取单个任务 — `GET /tasks/{id}`

- [ ] 根据路径参数 `id` 查找任务
- [ ] 存在返回 `200`
- [ ] 不存在返回 `404`

**存储层接口**：`store.get_task(id) -> Task | None`

---

### F5: 更新任务状态 — `PATCH /tasks/{id}/status`

- [ ] 解析请求体中的 `status`
- [ ] `status` 必须是合法值，否则 `400`
- [ ] 任务不存在返回 `404`
- [ ] 成功返回 `200`，`updatedAt` 应自动更新

**存储层接口**：`store.update_status(id, status) -> Task | None`

---

### F6: 删除任务 — `DELETE /tasks/{id}`

- [ ] 任务存在时删除并返回 `204 No Content`
- [ ] 任务不存在返回 `404`

**存储层接口**：`store.delete_task(id) -> bool`

---

## 错误响应格式

所有错误响应统一格式：

```json
{ "error": "描述信息" }
```

建议的错误消息：
- `"title is required"` — title 为空
- `"invalid status"` — status 不是合法值
- `"task not found"` — ID 不存在

---

## 测试扩展

`tests/conftest.py` 提供了测试辅助工具。已提供 4 个基础tests（在 `tests/python/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
