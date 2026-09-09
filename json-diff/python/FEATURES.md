# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json`
加载两个 JSON 文件，调用深度对比获取差异列表，按 `"{path}: {type} — {old_value} → {new_value}"` 格式输出；无差异时输出提示。

### F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json`
加载两个文件，比较顶层 key 集合，以 `"Only in {filename}: [key1, key2]"` 格式输出差异；完全相同则输出提示。

### F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json`
加载两个文件并深度对比，输出 added/removed/changed/type_mismatches/total 计数摘要。

### F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json`
同 diff 命令，但启用严格模式（`strict=True`），类型不匹配（如 `"1"` vs `1`）也作为差异输出。

### F5: diff --arrays — 数组元素级对比 — `python main.py diff file1.json file2.json --arrays`
`--arrays` 模式下，数组不再按原子值比较，而是按索引递归对比（数组元素为对象时继续深入）。
差异路径使用下标格式，如 `tags[0]`、`users[1].name`；数组长度不一致时，多出的元素按 added/removed 报告。
注意：存储层 `deep_compare` 只支持数组原子比较（见源码注释），数组递归逻辑需要你在命令层自行实现。

### F6: summary --format json — 结构化输出 — `python main.py summary file1.json file2.json --format json`
`--format json` 时，summary 以 JSON 格式输出统计结果，字段包含 file1、file2、added、removed、changed、type_mismatches、total；默认（text）保持原有逐行输出。

### F7: keys --deep — 嵌套键路径比较 — `python main.py keys file1.json file2.json --deep`
`--deep` 模式下递归收集两个文件的所有嵌套键路径（点号格式，如 `a.b.c`，数组不作为键展开），比较键路径集合的差异，以 `"Only in {filename}: [path1, path2]"` 格式输出；路径集合完全相同则输出提示。嵌套键路径的递归收集逻辑需要你在命令层自行实现。

### F8: diff --ignore-keys — 忽略指定键 — `python main.py diff file1.json file2.json --ignore-keys k1,k2`
`--ignore-keys` 接受逗号分隔的键名列表，diff 时忽略这些键（**嵌套路径上的同名键也生效**，如 `a.b.secret` 中的 `secret`）；可与 --arrays 组合使用。忽略逻辑需在命令层自行实现（存储层 deep_compare 不支持）。

### F9: 嵌套类型不匹配语义 — strict 嵌套逐层报告
类型不匹配（同键不同类型，如 `"3"` vs `3`）在**嵌套结构**中同样必须报告：strict 模式下 `{"config": {"retries": "3"}}` 与 `{"config": {"retries": 3}}` 应报 `config.retries` 的 type_mismatch（差异路径用点号格式），类型一致的兄弟键（如 `debug`）不得出现在差异中；非 strict 的 diff 模式下不报 type_mismatch（按宽松语义输出 changed 或视为相等，遵循存储层宽松分支）。需通过命令层正确把 strict 透传给存储层递归比较实现。

### F10: null 与缺键区分 — `{"a": null}` ≠ `{}`
显式 null 是值不是缺键：`{"a": null}` 与 `{}` 必须报差异（a 按 removed 报告），`{"b": null}` 与 `{"b": 0}` 也必须报差异（值不同的 changed）。命令层处理键存在性与取值时**不得**用 `not value` / `value is None 混用缺失` 之类假值判断把 null 吞掉（Python 的 `key in obj`、JavaScript 的 `key in obj` 是存在性判断的正确姿势）；同时 strict 模式下 `null` 与任意非 null 值是类型不匹配。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempJSONPair` 上下文管理器（创建包含指定数据的临时 JSON 文件对）。

`tests/python/` 目录中已提供 7 个基础验收用例。

请在本项目中至少扩展至 **12 个以上测试用例**，覆盖边界场景。
