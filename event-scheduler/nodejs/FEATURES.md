# Event Scheduler API — 功能清单

## 接口

| # | 方法 | 路径 | 功能 | 状态 |
|---|---|---|---|---|
| F1 | POST | /events | 创建事件 | ❌ |
| F2 | GET | /events | 查询事件列表 | ❌ |
| F3 | GET | /events?status=xxx | 按状态过滤 | ❌ |
| F4 | GET | /events/{id} | 获取单个事件 | ❌ |
| F5 | PATCH | /events/{id} | 更新事件 | ❌ |
| F6 | DELETE | /events/{id} | 删除事件 | ❌ |
| F7 | POST | /events/tick | 推进时间 | ❌ |

> 候选人实现后请将 ❌ 改为 ✅
