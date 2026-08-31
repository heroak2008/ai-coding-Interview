# 习惯打卡 CLI 工具

## 项目说明

这是一个预初始化的习惯打卡 CLI 工具项目。环境依赖和基础代码框架已搭建好，请阅读 `题目说明.md` 和 `FEATURES.md` 了解需要补全的功能。

## 项目结构

```
python/
├── main.py              # CLI 入口（已实现）
├── models/
│   └── habit.py         # 数据模型（已实现）
├── storage/
│   └── habitstore.py    # 存储层（已实现，需阅读理解）
├── commands/
│   └── habit.py         # 命令处理函数（需补全）
├── tests/
│   └── conftest.py      # 测试辅助（已实现）
├── FEATURES.md          # 功能清单
└── requirements.txt     # 依赖（无外部依赖）
```

## 运行方式

```bash
cd python
python main.py add --name "背单词" --target 30
python main.py checkin --habit "背单词"
python main.py streak --habit "背单词"
python main.py report --period week
```

## AI Usage

请在完成开发后，在此说明：
- 使用了哪些 AI 工具
- 关键 Prompt 内容
- AI 生成代码中你修改了哪些部分
- 如何验证 AI 输出的正确性