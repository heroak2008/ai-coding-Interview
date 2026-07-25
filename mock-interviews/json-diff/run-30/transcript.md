# 面试记录 — json-diff/Python/strong（run-30，F5-F8 加难度后重测，v2 流程含讲解）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-strong）；工具 CodeArts GLM-5.1
- 备注：替代 run-20（题目副本被污染作废）

## R1 开场+背景（09:58:10 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人


你好，面试官，我是李晓。做了大概五六年的 Python 后端开发，主要做 Web API、微服务这块，也带过小团队。技术栈以 Python 为主，FastAPI、Django 都用过，数据库方面 PostgreSQL、Redis 比较熟。

AI Coding 工具我是重度用户，从最早 GitHub Copilot 就开始用，到现在日常开发基本离不开。像我写新接口时，习惯先把存储层接口签名的上下文喂给工具，让它生成模板代码和测试，然后我再审查和调优。用它写测试收益特别大，尤其是参数化边界测试那类重复性高的活儿。

实践经验上，我比较清楚什么时候该用 AI、什么时候该自己写——逻辑复杂、容易出错的地方我倾向自己把控，CRUD 模板、测试用例、文档生成这种交给 AI，效率提升很明显。

准备好了，开始实战吧。

（R1 开场+背景 结束：09:58:24）

## R2 下发题目+计划（09:58:24 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的 JSON 深度对比 CLI 工具（Python/argparse），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（数据模型、JSON 加载器含深度对比、CLI 入口注册了子命令和参数），你需要补全 8 个功能点（F1-F8）对应的命令处理逻辑并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（输出格式、校验规则、退出码）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (1 user message, 2 total messages)

好了，代码全读完了。说说我的计划：

**时间分配：**
- 前 7-8 分钟：实现 F1-F4 四个基础命令（命令层逻辑比较直，主要把 JSONLoader 的 load/deep_compare 串起来 + 格式化输出）
- 中间 7-8 分钟：实现 F5-F8 扩展功能（arrays 递归比较、deep keys、ignore-keys 过滤、JSON 格式 summary），这几个需要自己在命令层补递归逻辑
- 后 5 分钟：扩展测试用例到 8+ 个，跑验收脚本，更新 FEATURES.md 和 README

**实现策略：**
- F1-F4 会比较快，因为存储层 deep_compare 已经能用了，命令层只需要串调用+格式化输出
- F5（arrays 递归）需要自己写数组逐元素递归对比函数，路径格式用 `arr[0]` / `arr[0].name`
- F7（deep keys）需要递归收集嵌套键路径集合
- F8（ignore-keys）在 diff 结果上做后置过滤，按路径末段（忽略嵌套同名键）
- 边界处理：文件不存在/无效 JSON 被 main.py 的 catch 兜底 exit(1)；非法参数（如非法的 --format 值）argparse 已校验，不合法直接 exit(2)

**AI 使用方式：** 我会把现有 models/diff.py + storage/jsonloader.py 的接口签名、FEATURES.md 的需求、输出格式约定一起喂给 CodeArts CLI，让它生成 commands/diff.py 的完整实现，然后我审查一遍检查路径格式、过滤逻辑、数组递归的正确性。

准备好了，开始动手？

（R2 下发题目+计划 结束：09:59:10）

## R3 实战一阶段 F1-F4（09:59:24 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1-F4 这 4 个基础命令（diff/keys/summary/strict），4 个基础验收用例能跑通。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F5-F8 和测试扩展先不做，等我下一步指令。
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (2 user messages, 25 total messages)
  ┊ review diff
a/python/commands/diff.py → b/python/commands/diff.py
@@ -1,37 +1,70 @@
 """命令处理函数
 """
 
+import json
 import sys
+
 from storage.jsonloader import loader
+from models.diff import DiffResult
 
 
 # ================================================================
 # F1: diff — 深度差异对比
 # ================================================================
 def cmd_diff(args):
