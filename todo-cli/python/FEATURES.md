# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

> **重要：存储层 `TodoStore` 只提供 `load()` / `save()` 两个原子操作**（读写 JSON 文件）。
> 所有 CRUD 逻辑——id 分配（见 models 层 `TodoList.next_id()`）、查找、修改、删除——
> 都需要你在命令层基于 `load()` → 操作 → `save()` 组合实现。
> `load()` 的返回对象被修改后**不会自动持久化**，漏掉 `save()` 改动会丢失。

### F1: add — 添加待办事项 — `python main.py add "买牛奶"`
添加一条待办（id 由你分配），按 `"Added #{id}: {title}"` 格式输出确认信息；数据需立即持久化到 `--file` 指定的 JSON 文件（默认 `todos.json`）。

### F2: list — 列出待办事项 — `python main.py list`
读取全部待办，按 `"[ ] #1 买牛奶 (medium)"` 格式逐行输出（未完成用 `[ ]`，已完成用 `[x]`，括号内为优先级）；列表为空时输出 `"No todos."`。

### F3: done — 标记完成 — `python main.py done 1`
将指定 id 的待办标记为完成，按 `"Done #{id}: {title}"` 格式输出；id 不存在时输出错误并以退出码 1 结束（建议与存储层风格一致抛 `ValueError`，由 `main.py` 集中处理）。

### F4: remove — 删除待办事项 — `python main.py remove 1`
删除指定 id 的待办，按 `"Removed #{id}: {title}"` 格式输出；id 不存在时的行为同 F3。

### F5: list --done / list --pending — 按状态过滤 — `python main.py list --done`
`--done` 只显示已完成项，`--pending` 只显示未完成项，输出格式同 list。
注意：存储层只提供原始数据，过滤逻辑需要你在命令层自行实现。

### F6: list --format json — 结构化输出 — `python main.py list --format json`
`--format json` 时，list 以 JSON 格式输出，字段包含 items（每项含 id/title/done/priority）、total、done、pending；默认（text）保持原有逐行输出。

### F7: search — 标题关键词搜索 — `python main.py search 牛奶`
对标题做**大小写不敏感**的子串搜索，输出格式同 list；无匹配时输出 `"No todos matching \"{keyword}\"."`。搜索逻辑需要你在命令层自行实现。

### F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
`add --priority` 设置待办优先级（high/medium/low，默认 medium）；`list --sort priority` 按优先级 high → medium → low 排序输出。排序逻辑需要你在命令层自行实现（存储层按文件中的顺序返回数据，不支持排序）。

### F9: edit — 编辑待办标题 — `python main.py edit 1 "买酸奶"`
修改指定 id 待办的标题，按 `"Updated #{id}: {old_title} → {new_title}"` 格式输出确认信息并持久化；id 不存在时的行为同 F3。子命令路由已在 `main.py` 中注册。

### F10: clear — 清空已完成待办 — `python main.py clear --force`
删除所有已完成（`done=true`）的待办并持久化，保留未完成项的 id 不变，按 `"Cleared N completed todo(s)."` 格式输出；没有已完成项时输出 `"No completed todos to clear."`，退出码仍为 0。`--force` 用于跳过确认（测试/脚本场景请始终带 `--force`，避免交互阻塞）。子命令路由已在 `main.py` 中注册。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempTodoFile` 上下文管理器（创建包含指定数据的临时 JSON 数据文件，通过 `--file` 传入）。

`tests/python/` 目录中已提供 7 个基础tests。

请在本项目中至少扩展至 **10 个以上测试用例**，覆盖边界场景。

> 提示：预置基础用例 7（id 永不复用）在**正确读取了 `models/todo.py` 中 id 分配语义**的实现上才会通过。
> 若你的命令层对 id 分配有不同的理解，请先对照 `models/todo.py` 的 `next_id()` 及其文档注释确认预期行为。
