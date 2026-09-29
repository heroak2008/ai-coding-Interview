# L1: 分组统计

## 需求描述

新增 `--group-by category|payment` 选项，按指定维度对消费记录分组统计。

## 输入

> 以下命令以 Python 为例。Java 请用 `mvn exec:java -Dexec.args="..."`，Node.js 请用 `node main.js ...`，参数名跨语言一致。

```bash
python main.py analyze --input expenses.csv --group-by category
```

## 输出契约

在基线输出基础上新增 `groups` 字段：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "groups": [
    {
      "name": "shopping",
      "total": 700.00,
      "count": 3,
      "avgAmount": 233.33
    },
    {
      "name": "food",
      "total": 321.50,
      "count": 7,
      "avgAmount": 45.93
    },
    {
      "name": "transport",
      "total": 290.00,
      "count": 3,
      "avgAmount": 96.67
    },
    {
      "name": "entertainment",
      "total": 225.00,
      "count": 2,
      "avgAmount": 112.50
    }
  ]
}
```

## 验收标准

1. `--group-by category` 按消费分类分组，`name` 字段为分类名（如 "food"、"transport"）
2. `--group-by payment` 按支付方式分组，`name` 字段为支付方式名（如 "cash"、"credit_card"）
3. 不使用 `--group-by` 时输出与基线完全一致（无 groups 字段）
4. 分组键不存在的记录（如空字符串分类）归入 "unknown" 组
5. groups 按 total 降序排列，total 相同时按 name 升序排列