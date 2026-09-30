# proc-monitor (Node.js)

进程资源监控命令行工具，采集指定进程的 cpu/mem/fd/thread 指标，提供详情、排行、告警、总览、统计能力。

## 快速开始

```powershell
# 安装依赖（无外部依赖，仅 node:test 用于测试）
# 推荐双击同目录 setup.cmd 自动初始化；手动方式:
npm install

# 监控单个进程
node index.js inspect 1001

# 一组进程按内存排行
node index.js top 1001,1002,1004 --by memory --limit 2

# 阈值告警
node index.js alerts 1001,1002,1004 --mem 500 --fd 1000 --thread 50
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── metrics.js      # 数据模型：ProcessMetrics, Alert
├── storage/
│   └── procstore.js     # 采集层：封装 /proc 读取 + FakeProcStore（已实现）
├── commands/
│   └── monitor.js       # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：FakeProcStore 固定指标夹具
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
node ..\tests\nodejs\acceptance-test.js

# 单元测试（进程内注入 FakeProcStore）
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
