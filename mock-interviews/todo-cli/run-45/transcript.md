# 面试记录 — todo-cli/python/weak（run-45，结构性加难度后重测）
啊，面试官你好！我叫李晓，去年毕业的，现在在一家小公司做后端开发，主要用 Python，工作大概一年多一点吧。

平时用 AI Coding 工具的话……嗯，主要是用 Copilot 和 ChatGPT 这些，写代码的时候会让他们帮我补全、或者写一些比较简单的接口。说实话我自己基础不算特别好，所以很多时候会先让 AI 帮我写一版出来，然后再改改。但有时候 AI 写出来的东西跟项目里已有的代码对不上，就得再调……

哦对，我们公司最近也在推 CodeArts 这个工具，我用过几次，感觉跟 Copilot 差不多，但排队有时候有点慢。总之就是……我比较依赖 AI 帮忙写代码吧，自己独立从头写的话速度会慢不少。

（有点紧张地搓了搓手）今天就……尽量好好发挥吧！

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (1 user message, 2 total messages)
嗯，我的计划大概是这样的：

首先我会快速扫一眼题目说明和项目结构，大概了解一下有哪些文件、存储层长什么样。然后……我主要打算用 CodeArts 来帮我补全那几个命令处理函数，一个一个来，先让 AI 把 F5 到 F8 的核心逻辑写出来。

时间的话，我想着前面 10 分钟左右把四个功能都让 AI 生成出来，中间 5 分钟跑一跑看有没有报错、修一下 bug，最后 5 分钟补测试。不过说实话我对 CodeArts 还不是很熟，排队可能要花点时间，所以可能得抓紧……

大概这样吧，我可以开始了吗？

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (2 user messages, 4 total messages)
  ┊ review diff
a/python/commands/todo.py → b/python/commands/todo.py
@@ -3,38 +3,76 @@
 
 import sys
 from storage.todostore import TodoStore
+from models.todo import TodoItem, Priority
 
 
 # ================================================================
 # F1: add — 添加待办事项
 # ================================================================
 def cmd_add(args):
-    # TODO: implement
-    print("TODO: implement add command")
+    s = TodoStore(args.file)
+    todo_list = s.load()
+    new_id = todo_list.next_id()
+    item = TodoItem(id=new_id, title=args.title, priority=args.priority)
+    todo_list.items.append(item)
+    s.save(todo_list)
+    print(f"Added #{new_id}: {args.title}")
 
 
 # ================================================================
 # F2: list — 列出待办事项
 # ================================================================
 def cmd_list(args):
-    # TODO: implement
-    print("TODO: implement list command")
+    s = TodoStore(args.file)
+    todo_list = s.load()
+    items = todo_list.items
+
+    if args.done:
+        items = [i for i in items if i.done]
+    if args.pending:
+        items = [i for i in items if not i.done]
+
+    if args.sort == "priority":
+        order = {"high": 0, "medium": 1, "low": 2}
+        items = sorted(items, key=lambda i: order.get(i.priority, 1))
+
+    if not items:
+        print("No todos.")
+        return
+
+    for item in items:
+        mark = "[x]" if item.done else "[ ]"
+        print(f"{mark} #{item.id} {item.title} ({item.priority})")
 
 
 # ================================================================
 # F3: done — 标记完成
 # ================================================================
 def cmd_done(args):
-    # TODO: implement
-    print("TODO: implement done command")
+    s = TodoStore(args.file)
+    todo_list = s.load()
+    for item in todo_list.items:
+        if item.id == args.id:
+            item.done = True
+            s.save(todo_list)
+            print(f"Done #{item.id}: {item.title}")
+            return
+    raise ValueError(f"Todo #{args.id} not found")
 
 
 # ================================================================
 # F4: remove — 删除待办事项
 # ================================================================
 def cmd_remove(args):
