# expense-tracker (Java)

记账追踪器 CLI — Java 实现。

> 环境要求: JDK 17+（推荐双击 setup.cmd 自动校验；或用 mvnw.cmd，无需预装 Maven）

## 快速开始

```powershell
# 双击 setup.cmd，或:
mvnw.cmd compile
mvnw.cmd exec:java "-Dexec.args=analyze --input ../sample-data/expenses.csv"
```

## 项目结构

```
java/
├── src/main/java/expensetracker/   # 分层骨架（model/service/storage）
├── pom.xml
├── mvnw.cmd                        # Maven Wrapper（无需预装 Maven）
└── FEATURES.md                     # 功能需求清单
```

功能需求与 L1-L3 闯关说明见题目根目录 `题目说明.md` 与 `change-requests/`。
