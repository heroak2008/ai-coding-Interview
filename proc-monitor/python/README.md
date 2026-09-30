# proc-monitor (Python)

进程资源监控命令行工具，采集指定进程的 cpu/mem/fd/thread 指标，提供详情、排行、告警、总览、统计能力。

## 快速开始

```powershell
# 初始化环境
setup.cmd（双击）或 .\setup.ps1

# 监控单个进程
python main.py inspect 1001

# 一组进程按内存排行
python main.py top 1001,1002,1004 --by memory --limit 2

# 阈值告警
python main.py alerts 1001,1002,1004 --mem 500 --fd 1000 --thread 50
```

## 项目结构

```
python/
├── main.py              # CLI 入口，argparse 子命令注册
├── models/
│   └── metrics.py       # 数据模型：ProcessMetrics, Alert
├── storage/
│   └── procstore.py     # 采集层：封装 /proc 读取 + FakeProcStore（已实现）
├── commands/
│   └── monitor.py       # 命令处理函数（待实现）
├── tests/
│   └── conftest.py      # 测试辅助：FakeProcStore 固定指标夹具
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `inspect <pid>` | 单进程指标详情 |
| `top <pids> --by memory\|fd\|thread [--limit N]` | 按指标排行 |
| `alerts <pids> [--mem M] [--fd F] [--thread T]` | 阈值告警 |
| `summary <pids>` | 一组进程总览 |
| `stats <pids> --by memory\|fd\|thread` | 指标分布统计 |

## 运行测试

```powershell
# 验收测试（子进程，使用 FakeProcStore）
python ..\tests\python\acceptance_test.py

# 单元测试（进程内注入 FakeProcStore）
pytest python/tests/ -v
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
