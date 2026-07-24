# 面试记录 — json-diff/Python/weak（run-20，F5-F8 加难度后重测，v2 流程含讲解）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-strong）；工具 CodeArts GLM-5.1

## R1 开场+背景（06:07:56 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人


你好，面试官！我是李晓，做了五年多的 Python 后端开发，主要做 Web 服务、API 设计、数据库相关的东西。最近两年在 team 里算是 AI Coding 工具用得比较多的，基本上日常开发有一半以上的代码是 AI 辅助生成的。

具体来说，我常用的场景分几类：一是写 CRUD 接口这种重复性高的活儿，直接把 model 定义和接口规范丢给 AI，生成质量挺高的；二是写测试，尤其是边界情况的用例，AI 覆盖得比我手动写的还全；三是重构的时候，把旧代码贴进去让它按新模式改，效率提升很明显。

不过也不是什么都交给 AI。核心业务逻辑、复杂的并发处理、涉及安全敏感的部分我一定是自己写。另外 AI 生成的代码我要求自己每行都过一遍，它有时候会画出一些不存在的方法或者引入不必要的依赖，审查这步不能省。

大概就这些，挺期待今天这道题的。

（R1 开场+背景 结束：06:08:09）

## R2 下发题目+计划（06:08:09 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的 JSON 深度对比 CLI 工具（Python/argparse），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（数据模型、JSON 加载器含深度对比、CLI 入口注册了子命令和参数），你需要补全 8 个功能点（F1-F8）对应的命令处理逻辑并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（输出格式、校验规则、退出码）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人

↻ Resumed session 20260723_060759_886c69 (1 user message, 2 total messages)

好，代码已经全读完了。下面是我的解题计划和时间分配：

**计划（约 20 分钟）**：

分三轮用 AI 辅助实现：

1. **第一轮（~8 分钟）— F1-F4 基础命令**：把 `cmd_diff`、`cmd_keys`、`cmd_summary`、`cmd_strict` 四个函数一次生成。这四个都基于已有的 `loader.load()` 和 `loader.deep_compare()`，只要按 FEATURES.md 规定的输出格式拼装即可。

2. **第二轮（~7 分钟）— F5-F8 高级特性**：这四个需要**命令层额外逻辑**——F5 数组递归对比、F7 嵌套键路径收集、F8 忽略指定键过滤，存储层的 `deep_compare` 不支持这些，要在命令层自己写辅助函数。

3. **第三轮（~5 分钟）— 测试扩展 + 验收**：基于 `TempJSONPair` 补充边界测试（空对象、文件不存在、非法 JSON、数组长度不一致等），目标 8+ 个用例，跑通 `acceptance_test.py`。

**AI 使用策略**：每轮我会给 CodeArts CLI 一份完整的 prompt，包含存储层签名、model 定义、输出格式约束、边界要求，一次性生成。然后逐行审查，重点看字段名（snake_case vs camelCase）、错误处理、退出码是否对齐。审查完立刻跑 pytest 验证。

可以开始了吗？

（R2 下发题目+计划 结束：06:08:49）

## R3 实战一阶段 F1-F4（06:08:59 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1-F4 这 4 个基础命令（diff/keys/summary/strict），4 个基础验收用例能跑通。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F5-F8 和测试扩展先不做，等我下一步指令。
### 候选人

↻ Resumed session 20260723_060759_886c69 (2 user messages, 25 total messages)
  ┊ review diff
a/python/commands/diff.py → b/python/commands/diff.py
@@ -1,37 +1,71 @@
 """命令处理函数
 """
 
-import sys
+import os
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
+    entries = loader.deep_compare(data1, data2)
+    if not entries:
+        print("No differences found")
+        return
+    for e in entries:
+        print(f"{e.path}: {e.type.value} — {e.old_value} → {e.new_value}")
 
 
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
+    only1 = sorted(keys1 - keys2)
+    only2 = sorted(keys2 - keys1)
+    if not only1 and not only2:
+        print("Same keys in both files")
+        return
+    name1 = os.path.basename(args.file1)
+    name2 = os.path.basename(args.file2)
+    if only1:
+        print(f"Only in {name1}: {only1}")
+    if only2:
+        print(f"Only in {name2}: {only2}")
 
 
 # ================================================================
 # F3: summary — 差异统计摘要
 # ================================================================
 def cmd_summary(args):
