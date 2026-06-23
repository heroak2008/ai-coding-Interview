# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: select — 选择列 — `python main.py select --csv file --columns col1,col2`

- [ ] 调用 `store.load(args.csv)` 加载 CSV 文件
- [ ] 解析 `--columns` 参数（逗号分隔）
- [ ] 验证列名存在，任一列名不存在则输出 `"错误: column 'xxx' not found"` 并 `sys.exit(2)`
- [ ] 按指定顺序输出对齐的表格（列宽自适应）

**存储层接口**：`store.load(filepath) -> Table`、`store.get_columns() -> list[str]`、`store.get_rows() -> list[dict[str, str]]`

**输出示例**：
```
name     age
Alice    30
Bob      25
Charlie  35
Diana    28
Eve      22
```

---

### F2: filter — 条件过滤 — `python main.py filter --csv file --where "col=val,col2>val2"`

- [ ] 调用 `store.load(args.csv)` 加载 CSV 文件
- [ ] 解析 `--where` 条件（格式: `"col=val,col2>val2"`，逗号分隔多个条件）
- [ ] 支持操作符: `=`、`>`、`<`、`>=`、`<=`
- [ ] 多个条件用 AND 逻辑连接
- [ ] 比较时尝试将值转为数字比较；数字转换失败则按字符串比较
- [ ] 列名或操作符非法时输出 `"错误: invalid column or operator in where clause"` 并 `sys.exit(2)`
- [ ] 无匹配行时输出 `"No rows match the filter."`
- [ ] 输出过滤后的表格（对齐列）

**存储层接口**：`store.load(filepath) -> Table`、`store.get_columns() -> list[str]`、`store.get_rows() -> list[dict[str, str]]`

**输出示例**：
```
name     age  city      score
Alice    30   Beijing   85
Charlie  35   Beijing   78
```

---

### F3: sort — 按列排序 — `python main.py sort --csv file --by col --order asc|desc`

- [ ] 调用 `store.load(args.csv)` 加载 CSV 文件
- [ ] 验证 `--by` 列名存在，列名不存在则 `"错误: column 'xxx' not found"` 并 `sys.exit(2)`
- [ ] `--order` 非法值（非 asc/desc）输出 `"错误: invalid order value 'xxx'"` 并 `sys.exit(2)`
- [ ] 按 `--by` 列排序，列值可转数字时按数值排序，否则按字符串排序
- [ ] 输出排序后的表格

**存储层接口**：`store.load(filepath) -> Table`、`store.get_rows() -> list[dict[str, str]]`

**输出示例**（desc）：
```
name     age  city         score
Eve      22   Shanghai     95
Bob      25   Shanghai     92
Diana    28   Guangzhou    88
Alice    30   Beijing      85
Charlie  35   Beijing      78
```

---

### F4: stats — 列统计 — `python main.py stats --csv file [--column col]`

- [ ] 调用 `store.load(args.csv)` 加载 CSV 文件
- [ ] 如果指定 `--column`，验证列存在；不指定则对所有列计算统计
- [ ] 列名不存在时输出 `"错误: column 'xxx' not found"` 并 `sys.exit(2)`
- [ ] 对数值列（所有值均可转为 float）：输出 count、min、max、mean（保留 2 位小数）
- [ ] 对文本列（或含非数字值的列）：输出各值的出现次数（value counts），按次数降序排列
- [ ] 输出格式参考规格说明

**存储层接口**：`store.load(filepath) -> Table`、`store.get_columns() -> list[str]`、`store.get_rows() -> list[dict[str, str]]`

**输出示例**（单数值列）：
```
Column: score
  Count: 5
  Min:   78.00
  Max:   95.00
  Mean:  87.60
```

**输出示例**（单文本列）：
```
Column: city
  Beijing:    2
  Shanghai:   2
  Guangzhou:  1
```

---

## 退出码约定

| 退出码 | 含义 |
|--------|------|
| 0 | 正常完成 |
| 1 | 运行时错误（如文件不存在） |
| 2 | 参数错误（非法列名、非法操作符、非法 order 值） |

---

## 测试扩展

`tests/conftest.py` 提供了 `TempCSV` 上下文管理器（创建包含 5 行测试数据的临时 CSV）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
