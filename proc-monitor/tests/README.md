# proc-monitor 验收测试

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

验收脚本以**子进程**方式运行 CLI，通过环境变量 `PROC_MONITOR_FAKE=1`
让 CLI 进程使用 `FakeProcStore` 的固定指标（4 个进程：worker-a 正常 /
worker-b fd 超限 / worker-c 僵尸 / worker-d 内存超限），从而保证测试可复现、
不依赖真实系统进程。

候选人扩展测试时，既可继续在 `acceptance_test.py` 中加子进程用例，
也可在 `python/tests/` 或 `nodejs/tests/` 下写进程内单元测试（用
`set_test_store(FakeProcStore())` / `setTestStore(new FakeProcStore())` 注入）。
