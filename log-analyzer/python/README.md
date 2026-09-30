# log-analyzer (Python)

Web 访问日志分析命令行工具。

## 快速开始

```powershell
# 初始化环境
setup.cmd（双击）或 .\setup.ps1

# 分析访问日志
python E:\Code\leetcode\log-analyzer\python\main.py summary access.log
python E:\Code\leetcode\log-analyzer\python\main.py top access.log --by ip
python E:\Code\leetcode\log-analyzer\python\main.py errors access.log
python E:\Code\leetcode\log-analyzer\python\main.py stats access.log
```

## 项目结构

```
python/
├── main.py              # CLI 入口，argparse 子命令注册
├── models/
│   └── log.py           # 数据模型：LogEntry（已实现）
├── storage/
│   └── logparser.py     # 存储层：封装日志文件读取和行解析（已实现）
├── commands/
│   └── analyze.py       # 命令处理函数（待实现）
├── tests/
│   └── conftest.py      # 测试辅助：TempLogFile 临时日志文件
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `summary logfile` | 总体统计摘要（请求总数、唯一 IP、错误数、总流量） |
| `top logfile --by ip` | Top N 排行（按 IP 或路径） |
| `errors logfile` | 错误请求列表（4xx/5xx） |
| `stats logfile` | 状态码分布统计 |

## 运行测试

```powershell
pytest python/tests/ -v
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
