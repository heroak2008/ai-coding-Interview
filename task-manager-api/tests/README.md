# tests

本目录提供两个语言版本的基础验收脚本，覆盖 **7 个核心用例**：

1. 创建任务成功
2. 拒绝空 title（400 + error）
3. 更新任务内容（PATCH /tasks/{id}，含空 title 400、不存在 404）
4. 更新任务状态成功（含非法枚举 400）
5. 状态机约束：done 终态非法跃迁应 409
6. 关键词搜索（大小写不敏感，title + description，可组合过滤）
7. 删除任务成功（含删除后 404）

> 其中用例 5 依赖存储层状态机校验的正确性。

## 候选人须知

以上只是基础用例，我们期待你补充更多边界场景，例如：

- 查询任务列表
- 按状态过滤（合法状态）
- 非法状态过滤返回 400
- 排序参数（合法 / 非法）
- 关键词与过滤、排序组合
- 非法状态跃迁被拒绝后任务状态不被污染
- 删除不存在的任务返回 404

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
