# csv-query (Python)

CSV 查询命令行工具，提供类 SQL 的子命令操作 CSV 文件。

## 快速开始

```powershell
# 初始化环境
setup.cmd（双击）或 .\setup.ps1

# 运行查询命令
python E:\Code\leetcode\csv-query\python\main.py select --csv data.csv --columns name,age
python E:\Code\leetcode\csv-query\python\main.py filter --csv data.csv --where "age>25"
python E:\Code\leetcode\csv-query\python\main.py sort --csv data.csv --by score --order desc
python E:\Code\leetcode\csv-query\python\main.py stats --csv data.csv --column score
```

## 项目结构

```
python/
├── main.py              # CLI 入口，argparse 子命令注册
├── models/
│   └── table.py         # 数据模型：Table, StatsResult
├── storage/
│   └── csvstore.py      # 存储层：封装 CSV 文件读取（已实现）
├── commands/
│   └── query.py         # 命令处理函数（待实现）
├── tests/
│   └── conftest.py      # 测试辅助：TempCSV 临时 CSV 文件
├── FEATURES.md          # 功能需求清单
└── README.md            # 本文件
```

## 命令

| 命令 | 说明 |
|------|------|
| `select --csv file --columns col1,col2` | 选择指定列输出 |
| `filter --csv file --where "col=val,..."` | 按条件过滤行 |
| `sort --csv file --by col --order asc\|desc` | 按列排序 |
| `stats --csv file [--column col]` | 列统计分析 |

## 运行测试

```powershell
pytest python/tests/ -v
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
