# cron-doctor (Node.js)

crontab 校验与预测命令行工具，校验表达式合法性、预测未来触发时间、检测任务重叠。

## 快速开始

```powershell
# 安装依赖（无外部依赖，仅 node:test 用于测试）
# 推荐双击同目录 setup.cmd 自动初始化；手动方式:
npm install

# 校验 crontab
node index.js lint mycrontab

# 预测第 2 条目未来 5 次触发时间
node index.js next mycrontab 2 --from 2026-01-01T00:00:00Z --count 5

# 重叠检测
node index.js overlaps mycrontab --from 2026-01-01T00:00:00Z --duration 30 --window 168
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── entry.js         # 数据模型：CronEntry
├── storage/
│   └── cronstore.js     # 解析层：crontab 文件读取 + 字段解析（已实现）
├── commands/
│   └── doctor.js         # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempCrontab 固定夹具
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `lint <file>` | 校验表达式合法性 |
| `list <file>` | 解析展示所有条目 |
| `next <file> <entry> --from T --count N` | 未来 N 次触发时间 |
| `stats <file> --from T --window H` | 频率分布（窗口内触发次数） |
| `overlaps <file> --from T --duration M --window H` | 重叠检测 |

## 运行测试

```powershell
# 验收测试（子进程，使用 TempCrontab 固定夹具）
node ..\tests\nodejs\acceptance-test.js

# 单元测试
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
