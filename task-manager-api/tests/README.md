# tests

本目录提供两个语言版本的基础验收脚本，仅覆盖 **4 个核心用例**：

1. 创建任务成功
2. 拒绝空 title
3. 更新任务状态成功
4. 删除任务成功

## 候选人须知

这些脚本**不是完整的测试**。你需要在此基础上自行扩展，至少补充以下场景：

- 查询任务列表
- 按状态过滤（合法状态）
- 非法状态过滤返回 400
- 更新非法状态返回 400
- 更新不存在的任务返回 404
- 删除不存在的任务返回 404

**这也是考察点之一**：看你是否有测试意识，是否会主动补充边界用例。

## 使用方式

### Node.js

```bash
cd nodejs
npm install
BASE_URL=http://localhost:3000 node acceptance-test.js
```

### Python

```bash
cd python
pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py
```

如果候选人使用其他端口，修改 `BASE_URL` 环境变量即可。
