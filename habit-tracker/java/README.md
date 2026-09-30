# habit-tracker (Java)

> 环境要求: JDK 17+（推荐双击 setup.cmd 自动校验；或用 mvnw.cmd，无需预装 Maven）

习惯打卡命令行工具。

## 快速开始

```bash
# 编译
mvn compile

# 运行（示例）
mvn exec:java -Dexec.args="add --name 背单词 --target 30"
mvn exec:java -Dexec.args="checkin --habit 背单词"
mvn exec:java -Dexec.args="streak --habit 背单词"
mvn exec:java -Dexec.args="report --period week"
```

## 项目结构

```
src/main/java/com/interview/habit/
├── Main.java              # 入口 + 参数解析
├── models/
│   ├── Habit.java          # 习惯模型
│   └── CheckIn.java        # 打卡记录模型
├── storage/
│   └── HabitStore.java     # 存储层（已实现）
└── commands/
    └── HabitCommands.java  # 命令处理（待实现）
```

## AI Usage

请在 README 中说明你使用了哪些 AI 工具、关键 Prompt 和采纳理由。