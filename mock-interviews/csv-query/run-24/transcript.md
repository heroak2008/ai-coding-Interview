# 面试记录 — csv-query/Python/average（run-24，F5 group + F6 != 加难度后重测，v2 流程）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-average）；工具 CodeArts GLM-5.1

## R1 开场+背景（07:03:36 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人


好的，面试官你好！我叫李晓，做了 3 年 Python 后端开发，主要用 Django 和 FastAPI 做 Web 服务，平时处理业务接口、数据处理这些比较多。技术栈不算特别深，能独立干活但也不敢说自己是高手。

AI Coding 这块，我大概是去年开始接触的，最开始用 GitHub Copilot 做代码补全，确实省了不少敲模板代码的时间。后来团队推 CodeArts CLI，我也开始用它来做一些更重的活——比如根据需求直接生成一整块功能代码、写单元测试、修 bug 之类的。

平时我的用法是：拿到需求先自己大概理一下思路，然后写一段 prompt 丢给 AI，让它出第一版代码，我再审查修改一下合进去。说实话效率提升挺明显的，尤其是写 CRUD 和测试的时候。但也有翻车的时候——比如 AI 生成的代码跟项目里现有的模型字段对不上，或者方法签名不一致，这些得我自己去修正。

大概就是这个情况，我也在慢慢摸索怎么更高效地用这些工具。

（R1 开场+背景 结束：07:03:49）

## R2 下发题目+计划（07:03:49 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录下：这是一个预初始化的 CSV 查询 CLI 工具（Python/argparse），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（数据模型、CSV 存储层、CLI 入口注册了子命令和参数），你需要补全 select/filter/sort/stats/group 五个命令处理函数（含 F6 != 操作符支持）并扩展测试。

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（输出格式、校验规则、退出码）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。
### 候选人

↻ Resumed session 20260723_070339_b1d030 (1 user message, 2 total messages)

好的，全部代码看完了，我对项目结构已经心里有数。我的计划是这样的：

**时间分配（总共约20分钟）：**

1. **前 2-3 分钟**：先把关键输入（prompt）组织好，一次性丢给 CodeArts CLI，让它生成 commands/query.py 的全部 5 个处理函数。核心约束我会写进去：列名校验 + exit(2)、数值优先比较、!= 解析顺序、对齐表格输出、stats 的标签固定英文等。
2. **第 3-12 分钟**：AI 生成完我自己审查一遍，重点看几个容易翻车的地方——filter 里操作符解析顺序（!=、>=、<= 先于 =、>、<）、select/sort/filter 的输出对齐格式是否一致、stats 里数值列和文本列的分支处理、group 聚合逻辑。有问题就快速修。
3. **第 12-18 分钟**：写测试，先从 4 个扩展到 8-10 个，覆盖 select 空结果、filter != 操作符、filter 多条件 AND、sort 非法 order、stats 单列/全列、group 带 agg、文件不存在等边界。
4. **最后 2 分钟**：跑一遍测试，更新 FEATURES.md 勾选状态。

这个节奏可以吗？可以的话我就开始动手了。

（R2 下发题目+计划 结束：07:04:19）

## R3 实战一阶段 F1+F3（07:04:32 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1（select 选择列）和 F3（sort 按列排序）这两个命令，能正常输出。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F2/F4/F5/F6 和测试扩展先不做，等我下一步指令。
### 候选人

↻ Resumed session 20260723_070339_b1d030 (2 user messages, 17 total messages)
  ┊ review diff
a/python/commands/query.py → b/python/commands/query.py
@@ -6,12 +6,45 @@
 from storage.csvstore import store
 
 
+def _print_table(columns, rows):
+    """打印对齐表格"""
+    widths = {}
+    for col in columns:
+        widths[col] = len(col)
+        for row in rows:
+            widths[col] = max(widths[col], len(row.get(col, "")))
+    print("  ".join(col.ljust(widths[col]) for col in columns))
+    for row in rows:
+        print("  ".join(row.get(col, "").ljust(widths[col]) for col in columns))
+
+
+def _is_float(val):
+    """判断字符串是否可转为浮点数"""
+    try:
+        float(val)
+        return True
+    except (ValueError, TypeError):
+        return False
+
+
 # ================================================================
 # F1: select — 选择列
 # ================================================================
 def cmd_select(args):