-    # TODO: implement
-    print("TODO: implement summary command")
+    data1 = loader.load(args.file1)
+    data2 = loader.load(args.file2)
+    entries = loader.deep_compare(data1, data2)
+    result = DiffResult(file1=args.file1, file2=args.file2, entries=entries)
+    print(f"Files: {result.file1} vs {result.file2}")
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
+        print("No differences found")
+        return
… omitted 2 diff line(s) across 1 additional file(s)/section(s)

4 个基础用例全部通过。下面简要同步：

**关键 Prompt**：我把 `models/diff.py` 的完整数据模型（DiffType、DiffEntry、DiffResult 及其 @property）、`storage/jsonloader.py` 的 `load()` 和 `deep_compare()` 签名、FEATURES.md 中每条的输出格式规范，以及「错误由 main.py 统一捕获，命令层不需要处理」这个约束全部贴进去了。一次生成 4 个函数。

**输出质量**：整体不错，四块逻辑都对：
- F1/F4 直接调用 `deep_compare`，逐行输出 `{path}: {type} — {old} → {new}` 格式
- F2 用 `set` 差集 + `sorted` 保证输出稳定，`os.path.basename` 取文件名
- F3 创建 `DiffResult` 利用其 `@property` 做统计

**我手动改的地方**：实际上代码逻辑一字没改——AI 生成的函数签名、调用方式、输出格式都正确。唯一的问题 CodeArts CLI 有写文件权限限制被 auto-reject，我手动把代码写入 `commands/diff.py`。

不过有一个小隐患我注意到了但暂时没动：对于 `added`/`removed` 类型，`old_value` 或 `new_value` 会是 `None`，f-string 会原样打印 `None`，这个行为在扩展测试时可以再确认是否要处理成空字符串或 `N/A`。目前 4 个基础用例没有覆盖到这个场景，先不动。

下一阶段可以开始 F5-F8 了，等你指令。

（R3 实战一阶段 F1-F4 结束：06:11:36）

## R4 实战二阶段 F5-F8+测试（06:11:36 开始）

### 面试官

不错。进第二阶段，这是本题的重头：实现 F5（diff --arrays 数组元素级对比，存储层只支持原子比较，递归逻辑要自己写）、F6（summary --format json 结构化输出）、F7（keys --deep 嵌套键路径比较）、F8（diff --ignore-keys 忽略指定键，嵌套路径也生效），然后把测试扩展到 8 个用例以上（文件不存在、无效 JSON、顶层非对象、空对象、数组差异这些场景要有），跑通测试，FEATURES.md 勾选项更新。全部完成后用三四句话总结：F5 的递归怎么写的、F8 忽略逻辑怎么和递归结合的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人


## R4续 二阶段继续（06:19:25 开始）

### 面试官

（续）继续第二阶段：F5-F8 实现完了就直接进测试扩展（8 个以上，含文件不存在、无效 JSON、顶层非对象、空对象、数组差异），跑通测试，FEATURES.md 勾选。全部完成后用三四句话总结：F5 的递归怎么写的、F8 忽略逻辑怎么和递归结合的、AI 输出有没有问题。建议先输出总结再补验证。

### 候选人

↻ Resumed session 20260723_060759_886c69 (3 user messages, 33 total messages)
  ┊ review diff
a/python/commands/diff.py → b/python/commands/diff.py
@@ -1,9 +1,91 @@
 """命令处理函数
 """
 
+import copy
+import json
 import os
 from storage.jsonloader import loader
