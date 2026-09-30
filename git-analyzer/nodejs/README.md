# git-analyzer (Node.js)

Git 仓库分析命令行工具。

## 快速开始

```powershell
# 安装依赖（无外部依赖，仅 node:test 用于测试）
# 推荐双击同目录 setup.cmd 自动初始化；手动方式:
npm install

# 进入任意 git 仓库目录
cd E:\projects\my-repo

# 运行分析命令
node E:\Code\leetcode\git-analyzer\nodejs\index.js summary
node E:\Code\leetcode\git-analyzer\nodejs\index.js authors
node E:\Code\leetcode\git-analyzer\nodejs\index.js authors --sort name
node E:\Code\leetcode\git-analyzer\nodejs\index.js files --limit 10
node E:\Code\leetcode\git-analyzer\nodejs\index.js commits --author Alice --since 2025-01-01
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── report.js        # 数据模型：Commit, AuthorStats, FileStats, Summary
├── storage/
│   └── gitlog.js        # 存储层：封装 git log 子进程调用（已实现）
├── commands/
│   └── analyze.js       # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempRepo 临时仓库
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
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
