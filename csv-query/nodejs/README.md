# csv-query (Node.js)

CSV 查询命令行工具，提供类 SQL 的子命令操作 CSV 文件。

## 快速开始

```powershell
# 安装依赖（无外部依赖，仅 node:test 用于测试）
# 推荐双击同目录 setup.cmd 自动初始化；手动方式:
npm install

# 运行查询命令
node E:\Code\leetcode\csv-query\nodejs\index.js select --csv data.csv --columns name,age
node E:\Code\leetcode\csv-query\nodejs\index.js filter --csv data.csv --where "age>25"
node E:\Code\leetcode\csv-query\nodejs\index.js sort --csv data.csv --by score --order desc
node E:\Code\leetcode\csv-query\nodejs\index.js stats --csv data.csv --column score
```

## 项目结构

```
nodejs/
├── index.js             # CLI 入口，命令路由
├── models/
│   └── table.js         # 数据模型：Table, StatsResult
├── storage/
│   └── csvstore.js      # 存储层：封装 CSV 文件读取（已实现）
├── commands/
│   └── query.js         # 命令处理函数（待实现）
├── tests/
│   └── conftest.js      # 测试辅助：TempCSV 临时 CSV 文件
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
node --test nodejs/tests/
```

## AI Usage

> （候选人请在此说明使用了哪些 AI 工具及使用方式）
