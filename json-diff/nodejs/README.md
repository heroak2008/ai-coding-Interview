# json-diff (Node.js)

JSON 深度对比命令行工具。

## 快速开始

```powershell
# 环境初始化（推荐双击同目录 setup.cmd，自动校验 Node.js 版本）
# 手动方式: npm install

# 比较两个 JSON 文件
node E:\Code\leetcode\json-diff\nodejs\index.js diff a.json b.json
node E:\Code\leetcode\json-diff\nodejs\index.js keys a.json b.json
node E:\Code\leetcode\json-diff\nodejs\index.js summary a.json b.json
node E:\Code\leetcode\json-diff\nodejs\index.js strict a.json b.json
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── diff.js          # 数据模型：DiffType, DiffEntry, DiffResult（已实现）
├── storage/
│   └── jsonloader.js    # 存储层：封装 JSON 文件读取和深度比较（已实现）
├── commands/
│   └── diff.js          # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempJSONPair 临时文件对
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `diff file1 file2` | 深度比较两个 JSON 文件，输出所有差异 |
| `keys file1 file2` | 比较两个 JSON 文件的顶层键 |
| `summary file1 file2` | 差异统计摘要（新增/删除/修改/类型不匹配计数） |
| `strict file1 file2` | 类型严格的深度比较（字符串 "1" ≠ 数字 1） |

比较语义须与 JSON 规范一致：对象键书写顺序不敏感、null 与缺键区分、嵌套类型不匹配以点号路径报告（见 FEATURES.md F9/F10）。

## 运行测试

```powershell
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
