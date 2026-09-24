# tests

本目录提供两个语言版本的基础验收脚本，覆盖 **7 个核心用例**：

1. 创建短链 + 302 重定向成功
2. 访问不存在的短码返回 404
3. 自定义短码冲突返回 409
4. 删除短链成功
5. SHORTENER_SEED 碰撞不覆盖（每次创建前重置同一 seed，两次创建应得到不同短码，且两条记录共存、第一条原 URL 不被覆盖）
6. 点击统计（重定向 3 次后 `GET /stats/{code}` 返回 clicks == 3）
7. 按域名过滤（`GET /urls?domain=`）

## 候选人须知

这些脚本**不是完整的测试**。你需要在此基础上自行扩展，至少补充以下场景：

- 创建短链时非法 URL 返回 400
- 点击计数（重定向 N 次后 clicks == N）
- 获取短链详情不增加点击数
- 更新短链（PATCH）成功 / 短码不存在返回 404
- TTL 过期后重定向返回 404
- 列出所有短链
- `SHORTENER_SEED` 下短码序列可预期（如 seed=1000 时首码为 base62(1000)）

**这也是考察点之一**：看你是否有测试意识，是否会主动补充边界用例。

## 测试支持端点

验收用例 5 依赖预置的 `PUT /__test__/seed` 端点（body `{"seed": 1000}` 注入起点、
`{"seed": null}` 恢复默认），等价于设置 `SHORTENER_SEED` 环境变量后重启服务。
该端点是预置测试基础设施，**请勿删除**，否则相关用例无法运行。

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
