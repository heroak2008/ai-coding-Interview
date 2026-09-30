# log-analyzer (Node.js)

Web 访问日志分析命令行工具。

## 快速开始

```powershell
# 环境初始化（推荐双击同目录 setup.cmd，自动校验 Node.js 版本）
# 手动方式: npm install

# 分析访问日志
node E:\Code\leetcode\log-analyzer\nodejs\index.js summary access.log
node E:\Code\leetcode\log-analyzer\nodejs\index.js top access.log --by ip
node E:\Code\leetcode\log-analyzer\nodejs\index.js errors access.log
node E:\Code\leetcode\log-analyzer\nodejs\index.js stats access.log
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── log.js           # 数据模型：LogEntry（已实现）
├── storage/
│   └── logparser.js     # 存储层：封装日志文件读取和行解析（已实现）
├── commands/
│   └── analyze.js       # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempLogFile 临时日志文件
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
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
