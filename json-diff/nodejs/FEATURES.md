# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: diff — 深度差异对比 — `node index.js diff file1.json file2.json`
加载两个 JSON 文件，调用深度对比获取差异列表，按 `"{path}: {type} — {old_value} → {new_value}"` 格式输出；无差异时输出提示。

### F2: keys — 顶层键比较 — `node index.js keys file1.json file2.json`
加载两个文件，比较顶层 key 集合，以 `"Only in {filename}: [key1, key2]"` 格式输出差异；完全相同则输出提示。

### F3: summary — 差异统计摘要 — `node index.js summary file1.json file2.json`
加载两个文件并深度对比，输出 added/removed/changed/type_mismatches/total 计数摘要。

### F4: strict — 类型严格对比 — `node index.js strict file1.json file2.json`
同 diff 命令，但启用严格模式（`strict=true`），类型不匹配（如 `"1"` vs `1`）也作为差异输出。

---

## 测试扩展

`tests/conftest.js` 提供了 `TempJSONPair` 类（创建包含指定数据的临时 JSON 文件对）。

`tests/nodejs/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
