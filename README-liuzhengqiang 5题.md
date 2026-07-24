# AI Coding 机试题库（校园版）

> 本仓库包含面向大学毕业生的 AI Coding 机试题，每道题包含预初始化项目（Python / Node.js / Java 三语言）和专属验收工具。题目场景贴近校园生活，难度递进合理。

---

## 目录结构

```
.
├── 面试官指南.md                  # 面试流程、追问题库 + 打分表
├── habit-tracker/                # 考题 1：习惯打卡 CLI
│   ├── 题目说明.md
│   ├── 进阶扩展.md
│   ├── 面试官专用.md
│   ├── auto-judgement/
│   │   ├── base_checker.py
│   │   └── auto_score.py
│   ├── tests/
│   │   ├── python/
│   │   ├── nodejs/
│   │   └── java/
│   ├── python/                    # Python CLI 预初始化项目
│   ├── nodejs/                    # Node.js CLI 预初始化项目
│   └── java/                      # Java Maven 预初始化项目
│
├── gpa-calculator/                # 考题 2：GPA 计算器 CLI
│   ├── ...（结构同上）
│
├── secondhand-market/             # 考题 3：闲置转让 API
│   ├── ...（结构同上，python/nodejs 为 FastAPI/Express，java 为 Spring Boot）
│
├── schedule-checker/              # 考题 4：日程冲突检测 CLI
│   ├── ...（结构同上）
│
└── syllabus-parser/               # 考题 5：课程大纲解析 CLI
    ├── ...（结构同上）
```

## 考题总览

| 考题 | 目录 | 类型 | 难度 | 核心技术动作 | 隐藏陷阱 | 预计工时 |
|---|---|---|---|---|---|---|
| 习惯打卡 CLI | `habit-tracker/` | CLI 工具 | 低 | 连续序列计算 | 重复打卡拒绝、streak断天归零、完成率分母 | 25–35 min |
| GPA 计算器 CLI | `gpa-calculator/` | CLI 工具 | 低-中 | 加权计算/推导 | pass_fail课程不参与GPA、重修取最高成绩 | 25–40 min |
| 闲置转让 API | `secondhand-market/` | REST API | 中 | 受约束状态机 | 状态转换路径约束、预留超时释放、仅available可删除 | 30–45 min |
| 日程冲突检测 CLI | `schedule-checker/` | CLI 工具 | 中 | 时间区间运算 | 相邻时段不算冲突、日期格式严格校验、add不拒绝冲突 | 30–45 min |
| 课程大纲解析 CLI | `syllabus-parser/` | CLI 工具 | 中-高 | 数据格式转换 | 相对日期识别、日期归一化、截止日期冲突检测 | 35–50 min |

## 公共 vs 考题专属

| 类型 | 内容 | 位置 |
|---|---|---|
| 公共 | 面试流程、评分标准、追问、Checklist | 根目录 `面试官指南.md` |
| 考题专属 | 题目描述、预初始化代码、验收脚本、进阶扩展、面试官专用观察点 | 各考题目录内 |

新增考题只需在根目录下新建一个目录，其他考题不受影响。

## 快速启动

```bash
# === 习惯打卡 CLI ===
# Python
python habit-tracker/python/main.py add --name "背单词" --target 30
# Node.js
node habit-tracker/nodejs/index.js add --name "背单词" --target 30
# Java
cd habit-tracker/java && mvn compile && mvn exec:java "-Dexec.args=add --name 背单词 --target 30"

# === GPA 计算器 CLI ===
python gpa-calculator/python/main.py calc
node gpa-calculator/nodejs/index.js calc

# === 闲置转让 API ===
# Python
cd secondhand-market/python && uvicorn main:app --reload --port 8000
# Node.js
cd secondhand-market/nodejs && npm install && node index.js
# Java
cd secondhand-market/java && mvn package -DskipTests && java -jar target/secondhand-market-1.0.jar

# === 日程冲突检测 CLI ===
python schedule-checker/python/main.py check --date 2025-12-01 --start 08:00 --end 09:00

# === 课程大纲解析 CLI ===
python syllabus-parser/python/main.py parse --file sample.txt --course "高等数学"
```

## 验收测试

```bash
# === 习惯打卡 CLI ===
cd habit-tracker/tests/python && python acceptance_test.py
cd habit-tracker/tests/nodejs && node acceptance-test.js
cd habit-tracker/tests/java && python acceptance_test.py

# === GPA 计算器 CLI ===
cd gpa-calculator/tests/python && python acceptance_test.py

# === 闲置转让 API（需先启动服务）===
cd secondhand-market/tests/python && BASE_URL=http://localhost:8000 python acceptance_test.py

# === 日程冲突检测 CLI ===
cd schedule-checker/tests/python && python acceptance_test.py

# === 课程大纲解析 CLI ===
cd syllabus-parser/tests/python && python acceptance_test.py
```

验收脚本仅覆盖 4 个核心用例，候选人需自行扩展至 8 个以上。

## 自动评分

```bash
cd <考题目录>/auto-judgement
python auto_score.py ../python         # Python 版
python auto_score.py ../nodejs         # Node.js 版
python auto_score.py ../java           # Java 版（自动编译）
python auto_score.py ../python --port 8000   # REST API 类需指定端口
```

脚本输出静态分析 + 动态验收两部分，自动计算建议评分。

### 环境要求

- Python 3.10+
- Node.js 18+
- JDK 21（设置 `JAVA_HOME` 环境变量）
- Maven 3.9+（设置 `MAVEN_HOME` 环境变量）
- Python 依赖：`requests`（REST API 验收用）