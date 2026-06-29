# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: select — 选择列 — `node index.js select --csv file --columns col1,col2`
加载 CSV 文件，解析 `--columns` 参数并验证列名存在，按指定顺序输出对齐表格；非法列名时输出错误并 `process.exit(2)`。

### F2: filter — 条件过滤 — `node index.js filter --csv file --where "col=val,col2>val2"`
加载 CSV 文件并解析 `--where` 条件（支持 `=`、`>`、`<`、`>=`、`<=`），多个条件以 AND 连接，数值优先数值比较，输出过滤后的对齐表格。

### F3: sort — 按列排序 — `node index.js sort --csv file --by col --order asc|desc`
加载 CSV 文件，按指定列排序（数值优先数值排序），验证列名和排序方向合法性，输出排序后的对齐表格。

### F4: stats — 列统计 — `node index.js stats --csv file [--column col]`
加载 CSV 文件，对数值列输出 count/min/max/mean，对文本列输出 value counts 降序分布；可指定单列或全部列。

---

## 测试扩展

`tests/conftest.js` 提供了 `TempCSV` 类（创建包含 5 行测试数据的临时 CSV 文件）。

`tests/nodejs/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
