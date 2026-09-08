# cron-doctor 验收测试

本目录存放跨语言的验收测试，分别覆盖 Python 与 Node.js 实现。

## 运行方式

```bash
# Python
cd tests/python && pip install -r requirements.txt
python acceptance_test.py

# Node.js
cd tests/nodejs && npm install
node acceptance-test.js
```

## 测试机制

验收脚本以**子进程**方式运行 CLI，使用 `TempCrontab` 固定夹具（7 条目覆盖
通配符/范围/步进/月日宏/2月30无效/日周OR/@宏）和基准时间
`BASE_FROM = 2026-01-01T00:00:00Z`。crontab 是静态文件、`--from` 是显式参数，
触发时间完全确定，测试在任意机器任意时刻都可复现。

4 个基础用例编码的关键陷阱：
- 用例 2: dow 范围 1-5（周末跳过）
- 用例 3: 日/周 OR 语义（13 号 OR 周一，13 号是周二——区分 OR 与 AND）
- 用例 4: 非法字段 → exit 2

候选人扩展测试时，既可继续在 `acceptance_test.py` 中加子进程用例，
也可在 `python/tests/` 或 `nodejs/tests/` 下写进程内单元测试。
