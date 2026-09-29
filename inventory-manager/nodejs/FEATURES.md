# Inventory Manager API — 功能清单

> 请阅读现有代码后，按以下需求补全路由处理器。
> 每完成一项请将 ❌ 改为 ✅。

---

## 通用约定

- **状态自动判定**：商品状态由存储层根据 `quantity` 与 `reorderThreshold` 自动计算并更新，路由层**不要**手动设置 status：
  - `in_stock`：`quantity > reorderThreshold`
  - `low_stock`：`0 < quantity <= reorderThreshold`
  - `out_of_stock`：`quantity = 0`
- **字段命名**：内部字段使用 snake_case（`reorder_threshold`/`created_at`/`updated_at`，见 `storage/itemstore.js`），对外 API 契约要求 **camelCase**（`reorderThreshold`/`createdAt`/`updatedAt`）。请对照 `题目说明.md` 的 Item 字段定义核对响应字段名。
- **错误响应**：统一使用 `{ "error": "..." }` 格式。错误码语义参照 HTTP 惯例与存储层方法返回值推导（`storage/itemstore.js` 各方法注释标明返回的 error 字符串）。
- **数量校验**：预留与补货的 `quantity` 必须为正整数。

---

## 功能列表

### F1: 创建商品 — `POST /items`
解析请求体中的 `name`、`quantity`、`reorderThreshold`，调用存储层创建商品，返回 201 及完整商品对象（camelCase 字段）。

### F2: 查询商品列表 — `GET /items`
返回商品列表及数量。

### F3: 按状态过滤 — `GET /items?status=xxx`
支持可选 `?status` 查询参数（`in_stock` / `low_stock` / `out_of_stock`）过滤列表；非法状态值返回 422。

### F4: 获取商品详情 — `GET /items/{id}`
商品存在返回 200 及完整对象，不存在返回 404（含 `error` 字段）。

### F5: 预留库存 — `POST /items/{id}/reserve`
请求体 `{ "quantity": n }`。库存充足时扣减 quantity 并返回 200 及更新后的商品对象（status 自动重判）；商品不存在返回 404；库存不足返回 422；数量非法（非正整数）返回 422。

### F6: 补货 — `PATCH /items/{id}/restock`
请求体 `{ "quantity": n }`。补货增加 quantity 并返回 200 及更新后的商品对象（status 自动重判）；商品不存在返回 404；数量非法返回 422。

### F7: 删除商品 — `DELETE /items/{id}`
商品存在时删除并返回 204，不存在返回 404。

---

## 测试扩展

已有基础验收用例（在题库侧验收脚本中）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景（库存不足、恰好清空、负数数量、不存在的 ID 等）。

---

## 接口状态总表

| # | 方法 | 路径 | 功能 | 状态 |
|---|---|---|---|---|
| F1 | POST | /items | 创建商品 | ❌ |
| F2 | GET | /items | 查询商品列表 | ❌ |
| F3 | GET | /items?status=xxx | 按状态过滤 | ❌ |
| F4 | GET | /items/{id} | 获取商品详情 | ❌ |
| F5 | POST | /items/{id}/reserve | 预留库存 | ❌ |
| F6 | PATCH | /items/{id}/restock | 补货 | ❌ |
| F7 | DELETE | /items/{id} | 删除商品 | ❌ |
