# tests

本目录提供两个语言版本的基础验收脚本，覆盖 **7 个核心用例**：

1. 创建事件成功（含 camelCase 字段契约：triggerAt/createdAt/updatedAt）
2. 拒绝空 name / 缺失 name（400）
3. 获取单个事件 + 不存在 404
4. 列表查询 + 按状态过滤（含非法状态 400/422）
5. tick 触发到期事件（含 triggerAt == now 边界、幂等性）
6. PATCH 更新 + 状态机约束（triggered → completed 合法、scheduled → completed 拒绝）
7. 删除事件（含删除后 404、重复删除 404）

> tick 用例通过请求体注入固定的 `now` 值控制时间推进，不依赖 sleep。

## 候选人须知

以上只是基础用例，我们期待你补充更多边界场景，例如：

- 更新 triggerAt 到未来时间后状态保持
- 更新不存在字段 / 空请求体的 PATCH 行为
- tick 返回体的结构（触发了哪些事件）
- 列表为空时的响应
- 创建时缺失 triggerAt 的 422/400 行为

**这也是考察点之一**：看你是否有测试意识，是否会主动补充边界用例。

## 运行方式

先启动候选服务，然后设置 `BASE_URL` 环境变量（默认 `http://localhost:3000`）：

```bash
# Python
pip install -r tests/python/requirements.txt
python tests/python/acceptance_test.py

# Node.js
cd tests/nodejs && npm install && cd ../..
node tests/nodejs/acceptance-test.js
```
