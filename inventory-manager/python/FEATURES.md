# Inventory Manager API — 功能清单

## 接口

| # | 方法 | 路径 | 功能 | 状态 |
|---|---|---|---|---|
| F1 | POST | /items | 创建商品 | ❌ |
| F2 | GET | /items | 查询商品列表 | ❌ |
| F3 | GET | /items?status=xxx | 按状态过滤 | ❌ |
| F4 | GET | /items/{id} | 获取商品详情 | ❌ |
| F5 | POST | /items/{id}/reserve | 预留库存 | ❌ |
| F6 | PATCH | /items/{id}/restock | 补货 | ❌ |
| F7 | DELETE | /items/{id} | 删除商品 | ❌ |

> 候选人实现后请将 ❌ 改为 ✅