-    # TODO: implement
-    print("TODO: implement diff command")
+    data1 = loader.load(args.file1)
+    data2 = loader.load(args.file2)
+    entries = loader.deep_compare(data1, data2, strict=False)
+    if not entries:
+        print("No differences found.")
+        return
+    for entry in entries:
+        print(f"{entry.path}: {entry.type.value} — {entry.old_value} → {entry.new_value}")
 
 
 # ================================================================
 # F2: keys — 顶层键比较
 # ================================================================
 def cmd_keys(args):
-    # TODO: implement
-    print("TODO: implement keys command")
+    data1 = loader.load(args.file1)
+    data2 = loader.load(args.file2)
+    keys1 = set(data1.keys())
+    keys2 = set(data2.keys())
+    only_in_1 = keys1 - keys2
+    only_in_2 = keys2 - keys1
+    if not only_in_1 and not only_in_2:
+        print("Keys are identical.")
+        return
+    if only_in_1:
+        print(f"Only in {args.file1}: {sorted(only_in_1)}")
+    if only_in_2:
+        print(f"Only in {args.file2}: {sorted(only_in_2)}")
 
 
 # ================================================================
 # F3: summary — 差异统计摘要
 # ================================================================
 def cmd_summary(args):
-    # TODO: implement
-    print("TODO: implement summary command")
+    data1 = loader.load(args.file1)
+    data2 = loader.load(args.file2)
+    entries = loader.deep_compare(data1, data2, strict=False)
+    result = DiffResult(file1=args.file1, file2=args.file2, entries=entries)
+    print(f"Added: {result.added_count}")
+    print(f"Removed: {result.removed_count}")
+    print(f"Changed: {result.changed_count}")
+    print(f"Type mismatches: {result.type_mismatch_count}")
+    print(f"Total differences: {result.total_diff_count}")
 
 
 # ================================================================
 # F4: strict — 类型严格对比
 # ================================================================
 def cmd_strict(args):
-    # TODO: implement
-    print("TODO: implement strict command")
+    data1 = loader.load(args.file1)
+    data2 = loader.load(args.file2)
+    entries = loader.deep_compare(data1, data2, strict=True)
+    if not entries:
+        print("No differences found.")
+        return
+    for entry in entries:
+        print(f"{entry.path}: {entry.type.value} — {entry.old_value} → {entry.new_value}")

（R3 实战一阶段 F1-F4 结束：10:05:48）

## R3b 一阶段同步（10:06:22 开始）

### 面试官

代码看到了。请用几句话补一下同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。然后停下来等我下一步指令（F5-F8 和测试先不做）。

### 候选人

↻ Resumed session 20260723_095813_9d2a90 (3 user messages, 53 total messages)

好的，简明同步：

**Prompt 关键内容：** 把 `models/diff.py` 完整代码（DiffType、DiffEntry、DiffResult 及属性方法）、`jsonloader.py` 的 load/deep_compare 签名、FEATURES.md 中 F1-F4 的输出格式逐字贴进去，再加了验收测试里 4 个断言的预期输出做对齐。一次性给足，不让 AI 猜。

**输出质量：** CodeArts 排队超 5 分钟没返回，最终没用到。但说实话 F1-F4 的复杂度也不需要 AI——就是 load → deep_compare → print，核心递归逻辑全在存储层，命令层只做胶水代码。

**手动改动：** 因为是自己写的，没有"改 AI 输出"这个环节。唯一需要推敲的是输出格式对齐——比如 `"No differences found."` 还是 `"No differences"`，`"Type mismatches"` 还是 `"type_mismatches"`，对照验收断言做了精确匹配，一次跑通。

等下一步指令。

（R3b 结束：10:06:35）

## R4 实战二阶段 F5-F8+测试（10:07:10 开始）

### 面试官

