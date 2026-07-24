# syllabus-parser (Java)

课程大纲解析命令行工具。

## 快速开始

```bash
mvn compile
mvn exec:java -Dexec.args="parse --file syllabus.txt"
mvn exec:java -Dexec.args="calendar"
mvn exec:java -Dexec.args="conflict"
mvn exec:java -Dexec.args="export --format json"
```

## 项目结构

```
src/main/java/com/interview/syllabus/
├── Main.java
├── models/
│   ├── Deadline.java
│   └── SyllabusInfo.java
├── storage/
│   └── SyllabusStore.java     # 存储层（已实现）
└── commands/
    └── SyllabusCommands.java  # 命令处理（待实现）
```

## AI Usage

请在 README 中说明你使用了哪些 AI 工具、关键 Prompt 和采纳理由。