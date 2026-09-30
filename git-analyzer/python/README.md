# git-analyzer (Python)

Git 仓库分析命令行工具。

## 快速开始

```powershell
# 初始化环境
setup.cmd（双击）或 .\setup.ps1

# 进入任意 git 仓库目录
cd E:\projects\my-repo

# 运行分析命令
python E:\Code\leetcode\git-analyzer\python\main.py summary
python E:\Code\leetcode\git-analyzer\python\main.py authors
python E:\Code\leetcode\git-analyzer\python\main.py authors --sort name
python E:\Code\leetcode\git-analyzer\python\main.py files --limit 10
python E:\Code\leetcode\git-analyzer\python\main.py commits --author Alice --since 2025-01-01
```

## 项目结构

```
python/
├── main.py              # CLI 入口，argparse 子命令注册
├── models/
│   └── report.py        # 数据模型：Commit, AuthorStats, FileStats, Summary
├── storage/
│   └── gitlog.py        # 存储层：封装 git log 子进程调用（已实现）
├── commands/
│   └── analyze.py       # 命令处理函数（待实现）
├── tests/
│   └── conftest.py      # 测试辅助：TempRepo 临时仓库
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `summary [--format text\|json]` | 仓库概览统计 |
| `authors [--sort commits\|name] [--since Y] [--until Z] [--format text\|json]` | 作者提交排行 |
| `files [--sort changes\|name] [--limit N] [--format text\|json]` | 文件变更排行 |
| `commits [--author X] [--since Y] [--until Z] [--limit N] [--grep W] [--format text\|json]` | 提交历史查询 |

## 运行测试

```powershell
pytest python/tests/ -v
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
