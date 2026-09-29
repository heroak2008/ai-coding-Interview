# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: select — 选择字段 — `python main.py select file.json --fields a,b,user.address.city`
加载 JSON 文件（数组或单对象均可），按 `--fields` 逗号分隔的字段列表取值输出。字段名支持点号路径访问嵌套字段（嵌套访问用存储层 `resolve_path()`）；**路径不存在时该字段输出 `null`，不算错误**。输出为 JSON（`json.dumps`），数组输入逐条取字段，未选择的字段不得出现在输出中。

### F2: filter — 条件过滤 — `python main.py filter file.json --where "status=active,age!=0"`
加载 JSON 数组，用存储层 `parse_condition()` 解析条件（仅支持 `=` 精确匹配与 `!=` 排除），多个条件以 AND 连接，遍历数组逐条判断后输出满足全部条件的条目（JSON 格式）。**值类型自动推断**：条件值经 `infer_type()` 转为 int/float 后与数据比较，`age!=25` 不会排除字符串 `"25"`（类型不同即不相等）。非数组 JSON 视为参数错误处理。

### F3: flatten — 扁平化 — `python main.py flatten file.json [--separator .] [--max-depth N]`
加载 JSON 对象，用存储层 `flatten_object(FlattenOptions(separator, max_depth))` 扁平化为点号键的单层对象并输出（JSON 格式）。`--separator` 自定义键分隔符（默认 `.`）；`--max-depth N` 只展开到第 N 层，更深层的嵌套对象作为值整体保留（`--max-depth 1` 时 `{"a":{"b":{"c":1}}}` 输出 `{"a.b": {"c": 1}}`），不传则全展开。

### F4: merge — 合并 — `python main.py merge file1.json file2.json`
加载两个 JSON 对象，用存储层 `merge_objects()` 合并后输出（JSON 格式）。**覆盖策略**：file2 的同名键覆盖 file1；两侧同名的嵌套 dict 递归合并而非整体替换（file1 独有的子键保留），非 dict 值直接以 file2 为准。

### 通用约定

- 文件不存在 / JSON 解析失败 / 非法输入结构：输出错误信息到 stderr 并以非零退出码结束（`main.py` 已捕获 `FileNotFoundError`、`ValueError`）。
- 命令层必须经 `JsonStore` 取数与转换，不得直接 `open()`/`json.load` 读文件绕过存储层。

---

## 测试扩展

`tests/python/` 目录中已提供 7 个基础验收用例（题库侧，位于本仓库 `tests/` 而非候选包）。

请在本项目中自行编写 pytest 测试（见 `requirements.txt`），至少扩展至 **8 个以上测试用例**，覆盖嵌套路径缺失、类型推断边界、flatten 深度边界、merge 递归合并等场景。