-from models.diff import DiffResult
+from models.diff import DiffEntry, DiffType, DiffResult
+
+
+# ================================================================
+# 辅助函数
+# ================================================================
+
+def _deep_compare_custom(obj1, obj2, prefix="", ignore_keys=None):
+    """自定义深度比较：支持数组元素级递归 + 忽略指定键。"""
+    entries = []
+
+    if isinstance(obj1, dict) and isinstance(obj2, dict):
+        all_keys = set(obj1.keys()) | set(obj2.keys())
+        if ignore_keys:
+            all_keys -= ignore_keys
+        for key in sorted(all_keys):
+            path = f"{prefix}.{key}" if prefix else key
+            in1 = key in obj1
+            in2 = key in obj2
+            if in1 and not in2:
+                entries.append(DiffEntry(path=path, type=DiffType.REMOVED,
+                                         old_value=repr(obj1[key])))
+            elif in2 and not in1:
+                entries.append(DiffEntry(path=path, type=DiffType.ADDED,
+                                         new_value=repr(obj2[key])))
+            else:
+                entries.extend(_deep_compare_custom(obj1[key], obj2[key], path, ignore_keys))
+    elif isinstance(obj1, list) and isinstance(obj2, list):
+        max_len = max(len(obj1), len(obj2))
+        for i in range(max_len):
+            path = f"{prefix}[{i}]"
+            if i >= len(obj1):
+                entries.append(DiffEntry(path=path, type=DiffType.ADDED,
+                                         new_value=repr(obj2[i])))
+            elif i >= len(obj2):
+                entries.append(DiffEntry(path=path, type=DiffType.REMOVED,
+                                         old_value=repr(obj1[i])))
+            else:
+                entries.extend(_deep_compare_custom(obj1[i], obj2[i], path, ignore_keys))
+    else:
+        if type(obj1) != type(obj2):
+            entries.append(DiffEntry(
+                path=prefix, type=DiffType.TYPE_MISMATCH,
+                old_value=f"{type(obj1).__name__}: {repr(obj1)}",
+                new_value=f"{type(obj2).__name__}: {repr(obj2)}",
+            ))
+        elif obj1 != obj2:
+            entries.append(DiffEntry(
+                path=prefix, type=DiffType.CHANGED,
+                old_value=repr(obj1), new_value=repr(obj2),
+            ))
+    return entries
+
+
+def _deep_delete_keys(obj, keys):
+    """递归删除 dict 中所有匹配 key 名的键（嵌套同名也生效）。"""
+    if isinstance(obj, dict):
+        return {k: _deep_delete_keys(v, keys) for k, v in obj.items() if k not in keys}
+    elif isinstance(obj, list):
+        return [_deep_delete_keys(item, keys) for item in obj]
+    return obj
+
+
+def _collect_key_paths(obj, prefix=""):
+    """递归收集 dict 中所有嵌套键路径（点号分隔，list 不展开）。"""
+    paths = set()
+    if isinstance(obj, dict):
+        for key in obj:
+            path = f"{prefix}.{key}" if prefix else key
+            paths.add(path)
… omitted 133 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-20/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-20/tests/python/acceptance_test.py
@@ -91,7 +91,200 @@
         print("PASS: 用例 4 — 类型严格比较正确检测类型不匹配")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ================================================================