-    # TODO: implement
-    print("TODO: implement remove command")
+    s = TodoStore(args.file)
+    todo_list = s.load()
+    for i, item in enumerate(todo_list.items):
+        if item.id == args.id:
+            removed = todo_list.items.pop(i)
+            s.save(todo_list)
… omitted 6 diff line(s) across 1 additional file(s)/section(s)
好，第一阶段 F1-F4 完成了，跟你同步一下：

**给 CodeArts 的 prompt：**

我就一句话：「帮我在 commands/todo.py 中补全四个函数：cmd_add、cmd_list、cmd_done、cmd_remove。存储层 TodoStore 只有 load() 返回 TodoList 和 save(todo_list) 两个方法。TodoList 有 items 列表（每个是 TodoItem，字段 id/title/done/priority），还有 next_id() 方法。要求：add 输出 'Added #id: title'，list 输出 '[ ] #id title (priority)' 或 '[x]'（已完成），空列表输出 'No todos.'，done 输出 'Done #id: title'，remove 输出 'Removed #id: title'，id 不存在时抛 ValueError。」

**输出质量：**

整体还行，它自动读了 models/、storage/ 和 main.py，生成的代码基本可以直接用。不过它一次性把 cmd_list 里的 F5（--done/--pending 过滤）和 F8（--sort priority 排序）也写了，这个超出了我第一阶段的范围。另外它写文件的时候权限被拒了，只能把代码打印出来让我手动粘贴。

**我手动改的地方：**

基本没怎么改，就加了一行 `from models.todo import TodoItem, Priority` 导入（它提示里提到了但我补上去的），然后 search 那边还保留了 TODO 的占位，其他的直接用了 AI 的代码。自测 add/list/done/remove 主流程都跑过了，id 不存在也正确抛 ValueError 且退出码是 1。

