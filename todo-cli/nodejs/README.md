# todo-cli (Node.js)

带 JSON 文件持久化的待办事项命令行工具。

## 快速开始

```powershell
# 安装依赖（无外部依赖）
npm install

# 管理待办事项
node E:\Code\leetcode\todo-cli\nodejs\index.js add "买牛奶"
node E:\Code\leetcode\todo-cli\nodejs\index.js list
node E:\Code\leetcode\todo-cli\nodejs\index.js done 1
node E:\Code\leetcode\todo-cli\nodejs\index.js remove 1
node E:\Code\leetcode\todo-cli\nodejs\index.js search 牛奶
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── todo.js          # 数据模型：Priority, TodoItem, TodoList（已实现）
├── storage/
│   └── todostore.js     # 存储层：封装 JSON 数据文件读写和 CRUD（已实现）
├── commands/
│   └── todo.js          # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempTodoFile 临时数据文件
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `add "title"` | 添加一条待办事项 |
| `list` | 列出所有待办事项 |
| `done <id>` | 标记待办为已完成 |
| `remove <id>` | 删除待办事项 |
| `search <keyword>` | 按标题关键词搜索 |

所有命令支持 `--file` 指定数据文件（默认 `todos.json`）。

## 运行测试

```powershell
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
