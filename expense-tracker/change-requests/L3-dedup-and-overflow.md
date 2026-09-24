# L3: 重复检测与溢出告警

## 需求描述

新增 `--dedup` 重复消费检测和 `--overflow` 分类预算溢出告警选项。

## 输入

> 以下命令以 Python 为例。Java 请用 `mvn exec:java -Dexec.args="..."`，Node.js 请用 `node main.js ...`，参数名跨语言一致。

```bash
python main.py analyze --input expenses.csv --dedup
python main.py analyze --input expenses.csv --budget '{"shopping":600}' --overflow
```

## 输出契约

### --dedup

在输出中新增 `duplicates` 字段：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "duplicates": [
    {
      "amount": 45.50,
      "category": "food",
      "date": "2024-01-05",
      "count": 2,
      "ids": ["1", "8"]
    }
  ]
}
```

### --overflow

在输出中新增 `overflow` 字段（需与 `--budget` 联动）：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "budget": [ ... ],
  "overflow": [
    {
      "category": "shopping",
      "budget": 600.00,
      "actual": 700.00,
      "overBudget": true,
      "overAmount": 100.00
    }
  ]
}
```

`overflow` 是 `budget` 结果中 `overBudget=true` 的子集，仅包含超支分类。

### 组合使用

`--dedup` 和 `--overflow` 可同时使用（`--overflow` 仍需 `--budget` 联动），输出同时包含 `duplicates` 和 `overflow` 字段：

```bash
python main.py analyze --input expenses.csv --budget '{"shopping":600}' --dedup --overflow
```

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "budget": [ ... ],
  "duplicates": [ ... ],
  "overflow": [ ... ]
}
```

## 验收标准

1. `--dedup` 检测同金额+同分类+同日的重复消费（在存储层实现：Python `detect_duplicates()`、Java/Node.js `detectDuplicates()`）
2. 重复组按 count 降序排列，count 相同时按 date 升序排列
3. `--overflow` 必须与 `--budget` 同时使用，否则报错退出（退出码 2，错误消息：`"--overflow requires --budget"`）
4. `--overflow` 仅输出超支分类的列表
5. L3 变更不能破坏 L1、L2 和基线功能