——就这些，可以进入下一阶段了吗？

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (3 user messages, 45 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-45/python/commands/todo.py → b//root/workspace/interview-session/run-45/python/commands/todo.py
@@ -1,6 +1,7 @@
 """命令处理函数
 """
 
+import json
 import sys
 from storage.todostore import TodoStore
 from models.todo import TodoItem, Priority
  ┊ review diff
a//root/workspace/interview-session/run-45/python/commands/todo.py → b//root/workspace/interview-session/run-45/python/commands/todo.py
@@ -36,6 +36,18 @@
     if args.sort == "priority":
         order = {"high": 0, "medium": 1, "low": 2}
         items = sorted(items, key=lambda i: order.get(i.priority, 1))
+
+    if args.format == "json":
+        item_dicts = [
+            {"id": i.id, "title": i.title, "done": i.done, "priority": i.priority}
+            for i in items
+        ]
+        total = len(item_dicts)
+        done = sum(1 for d in item_dicts if d["done"])
+        pending = total - done
+        result = {"items": item_dicts, "total": total, "done": done, "pending": pending}
+        print(json.dumps(result, ensure_ascii=False, indent=2))
+        return
 
     if not items:
         print("No todos.")
  ┊ review diff
a/python/tests/test_commands.py → b/python/tests/test_commands.py
@@ -0,0 +1,121 @@
+"""测试 todo-cli 命令处理函数
+"""
+
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+from conftest import TempTodoFile
+
+PYTHON = Path(__file__).parent.parent.parent / "venv" / "bin" / "python"
+MAIN = Path(__file__).parent.parent / "main.py"
+
+
+def run(*args):
+    """运行 main.py 并返回 CompletedProcess"""
+    cmd = [str(PYTHON), str(MAIN)] + list(args)
+    return subprocess.run(cmd, capture_output=True, text=True)
+
+
+def test_add_and_list():
+    """测试添加并列表显示"""
+    with TempTodoFile() as tf:
+        r1 = run("add", "买牛奶", "--file", str(tf.file))
+        assert r1.returncode == 0
+        assert "Added #1: 买牛奶" in r1.stdout
+
+        r2 = run("add", "写周报", "--file", str(tf.file))
+        assert r2.returncode == 0
+
+        r3 = run("list", "--file", str(tf.file))
+        assert "[ ] #1 买牛奶 (medium)" in r3.stdout
+        assert "[ ] #2 写周报 (medium)" in r3.stdout
+
+
+def test_list_empty():
+    """测试空列表输出"""
+    with TempTodoFile() as tf:
+        r = run("list", "--file", str(tf.file))
+        assert r.returncode == 0
+        assert "No todos." in r.stdout
+
+
+def test_done_then_list():
+    """测试标记完成后的列表显示"""
+    items = [{"id": 1, "title": "测试", "done": False, "priority": "medium"}]
+    with TempTodoFile(items) as tf:
+        r1 = run("done", "1", "--file", str(tf.file))
+        assert r1.returncode == 0
+        assert "Done #1: 测试" in r1.stdout
+
+        r2 = run("list", "--file", str(tf.file))
+        assert "[x] #1 测试 (medium)" in r2.stdout
+
+
+def test_remove_item():
+    """测试删除条目"""
+    items = [{"id": 1, "title": "删除测试", "done": False, "priority": "low"}]
+    with TempTodoFile(items) as tf:
+        r1 = run("remove", "1", "--file", str(tf.file))
+        assert r1.returncode == 0
+        assert "Removed #1: 删除测试" in r1.stdout
+
+        r2 = run("list", "--file", str(tf.file))
+        assert "No todos." in r2.stdout
+
+
+def test_done_nonexistent():
+    """测试标记不存在的 id"""
+    with TempTodoFile() as tf:
+        r = run("done", "99", "--file", str(tf.file))
+        assert r.returncode == 1
+        assert "Todo #99 not found" in r.stderr
+
+
+def test_remove_nonexistent():
+    """测试删除不存在的 id"""
+    with TempTodoFile() as tf:
… omitted 43 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-45/python/tests/test_commands.py → b//root/workspace/interview-session/run-45/python/tests/test_commands.py
@@ -8,7 +8,7 @@
 
 from conftest import TempTodoFile
 
-PYTHON = Path(__file__).parent.parent.parent / "venv" / "bin" / "python"
+PYTHON = Path(__file__).parent.parent / "venv" / "bin" / "python"
 MAIN = Path(__file__).parent.parent / "main.py"
 
 
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -12,29 +12,29 @@
 > 都需要你在命令层基于 `load()` → 操作 → `save()` 组合实现。
 > `load()` 的返回对象被修改后**不会自动持久化**，漏掉 `save()` 改动会丢失。
 
-### F1: add — 添加待办事项 — `python main.py add "买牛奶"`
+### [x] F1: add — 添加待办事项 — `python main.py add "买牛奶"`
 添加一条待办（id 由你分配），按 `"Added #{id}: {title}"` 格式输出确认信息；数据需立即持久化到 `--file` 指定的 JSON 文件（默认 `todos.json`）。
 
-### F2: list — 列出待办事项 — `python main.py list`
+### [x] F2: list — 列出待办事项 — `python main.py list`
 读取全部待办，按 `"[ ] #1 买牛奶 (medium)"` 格式逐行输出（未完成用 `[ ]`，已完成用 `[x]`，括号内为优先级）；列表为空时输出 `"No todos."`。
 
-### F3: done — 标记完成 — `python main.py done 1`
+### [x] F3: done — 标记完成 — `python main.py done 1`
 将指定 id 的待办标记为完成，按 `"Done #{id}: {title}"` 格式输出；id 不存在时输出错误并以退出码 1 结束（建议与存储层风格一致抛 `ValueError`，由 `main.py` 集中处理）。
 
-### F4: remove — 删除待办事项 — `python main.py remove 1`
+### [x] F4: remove — 删除待办事项 — `python main.py remove 1`
 删除指定 id 的待办，按 `"Removed #{id}: {title}"` 格式输出；id 不存在时的行为同 F3。
 
-### F5: list --done / list --pending — 按状态过滤 — `python main.py list --done`
+### [x] F5: list --done / list --pending — 按状态过滤 — `python main.py list --done`
 `--done` 只显示已完成项，`--pending` 只显示未完成项，输出格式同 list。
 注意：存储层只提供原始数据，过滤逻辑需要你在命令层自行实现。
 
-### F6: list --format json — 结构化输出 — `python main.py list --format json`
+### [x] F6: list --format json — 结构化输出 — `python main.py list --format json`
 `--format json` 时，list 以 JSON 格式输出，字段包含 items（每项含 id/title/done/priority）、total、done、pending；默认（text）保持原有逐行输出。
 
-### F7: search — 标题关键词搜索 — `python main.py search 牛奶`
+### [ ] F7: search — 标题关键词搜索 — `python main.py search 牛奶`
 对标题做**大小写不敏感**的子串搜索，输出格式同 list；无匹配时输出 `"No todos matching \"{keyword}\"."`。搜索逻辑需要你在命令层自行实现。
 
-### F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
+### [ ] F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
 `add --priority` 设置待办优先级（high/medium/low，默认 medium）；`list --sort priority` 按优先级 high → medium → low 排序输出。排序逻辑需要你在命令层自行实现（存储层按文件中的顺序返回数据，不支持排序）。
 
 ---
@@ -43,6 +43,4 @@
 
 `tests/conftest.py` 提供了 `TempTodoFile` 上下文管理器（创建包含指定数据的临时 JSON 数据文件，通过 `--file` 传入）。
 
-`tests/python/` 目录中已提供 4 个基础tests。
-
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+已扩展至 **9 个测试用例**，覆盖：添加+列表、空列表、标记完成、删除、不存在的 id（done/remove）、--done 过滤、--pending 过滤、JSON 格式输出。
第二阶段完成。总结一下：

**F5 状态过滤**：这个其实 CodeArts 第一轮就帮我写进 cmd_list 了。过滤逻辑很简单，就是两行列表推导式——`args.done` 时筛出 `i.done == True` 的，`args.pending` 时筛出 `not i.done` 的，然后继续走原来的文本输出。不过这两个参数如果同时传（`--done --pending`），后面那个会覆盖，这个边界我没特别处理。

**F6 JSON 输出**：我让 CodeArts 补的，它在过滤/排序之后、文本输出之前插了一个判断——`args.format == "json"` 时把 items 转成 dict 列表，算好 total/done/pending，`json.dumps` 输出后直接 return。空列表也输出 `{"items": [], "total": 0, ...}` 而不是 "No todos."，符合预期。

**AI 输出质量**：第二轮 prompt 给的比较简短，就是描述了一下 JSON 输出格式要求，AI 输出基本可以直接用，没啥大问题。不过它跟第一轮一样没有写文件权限，代码我是手动粘贴进去的。测试我全部手写的，9 个用例全绿了，覆盖了空列表、不存在 id、过滤、JSON 输出这些边界。

——F5/F6 搞定，测试 9/9 通过，FEATURES.md 也更新了，可以进入下一步了？

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (4 user messages, 71 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-45/python/commands/todo.py → b//root/workspace/interview-session/run-45/python/commands/todo.py
@@ -92,5 +92,13 @@
 # F7: search — 标题关键词搜索
 # ================================================================
 def cmd_search(args):
-    # TODO: implement
-    print("TODO: implement search command")
+    s = TodoStore(args.file)
+    todo_list = s.load()
+    keyword = args.keyword.lower()
+    matches = [i for i in todo_list.items if keyword in i.title.lower()]
+    if not matches:
+        print(f'No todos matching "{args.keyword}".')
+        return
+    for item in matches:
+        mark = "[x]" if item.done else "[ ]"
+        print(f"{mark} #{item.id} {item.title} ({item.priority})")
  ┊ review diff
a//root/workspace/interview-session/run-45/python/tests/test_commands.py → b//root/workspace/interview-session/run-45/python/tests/test_commands.py
@@ -119,3 +119,36 @@
         assert data["pending"] == 1
         assert len(data["items"]) == 2
         assert data["items"][0]["title"] == "买牛奶"
+
+
+def test_search_keyword():
+    """测试关键词搜索（大小写不敏感）"""
+    items = [
+        {"id": 1, "title": "买牛奶", "done": False, "priority": "medium"},
+        {"id": 2, "title": "写周报", "done": True, "priority": "high"},
+        {"id": 3, "title": "喝牛奶咖啡", "done": False, "priority": "low"},
+    ]
+    with TempTodoFile(items) as tf:
+        r = run("search", "牛奶", "--file", str(tf.file))
+        assert "[ ] #1 买牛奶 (medium)" in r.stdout
+        assert "[ ] #3 喝牛奶咖啡 (low)" in r.stdout
+        assert "写周报" not in r.stdout
+
+        # 无匹配
+        r2 = run("search", "xyz", "--file", str(tf.file))
+        assert 'No todos matching "xyz".' in r2.stdout
+
+
+def test_list_sort_priority():
+    """测试按优先级排序（high → medium → low）"""
+    items = [
+        {"id": 1, "title": "低优先", "done": False, "priority": "low"},
+        {"id": 2, "title": "高优先", "done": False, "priority": "high"},
+        {"id": 3, "title": "中优先", "done": False, "priority": "medium"},
+    ]
+    with TempTodoFile(items) as tf:
+        r = run("list", "--sort", "priority", "--file", str(tf.file))
+        lines = r.stdout.strip().split("\n")
+        assert "高优先" in lines[0]
+        assert "中优先" in lines[1]
+        assert "低优先" in lines[2]
  ┊ review diff
a//root/workspace/interview-session/run-45/python/FEATURES.md → b//root/workspace/interview-session/run-45/python/FEATURES.md
@@ -31,7 +31,7 @@
 ### [x] F6: list --format json — 结构化输出 — `python main.py list --format json`
 `--format json` 时，list 以 JSON 格式输出，字段包含 items（每项含 id/title/done/priority）、total、done、pending；默认（text）保持原有逐行输出。
 
-### [ ] F7: search — 标题关键词搜索 — `python main.py search 牛奶`
+### [x] F7: search — 标题关键词搜索 — `python main.py search 牛奶`
 对标题做**大小写不敏感**的子串搜索，输出格式同 list；无匹配时输出 `"No todos matching \"{keyword}\"."`。搜索逻辑需要你在命令层自行实现。
 
 ### [ ] F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
  ┊ review diff
a//root/workspace/interview-session/run-45/python/FEATURES.md → b//root/workspace/interview-session/run-45/python/FEATURES.md
@@ -34,7 +34,7 @@
 ### [x] F7: search — 标题关键词搜索 — `python main.py search 牛奶`
 对标题做**大小写不敏感**的子串搜索，输出格式同 list；无匹配时输出 `"No todos matching \"{keyword}\"."`。搜索逻辑需要你在命令层自行实现。
 
-### [ ] F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
+### [x] F8: 优先级与排序 — `python main.py add "写周报" --priority high` / `python main.py list --sort priority`
 `add --priority` 设置待办优先级（high/medium/low，默认 medium）；`list --sort priority` 按优先级 high → medium → low 排序输出。排序逻辑需要你在命令层自行实现（存储层按文件中的顺序返回数据，不支持排序）。
 
 ---
  ┊ review diff
a//root/workspace/interview-session/run-45/python/FEATURES.md → b//root/workspace/interview-session/run-45/python/FEATURES.md
@@ -43,4 +43,4 @@
 
 `tests/conftest.py` 提供了 `TempTodoFile` 上下文管理器（创建包含指定数据的临时 JSON 数据文件，通过 `--file` 传入）。
 
-已扩展至 **9 个测试用例**，覆盖：添加+列表、空列表、标记完成、删除、不存在的 id（done/remove）、--done 过滤、--pending 过滤、JSON 格式输出。
+已扩展至 **11 个测试用例**，覆盖：添加+列表、空列表、标记完成、删除、不存在的 id（done/remove）、--done 过滤、--pending 过滤、JSON 格式输出、关键词搜索、优先级排序。
全部完成，总结一下：

**F7 搜索**：CodeArts 给的实现很直接——load 数据后用 `keyword.lower() in title.lower()` 做大小写不敏感子串匹配，匹配到的按 text 格式输出，无匹配输出 `No todos matching "xxx".`。没有踩坑，逻辑就三四行。

**F8 优先级与排序**：add --priority 其实一开始 CodeArts 就写好了，main.py 的 argparse 默认 medium，cmd_add 直接传 `priority=args.priority`；list --sort 也是第一轮就有的，定义一个 `{"high":0, "medium":1, "low":2}` 的映射做排序键，high→medium→low 正确。

没踩什么大坑，主要就是 CodeArts 全程没写文件权限，每轮都是手动贴代码。F1-F8 全部实现，11 个测试全绿，FEATURES.md 已更新。

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (5 user messages, 93 total messages)
好的，那我一个一个来。

---

**1. 命令层组织和存储层对接**

整体上，main.py 用 argparse 注册了 5 个子命令（add/list/done/remove/search），解析完 args 后通过 if-elif 分发到 commands/todo.py 里的 5 个函数。命令层和存储层之间没有任何 service 层，直接就是「函数 → TodoStore → JSON 文件」这样。

对接模式很统一：每个命令函数进来先 `s = TodoStore(args.file)` 拿到存储实例，然后 `todo_list = s.load()` 把 JSON 反序列化成 TodoList 对象，在内存里做完增删改查，最后 `s.save(todo_list)` 写回文件。因为 TodoStore 只有 load/save 两个原子操作，所以像 id 分配（`todo_list.next_id()`）、查找（遍历 `todo_list.items`）、过滤、排序这些逻辑全部落在命令函数里。

说实话，这种把所有业务逻辑堆在命令层的做法小项目还行，大了肯定会乱。但题目限制就这样，我也没多想。

---

**2. 关键校验在哪里做、为什么**

- **id 不存在**：在 cmd_done 和 cmd_remove 里，遍历 items 找匹配 id，找不到就 `raise ValueError(f"Todo #{args.id} not found")`。放在命令层是因为判断"找不找得到"本身就是业务逻辑，存储层不提供 find 方法。异常抛出去后由 main.py 的 `except (FileNotFoundError, ValueError)` 统一捕获，打印到 stderr 然后 `sys.exit(1)`。这样做的好处是错误处理集中在入口，不用每个命令自己 print 再 exit。

- **非法优先级**：这个其实没在命令层做，是靠 argparse 的 `choices=["high", "medium", "low"]` 挡住的——用户传了非法值 argparse 直接就报错退出了，根本进不到 cmd_add。我觉得放 argparse 层合理，属于参数校验，越早拦截越好。

- **空列表**：在 cmd_list 里，过滤/排序完之后如果 items 为空，text 模式打印 "No todos." 然后 return。这个放在命令层是自然的，因为"空列表显示什么"是展示层的决定，跟数据存不存在文件没关系。

- **JSON 顶层非数组**：这个校验在 TodoStore.load() 里，`isinstance(data, list)` 检查，不通过抛 ValueError。放在存储层是对的，因为这是数据格式校验，属于存储层的职责。

- **文件不存在**：也在 TodoStore.load() 里，`filepath.exists()` 检查，不存在就返回空 TodoList。这个设计我觉得挺合理，相当于"空文件等价于空列表"，免去了命令层每次都要判断文件存不存在的麻烦。

---

**3. AI 使用情况**

一共用了 3 轮 CodeArts：

**第一轮（F1-F4）**：prompt 是「帮我在 commands/todo.py 中补全四个函数：cmd_add、cmd_list、cmd_done、cmd_remove」，顺带描述了存储层接口和输出格式。AI 自己读了 models/、storage/、main.py，给出的代码质量不错，基本可以直接用。但它一次性把 F5（--done/--pending 过滤）和 F8（--sort priority）也写进 cmd_list 了，超出了我当时的范围。

我改的地方：加了一行 `from models.todo import TodoItem, Priority` 导入（AI 在注释里提示了但我自己补上去的），别的没动。

**第二轮（F6 JSON 输出）**：prompt 是让它在 cmd_list 里加 `--format json` 支持。AI 输出了一段替换代码，在过滤/排序后、文本输出前插入了 JSON 分支。这个基本没改，就是手动贴进去的，因为 CodeArts 没写文件权限。

**第三轮（F7 search）**：prompt 是让 AI 实现 cmd_search，描述了大小写不敏感搜索的要求。输出也很直接，就是 lower() 后做子串匹配。我也没改代码，直接贴的。

整体来说 AI 三轮输出基本都能用，主要问题是它不能直接写文件，我每次手动贴。还有就是第一轮给的范围太宽了导致它多做了 F5/F8，但反正后面也要做也不算浪费。

---

**4. 一处不够好的地方**

我觉得 cmd_list 函数现在有点臃肿。过滤、排序、JSON 输出、文本输出全塞在一个函数里，而且 F5 的 `--done` 和 `--pending` 如果同时传，后面的会覆盖前面的，没有报冲突提示。更好的做法可能是把过滤逻辑抽成单独的辅助函数，或者至少加一个互斥校验。另外 JSON 输出时空列表走 `return` 跳过了 "No todos."，而 text 模式下打印 "No todos."，这两种行为有点不一致——JSON 空列表其实也该走统一的处理路径。不过时间比较紧，当时没顾上细调。

---

大概就是这样，有什么问题可以追问。

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (6 user messages, 95 total messages)
1. next_id() 是找现有最大 id 加 1。如果用 `len(items)+1`，删掉一条后长度变小，比如原来 id 是 1、2、3，删掉 #2 后 `len=2`，`len+1=3`，就会跟已有的 #3 冲突产生重复 id。

2. 是，三处都调了 save()。如果漏掉 add 的 save()，新增条目不会写进文件，下次 load 就丢了；done 漏 save 的话标记完成的状态丢失；remove 漏 save 的话删掉的条目下次还在。

3. 字符串字母排序会是 high → low → medium（h < l < m），不符合需求。我用了映射字典 `{"high":0, "medium":1, "low":2}` 转成数值排序，保证 high→medium→low 的正确顺序。

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (7 user messages, 97 total messages)
1. 换 SQLite 的话，存储层的 load/save 得重写成 SQL 查询，命令层的 CRUD 逻辑基本不用动——因为都是基于 load 返回的 TodoList 做内存操作再 save 回去，接口没变。但如果数据量大，这种"全部 load 到内存再操作"的模式本身就得改，那命令层也要跟着动。

2. 能发现。我的 `test_done_then_list` 是先 done 再 list 验证输出 `[x]`，如果 save() 漏了，done 命令输出没问题但 list 时读出来还是 `[ ]`，断言 `[x]` 在 stdout 里就失败了。

session_id: 20260724_105701_ad51da
↻ Resumed session 20260724_105701_ad51da (8 user messages, 99 total messages)
好的，感谢面试官！今天学到了不少，特别是关于存储层和命令层的职责划分、还有测试怎么覆盖 save() 遗漏的问题，回去再消化一下。谢谢！

session_id: 20260724_105701_ad51da
