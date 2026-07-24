# AI Coding 机试题库

> 本仓库包含用于面试的 AI Coding 机试题，每道题包含预初始化项目和专属验收工具。

---

## 目录结构

```
.
├── README.md                    # 本文件
├── 题目规划.md                   # 新6道题目规划文档
├── 面试官指南.md                  # 面试流程、追问题库 + 打分表（🖥️自动/👤人工）
├── .gitignore
├── auto-judgement/                     # 共享评分框架（各考题引用）
│   └── base_checker.py
│
├── event-scheduler/              # 考题 1：事件调度器 REST API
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
├── log-parser/                   # 考题 2：日志解析器 CLI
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
├── json-transformer/             # 考题 3：JSON 转换器 CLI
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
├── inventory-manager/            # 考题 4：库存管理器 REST API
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
├── env-file-manager/             # 考题 5：环境变量管理器 CLI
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
└── expense-tracker/              # 考题 6：记账分析器 CLI（逐级闯关）
    ├── 题目说明.md
    ├── 进阶扩展.md
    ├── change-requests/          # L1/L2/L3 按难度分级的需求变更单
    ├── auto-judgement/
    │   └── auto_score.py
    ├── sample-data/              # 示例 CSV 数据
    └── python/                   # 完整可运行的 Python 基线
```

## 考题总览

| 考题 | 目录 | 类型 | 核心特色 | 难度 | 预计工时 |
|---|---|---|---|---|---|
| Event Scheduler | `event-scheduler/` | REST API | tick 时间推进 + 3态状态机 | 中等 | 30–45 min |
| Log Parser | `log-parser/` | CLI 工具 | 日志解析 + 错误模式聚合 | 中等 | 30–45 min |
| JSON Transformer | `json-transformer/` | CLI 工具 | JSON 查询转换 + 嵌套路径 | 中等 | 30–45 min |
| Inventory Manager | `inventory-manager/` | REST API | 库存预留扣减 + 自动状态判定 | 中等 | 30–45 min |
| Env File Manager | `env-file-manager/` | CLI 工具 | .env 解析 + 差异比较 + 合并策略 | 中等 | 30–45 min |
| Expense Tracker | `expense-tracker/` | CLI 逐级闯关 | 逐级需求变更（分组→预算→重复检测） | L1 必做 → L2/L3 拔高 | 标准 30 min |

## 考题详情

### 考题 1：Event Scheduler（事件调度器）

**类型**：REST API | **技术栈**：Python/FastAPI 或 Node.js/Express

管理定时事件，支持创建、查询、更新、删除事件，以及通过 tick 机制推进时间触发到期事件。

**数据模型**：Event(id, name, description, triggerAt, status[scheduled/triggered/completed], createdAt, updatedAt)

**6 个接口**：

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/events` | 创建事件 (201) |
| `GET` | `/events` | 查询事件列表（`?status=` 过滤） |
| `GET` | `/events/{id}` | 获取事件详情 |
| `PATCH` | `/events/{id}` | 更新事件 |
| `DELETE` | `/events/{id}` | 删除事件 (204) |
| `POST` | `/events/tick` | 推进时间，触发到期事件 |

**核心考察点**：
- tick 请求体格式需阅读存储层代码发现
- 状态转换合法性（非法转换返回 400）
- `GET /events` 与 `GET /events/{id}` 路由顺序陷阱

---

### 考题 2：Log Parser（日志解析器）

**类型**：CLI 工具 | **技术栈**：Python/argparse 或 Node.js

解析应用日志文件，统计日志级别分布、提取错误模式、生成时间线统计。

**数据模型**：LogEntry(timestamp, level, message, source), LevelStats, ErrorPattern, TimeBucket

**4 个子命令**：

| 命令 | 功能 |
|---|---|
| `parse <file>` | 解析日志，输出结构化条目 |
| `stats <file> [--level LEVEL]` | 统计各级别日志数量 |
| `errors <file> [--pattern REGEX] [--limit N]` | 提取错误模式 |
| `timeline <file> [--interval 1m|1h|1d]` | 时间线分布统计 |

**核心考察点**：
- `--pattern` 默认值为 `ERROR|Exception|Failed`（需阅读代码发现）
- `--level` 非法值校验
- 空文件/全无效行处理

---

### 考题 3：JSON Transformer（JSON 转换器）

**类型**：CLI 工具 | **技术栈**：Python/argparse 或 Node.js

对 JSON 数据执行查询转换操作：选择字段、条件过滤、嵌套扁平化、文件合并。

**数据模型**：TransformResult(format, data, stats), FlattenOptions(separator, maxDepth)

**4 个子命令**：

| 命令 | 功能 |
|---|---|
| `select <file> --fields a,b,c` | 选择字段输出（支持嵌套路径 `user.name`） |
| `filter <file> --where "status=active,age!=0"` | 条件过滤行（仅 `=` 和 `!=`） |
| `flatten <file> [--separator .] [--max-depth N]` | 嵌套对象扁平化 |
| `merge <file1> <file2>` | 合并两个 JSON（覆盖策略） |

**核心考察点**：
- 嵌套路径访问（点号路径，不存在返回 null）
- filter 表达式解析（值类型自动推断）
- flatten 的 `--max-depth` 行为

---

### 考题 4：Inventory Manager（库存管理器）

**类型**：REST API | **技术栈**：Python/FastAPI 或 Node.js/Express

管理商品库存，支持创建商品、预留库存（直接扣减）、补货，以及自动状态判定。

**数据模型**：Item(id, name, quantity, reorderThreshold, status[in_stock/low_stock/out_of_stock], createdAt, updatedAt)

**6 个接口**：

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/items` | 创建商品 (201) |
| `GET` | `/items` | 查询商品列表（`?status=` 过滤） |
| `GET` | `/items/{id}` | 获取商品详情 |
| `POST` | `/items/{id}/reserve` | 预留库存（body: `{"quantity": int}`） |
| `PATCH` | `/items/{id}/restock` | 补货（body: `{"quantity": int}`） |
| `DELETE` | `/items/{id}` | 删除商品 (204) |

