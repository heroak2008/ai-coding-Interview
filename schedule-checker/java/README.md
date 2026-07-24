# schedule-checker (Java)

日程冲突检测命令行工具。

## 快速开始

```bash
mvn compile
mvn exec:java -Dexec.args="check --date 2025-01-15 --start 09:00 --end 10:00"
mvn exec:java -Dexec.args="add --title 高数 --date 2025-01-15 --start 08:00 --end 09:30"
mvn exec:java -Dexec.args="free --date 2025-01-15"
mvn exec:java -Dexec.args="week"
```

## 项目结构

```
src/main/java/com/interview/schedule/
├── Main.java
├── models/
│   ├── Schedule.java
│   └── ConflictResult.java
├── storage/
│   └── ScheduleStore.java    # 存储层（已实现）
└── commands/
    └── ScheduleCommands.java # 命令处理（待实现）
```

## AI Usage

请在 README 中说明你使用了哪些 AI 工具、关键 Prompt 和采纳理由。