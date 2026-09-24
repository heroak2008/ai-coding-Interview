# L2: 预算对比与趋势

## 需求描述

新增 `--budget <json>` 预算对比和 `--trend monthly|weekly` 趋势分析选项。

## 输入

> 以下命令以 Python 为例。Java 请用 `mvn exec:java -Dexec.args="..."`，Node.js 请用 `node main.js ...`，参数名跨语言一致。

```bash
python main.py analyze --input expenses.csv --budget '{"food":500,"transport":300}'
python main.py analyze --input expenses.csv --trend monthly
```

> **注意**：`--budget` 参数为 JSON 字符串。在 Windows CMD/PowerShell 中需使用双引号并转义内部引号，如 `--budget "{\"food\":500,\"transport\":300}"`；在 Linux/macOS 或 Git Bash 中可使用单引号包裹。

## 输出契约

### --budget

在输出中新增 `budget` 字段：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "budget": [
    {
      "category": "food",
      "budget": 500.00,
      "actual": 321.50,
      "overBudget": false,
      "overAmount": 0.00
    },
    ...
  ]
}
```

### --trend

在输出中新增 `trend` 字段：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "trend": [
    {
      "period": "2024-01",
      "total": 1091.00,
      "count": 10
    },
    {
      "period": "2024-02",
      "total": 445.50,
      "count": 5
    }
  ]
}
```

`--trend weekly` 按周分组，period 格式为 ISO 周年（如 `2024-W01`、`2024-W05`）：

```json
"trend": [
  { "period": "2024-W01", "total": 246.00, "count": 4 },
  { "period": "2024-W02", "total": 255.00, "count": 2 },
  { "period": "2024-W03", "total": 230.00, "count": 2 },
  { "period": "2024-W04", "total": 360.00, "count": 2 },
  { "period": "2024-W05", "total": 90.00, "count": 1 },
  { "period": "2024-W06", "total": 120.50, "count": 2 },
  { "period": "2024-W07", "total": 200.00, "count": 1 },
  { "period": "2024-W08", "total": 35.00, "count": 1 }
]
```

### 组合使用

`--budget` 和 `--trend` 可同时使用，输出同时包含 `budget` 和 `trend` 字段：

```json
{
  "summary": { ... },
  "expenses": [ ... ],
  "budget": [ ... ],
  "trend": [ ... ]
}
```

## 验收标准

1. `--budget` 接受 JSON 字符串，格式为 `{"category": budget_amount}`
2. 超支项 `overBudget` 为 true，`overAmount` 为超出金额
3. 预算中未覆盖的分类不纳入对比；消费中存在但预算中未定义的分类同样不纳入对比
4. `--trend monthly` 按月分组，`--trend weekly` 按周分组
5. 缺失月份/周不填充，直接跳过
6. L2 变更不能破坏 L1 和基线功能