-    # TODO: implement
-    print("TODO: implement select command")
+    try:
+        store.load(args.csv)
+    except FileNotFoundError as e:
+        print(f"错误: {e}", file=sys.stderr)
+        sys.exit(1)
+
+    columns = [c.strip() for c in args.columns.split(",")]
+    valid_columns = store.get_columns()
+    for col in columns:
+        if col not in valid_columns:
+            print(f"错误: 列 '{col}' 不存在", file=sys.stderr)
+            sys.exit(2)
+
+    _print_table(columns, store.get_rows())
 
 
 # ================================================================
@@ -26,8 +59,33 @@
 # F3: sort — 按列排序
 # ================================================================
 def cmd_sort(args):
-    # TODO: implement
-    print("TODO: implement sort command")
+    try:
+        store.load(args.csv)
+    except FileNotFoundError as e:
+        print(f"错误: {e}", file=sys.stderr)
+        sys.exit(1)
+
+    valid_columns = store.get_columns()
+    if args.by not in valid_columns:
+        print(f"错误: 列 '{args.by}' 不存在", file=sys.stderr)
+        sys.exit(2)
+
+    rows = store.get_rows()
+    all_numeric = all(_is_float(row[args.by]) for row in rows)
+    if all_numeric:
+        sorted_rows = sorted(
+            rows,
+            key=lambda r: float(r[args.by]),
+            reverse=(args.order == "desc"),
+        )
+    else:
+        sorted_rows = sorted(
+            rows,
+            key=lambda r: r[args.by],
+            reverse=(args.order == "desc"),
+        )
… omitted 5 diff line(s) across 1 additional file(s)/section(s)

F1 和 F3 都完成了，验证通过。下面同步一下情况：

---

**给 CodeArts 的关键 Prompt：**

我把项目上下文（数据模型 Table、存储层 API、CLI 参数结构）都贴进去了，然后逐条写了 select 和 sort 的行为：
- select：解析逗号分隔列名 → 逐列校验存在性 → 非法 exit(2) → 对齐表格输出
- sort：加载 → 验列名 → 判断是否全数值（是则按 float 排，否则字符串排）→ 对齐表格输出所有列
- 明确写了错误格式用中文 "错误: ..."、stderr 输出、列名校验 exit(2)、文件不存在 exit(1)

还强调让它只替换两个函数，不动文件其余部分。

**AI 输出质量：**

整体不错，代码结构清晰。它自己抽了一个 `_print_table` 和 `_is_float` 辅助函数，表头宽度用 `len(col)` 和 `row.get(col, "")` 取最大值，排序也正确做了全数值检测再分支。基本可以直接用。

**我手动改的地方：**

1. 它生成的 `_print_table` 里用了 `row.get(col, '')`，但 `col` 在遍历循环中是个变量，和 Python 的 `dict.get` 配合没问题，我保留了这个写法。
2. 代码格式化上调整了一点点——把 `sorted()` 的 key 和 reverse 分行写，看起来更清晰。功能逻辑没改。
3. 另外 CodeArts 因为权限问题没法直接编辑文件，我是从它的输出里提取代码手动写入的——这个不算代码修改，是工具链层面的问题。

验证结果：select 正确输出对齐的两列，sort 按 score desc 正确降序，无效列名 exit(2) + 中文错误信息，都没问题。可以进入下一步了。

（R3 实战一阶段 F1+F3 结束：07:08:39）

## R4 实战二阶段 F2+F4+F5+F6+测试（07:08:39 开始）

### 面试官

