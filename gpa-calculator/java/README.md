# gpa-calculator (Java)

> 环境要求: JDK 17+（推荐双击 setup.cmd 自动校验；或用 mvnw.cmd，无需预装 Maven）

GPA 计算器命令行工具。

## 快速开始

```bash
mvn compile
mvn exec:java -Dexec.args="calc"
mvn exec:java -Dexec.args="detail --semester 2024-Fall"
mvn exec:java -Dexec.args="predict --plan \"OS:4:A,Net:3:B\""
mvn exec:java -Dexec.args="rank"
```

## 项目结构

```
src/main/java/com/interview/gpa/
├── Main.java
├── models/
│   ├── Course.java
│   └── GPAReport.java
├── storage/
│   └── GPAStore.java       # 存储层（已实现）
└── commands/
    └── GpaCommands.java     # 命令处理（待实现）
```

## AI Usage

请在 README 中说明你使用了哪些 AI 工具、关键 Prompt 和采纳理由。