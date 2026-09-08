# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: select — 选择列 — `python main.py select --csv file --columns col1,col2`
加载 CSV 文件，解析 `--columns` 参数并验证列名存在，按指定顺序输出对齐表格；非法列名时输出错误并 `sys.exit(2)`。

### F2: filter — 条件过滤 — `python main.py filter --csv file --where "col=val,col2>val2"`
加载 CSV 文件并解析 `--where` 条件（支持 `=`、`>`、`<`、`>=`、`<=`），多个条件以 AND 连接，数值优先数值比较，输出过滤后的对齐表格。

### F3: sort — 按列排序 — `python main.py sort --csv file --by col --order asc|desc`
加载 CSV 文件，按指定列排序（数值优先数值排序），验证列名和排序方向合法性，输出排序后的对齐表格。

### F4: stats — 列统计 — `python main.py stats --csv file [--column col]`
加载 CSV 文件，对数值列输出 count/min/max/mean（**输出标签固定使用英文 `count`/`min`/`max`/`mean`**），对文本列输出 value counts 降序分布；可指定单列或全部列。

### F5: group — 分组聚合 — `python main.py group --csv file --by col [--agg col2]`
加载 CSV 文件，按 `--by` 列分组，输出每个分组的行数；指定 `--agg col2` 时，若 col2 为数值列，每组额外输出该列的 mean/min/max。校验 `--by` 和 `--agg` 列名存在性（非法列名 exit(2)）。分组与聚合逻辑需在命令层自行实现。

### F6: filter 支持 `!=` 操作符 — `python main.py filter --csv file --where "col!=val"`
`--where` 新增合法操作符 `!=`（不等于），与其他操作符（=、>、<、>=、<=）一样参与多条件 AND；注意解析顺序——必须先匹配 `!=`、`>=`、`<=` 再匹配 `=`、`<`、`>`，否则会被截获误判。数值优先数值比较规则不变。

### F7: aggregate — 数值聚合 — `python main.py aggregate --csv file --column col --op avg|sum|count [--group-by col2]`
加载 CSV 文件，对 `--column` 指定的数值列做聚合：`--op` 必填，合法值为 `avg`（均值）、`sum`（求和）、`count`（行数）；数值结果保留两位小数（`count` 输出整数）。未指定 `--group-by` 时对全表输出一行 `<op>(<column>) = <值>`；指定 `--group-by col2` 时先按 col2 分组，再输出每组一行的对齐表格（组值 + 聚合结果）。校验 `--column` / `--group-by` 列名存在性与 `--op` 合法性（非法列名或非法操作符均 `sys.exit(2)`）。聚合逻辑需在命令层自行实现。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempCSV` 上下文管理器（创建包含 8 行测试数据的临时 CSV）。

`tests/python/` 目录中已提供 7 个基础验收用例。

请在本项目中至少扩展至 **12 个以上测试用例**，覆盖边界场景。
