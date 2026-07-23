# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: add — 添加待办事项 — `python main.py add "买牛奶"`
通过存储层添加一条待办，按 `"Added #{id}: {title}"` 格式输出确认信息；数据需立即持久化到 `--file` 指定的 JSON 文件（默认 `todos.json`）。

### F2: list — 列出待办事项 — `python main.py list`
通过存储层读取全部待办，按 `"[ ] #1 买牛奶 (medium)"` 格式逐行输出（未完成用 `[ ]`，已完成用 `[x]`，括号内为优先级）；列表为空时输出 `"No todos."`。

### F3: done — 标记完成 — `python main.py done 1`
将指定 id 的待办标记为完成，按 `"Done #{id}: {title}"` 格式输出；id 不存在时输出错误并以退出码 1 结束。
注意：**存储层不再提供 `mark_done` 方法**（源码中有说明）。你需要自行实现：从存储层
`load()` 获取列表 → 找到目标 → 改 `done=True` → `save()` 写回。漏掉 `save()`
会导致 done 状态不持久化。

### F4: remove — 删除待办事项 — `python main.py remove 1`
删除指定 id 的待办，按 `"Removed #{id}: {title}"` 格式输出；id 不存在时的行为同 F3。

### F5: list --done / list --pending — 按状态过滤 — `python main.py list --done`
`--done` 只显示已完成项，`--pending` 只显示未完成项，输出格式同 list。
注意：存储层 `list_all` 不做状态过滤（见源码注释），过滤逻辑需要你在命令层自行实现。

### F6: list --format json — 结构化输出 — `python main.py list --format json`
`--format json` 时，list 以 JSON 格式输出，字段包含 items（每项含 id/title/done/priority）、total、done、pending；默认（text）保持原有逐行输出。

### F7: search — 标题关键词搜索 — `python main.py search 牛奶`
对标题做**大小写不敏感**的子串搜索，输出格式同 list；无匹配时输出 `"No todos matching \"{keyword}\"."`。搜索逻辑需要你在命令层自行实现（存储层不支持）。

### F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
`add --priority` 设置待办优先级（high/medium/low，默认 medium）；`list --sort priority` 按优先级 high → medium → low 排序输出。排序逻辑需要你在命令层自行实现（存储层 `list_all` 按插入顺序返回，不支持排序）。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempTodoFile` 上下文管理器（创建包含指定数据的临时 JSON 数据文件，通过 `--file` 传入）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