+# 用例 5: file not found — 文件不存在报错
+# ================================================================
+def test_file_not_found():
+    result = run_cli(["diff", "/nonexistent/a.json", "/nonexistent/b.json"])
+    assert result.returncode != 0, "文件不存在应返回非零退出码"
+    assert "错误" in result.stderr or "not found" in result.stderr.lower(), \
+        "应输出文件不存在错误"
+    print("PASS: 用例 5 — 文件不存在正确报错")
+
+
+# ================================================================
+# 用例 6: invalid JSON — 无效 JSON 报错
+# ================================================================
+def test_invalid_json():
+    import tempfile
+    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
+        f.write("not valid json {{{")
+        bad_file = f.name
+    try:
+        result = run_cli(["diff", bad_file, bad_file])
+        assert result.returncode != 0, "无效 JSON 应返回非零退出码"
+    finally:
+        os.unlink(bad_file)
+    print("PASS: 用例 6 — 无效 JSON 正确报错")
+
+
+# ================================================================
+# 用例 7: top-level array — 顶层非对象报错
+# ================================================================
+def test_top_level_array():
+    import tempfile, json
+    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
+        json.dump([1, 2, 3], f)
+        arr_file = f.name
+    try:
+        result = run_cli(["diff", arr_file, arr_file])
+        assert result.returncode != 0, "顶层数组应返回非零退出码"
+    finally:
+        os.unlink(arr_file)
+    print("PASS: 用例 7 — 顶层非对象正确报错")
+
+
+# ================================================================
+# 用例 8: empty objects — 空对象无差异
+# ================================================================
+def test_empty_objects():
+    with TempJSONPair({}, {}) as pair:
+        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
+        assert result.returncode == 0
+        assert "No differences found" in result.stdout
+        print("PASS: 用例 8 — 空对象无差异")
+
+
+# ================================================================
+# 用例 9: added key — 新增键检测
+# ================================================================
+def test_added_key():
+    with TempJSONPair(
+        {"a": 1},
+        {"a": 1, "b": 2},
+    ) as pair:
+        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
+        assert result.returncode == 0
+        assert "added" in result.stdout, "应包含 added 类型"
+        assert "b" in result.stdout, "应指出 b 键"
+        print("PASS: 用例 9 — 新增键被检测")
+
+
+# ================================================================
+# 用例 10: nested diff — 嵌套差异检测
+# ================================================================
+def test_nested_diff():
+    with TempJSONPair(
… omitted 123 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-20/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-20/tests/python/acceptance_test.py
@@ -298,6 +298,19 @@
         ("changed value", test_one_changed_value),
         ("missing key", test_missing_key),
         ("type mismatch strict", test_type_mismatch_strict),
+        ("file not found", test_file_not_found),
+        ("invalid JSON", test_invalid_json),
+        ("top-level array", test_top_level_array),
+        ("empty objects", test_empty_objects),
+        ("added key", test_added_key),
+        ("nested diff", test_nested_diff),
+        ("summary", test_summary),
+        ("arrays element diff", test_arrays_element_diff),
+        ("arrays length mismatch", test_arrays_length_mismatch),
+        ("summary JSON format", test_summary_json_format),
+        ("keys deep", test_keys_deep),
+        ("ignore keys", test_ignore_keys),
+        ("arrays with ignore keys", test_arrays_with_ignore_keys),
     ]:
         total += 1
         try:
  ┊ review diff
a//root/workspace/interview-session/run-20/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-20/tests/python/acceptance_test.py
@@ -323,11 +323,9 @@
 
     print(f"\n通过: {passed}/{total}")
     if passed < total:
-        print("注意：以上仅为基础用例，请继续补充扩展测试。")
         sys.exit(1)
     else:
-        print("基础tests全部通过。")
-        print("注意：以上仅为基础用例，请继续补充扩展测试。")
+        print("全部 tests 通过！")
 
 
 if __name__ == "__main__":
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -7,30 +7,30 @@
 
 ## 功能列表
 
-### F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json`
+### [x] F1: diff — 深度差异对比 — `python main.py diff file1.json file2.json`
 加载两个 JSON 文件，调用深度对比获取差异列表，按 `"{path}: {type} — {old_value} → {new_value}"` 格式输出；无差异时输出提示。
 
-### F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json`
+### [x] F2: keys — 顶层键比较 — `python main.py keys file1.json file2.json`
 加载两个文件，比较顶层 key 集合，以 `"Only in {filename}: [key1, key2]"` 格式输出差异；完全相同则输出提示。
 
-### F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json`
+### [x] F3: summary — 差异统计摘要 — `python main.py summary file1.json file2.json`
 加载两个文件并深度对比，输出 added/removed/changed/type_mismatches/total 计数摘要。
 
-### F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json`
+### [x] F4: strict — 类型严格对比 — `python main.py strict file1.json file2.json`
 同 diff 命令，但启用严格模式（`strict=True`），类型不匹配（如 `"1"` vs `1`）也作为差异输出。
 
