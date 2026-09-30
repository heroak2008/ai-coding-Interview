# incremental-parser

> 环境要求: Go 1.21+（推荐双击 setup.cmd 自动校验环境）

增量协议解析 CLI 工具 — Go 实现

## 运行

```bash
go run main.go parse events.log
go run main.go stats events.log
```

## 项目结构

```
go/
├── main.go              # CLI 入口
├── models/              # 数据模型
│   └── parsed_event.go  # ParsedEvent 定义
├── parsers/             # 解析器
│   ├── base_parser.go   # Parser 接口定义
│   └── plain_parser.go  # 纯文本格式解析器（已实现）
├── commands/            # 命令处理
│   └── parse_cmd.go     # parse/stats 命令（待实现）
└── tests/               # 测试
```