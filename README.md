# AI Coding 机试题库

> 本仓库包含用于面试的 AI Coding 机试题，每道题包含预初始化项目和专属验收工具。

---

## 目录结构

```
.
├── README.md                    # 本文件
├── 面试官指南.md                  # 面试流程、追问题库 + 打分表（🖥️自动/👤人工）
├── .gitignore
│
├── task-manager-api/            # 考题 1：任务管理 API
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── 评审脚本/
│   │   └── auto_score.py
│   ├── 验收测试/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # FastAPI 预初始化项目
│   └── nodejs/                  # Express 预初始化项目
│
└── git-analyzer/                # 考题 2：Git 仓库分析 CLI
    ├── 题目说明.md
    ├── 进阶扩展.md
    ├── 评审脚本/
    │   └── auto_score.py
    ├── 验收测试/
    │   ├── python/
    │   └── nodejs/
    ├── python/                  # Python CLI 预初始化项目
    └── nodejs/                  # Node.js CLI 预初始化项目
```

## 考题总览

| 考题 | 目录 | 类型 | 难度 | 预计工时 |
|---|---|---|---|---|
| Task Manager API | `task-manager-api/` | REST API | 中等 | 30–50 min |
| Git Analyzer | `git-analyzer/` | CLI 工具 | 中等 | 30–50 min |

## 公共 vs 考题专属

| 类型 | 内容 | 位置 |
|---|---|---|
| 公共 | 面试流程、评分标准、追问、Checklist | 根目录 |
| 考题专属 | 题目描述、预初始化代码、验收脚本、进阶扩展 | 各考题目录内 |

新增考题只需在根目录下新建一个目录，其他考题不受影响。

## 快速启动

```bash
# === task-manager-api（REST API）===
# Python
cd task-manager-api/python
.\setup.ps1
.venv\Scripts\activate
uvicorn main:app --reload --port 3000

# Node.js
cd task-manager-api/nodejs
npm install
node index.js

# === git-analyzer（CLI 工具）===
# 在对面的 git 仓库目录中运行
cd path/to/any/git/repo

# Python
python E:\Code\leetcode\git-analyzer\python\main.py summary

# Node.js
node E:\Code\leetcode\git-analyzer\nodejs\index.js summary
```

## 验收测试

```bash
# === task-manager-api ===
cd task-manager-api/验收测试/nodejs && npm install
BASE_URL=http://localhost:3000 node acceptance-test.js
cd task-manager-api/验收测试/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py

# === git-analyzer ===
cd git-analyzer/验收测试/python && pip install -r ../../python/requirements.txt
python acceptance_test.py
```

验收脚本仅覆盖 4 个核心用例，候选人需自行扩展。