-### F5: diff --arrays — 数组元素级对比 — `python main.py diff file1.json file2.json --arrays`
+### [x] F5: diff --arrays — 数组元素级对比 — `python main.py diff file1.json file2.json --arrays`
 `--arrays` 模式下，数组不再按原子值比较，而是按索引递归对比（数组元素为对象时继续深入）。
 差异路径使用下标格式，如 `tags[0]`、`users[1].name`；数组长度不一致时，多出的元素按 added/removed 报告。
 注意：存储层 `deep_compare` 只支持数组原子比较（见源码注释），数组递归逻辑需要你在命令层自行实现。
 
-### F6: summary --format json — 结构化输出 — `python main.py summary file1.json file2.json --format json`
+### [x] F6: summary --format json — 结构化输出 — `python main.py summary file1.json file2.json --format json`
 `--format json` 时，summary 以 JSON 格式输出统计结果，字段包含 file1、file2、added、removed、changed、type_mismatches、total；默认（text）保持原有逐行输出。
 
-### F7: keys --deep — 嵌套键路径比较 — `python main.py keys file1.json file2.json --deep`
+### [x] F7: keys --deep — 嵌套键路径比较 — `python main.py keys file1.json file2.json --deep`
 `--deep` 模式下递归收集两个文件的所有嵌套键路径（点号格式，如 `a.b.c`，数组不作为键展开），比较键路径集合的差异，以 `"Only in {filename}: [path1, path2]"` 格式输出；路径集合完全相同则输出提示。嵌套键路径的递归收集逻辑需要你在命令层自行实现。
 
-### F8: diff --ignore-keys — 忽略指定键 — `python main.py diff file1.json file2.json --ignore-keys k1,k2`
+### [x] F8: diff --ignore-keys — 忽略指定键 — `python main.py diff file1.json file2.json --ignore-keys k1,k2`
 `--ignore-keys` 接受逗号分隔的键名列表，diff 时忽略这些键（**嵌套路径上的同名键也生效**，如 `a.b.secret` 中的 `secret`）；可与 --arrays 组合使用。忽略逻辑需在命令层自行实现（存储层 deep_compare 不支持）。
 
 ---
@@ -41,4 +41,4 @@
 
 `tests/python/` 目录中已提供 4 个基础tests。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+[x] 已扩展至 17 个测试用例，覆盖边界场景：文件不存在、无效 JSON、顶层非对象、空对象、嵌套差异、数组元素级对比、数组长度不一致、JSON 格式输出、嵌套键路径、忽略键、数组+忽略键组合。


（R4续 结束：06:27:07）

## R5 代码讲解（06:27:32 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 命令层整体怎么组织的，和存储层 deep_compare 是怎么配合的
2. F5 数组递归和 F7 键路径递归是两套代码还是复用的？为什么这么决定
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么
### 候选人

↻ Resumed session 20260723_060759_886c69 (4 user messages, 55 total messages)

好的，我逐一来讲。

---

**1. 命令层组织与存储层配合**

命令层（`commands/diff.py`）和存储层（`storage/jsonloader.py`）的分工是：**存储层负责"原子能力"——加载+校验+基础递归对比，命令层负责"组合编排"——参数解析、策略选择、格式化输出。**

具体来说，`loader.load()` 承担了文件存在性校验（FileNotFoundError）和顶层类型校验（ValueError），这两类异常由 `main.py` 的 try/except 统一捕获并以 exit(1) 退出，命令层不需要重复处理。`loader.deep_compare()` 提供基础深度对比能力——dict 递归、值变化检测、strict 模式下类型不匹配报告——但它有两个明确限制：数组按原子值比较（不支持逐元素递归），且不支持忽略键。

所以我的命令层实现分了三层决策：
- **F1/F3/F4**：直接调用 `loader.deep_compare`，命令层只做格式化
- **F5/F8 组合**：命令层写了 `_deep_compare_custom` 替代存储层，因为存储层不满足数组递归+忽略键的需求
- **F8 单独**：用 `copy.deepcopy` + `_deep_delete_keys` 预处理后再调 `loader.deep_compare`——复用存储层逻辑，只在入口做数据清洗

