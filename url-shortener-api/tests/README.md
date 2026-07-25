# tests

本目录提供两个语言版本的基础验收脚本，仅覆盖 **4 个核心用例**：

1. 创建短链 + 302 重定向成功
2. 访问不存在的短码返回 404
3. 自定义短码冲突返回 409
4. 删除短链成功

## 候选人须知

这些脚本**不是完整的测试**。你需要在此基础上自行扩展，至少补充以下场景：

- 创建短链时非法 URL 返回 400
- 点击计数（重定向 N 次后 clicks == N）
- 获取短链详情不增加点击数
- 更新短链（PATCH）成功 / 短码不存在返回 404
- TTL 过期后重定向返回 404
- 列出所有短链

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
