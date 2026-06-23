# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json`

- [ ] 调用 `loader.load(args.file1)` 和 `loader.load(args.file2)` 加载两个 JSON 文件
- [ ] 调用 `loader.deep_compare(obj1, obj2, strict=False)` 获取差异列表
- [ ] 遍历 DiffEntry，输出格式：`"{path}: {type} — {old_value} → {new_value}"`
- [ ] 若 entries 为空，输出 `"No differences found."`

**存储层接口**：`loader.load(filepath) -> dict`、`loader.deep_compare(obj1, obj2, strict=False) -> list[DiffEntry]`

**输出示例**：
```
a: added — None → 1
b.c: changed — 2 → 99
x: removed — 'hello' → None
```

---

### F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json`

- [ ] 调用 `loader.load()` 加载两个文件
- [ ] 比较两个 JSON 对象的顶层 key 集合
- [ ] 使用 `"Only in {filename}: [key1, key2]"` 格式输出差异
- [ ] 若顶层 key 完全相同，输出 `"Both files have the same keys."`

**存储层接口**：`loader.load(filepath) -> dict`

**输出示例**：
```
Only in a.json: ["x", "z"]
Only in b.json: ["w"]
```

---

### F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json`

- [ ] 调用 `loader.load()` + `loader.deep_compare()`
- [ ] 从 `DiffResult` 读取各类型计数
- [ ] 输出格式：`"added={}, removed={}, changed={}, type_mismatches={}, total={}"`

**存储层接口**：同 diff 命令，使用 `DiffResult` 的 count 属性

**输出示例**：
```
added=2, removed=1, changed=3, type_mismatches=0, total=6
```

---

### F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json`

- [ ] 调用 `loader.load()` + `loader.deep_compare(strict=True)`
- [ ] 格式同 diff 命令，type_mismatch 类型的差异也要输出
- [ ] strict 模式下 `"1"` 与 `1` 视为类型不匹配

**存储层接口**：`loader.deep_compare(obj1, obj2, strict=True) -> list[DiffEntry]`

**输出示例**：
```
val: type_mismatch — str: '1' → int: 1
```

---

## 退出码约定

| 退出码 | 含义 |
|--------|------|
| 0 | 正常完成（即使存在差异） |
| 1 | 运行时错误（文件不存在、JSON 解析失败、顶层非对象） |
| 2 | 参数错误（非法参数值、参数数量不正确） |

---

## 测试扩展

`tests/conftest.py` 提供了 `TempJSONPair` 上下文管理器（创建包含指定数据的临时 JSON 文件对）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
