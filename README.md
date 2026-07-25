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
└── http-latency-monitor/        # 考题 6：HTTP 消息时延统计 CLI
    ├── 题目说明.md
    ├── 面试官指南.md
    ├── change-requests/         # L1/L2/L3 按难度分级的需求变更单
    ├── fixtures/                # 固定场景生成的脱敏 JSONL 数据
    ├── auto-judgement/          # 黑盒行为评分器
    ├── scripts/                 # PowerShell 一键运行、打包与评分脚本
    ├── tools/                   # 数据生成与候选包打包工具
    └── python/                  # 完整可运行的 Python 基线
│
└── proc-monitor/                # 考题 9：进程资源监控 CLI
    ├── 题目说明.md
    ├── 进阶扩展.md
    ├── auto-judgement/
    │   └── auto_score.py       # 引用根auto-judgement/base_checker.py
    ├── tests/
    │   ├── python/
    │   └── nodejs/
    ├── python/                  # Python CLI 预初始化项目（含可注入采集层）
    └── nodejs/                  # Node.js CLI 预初始化项目
│
└── cron-doctor/                 # 考题 10：crontab 校验与预测 CLI
    ├── 题目说明.md
    ├── 进阶扩展.md
    ├── auto-judgement/
    │   └── auto_score.py       # 引用根auto-judgement/base_checker.py（含禁库检查）
    ├── tests/
    │   ├── python/
    │   └── nodejs/
    ├── python/                  # Python CLI 预初始化项目
    └── nodejs/                  # Node.js CLI 预初始化项目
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
| HTTP Latency Monitor | `http-latency-monitor/` | CLI 逐级闯关 | L1 必做 → L2/L3 拔高 | 标准 30 min |
| Proc Monitor | `proc-monitor/` | CLI 工具 | 中等 | 30–45 min |
| Cron Doctor | `cron-doctor/` | CLI 工具 | 中等偏上 | 30–45 min |

## 公共 vs 考题专属

| 类型 | 内容 | 位置 |
|---|---|---|
| 公共 | 面试流程、评分标准、追问、Checklist | 根目录 |
| 考题专属 | 题目描述、预初始化代码、验收脚本、进阶扩展或分级需求变更单 | 各考题目录内 |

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
# === http-latency-monitor（CLI 需求变更）===
.\http-latency-monitor\scripts\check-baseline.ps1

# === proc-monitor（CLI 工具）===
# 验收脚本通过环境变量 PROC_MONITOR_FAKE=1 注入 FakeProcStore 固定指标，保证可复现
# Python
cd proc-monitor/python
.\setup.ps1
PROC_MONITOR_FAKE=1 python main.py inspect 1001          # Windows 用 $env:PROC_MONITOR_FAKE=1

# Node.js
cd proc-monitor/nodejs
npm install
PROC_MONITOR_FAKE=1 node index.js inspect 1001

# === cron-doctor（CLI 工具）===
# crontab 是静态文件 + --from 显式 UTC 参数，触发时间完全可复现，无需注入
# Python
cd cron-doctor/python
.\setup.ps1
python main.py next mycrontab 2 --from 2026-01-01T00:00:00Z --count 5

# Node.js
cd cron-doctor/nodejs
npm install
node index.js next mycrontab 2 --from 2026-01-01T00:00:00Z --count 5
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
# === http-latency-monitor（基线回归）===
.\http-latency-monitor\scripts\check-baseline.ps1

# === proc-monitor ===
cd proc-monitor/tests/python && pip install -r requirements.txt
python acceptance_test.py                      # 自动注入 PROC_MONITOR_FAKE=1
cd proc-monitor/tests/nodejs && npm install
node acceptance-test.js                         # 自动注入 PROC_MONITOR_FAKE=1

# === cron-doctor ===
cd cron-doctor/tests/python && pip install -r requirements.txt
python acceptance_test.py                      # 用 TempCrontab 固定夹具 + --from 基准时间
cd cron-doctor/tests/nodejs && npm install
node acceptance-test.js
```

前 5 道题的验收脚本仅覆盖 4 个核心用例，候选人需自行扩展。HTTP Latency Monitor 使用累计行为评分器，按 baseline → L1 → L2 → L3 逐级验收。proc-monitor 的采集层可注入（环境变量 `PROC_MONITOR_FAKE=1` 或 `set_test_store()`），验收脚本据此复现固定指标，不依赖真实进程。cron-doctor 的可复现性来自静态 crontab 夹具 + 显式 `--from` UTC 参数，触发时间完全确定；并禁用 croniter/cron-parser 等定时库（auto_score 静态强制）。