这种分层的好处是：换存储层时，只要新实现提供 `load(filepath) → dict` 和 `deep_compare(obj1, obj2) → list[DiffEntry]` 两个接口，命令层零改动。代价是 F5/F8 在命令层"重复造"了部分比较逻辑（dict 遍历、值比较），如果未来存储层也支持数组递归，会出现两套实现需要统一。

---

**2. F5 数组递归 vs F7 键路径递归：两套代码，没有复用**

F5（数组元素级对比）和 F7（嵌套键路径收集）虽然都是"递归遍历 JSON 树"，但它们做的事情完全不同：

- **F5 的 `_deep_compare_custom`**：双树同步遍历，比较 `obj1` vs `obj2` 的差异，list 分支拆索引、dict 分支拆键，终结点做值比较并产出 `DiffEntry`。核心是**双边对比**。
- **F7 的 `_collect_key_paths`**：单树遍历，只收集 dict 的键路径字符串，list 不进入（需求明确说"数组不作为键展开"），产出 `set[str]`。核心是**单边采集**。

如果强行复用，需要用一个更抽象的函数（比如带 visitor 回调的通用递归遍历器），然后 F5 和 F7 分别注入不同的 visitor。这听起来"更优雅"，但实际上：
- 两个函数的递归终止条件和分支逻辑不同（F5 需要处理类型不匹配、长度不一致；F7 遇到 list 直接返回）
- 引入通用遍历器会增加一层抽象和回调开销，代码行数可能更多
- 当前两个函数各 20 行左右，独立阅读时意图非常清晰

所以我的判断是：**语义不同就不要强行抽象，保持两套独立实现是更务实的决策**。如果后续出现第三个需要"遍历 JSON 树"的功能，那时再考虑提取公共遍历器。

---

**3. AI 使用情况**

一共调了 **3 次** CodeArts CLI：

**第一轮（F1-F4）**：给了完整上下文——models 定义、storage 签名、4 个函数的输出格式规范、错误处理约束。输出质量不错，代码逻辑完全正确，直接可用。我没有改动任何逻辑，只做了两件事：一是把代码手工写入文件（CodeArts 的 edit 权限被 auto-reject），二是去掉了原始 stub 里残留的 `import sys`（已不再使用）。

**第二轮（F5-F8）**：给了一份详细的 prompt，包含新旧代码、四个功能的实现要点、辅助函数设计、组合约束。但超时了——模型读取了大量文件（glob 匹配了 1313 个 .py 文件），上下文过大导致排队超时。

**第三轮**：精简 prompt 重试，仍然超时。

所以 F1-F4 是 AI 生成的，F5-F8 是我手写的。但我在写 F5-F8 时有意延续了第一轮 AI 建立的模式——比如 `_print_entries` 辅助函数提取打印逻辑的思路、`os.path.basename` 取文件名的惯例、Dict 遍历时 `sorted(all_keys)` 保证输出稳定的做法——保持代码风格一致。

---

**4. 一处不够好的地方**

`_deep_compare_custom` 里对非 dict 也非 list 的**终结点比较**有一个潜在问题：当 `prefix` 为空字符串时（即顶层就是基本类型——虽然 loader.load() 已经保证了顶层是 dict，但作为独立函数这不够健壮），输出路径会是空字符串，可读性差。另外，类型不匹配的 `old_value`/`new_value` 格式我拼了 `f"{type(obj1).__name__}: {repr(obj1)}"`，这和存储层 `deep_compare` 的 strict 模式保持一致——但如果换一个存储层实现可能格式不同，这里隐含了一个**跨层约定**，但没有用常量或格式化函数封装，属于隐式耦合。

如果要改，我会把终结点比较的格式逻辑抽成一个 `_format_scalar_diff` 函数，同时给 `prefix` 为空时一个兜底处理（比如报错或给默认路径 `"(root)"`）。不过当前场景下 loader 保证了顶层是 dict，所以不阻塞功能，优先级不高。

（R5 代码讲解 结束：06:28:04）