**核心考察点**：
- 库存不足返回 422
- `POST /items/{id}/reserve` 路由冲突陷阱
- 自动状态判定（无需手动设置 status）

---

### 考题 5：Env File Manager（环境变量管理器）

**类型**：CLI 工具 | **技术栈**：Python/argparse 或 Node.js

管理 .env 环境变量文件，支持解析、差异比较、合并和格式校验。

**数据模型**：EnvEntry(key, value, is_quoted, line_number), EnvDiff, MergeResult, ValidationResult

**4 个子命令**：

| 命令 | 功能 |
|---|---|
| `parse <file>` | 解析 .env 文件，输出结构化键值对 |
| `diff <file1> <file2>` | 比较两个 .env 文件的差异 |
| `merge <file1> <file2> [--strategy overwrite|skip]` | 合并两个 .env 文件 |
| `validate <file>` | 校验 .env 文件格式合法性 |

**核心考察点**：
- 引号处理（解析后不含引号，输出时需还原）
- `merge --strategy` 默认值为 `overwrite`
- `validate` 校验规则（无 `=` 号、空键名、重复键）

---

### 考题 6：Expense Tracker（记账分析器 — 逐级闯关）

**类型**：CLI 逐级闯关 | **技术栈**：Python/argparse（仅 Python 版本）

在已完整可运行的基线上逐级完成需求变更。基线功能：解析 CSV 记账记录，统计总支出。

**数据模型**：Expense(id, date, amount, category, description, paymentMethod), Summary(total, count, dateRange, avgAmount)

**三级需求变更**：

| 级别 | 变更内容 | 核心要求 |
|---|---|---|
| **L1** | 分组统计 | 新增 `--group-by category|payment`，输出 groups 数组 |
| **L2** | 预算对比与趋势 | 新增 `--budget <json>` 预算对比 + `--trend monthly|weekly` 趋势分析 |
| **L3** | 重复检测与溢出告警 | 新增 `--dedup` 重复消费检测 + `--overflow` 分类预算溢出告警 |

**核心考察点**：
- L1：分组键不存在的处理
- L2：预算 JSON 格式、缺失月份处理
- L3：重复判定逻辑、`--overflow` 与 `--budget` 联动
- 回归测试：高级别变更不能破坏低级别功能

## 公共 vs 考题专属

| 类型 | 内容 | 位置 |
|---|---|---|
| 公共 | 面试流程、评分标准、追问、Checklist | 根目录 |
| 考题专属 | 题目描述、预初始化代码、验收脚本、进阶扩展或分级需求变更单 | 各考题目录内 |

新增考题只需在根目录下新建一个目录，其他考题不受影响。

## 快速启动

```bash
# === event-scheduler（REST API）===
# Python
cd event-scheduler/python
pip install -r requirements.txt
uvicorn main:app --reload --port 3000

# Node.js
cd event-scheduler/nodejs
npm install
node index.js

# === log-parser（CLI 工具）===
# Python
python log-parser/python/main.py parse app.log

# Node.js
node log-parser/nodejs/index.js parse app.log

# === json-transformer（CLI 工具）===
# Python
python json-transformer/python/main.py select --fields name,age data.json

# Node.js
node json-transformer/nodejs/index.js select --fields name,age data.json

# === inventory-manager（REST API）===
# Python
cd inventory-manager/python
pip install -r requirements.txt
uvicorn main:app --reload --port 3000

# Node.js
cd inventory-manager/nodejs
npm install
node index.js

# === env-file-manager（CLI 工具）===
# Python
python env-file-manager/python/main.py parse .env

# Node.js
node env-file-manager/nodejs/index.js parse .env

# === expense-tracker（CLI 逐级闯关）===
cd expense-tracker/python
pip install -r requirements.txt
python main.py analyze --input expenses.csv
```

## 验收测试

```bash
# === event-scheduler ===
cd event-scheduler/tests/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py

# === log-parser ===
cd log-parser/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === json-transformer ===
cd json-transformer/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === inventory-manager ===
cd inventory-manager/tests/python && pip install -r requirements.txt
BASE_URL=http://localhost:3000 python acceptance_test.py

# === env-file-manager ===
cd env-file-manager/tests/python && pip install -r requirements.txt
python acceptance_test.py

# === expense-tracker（基线回归）===
cd expense-tracker/python
python -m pytest tests/
```

前 5 道题的验收脚本仅覆盖 4 个核心用例，候选人需自行扩展。Expense Tracker 使用累计行为评分器，按 baseline → L1 → L2 → L3 逐级验收。