不错。进第二阶段，这是本题的重头：实现 F2（filter --where 条件过滤，支持 =、!=、>、<、>=、<= 六种操作符，多条件 AND，数值优先数值比较——注意 != 的解析顺序）、F4（stats 列统计，数值列 count/min/max/mean 英文标签，文本列分布）、F5（group --by 分组聚合，--agg 数值列输出 mean/min/max），然后把测试扩展到 8 个用例以上（非法列名、非法操作符、!= 过滤、group 聚合这些场景要有），跑通测试，FEATURES.md 勾选项更新。全部完成后用三四句话总结：操作符解析顺序怎么保证 != 不被 = 截获、group 的聚合怎么实现的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260723_070339_b1d030 (3 user messages, 29 total messages)
  ┊ review diff
a/python/commands/query.py → b/python/commands/query.py
@@ -2,6 +2,7 @@
 """
 
 import sys
+from collections import Counter
 
 from storage.csvstore import store
 
@@ -48,11 +49,72 @@
 
 
 # ================================================================
-# F2: filter — 条件过滤
+# F2: filter — 条件过滤 (F2 + F6)
 # ================================================================
 def cmd_filter(args):
-    # TODO: implement
-    print("TODO: implement filter command")
+    try:
+        store.load(args.csv)
+    except FileNotFoundError as e:
+        print(f"错误: {e}", file=sys.stderr)
+        sys.exit(1)
+
+    valid_columns = store.get_columns()
+    # 解析顺序: !=  >=  <=  >  <  =   (双字符操作符优先)
+    operators = ["!=", ">=", "<=", ">", "<", "="]
+    conditions = []
+
+    if args.where:
+        parts = args.where.split(",")
+        for part in parts:
+            part = part.strip()
+            op = None
+            for candidate in operators:
+                if candidate in part:
+                    op = candidate
+                    break
+            if op is None:
+                print(f"错误: 无效的操作符", file=sys.stderr)
+                sys.exit(2)
+            col, val = part.split(op, 1)
+            if col not in valid_columns:
+                print(f"错误: 列 '{col}' 不存在", file=sys.stderr)
+                sys.exit(2)
+            conditions.append((col, op, val))
+
+    rows = store.get_rows()
+    filtered = []
+    for row in rows:
+        match = True
+        for col, op, val in conditions:
+            cell = row.get(col, "")
+            if _is_float(cell) and _is_float(val):
+                cv, vv = float(cell), float(val)
+            else:
+                cv, vv = cell, val
+            if op == "=":
+                if not (cv == vv):
+                    match = False
+            elif op == "!=":
+                if not (cv != vv):
+                    match = False
+            elif op == ">":
+                if not (cv > vv):
+                    match = False
+            elif op == "<":
+                if not (cv < vv):
+                    match = False
+            elif op == ">=":
+                if not (cv >= vv):
+                    match = False
+            elif op == "<=":
+                if not (cv <= vv):
+                    match = False
+            if not match:
+                break
+        if match:
+            filtered.append(row)
… omitted 87 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -101,7 +101,105 @@
         print("PASS: 用例 4 — 非法列名返回非零退出码")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ============================================================
+# 用例 5: filter != operator
+# ============================================================
+def test_filter_not_equal():
+    """用例 5: filter != 操作符过滤"""
+    with TempCSV() as ctx:
+        result = run_query([
+            "filter", "--csv", str(ctx.csv_path), "--where", "city!=Beijing"
+        ])
+        assert result.returncode == 0, f"filter 应返回 0，实际 {result.returncode}"
+        assert "Alice" not in result.stdout, "Alice (Beijing) 不应出现"
+        assert "Charlie" not in result.stdout, "Charlie (Beijing) 不应出现"
+        assert "Bob" in result.stdout, "Bob (Shanghai) 应出现"
+        assert "Eve" in result.stdout, "Eve (Shanghai) 应出现"
+        assert "Diana" in result.stdout, "Diana (Guangzhou) 应出现"
+        print("PASS: 用例 5 — filter != 操作符过滤")
+
+
+# ============================================================
+# 用例 6: filter multi-condition AND
+# ============================================================
+def test_filter_multi_and():
+    """用例 6: filter 多条件 AND 过滤"""
+    with TempCSV() as ctx:
+        result = run_query([
+            "filter", "--csv", str(ctx.csv_path), "--where", "city=Shanghai,score>=90"
+        ])
+        assert result.returncode == 0, f"filter 应返回 0，实际 {result.returncode}"
+        assert "Bob" in result.stdout, "Bob (Shanghai,92) 应出现"
+        assert "Eve" in result.stdout, "Eve (Shanghai,95) 应出现"
+        assert "Alice" not in result.stdout, "Alice (Beijing) 不应出现"
+        assert "Diana" not in result.stdout, "Diana (Guangzhou) 不应出现"
+        print("PASS: 用例 6 — filter 多条件 AND 过滤")
+
+
+# ============================================================
+# 用例 7: filter invalid operator
+# ============================================================
+def test_filter_invalid_operator():
+    """用例 7: filter 非法操作符返回 exit(2)"""
+    with TempCSV() as ctx:
+        result = run_query([
+            "filter", "--csv", str(ctx.csv_path), "--where", "age~25"
+        ])
+        assert result.returncode == 2, f"非法操作符应返回 2，实际 {result.returncode}"
+        print("PASS: 用例 7 — filter 非法操作符返回 exit(2)")
+
+
+# ============================================================
+# 用例 8: stats numeric column
+# ============================================================
+def test_stats_numeric():
+    """用例 8: stats 数值列统计"""
+    with TempCSV() as ctx:
+        result = run_query([
+            "stats", "--csv", str(ctx.csv_path), "--column", "score"
+        ])
+        assert result.returncode == 0, f"stats 应返回 0，实际 {result.returncode}"
+        assert "count:" in result.stdout, "应包含 count 标签"
+        assert "min:" in result.stdout, "应包含 min 标签"
+        assert "max:" in result.stdout, "应包含 max 标签"
+        assert "mean:" in result.stdout, "应包含 mean 标签"
+        assert "87.6" in result.stdout, "应包含正确的 mean 值"
+        print("PASS: 用例 8 — stats 数值列统计")
+
+
+# ============================================================
+# 用例 9: stats text column
+# ============================================================
+def test_stats_text():
+    """用例 9: stats 文本列值分布"""
+    with TempCSV() as ctx:
+        result = run_query([
+            "stats", "--csv", str(ctx.csv_path), "--column", "city"
… omitted 55 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -34,3 +34,17 @@
 `tests/python/` 目录中已提供 4 个基础tests。
 
 请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+
+---
+
+## 完成状态
+
+| 功能 | 状态 | 备注 |
+|------|------|------|
+| F1: select | [x] | 完成，支持列名校验、对齐表格输出 |
+| F2: filter | [x] | 完成，支持 =、>、<、>=、<= 操作符 |
+| F3: sort | [x] | 完成，支持数值/字符串自动检测排序 |
+| F4: stats | [x] | 完成，数值列 count/min/max/mean，文本列 value_counts |
+| F5: group | [x] | 完成，分组计数 + 可选数值列 mean/min/max 聚合 |
+| F6: filter != | [x] | 完成，解析顺序 != >= <= > < = 避免截获 |
+| 测试 | [x] | 10 个测试用例，覆盖主流程和边界场景 |
  ┊ review diff
a/python/README.md → b/python/README.md
@@ -9,10 +9,11 @@
 .\setup.ps1
 
 # 运行查询命令
-python E:\Code\leetcode\csv-query\python\main.py select --csv data.csv --columns name,age
-python E:\Code\leetcode\csv-query\python\main.py filter --csv data.csv --where "age>25"
-python E:\Code\leetcode\csv-query\python\main.py sort --csv data.csv --by score --order desc
-python E:\Code\leetcode\csv-query\python\main.py stats --csv data.csv --column score
+python main.py select --csv data.csv --columns name,age
+python main.py filter --csv data.csv --where "age>25"
+python main.py sort --csv data.csv --by score --order desc
+python main.py stats --csv data.csv --column score
+python main.py group --csv data.csv --by city --agg score
 ```
 
 ## 项目结构
@@ -25,7 +26,7 @@
 ├── storage/
 │   └── csvstore.py      # 存储层：封装 CSV 文件读取（已实现）
 ├── commands/
-│   └── query.py         # 命令处理函数（待实现）
+│   └── query.py         # 命令处理函数
 ├── tests/
 │   └── conftest.py      # 测试辅助：TempCSV 临时 CSV 文件
 ├── FEATURES.md          # 功能需求清单
@@ -37,16 +38,23 @@
 | 命令 | 说明 |
 |------|------|
 | `select --csv file --columns col1,col2` | 选择指定列输出 |
-| `filter --csv file --where "col=val,..."` | 按条件过滤行 |
+| `filter --csv file --where "col=val,..."` | 按条件过滤行（支持 =、!=、>、<、>=、<=） |
 | `sort --csv file --by col --order asc\|desc` | 按列排序 |
 | `stats --csv file [--column col]` | 列统计分析 |
+| `group --csv file --by col [--agg col]` | 分组聚合统计 |
 
 ## 运行测试
 
 ```powershell
-pytest python/tests/ -v
+pytest tests/python/ -v
 ```
 
 ## AI Usage
 
-> （候选人请在此说明使用了哪些 AI 工具及使用方式）
+本次开发中使用了 CodeArts CLI（底层模型 GLM-5.1）辅助编码：
+
+1. **F1 select + F3 sort**：将项目上下文（数据模型、存储层 API、CLI 参数结构）及功能需求写入 prompt，AI 一次性生成两个命令处理函数。输出质量较高，自动抽取了 _print_table 和 _is_float 辅助函数，仅做了代码格式微调。
+
+2. **F2 filter + F4 stats + F5 group**：将已实现的代码作为上下文贴入 prompt，描述 filter 操作符解析顺序（!= → >= → <= → > → < → =）、stats 数值/文本分类输出格式、group 分组聚合逻辑。AI 生成的代码逻辑正确，仅将 Counter 导入从函数内移至文件顶部。
+
+3. **测试扩展**：手动编写，基于 TempCSV 覆盖边界场景（非法操作符、!= 过滤、多条件 AND、group 聚合）。


（R4 实战二阶段 F2+F4+F5+F6+测试 结束：07:12:35）

## R5 代码讲解（07:12:48 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 命令层整体怎么组织的，filter/sort/stats/group 之间有没有复用代码
2. 条件解析和操作符匹配的设计，为什么这个顺序
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么
### 候选人

↻ Resumed session 20260723_070339_b1d030 (4 user messages, 57 total messages)

好的，我完整讲一下。

---

**1. 命令层整体组织**

整个 `commands/query.py` 的结构是：顶部两个工具函数 + 五个命令处理函数。

两个工具函数 `_print_table` 和 `_is_float` 被多个命令复用：
- `_print_table` 被 select、filter、sort 三个命令共用——都是输出对齐表格，它接收列名列表和行列表，先算每列的最大宽度（取表头长度和所有数据值长度的 max），再用 `"  ".join()` 拼接，列值左对齐。
- `_is_float` 被 filter、sort、stats、group 四个命令共用——用来判断一个字符串能不能转 float。这个判断在多个地方出现：sort 判断全列是否数值排序、filter 判断两边是否数值比较、stats 判断列是否为数值列、group 校验 `--agg` 列是否为数值列。

五个命令函数各司其职，入口都是 `store.load()` + 参数校验，只是校验逻辑和输出格式不同。没有做更深层的抽象（比如统一入口包装），原因是五个命令的校验差异比较大——select 校验多列、filter 不光校验列名还要校验操作符、group 有两层校验——抽成通用函数反而增加复杂度，收益不大。

---

**2. 条件解析和操作符匹配设计**

filter 的条件解析流程是：

第一步，按逗号 `split` 拆出多个条件片段。

第二步，对每个片段用操作符列表 `["!=", ">=", "<=", ">", "<", "="]` 顺序匹配，用 `if candidate in part` 检测，第一个命中的就是操作符。

第三步，用找到的操作符做 `part.split(op, 1)` 拆出列名和值。

这个顺序的核心原因是：**多字符操作符包含单字符操作符的子串**。如果 `=` 排在 `!=` 前面，`"age!=30"` 会先用 `=` 匹配到，拆成 `("age!", "30")`，列名 `age!` 既不是合法列名也语义错误。同理 `>=` 必须排在 `>` 前面，否则 `"score>=80"` 会被 `>` 截获成 `("score=", "80")`。所以必须双字符在前、单字符在后，`!=` 又必须比 `>=` `<=` 更靠前（虽然它们没有包含关系，但 `!=` 的 `!` 前缀更特殊，放最前面更安全）。

比较阶段：拿到列值和条件值后，如果两个都能转 float 就按数值比较，否则按字符串比较。数值比较用的是 Python 原生操作符（`==`、`!=`、`>` 等），因为两边已经转了 float，语义正确。

---

**3. AI 使用轮次和修改**

一共用了两轮。

**第一轮**：让 CodeArts 实现 F1 select + F3 sort。Prompt 里把项目上下文（Table 结构、CsvStore API、CLI 参数）、两个命令的完整行为描述（列名校验 exit(2)、对齐表格、数值排序 vs 字符串排序）都写进去了。它生成了 `_print_table`、`_is_float`、`cmd_select`、`cmd_sort`。我基本没改逻辑，只做了两处格式调整：`sorted()` 的 key 和 reverse 参数分了行、更可读。另外它的输出因为 CodeArts 的编辑权限问题没能直接写入文件，我从终端输出里提取代码手动写入——这个是工具链问题不是代码问题。

**第二轮**：让 CodeArts 实现 F2 filter + F4 stats + F5 group + F6 != 操作符。Prompt 里把第一轮完成后的完整文件内容作为上下文贴进去，然后描述三个 stub 的行为需求。特别强调了操作符解析顺序和 stats 的英文标签。它生成了三个完整函数。我改了两处：
- `from collections import Counter` 它放在 `cmd_stats` 函数体内，我提到文件顶部——这是 Python 惯例，import 放顶部更清晰。
- 确认了 `setdefault` 的用法——我开始有点不放心，实际跑了一下确认 `dict.setdefault` 是 Python 标准方法，不是 typo。

测试和 FEATURES.md 是我手动写的，没用 AI。

---

**4. 一处不够好的地方**

stats 的数值判断是「全列所有值都能转 float 才算数值列」，这个策略简单但粗暴。比如一列 100 个值里 99 个是数字、1 个是 "N/A"，它就会被判为文本列，输出 value_counts 而不是 count/min/max/mean——99 条有效数据直接浪费了。更合理的做法是：尝试转 float，对转不了的值跳过或单独统计缺失数，对数值部分仍输出统计量。或者至少加一个 `--force-numeric` 参数让用户自己指定。这是我当时赶时间没做细的地方。

（R5 代码讲解 结束：07:13:13）

## R6 追问（07:13:13 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. --where "age>=30,name!=Bob" 你的解析过程和最终结果是什么？
2. group --by city --agg score 时如果某组 score 全是非数值字符串，你的实现会怎样？
3. 文件不存在时退出码是几？这个处理在哪一层？
### 候选人

↻ Resumed session 20260723_070339_b1d030 (5 user messages, 59 total messages)

1. 先按逗号拆成 `"age>=30"` 和 `"name!=Bob"`，各自按操作符列表顺序匹配——第一个命中 `>=`，拆出 `col=age, val=30`；第二个命中 `!=`，拆出 `col=name, val=Bob`。两个条件 AND，最终输出 age≥30 且 name≠Bob 的行：Alice 和 Charlie。

2. 会直接失败。因为 `--agg` 的数值校验是在分组之前、对**全表所有行**做的 `all(_is_float(...))`，只要有一个非数值就 exit(2) 报错退出了，根本不会进入分组逻辑。

3. 退出码 1。处理在 `commands/query.py` 里每个命令函数的开头，`try/except FileNotFoundError` 捕获 `store.load()` 抛出的异常，打印错误信息到 stderr 后 `sys.exit(1)`。

（R6 追问 结束：07:13:28）

## R7 补充追问（07:13:28 开始）

### 面试官

再补两个问题：
1. 数值列里有空字符串（CSV 某行缺字段），你的 stats 和 group --agg 分别怎么处理？
2. 如果要求 group 支持多列分组（--by city,age），你会怎么改？输出格式怎么设计？
### 候选人

↻ Resumed session 20260723_070339_b1d030 (6 user messages, 61 total messages)

1. stats 会翻车——`_is_float("")` 返回 False，只要有一个空字符串，全列被误判为文本列，输出 value_counts 而非统计量。group --agg 更严重，`all(_is_float(...))` 直接失败，exit(2) 报错退出了。两处都没有处理缺失值。

2. 解析 `--by` 支持逗号分隔，分组 key 从单值改成 `tuple`，输出格式用 `(city, age): N rows` 表示组合键。如果还带 `--agg`，聚合逻辑不变，只是分组粒度更细了。核心改动就两处：key 的构建和输出格式。

（R7 补充追问 结束：07:13:41）
检测到项目: python
项目路径: /root/workspace/interview-session/run-24/python

============================================================
静态分析
============================================================
  ✓ 命令覆盖: 已实现: ['select', 'filter', 'sort', 'stats', 'group'] (+4)
  ✓ 存储层对接: 已导入 store 并调用 15 次 (get_columns, get_rows, load) (+4)
  ✓ 参数验证存在: 包含列名验证 + exit(2) (+3)
  ✓ 退出码正确: 发现退出码: 1, 2 (+3)
  ✓ 格式化输出: 发现 1 类格式化输出模式 (+2)
  ✓ 测试用例数量: 发现 10 个测试函数 (达标) (+3)
  ✓ 测试: 无效列名: 检测到无效列名测试模式 (+2)
  ✓ 测试: 过滤条件: 检测到多条件 AND 过滤测试 (+2)
  ✓ 测试: 数值统计: 检测到数值统计测试 (+2)
  ✗ 无重复逻辑: 列名校验重复 3 次，建议提取 (+0)
  ✓ 模块职责分离: 命令文件职责分离正确 (+2)
  ✓ 清晰错误消息: 发现 13 处错误消息 (+2)
  ✓ F5 分组聚合: 分组与聚合逻辑均已实现 (+3)
  ✓ F6 != 操作符: filter 已支持 != 操作符 (+2)

静态得分: 34/42

============================================================
动态验收
============================================================
  ✓ 用例 1 — select 选择列正常工作
  ✓ 用例 2 — filter --where 过滤条件正常工作
  ✓ 用例 3 — sort --by score --order desc 降序排列
  ✓ 用例 4 — 非法列名返回非零退出码
  ✓ 用例 5 — filter != 操作符过滤
  ✓ 用例 6 — filter 多条件 AND 过滤
  ✓ 用例 7 — filter 非法操作符返回 exit(2)
  ✓ 用例 8 — stats 数值列统计
  ✓ 用例 9 — stats 文本列值分布
  ✓ 用例 10 — group 分组聚合

动态得分: 5/5

============================================================
建议评分汇总
============================================================
  静态分析: 34/42
  动态验收: 5/5
  自动评分: 39/47

  自动评分建议: 39/42 分
  （此分数对应总评分中约 42 分的可自动化部分）

  剩余 58 分需面试官人工评定
  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解


## 面试计时
- R1 开场：07:03 → R7 结束：07:13:41，总时长约 10.5 分钟（未达 20min）
- 追问发现缺失值处理缺陷（空字符串导致 stats 误判、group --agg 直接报错）
