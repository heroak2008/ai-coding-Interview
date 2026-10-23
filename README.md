# AI Coding 机试题库

本仓库是一套用于现场 AI Coding 面试的多语言题库，每道题包含预初始化项目和专属验收工具，重点评估候选人的需求拆解、代码阅读、AI 协作、实现验证和工程判断能力，而不只考察最终代码是否运行。

## 题目索引

| 题目 | 类型 | 语言 | 评分方式 |
|---|---|---|---|
| Task Manager API | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| Key-Value Store | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| URL Shortener API | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| Git Analyzer | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| CSV Query | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| JSON Diff | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| Todo CLI | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| Log Analyzer | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| Log Parser | CLI | Python, Node.js, Java | 独立语言工程 + 统一黑盒验收 |
| HTTP Latency Monitor | 增量需求变更 CLI | Python | 隔离候选包 + 分级黑盒评分 |
| Incremental Parser | CLI / 解析器 | Python, Go | 静态检查 + 隐藏验收 |
| Schema Validator | SDK | Python, Go | 静态检查 + 隐藏验收 |
| Communication Tool | 通信与协议 | C, Python | 编译测试 |
| Diff Tool | 算法与格式化 | C, Python | 编译测试 |
| Rent Agent LLM Contract | Agent 可靠性改造 | Python 标准库 | 离线 mock 评分 |
| Proc Monitor | CLI 工具 | Python, Node.js | 静态检查 + 黑盒验收 |
| Cron Doctor | CLI 工具 | Python, Node.js | 静态检查 + 黑盒验收 |
| GPA Calculator | CLI 工具 | Java, Python, Node.js | 静态检查 + 黑盒验收 |
| Habit Tracker | CLI 工具 | Java, Python, Node.js | 静态检查 + 黑盒验收 |

机器可读的完整索引位于 [`challenges.json`](challenges.json)，面试流程和观察维度见 [`面试官指南.md`](面试官指南.md)。

## 使用方式

1. 面试官根据技术栈和目标级别选择题目，**选题前先查 [`题目使用记录.md`](题目使用记录.md)，避免向不同候选人重复使用同一道题**；确定后在使用记录中登记。
2. 只向候选人提供对应的候选项目，不要暴露 `auto-judgement`、`进阶扩展.md` 或模拟面试记录。
3. 候选人先运行基线、阅读已有模型和存储层，再实现 `FEATURES.md` 中的需求。
4. 面试结束后，由面试官在隔离环境运行题目自己的评分入口。
5. 自动评分只覆盖可机器验证部分，最终结论必须结合人工观察。

## 公共 vs 考题专属

| 类型 | 内容 | 位置 |
|---|---|---|
| 公共 | 面试流程、评分标准、追问、Checklist | 根目录 |
| 考题专属 | 题目描述、预初始化代码、验收脚本、进阶扩展或分级需求变更单 | 各考题目录内 |

新增考题只需在根目录下新建一个目录，并同步更新 [`challenges.json`](challenges.json)，其他考题不受影响。

## 快速启动

```bash
# === event-scheduler（REST API）===
# Python
cd event-scheduler/python
.\setup.cmd / setup.ps1
.venv\Scripts\activate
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
.\setup.cmd / setup.ps1
.venv\Scripts\activate
uvicorn main:app --reload --port 3000

# Node.js
cd url-shortener-api/nodejs
npm install
node index.js

# === http-latency-monitor（CLI 需求变更）===
# 基线直接运行（详见题目内 题目说明.md）
python http-latency-monitor\python\main.py analyze --input http-latency-monitor\fixtures\baseline.jsonl

# === proc-monitor（CLI 工具）===
# 验收脚本通过环境变量 PROC_MONITOR_FAKE=1 注入 FakeProcStore 固定指标，保证可复现
# Python
cd proc-monitor/python
.\setup.cmd / setup.ps1
PROC_MONITOR_FAKE=1 python main.py inspect 1001          # Windows 用 $env:PROC_MONITOR_FAKE=1

# Node.js
cd proc-monitor/nodejs
npm install
PROC_MONITOR_FAKE=1 node index.js inspect 1001

# === cron-doctor（CLI 工具）===
# crontab 是静态文件 + --from 显式 UTC 参数，触发时间完全可复现，无需注入
# Python
cd cron-doctor/python
.\setup.cmd / setup.ps1
python main.py next mycrontab 2 --from 2026-01-01T00:00:00Z --count 5

# Node.js
cd cron-doctor/nodejs
npm install
node index.js next mycrontab 2 --from 2026-01-01T00:00:00Z --count 5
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

# === http-latency-monitor（面试官打包，含基线自动检查）===
python http-latency-monitor\scripts\prepare_candidate.py --output <独立目录>
# 面试后隐藏评分
python http-latency-monitor\scripts\score_candidate.py --candidate-root <候选包目录>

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

标准 REST/CLI 题的验收脚本仅覆盖核心用例，候选人需自行扩展。HTTP Latency Monitor 使用累计行为评分器，按 baseline → L1 → L2 → L3 逐级验收。proc-monitor 的采集层可注入（环境变量 `PROC_MONITOR_FAKE=1` 或 `set_test_store()`），验收脚本据此复现固定指标，不依赖真实进程。cron-doctor 的可复现性来自静态 crontab 夹具 + 显式 `--from` UTC 参数，触发时间完全确定；并禁用 croniter/cron-parser 等定时库（auto_score 静态强制）。

## 仓库维护

仓库完整性检查由 `.github\workflows\repository-integrity.yml` 执行，包括题目清单、Python/Node.js 语法、Go 编译和 C 编译。贡献规范见 [`CONTRIBUTING.md`](CONTRIBUTING.md)，安全问题报告方式见 [`SECURITY.md`](SECURITY.md)。

本仓库目前未声明开源许可证；在仓库所有者明确许可前，不应假定代码可在仓库之外复制、修改或重新发布。
