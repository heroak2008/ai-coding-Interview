# AI Coding 机试题库

> 本仓库包含用于面试的 AI Coding 机试题，每道题包含预初始化项目和专属验收工具。

---

## 目录结构

```
.
├── README.md                    # 本文件
├── 面试官指南.md                  # 面试流程、追问题库 + 打分表（🖥️自动/👤人工）
├── .gitignore
├── auto-judgement/                     # 共享评分框架（各考题引用）
│   └── base_checker.py
│
├── task-manager-api/            # 考题 1：任务管理 API
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py       # 引用根auto-judgement/base_checker.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # FastAPI 预初始化项目
│   └── nodejs/                  # Express 预初始化项目
│
├── git-analyzer/                # 考题 2：Git 仓库分析 CLI
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py       # 引用根auto-judgement/base_checker.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # Python CLI 预初始化项目
│   └── nodejs/                  # Node.js CLI 预初始化项目
│
├── csv-query/                   # 考题 3：CSV 查询 CLI 工具
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # Python CLI 预初始化项目
│   └── nodejs/                  # Node.js CLI 预初始化项目
│
├── key-value-store/             # 考题 4：键值存储 REST API
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # FastAPI 预初始化项目
│   └── nodejs/                  # Express 预初始化项目
│
├── json-diff/                   # 考题 5：JSON 深度比较 CLI 工具
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # Python CLI 预初始化项目
│   └── nodejs/                  # Node.js CLI 预初始化项目
│
├── todo-cli/                    # 考题 6：待办事项 CLI 工具（JSON 持久化）
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # Python CLI 预初始化项目
│   └── nodejs/                  # Node.js CLI 预初始化项目
│
├── log-analyzer/                # 考题 7：Web 访问日志分析 CLI 工具
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── auto-judgement/
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   └── nodejs/
│   ├── python/                  # Python CLI 预初始化项目
│   └── nodejs/                  # Node.js CLI 预初始化项目
│
└── url-shortener-api/           # 考题 8：URL 短链 REST API
    ├── 题目说明.md
    ├── 进阶扩展.md
    ├── auto-judgement/
    │   └── auto_score.py
    ├── tests/
    │   ├── python/
    │   └── nodejs/
    ├── python/                  # FastAPI 预初始化项目
    └── nodejs/                  # Express 预初始化项目
```

## 考题总览

| 考题 | 目录 | 类型 | 难度 | 预计工时 |
|---|---|---|---|---|
| Task Manager API | `task-manager-api/` | REST API | 中等 | 30–45 min |
| Git Analyzer | `git-analyzer/` | CLI 工具 | 中等 | 30–45 min |
| CSV Query | `csv-query/` | CLI 工具 | 中等 | 30–45 min |
| Key-Value Store | `key-value-store/` | REST API | 中等 | 30–45 min |
| JSON Diff | `json-diff/` | CLI 工具 | 中等 | 30–45 min |
| Log Analyzer | `log-analyzer/` | CLI 工具 | 中等 | 30–45 min |
| Todo CLI | `todo-cli/` | CLI 工具 | 中等 | 30–45 min |
| URL Shortener API | `url-shortener-api/` | REST API | 中等 | 30–45 min |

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
# 在任意 git 仓库目录中运行
cd path/to/any/git/repo

# Python
python E:\Code\leetcode\git-analyzer\python\main.py summary

# Node.js
node E:\Code\leetcode\git-analyzer\nodejs\index.js summary

# === csv-query（CLI 工具）===
# Python
python E:\Code\leetcode\csv-query\python\main.py select --csv data.csv --columns name,age

# Node.js
node E:\Code\leetcode\csv-query\nodejs\index.js select --csv data.csv --columns name,age

# === key-value-store（REST API）===
# Python
cd key-value-store/python
.\setup.ps1
.venv\Scripts\activate
uvicorn main:app --reload --port 3000

# Node.js
cd key-value-store/nodejs
npm install
node index.js

# === json-diff（CLI 工具）===
# Python
python E:\Code\leetcode\json-diff\python\main.py diff file1.json file2.json

# Node.js
node E:\Code\leetcode\json-diff\nodejs\index.js diff file1.json file2.json

# === todo-cli（CLI 工具）===
# Python
python E:\Code\leetcode\todo-cli\python\main.py add "买牛奶"
python E:\Code\leetcode\todo-cli\python\main.py list

# Node.js
node E:\Code\leetcode\todo-cli\nodejs\index.js add "买牛奶"
node E:\Code\leetcode\todo-cli\nodejs\index.js list

# === log-analyzer（CLI 工具）===
# Python
python E:\Code\leetcode\log-analyzer\python\main.py summary access.log

# Node.js
node E:\Code\leetcode\log-analyzer\nodejs\index.js summary access.log

# === url-shortener-api（REST API）===
# Python
cd url-shortener-api/python
.\setup.ps1
.venv\Scripts\activate
uvicorn main:app --reload --port 3000

# Node.js
cd url-shortener-api/nodejs
npm install
node index.js
```

## tests

```bash
# === task-manager-api ===
cd task-manager-api/tests/nodejs && npm install
BASE_URL=http://localhost:3000 node acceptance-test.js
cd task-manager-api/tests/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py

# === git-analyzer ===
cd git-analyzer/tests/python && pip install -r ../../python/requirements.txt
python acceptance_test.py

# === csv-query ===
cd csv-query/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === key-value-store ===
cd key-value-store/tests/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py

# === json-diff ===
cd json-diff/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === todo-cli ===
cd todo-cli/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === log-analyzer ===
cd log-analyzer/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === url-shortener-api ===
cd url-shortener-api/tests/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py
```

验收脚本仅覆盖 4 个核心用例，候选人需自行扩展。