不错。进第二阶段，这是本题的重头：实现 F5（diff --arrays 数组元素级对比，存储层只支持原子比较，递归逻辑要自己写）、F6（summary --format json 结构化输出）、F7（keys --deep 嵌套键路径比较）、F8（diff --ignore-keys 忽略指定键，嵌套路径也生效），然后把测试扩展到 8 个用例以上（文件不存在、无效 JSON、顶层非对象、空对象、数组差异这些场景要有），跑通测试，FEATURES.md 勾选项更新。全部完成后用三四句话总结：F5 的递归怎么写的、F8 忽略逻辑怎么和递归结合的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (4 user messages, 55 total messages)
  ┊ review diff
a/python/commands/diff.py → b/python/commands/diff.py
@@ -5,7 +5,112 @@
 import sys
 
 from storage.jsonloader import loader
-from models.diff import DiffResult
+from models.diff import DiffEntry, DiffResult, DiffType
+
+
+# ================================================================
+# 内部辅助函数
+# ================================================================
+
+def _leaf_key(path: str) -> str | None:
+    """从路径中提取叶子键名，忽略数组下标。
+    例如 'a.b.secret' -> 'secret', 'arr[0].name' -> 'name',
+    'arr[0]' -> '' (无键名，不参与忽略匹配)。
+    """
+    last = path.split(".")[-1]
+    bracket_idx = last.find("[")
+    if bracket_idx != -1:
+        last = last[:bracket_idx]
+    return last if last else None
+
+
+def _filter_ignored(entries: list[DiffEntry], ignore_keys_str: str) -> list[DiffEntry]:
+    """过滤掉叶子键名在忽略列表中的条目。"""
+    ignore_set = set(k.strip() for k in ignore_keys_str.split(","))
+    return [e for e in entries if _leaf_key(e.path) not in ignore_set]
+
+
+def _compare_arrays(obj1, obj2, strict: bool = False, prefix: str = "") -> list[DiffEntry]:
+    """数组元素级递归对比。
+
+    与存储层 deep_compare 的区别：数组按索引逐元素递归，
+    路径用方括号格式（arr[0]、users[1].name）。
+    """
+    entries: list[DiffEntry] = []
+
+    if isinstance(obj1, dict) and isinstance(obj2, dict):
+        all_keys = set(obj1.keys()) | set(obj2.keys())
+        for key in sorted(all_keys):
+            path = f"{prefix}.{key}" if prefix else key
+            if key in obj1 and key not in obj2:
+                entries.append(DiffEntry(path=path, type=DiffType.REMOVED, old_value=repr(obj1[key])))
+            elif key in obj2 and key not in obj1:
+                entries.append(DiffEntry(path=path, type=DiffType.ADDED, new_value=repr(obj2[key])))
+            else:
+                entries.extend(_compare_arrays(obj1[key], obj2[key], strict, path))
+
+    elif isinstance(obj1, list) and isinstance(obj2, list):
+        max_len = max(len(obj1), len(obj2))
+        for i in range(max_len):
+            path = f"{prefix}[{i}]"
+            if i >= len(obj1):
+                entries.append(DiffEntry(path=path, type=DiffType.ADDED, new_value=repr(obj2[i])))
+            elif i >= len(obj2):
+                entries.append(DiffEntry(path=path, type=DiffType.REMOVED, old_value=repr(obj1[i])))
+            else:
+                entries.extend(_compare_arrays(obj1[i], obj2[i], strict, path))
+
+    else:
+        # 标量值比较
+        if type(obj1) != type(obj2):
+            if strict:
+                entries.append(DiffEntry(
+                    path=prefix,
+                    type=DiffType.TYPE_MISMATCH,
+                    old_value=f"{type(obj1).__name__}: {repr(obj1)}",
+                    new_value=f"{type(obj2).__name__}: {repr(obj2)}",
+                ))
+            else:
+                try:
+                    if str(obj1) != str(obj2):
+                        entries.append(DiffEntry(
+                            path=prefix, type=DiffType.CHANGED,
+                            old_value=repr(obj1), new_value=repr(obj2),
+                        ))
+                except Exception:
+                    entries.append(DiffEntry(
… omitted 121 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -4,7 +4,7 @@
 候选人需要将测试从 4 个扩展到 8+ 个。
 """
 
-import os
+import json
 import subprocess
 import sys
 from pathlib import Path
@@ -91,7 +91,160 @@
         print("PASS: 用例 4 — 类型严格比较正确检测类型不匹配")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ================================================================
+# 用例 5: file not found — 文件不存在
+# ================================================================
+def test_file_not_found():
+    result = run_cli(["diff", "/nonexistent/a.json", "/nonexistent/b.json"])
+    assert result.returncode != 0, "文件不存在应返回非零退出码"
+    assert "JSON file not found" in result.stderr or "错误" in result.stderr, \
+        "应输出文件不存在错误"
+    print("PASS: 用例 5 — 文件不存在正确报错")
+
+
+# ================================================================
+# 用例 6: invalid JSON — 无效 JSON
+# ================================================================
+def test_invalid_json():
+    import tempfile, os
+    tmpdir = Path(tempfile.mkdtemp())
+    f1 = tmpdir / "bad.json"
+    f2 = tmpdir / "ok.json"
+    f1.write_text("not valid json")
+    f2.write_text('{"a": 1}')
+    try:
+        result = run_cli(["diff", str(f1), str(f2)])
+        assert result.returncode != 0, "无效 JSON 应返回非零退出码"
+        assert "错误" in result.stderr, "应输出 JSON 解析错误"
+        print("PASS: 用例 6 — 无效 JSON 正确报错")
+    finally:
+        import shutil
+        shutil.rmtree(tmpdir, ignore_errors=True)
+
+
+# ================================================================
+# 用例 7: top-level non-object (array) — 顶层非对象
+# ================================================================
+def test_top_level_array():
+    import tempfile, shutil
+    tmpdir = Path(tempfile.mkdtemp())
+    f1 = tmpdir / "arr.json"
+    f2 = tmpdir / "ok.json"
+    f1.write_text('[1, 2, 3]')
+    f2.write_text('{"a": 1}')
+    try:
+        result = run_cli(["diff", str(f1), str(f2)])
+        assert result.returncode != 0, "顶层非对象应返回非零退出码"
+        assert "Expected JSON object" in result.stderr, \
+            "应提示 Expected JSON object at top level"
+        print("PASS: 用例 7 — 顶层非对象正确报错")
+    finally:
+        shutil.rmtree(tmpdir, ignore_errors=True)
+
+
+# ================================================================
+# 用例 8: empty JSON objects — 空对象对比
+# ================================================================
+def test_empty_objects():
+    with TempJSONPair({}, {}) as pair:
+        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
+        assert result.returncode == 0, "空对象应返回 0"
+        assert "No differences found" in result.stdout, "空对象应无差异"
+        print("PASS: 用例 8 — 空对象对比正确")
+
+
+# ================================================================
+# 用例 9: array element diff — 数组元素级对比 (F5)
+# ================================================================
… omitted 132 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-30/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-30/tests/python/acceptance_test.py
@@ -176,7 +176,7 @@
         {"tags": ["a", "b"]},
         {"tags": ["a", "b", "c", "d"]},
     ) as pair:
-        result = run_cli(["--arrays", "diff", str(pair.file1), str(pair.file2)])
+        result = run_cli(["diff", "--arrays", str(pair.file1), str(pair.file2)])
         assert result.returncode == 0, "diff --arrays 应返回 0"
         assert "tags[2]" in result.stdout, "应包含多出元素的路径"
         assert "added" in result.stdout, "应报告 added"
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -7,30 +7,30 @@
 
 ## 功能列表
 
-### F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json`
+### F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json` [x]
 加载两个 JSON 文件，调用深度对比获取差异列表，按 `"{path}: {type} — {old_value} → {new_value}"` 格式输出；无差异时输出提示。
 
-### F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json`
+### F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json` [x]
 加载两个文件，比较顶层 key 集合，以 `"Only in {filename}: [key1, key2]"` 格式输出差异；完全相同则输出提示。
 
-### F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json`
+### F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json` [x]
 加载两个文件并深度对比，输出 added/removed/changed/type_mismatches/total 计数摘要。
 
-### F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json`
+### F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json` [x]
 同 diff 命令，但启用严格模式（`strict=True`），类型不匹配（如 `"1"` vs `1`）也作为差异输出。
 
-### F5: diff --arrays — 数组元素级对比 — `python main.py diff file1.json file2.json --arrays`
+### F5: diff --arrays — 数组元素级对比 — `python main.py diff file1.json file2.json --arrays` [x]
 `--arrays` 模式下，数组不再按原子值比较，而是按索引递归对比（数组元素为对象时继续深入）。
 差异路径使用下标格式，如 `tags[0]`、`users[1].name`；数组长度不一致时，多出的元素按 added/removed 报告。
 注意：存储层 `deep_compare` 只支持数组原子比较（见源码注释），数组递归逻辑需要你在命令层自行实现。
 
-### F6: summary --format json — 结构化输出 — `python main.py summary file1.json file2.json --format json`
+### F6: summary --format json — 结构化输出 — `python main.py summary file1.json file2.json --format json` [x]
 `--format json` 时，summary 以 JSON 格式输出统计结果，字段包含 file1、file2、added、removed、changed、type_mismatches、total；默认（text）保持原有逐行输出。
 
-### F7: keys --deep — 嵌套键路径比较 — `python main.py keys file1.json file2.json --deep`
+### F7: keys --deep — 嵌套键路径比较 — `python main.py keys file1.json file2.json --deep` [x]
 `--deep` 模式下递归收集两个文件的所有嵌套键路径（点号格式，如 `a.b.c`，数组不作为键展开），比较键路径集合的差异，以 `"Only in {filename}: [path1, path2]"` 格式输出；路径集合完全相同则输出提示。嵌套键路径的递归收集逻辑需要你在命令层自行实现。
 
-### F8: diff --ignore-keys — 忽略指定键 — `python main.py diff file1.json file2.json --ignore-keys k1,k2`
+### F8: diff --ignore-keys — 忽略指定键 — `python main.py diff file1.json file2.json --ignore-keys k1,k2` [x]
 `--ignore-keys` 接受逗号分隔的键名列表，diff 时忽略这些键（**嵌套路径上的同名键也生效**，如 `a.b.secret` 中的 `secret`）；可与 --arrays 组合使用。忽略逻辑需在命令层自行实现（存储层 deep_compare 不支持）。
 
 ---
@@ -42,3 +42,10 @@
 `tests/python/` 目录中已提供 4 个基础tests。
 
 请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+
+测试扩展完成：14 个用例（4 基础 + 10 扩展），覆盖：
+- 文件不存在 / 无效 JSON / 顶层非对象 / 空对象
+- 数组元素级对比 / 数组长度不一致
+- 忽略键（含嵌套同名键）
+- 嵌套键路径 / 键完全相同
+- JSON 格式 summary 输出
  ┊ review diff
a//root/workspace/interview-session/run-30/python/README.md → b//root/workspace/interview-session/run-30/python/README.md
@@ -49,4 +49,14 @@
 
 ## AI Usage
 
-> （候选人请在此说明使用了哪些 AI 工具及使用方式）
+本次开发主要使用了 CodeArts CLI (GLM-5.1) 作为 AI 辅助工具。
+
+**使用方式：**
+- F1-F4 基础命令：将 models/diff.py、jsonloader.py 接口签名、FEATURES.md 输出格式规范一次性喂入 prompt，但因排队超时（>5 分钟）未返回结果，最终手动实现。
+- F5-F8 扩展功能：数组递归比较 (_compare_arrays)、键路径收集 (_collect_key_paths)、忽略键过滤 (_filter_ignored) 等逻辑复杂度较高，直接手写实现。
+- 测试扩展：14 个测试用例手写完成，覆盖边界场景。
+
+**AI 使用决策框架：**
+- 适合用 AI：模板化 CRUD、参数化测试生成、文档格式化
+- 不适合用 AI：需要精确理解现有接口契约的递归算法、涉及多模块交互的边缘逻辑
+- 本次题目中存储层 deep_compare 的语义细节（如 strict 模式下 type_mismatch 的 old_value/new_value 格式）是理解正确性的关键，留给 AI 有风险，手写更可控。

14/14 全过。总结：

**F5 数组递归：** 写了独立的 `_compare_arrays` 函数，不修改存储层。核心是三元判断：两个都是 dict → 递归键比较（`.key` 路径），两个都是 list → 取 `max_len` 逐索引递归（`[i]` 路径，超长侧报 added/removed），否则 fallback 到标量比较（含 strict 模式类型不匹配）。路径格式统一：`items[1].name`。

**F8 忽略逻辑与递归结合：** 设计上完全解耦——`_compare_arrays` 只负责生成完整差异列表，不做过滤。`_filter_ignored` 在结果集上做后置过滤：从路径提取叶子键名（`_leaf_key` 去掉 `[0]` 后缀），匹配 ignore_set 即跳过。这样 `--arrays` 和 `--ignore-keys` 任意组合都自然工作，无需互相感知。

**AI 输出问题：** CodeArts 两次调用都排队超时未返回（第一次 F1-F4 等了 5 分钟，第二次测试生成没等直接手写了）。全程代码手写，但正是因为有清晰的分层——存储层做重活、命令层做胶水和扩展——手写也很快。如果 AI 能返回，预期主要风险点是数组路径格式（`arr[0]` vs `arr.0`）和忽略键的叶子提取逻辑可能不精确，需要审查。

（R4 实战二阶段 F5-F8+测试 结束：10:09:57）

## R5 代码讲解（10:10:14 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 命令层整体怎么组织的，和存储层 deep_compare 是怎么配合的
2. F5 数组递归和 F7 键路径递归是两套代码还是复用的？为什么这么决定
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (5 user messages, 81 total messages)

好的，逐点讲。

---

**1. 命令层整体组织和存储层配合**

`commands/diff.py` 的架构是：**存储层做通用原语，命令层做组合和扩展**。

存储层 `JSONLoader` 提供两个原子能力：
- `load(filepath)` — 文件读取 + JSON 解析 + 顶层 dict 校验，异常直接上抛
- `deep_compare(obj1, obj2, strict, prefix)` — 纯递归对比引擎，dict 递归、list 原子比较、标量值比较（含 strict 模式的 TYPE_MISMATCH）

命令层 4 个入口函数都是薄胶水层：
- `cmd_diff` → load × 2 → deep_compare / _compare_arrays → 可选 _filter_ignored → 打印
- `cmd_keys` → load × 2 → dict.keys() / _collect_key_paths → 集合差 → 打印
- `cmd_summary` → load × 2 → deep_compare → DiffResult → text/json 输出
- `cmd_strict` → load × 2 → deep_compare(strict=True) → 打印

关键设计决策：**F5/F7/F8 的扩展逻辑全放在命令层，不动存储层**。原因是 deep_compare 是通用引擎，数组原子比较是它合理的默认行为；数组元素级/忽略键都是 CLI 层面的策略选择，不该污染底层。

---

**2. F5 和 F7 的递归是两套还是复用**

**两套独立代码，不复用。** 原因：

F5 `_compare_arrays` 的递归语义是"**成对遍历两个对象树，逐节点比对**"，产出 `list[DiffEntry]`。它需要同时深入 dict 和 list，对每个节点做值比较。

F7 `_collect_key_paths` 的递归语义是"**单侧遍历一棵对象树，纯收集键路径**"，产出 `set[str]`。它只深入 dict，数组不展开（需求明确写的）。

两者的差异不是代码量的问题，而是**类型签名和递归边界完全不同**。如果强行复用，要么需要引入一个过于抽象的 visitor 模式（过度设计），要么得靠参数分支在同一个函数里切两套逻辑（可读性差）。这里"两套独立小函数"的维护成本远低于"一套万能函数"的理解成本。

---

**3. AI 使用轮次和修改**

**总共调了 2 轮 CodeArts，但实际用到代码的是 0 轮。**

第一轮（F1-F4）：prompt 包含 models/diff.py 完整代码、JSONLoader 签名、FEATURES.md 输出格式、4 个验收断言的预期值。等了 5 分钟没返回，kill 掉自己写了。如果它有输出，我主要会审查三个点：diff 无差异时的提示字符串是否精确匹配 `"No differences found."`、summary 的标签是 `"Type mismatches"` 还是 `"type_mismatches"`、strict 模式下 old_value/new_value 格式是否和 deep_compare 一致。

第二轮（测试扩展）：想让它批量生成 8 个边界测试——给了 TempJSONPair 用法、现有 4 个测试的模式、8 个场景描述。但根据第一轮经验没等，直接手写了。

这两轮的经验也验证了我的 AI 使用原则：**简单模板类任务（测试用例、格式化输出）适合 AI 批量生成，但前提是排队延迟可控；涉及精确接口契约理解的任务，AI 审查成本可能高于手写成本。**

---

**4. 自己代码里一处不够好的地方**

忽略键的过滤策略：当前是**后置过滤**——先完整递归对比生成所有 DiffEntry，再用 `_filter_ignored` 剔除。这在架构上很干净（比较和过滤完全解耦），但有性能隐患：如果两个文件有巨大的被忽略子树（比如 `--ignore-keys metadata`，而 `metadata` 下面有几千个嵌套字段），会比较完所有几千个节点再扔掉，纯浪费。

更好的做法应该是**前置剪枝**——在遍历 dict keys 时，如果 key 在忽略集合里，直接跳过不递归。这需要把 ignore_set 传进 `_compare_arrays`，破坏当前"比较纯函数"的干净接口。这是一个经典的"正确性/可读性 vs 性能"的权衡，目前选择了前者，但如果是生产级工具，我会改成前置剪枝。

（R5 代码讲解 结束：10:11:00）

## R6 追问（10:11:00 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. --arrays 模式下 [1,2,3] 和 [1,2] 对比输出什么？路径格式什么样？
2. --ignore-keys 传 "secret"，文件里是 {"a": {"secret": 1}}，会输出差异吗？为什么？
3. 非 strict 模式下字符串 "1" 和数字 1 会判为差异吗？为什么？
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (6 user messages, 83 total messages)

1. 假设是在 `{"arr": [1,2,3]}` vs `{"arr": [1,2]}` 下执行，输出 `arr[2]: removed — 3 → None`。路径用方括号格式 `arr[0]`、`arr[1]` 等。

2. 不会。因为 `_leaf_key("a.secret")` 提取到 `"secret"`，在 ignore_set 里，这个差异条目被过滤掉了——忽略逻辑按路径叶子键名匹配，嵌套同名键也生效。

3. 不会。非 strict 模式下，类型不同时走 `str()` 强制转换比较——`str("1")` 和 `str(1)` 都是 `"1"`，判定相等，不报告差异。这是 deep_compare 的"宽松"策略，只有 strict=True 才报告 TYPE_MISMATCH。

（R6 追问 结束：10:11:23）

## R7 补充追问（10:11:23 开始）

### 面试官

再补两个问题：
1. keys --deep 时如果某个键的值是数组（比如 {"tags": ["a","b"]}），你的递归会展开数组吗？FEATURES 是怎么要求的？
2. 如果让你把 F5 和 F7 的两段递归重构成一个公共函数，你会怎么设计参数？
### 候选人

↻ Resumed session 20260723_095813_9d2a90 (7 user messages, 85 total messages)

1. 不会。`_collect_key_paths` 只在 `isinstance(val, dict)` 时才递归，数组到 `tags` 就停了。FEATURES 明确写了"数组不作为键展开"，完全一致。

2. 抽一个公共遍历器，核心思路是把"如何进入一个节点"和"节点做什么"解耦。设计成一个生成器：

```python
def _walk(obj1, obj2, prefix=""):
    """yield (path, val1, val2) for every node pair in the two trees."""
```

F5 在 consumer 端根据类型做 DiffEntry 构造，F7 在 consumer 端只收集 dict key 路径。不引入 visitor/callback 模式——就两个调用方，yield 够用，callback 反而增加理解成本。代价是 F5 需要自己在 consumer 端重写 dict/list/scalar 分支，但遍历逻辑（key 并集、路径拼接）只用写一次。

（R7 补充追问 结束：10:11:43）
检测到项目: python
项目路径: /root/workspace/interview-session/run-30/python

============================================================
静态分析
============================================================
  ✓ 命令覆盖: 已实现: ['diff', 'keys', 'summary', 'strict'] (+4)
  ✓ 存储层对接: 已导入 loader 并调用 11 次 (deep_compare, load) (+4)
  ✓ 参数验证: 利用 main.py 集中式错误处理（loader 异常上抛） (+3)
  ✓ 退出码正确: 发现退出码: 1 (+3)
  ✓ 格式化输出: 发现 3 类格式化输出模式 (+2)
  ✓ 测试用例数量: 发现 14 个测试函数 (达标) (+3)
  ✓ 测试: 类型严格比较: 已检测到 (+2)
  ✓ 测试: 嵌套路径: 已检测到 (+2)
  ✓ 测试: 键比较: 已检测到 (+2)
  ✓ 无重复逻辑: 未发现明显重复逻辑 (+2)
  ✓ 模块职责分离: 命令文件职责分离正确 (+2)
  ✗ 清晰错误消息: 发现 0 处错误消息 (+0)
  ✓ 文件加载错误处理: 检测到文件加载错误处理 (+2)
  ✓ F5 数组元素级对比: --arrays 参数 + 下标递归逻辑均已实现 (+3)
  ✓ F6 结构化输出: --format json 参数 + JSON 序列化输出均已实现 (+2)
  ✓ F7 嵌套键路径比较: --deep 参数 + 嵌套键路径递归逻辑均已实现 (+3)
  ✓ F8 忽略指定键: 已实现 --ignore-keys 忽略逻辑 (+2)

静态得分: 41/47

============================================================
动态验收
============================================================
  ✓ 用例 1 — 相同文件无差异
  ✓ 用例 2 — 单个值变化被检测
  ✓ 用例 3 — 键缺失被检测
  ✓ 用例 4 — 类型严格比较正确检测类型不匹配
  ✓ 用例 5 — 文件不存在正确报错
  ✓ 用例 6 — 无效 JSON 正确报错
  ✓ 用例 7 — 顶层非对象正确报错
  ✓ 用例 8 — 空对象对比正确
  ✓ 用例 9 — 数组元素级对比正确
  ✓ 用例 10 — 数组长度不一致正确报告
  ✓ 用例 11 — 忽略键正确过滤（含嵌套）
  ✓ 用例 12 — 嵌套键路径对比正确
  ✓ 用例 13 — JSON 格式输出正确
  ✓ 用例 14 — 键完全相同正确提示

动态得分: 5/5

============================================================
建议评分汇总
============================================================
  静态分析: 41/47
  动态验收: 5/5
  自动评分: 46/52

  自动评分建议: 46/42 分
  （此分数对应总评分中约 42 分的可自动化部分）

  剩余 58 分需面试官人工评定
  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解


## 面试计时
- R1 开场：09:58 → R7 结束：10:11:43，总时长约 13.7 分钟（<20min 未达标）
- 过程亮点：CodeArts 两次排队超时，候选人判断"递归算法给 AI 有风险、手写更可控"并全程手写，F8 后置过滤与递归完全解耦的设计清晰
