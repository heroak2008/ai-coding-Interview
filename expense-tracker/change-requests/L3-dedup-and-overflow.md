# L3: 重复检测与溢出告警

## 需求描述

新增 `--dedup` 重复消费检测和 `--overflow` 分类预算溢出告警选项。

## 输入

```bash
python main.py analyze --input expenses.csv --dedup
python main.py analyze --input expenses.csv --budget '{"food":500}' --overflow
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
      "category": "food",
      "budget": 500.00,
      "actual": 321.00,
      "overBudget": false
    }
  ]
}
```

## 验收标准

1. `--dedup` 检测同金额+同分类+同日的重复消费（存储层 `detect_duplicates()` 实现）
2. 重复组按 count 降序排列
3. `--overflow` 必须与 `--budget` 同时使用，否则报错退出
4. `--overflow` 仅输出超支分类的列表
5. L3 变更不能破坏 L1、L2 和基线功能