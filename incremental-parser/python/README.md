# incremental-parser

增量协议解析 CLI 工具 — Python 实现

## 运行

```bash
python main.py parse events.log
python main.py stats events.log
```

## 项目结构

```
python/
├── main.py              # CLI 入口
├── models/              # 数据模型
│   └── parsed_event.py  # ParsedEvent 定义
├── parsers/             # 解析器
│   ├── base_parser.py   # BaseParser 抽象基类
│   └── plain_parser.py  # 纯文本格式解析器（已实现）
├── commands/            # 命令处理
│   └── parse_cmd.py     # parse/stats 命令（待实现）
└── tests/               # 测试
    └── conftest.py       # 测试辅助
```