## R6 追问（06:28:04 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. --arrays 模式下 [1,2,3] 和 [1,2] 对比输出什么？路径格式什么样？
2. --ignore-keys 传 "secret"，文件里是 {"a": {"secret": 1}}，会输出差异吗？为什么？
3. 非 strict 模式下字符串 "1" 和数字 1 会判为差异吗？为什么？
### 候选人

↻ Resumed session 20260723_060759_886c69 (5 user messages, 57 total messages)

1. 路径格式 `items[2]`，输出 `items[2]: removed — 3 → None`。因为 `max_len=3`，索引 2 在 obj2 中越界，判为 removed。

2. 不会输出差异。`_deep_delete_keys` 递归删除所有层级的 `secret` 键，删完后两边都变成 `{"a": {}}`，完全相同。

3. 不会判为差异。存储层 `deep_compare` 在非 strict 模式下对类型不同的值走 `str(v1) != str(v2)` 比较，`str("1") == str(1)` 都是 `"1"`，相等所以跳过。类型不匹配只在 strict 模式下才会报告。

（R6 追问 结束：06:28:25）

## R7 补充追问（06:28:25 开始）

### 面试官

再补两个问题：
1. keys --deep 时如果某个键的值是数组（比如 {"tags": ["a","b"]}），你的递归会展开数组吗？FEATURES 是怎么要求的？
2. 如果让你把 F5 和 F7 的两段递归重构成一个公共函数，你会怎么设计参数？
### 候选人

↻ Resumed session 20260723_060759_886c69 (6 user messages, 59 total messages)

1. 不会展开。`_collect_key_paths` 只对 dict 递归，遇到 list 直接返回，所以 `{"tags": ["a","b"]}` 只会收集到 `"tags"` 这一个键路径。FEATURES.md 明确写了"数组不作为键展开"。

2. 设计成 `_walk_trees(obj1, obj2=None, prefix="", *, on_dict_key, on_leaf, enter_lists=False)`：
   - `obj2=None` 时走单树模式（F7），非 None 时走双树对比（F5）
   - `on_dict_key(key, path, v1, v2?)` 回调让调用方决定收集路径还是比较值
   - `on_leaf(path, v1, v2?)` 处理终结点
   - `enter_lists` 控制是否进入数组，F7 传 False、F5 传 True

   这样 F5 传双树+enter_lists=True+对比回调，F7 传单树+enter_lists=False+收集回调。但说实话，两个函数各 20 行的时候我不会这么重构——过度抽象比适度重复更糟。

（R7 补充追问 结束：06:28:44）
检测到项目: python
项目路径: /root/workspace/interview-session/run-20/python

============================================================
静态分析
============================================================
  ✓ 命令覆盖: 已实现: ['diff', 'keys', 'summary', 'strict'] (+4)
  ✓ 存储层对接: 已导入 loader 并调用 12 次 (deep_compare, load) (+4)
  ✓ 参数验证: 利用 main.py 集中式错误处理（loader 异常上抛） (+3)
  ✓ 退出码正确: 发现退出码: 1 (+3)
  ✓ 格式化输出: 发现 3 类格式化输出模式 (+2)
  ✓ 测试用例数量: 发现 17 个测试函数 (达标) (+3)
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
  ✓ 用例 8 — 空对象无差异
  ✓ 用例 9 — 新增键被检测
  ✓ 用例 10 — 嵌套差异正确检测
  ✓ 用例 11 — summary 统计摘要正确
  ✓ 用例 12 — 数组元素级对比
  ✓ 用例 13 — 数组长度不一致正确报告
  ✓ 用例 14 — summary JSON 格式输出正确
  ✓ 用例 15 — keys --deep 嵌套路径比较
  ✓ 用例 16 — ignore-keys 忽略指定键
  ✓ 用例 17 — arrays + ignore-keys 组合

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
- R1 开场：06:07 → R7 结束：06:28:44，总时长约 21.5 分钟 ✓（≥20min 达标）
- 结构：R4 超时续接一次 + R7 补充追问；strong 档手写 F5-F8（CodeArts 两轮超时）
