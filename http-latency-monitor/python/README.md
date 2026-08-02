# HTTP Latency Monitor（Python）

这是一个完整可运行的基线程序。它读取抓包工具已经解析好的 HTTP 消息记录，按 `requestId` 关联请求和响应，并输出时延汇总及事务明细。程序不负责读取 pcap，也不解析 HTTP/1.1 或 HTTP/2 的线上编码。

## 运行

只需要 Python 3.10+，无第三方运行依赖。

在候选包根目录运行累计公开验证：

```powershell
python .\scripts\verify_level.py --level baseline
```

在 `python/` 目录执行的等价底层命令为：

```powershell
python main.py analyze --input ..\fixtures\baseline.jsonl
```

标准输出是单个 JSON 对象：

```json
{
  "summary": {
    "completed": 1,
    "unmatched": 0,
    "invalid": 0,
    "latency": {"minMs": 120, "maxMs": 120, "avgMs": 120.0}
  },
  "transactions": [
    {
      "requestId": "req-001",
      "method": "POST",
      "apiName": "create-session",
      "source": "amf",
      "target": "smf",
      "requestTimestampMs": 1000,
      "responseTimestampMs": 1120,
      "statusCode": 201,
      "latencyMs": 120
    }
  ]
}
```

读取文件失败时程序返回非零退出码；单条坏数据不会终止分析，而是计入 `invalid`。

## 测试

候选包根目录的 `verify_level.py` 已经同时运行本命令和基线 CLI。如需只运行单元测试，可在 `python/` 目录执行底层命令：

```powershell
python -m unittest discover -s tests -v
```

## 目录

- `main.py`：CLI 入口
- `models/message.py`：消息模型与字段校验
- `storage/jsonl_loader.py`：JSONL 加载与坏行统计
- `services/analyzer.py`：关联与时延统计
- `tests/`：纯标准库单元测试及 CLI 测试

具体字段和基线边界见 [FEATURES.md](FEATURES.md)。面试时先完成 L1；L1 完整通过且有余力时，再按顺序继续 L2、L3。
