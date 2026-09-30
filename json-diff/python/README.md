# json-diff (Python)

JSON 深度对比命令行工具。

## 快速开始

```powershell
# 初始化环境
setup.cmd（双击）或 .\setup.ps1

# 比较两个 JSON 文件
python E:\Code\leetcode\json-diff\python\main.py diff a.json b.json
python E:\Code\leetcode\json-diff\python\main.py keys a.json b.json
python E:\Code\leetcode\json-diff\python\main.py summary a.json b.json
python E:\Code\leetcode\json-diff\python\main.py strict a.json b.json
```

## 项目结构

```
python/
├── main.py              # CLI 入口，argparse 子命令注册
├── models/
│   └── diff.py          # 数据模型：DiffType, DiffEntry, DiffResult（已实现）
├── storage/
│   └── jsonloader.py    # 存储层：封装 JSON 文件读取和深度比较（已实现）
├── commands/
│   └── diff.py          # 命令处理函数（待实现）
├── tests/
│   └── conftest.py      # 测试辅助：TempJSONPair 临时文件对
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
pytest python/tests/ -v
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
