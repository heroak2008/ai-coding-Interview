# L1: 分组统计

## 需求描述

新增 `--group-by category|payment` 选项，按指定维度对消费记录分组统计。

## 输入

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
      "name": "food",
      "total": 321.00,
      "count": 6,
      "avgAmount": 53.50
    },
    ...
  ]
}
```

## 验收标准

1. `--group-by category` 按消费分类分组
2. `--group-by payment` 按支付方式分组
3. 不使用 `--group-by` 时输出与基线完全一致（无 groups 字段）
4. 分组键不存在的记录（如空字符串分类）归入 "unknown" 组
5. groups 按 total 降序排列