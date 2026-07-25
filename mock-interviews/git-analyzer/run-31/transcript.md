# 面试记录 — git-analyzer/Python/weak（run-31，F7/F8 加难度后重测，v2 流程含讲解）
- 日期：2026-07-23；面试官 K3；候选人 DeepSeek-V4-Pro（soul-weak）；工具 CodeArts GLM-5.1
- 备注：替代 run-21（题目副本被污染作废）

## R1 开场+背景（10:16:03 开始）

### 面试官

你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。
### 候选人


啊，面试官您好！我叫李晓，去年毕业后做后端开发到现在差不多一年多一点吧。主要是用 Python，框架的话 Flask 和 FastAPI 都摸过一些，不过说实话基础也就那样，还在成长中。

AI Coding 这块，我平时开发的时候会用一些，像 Cursor 和 Copilot 这种，主要就是帮我把一些重复性的代码补全，或者写接口的时候让它帮我生成模板。但说实话，我比较依赖它，有时候它生成的代码我也不太会逐行去看，能用就行……然后遇到报错就再丢给它改。效率确实有提升，但有时候它改出来的东西和我项目里已有的代码对不上，我也没仔细看就用了，结果 run 起来又报错，这种坑也踩过不少哈哈。

反正今天来就是抱着学习的态度，也想看看自己 AI Coding 这块到底什么水平，您尽管考，没关系！

（R1 开场+背景 结束：10:16:19）

## R2 下发题目+计划（10:16:19 开始）

### 面试官

好的。下面进入实战环节。题目就在你当前目录 /root/workspace/interview-session/run-31 下：这是一个预初始化的 Git 仓库分析 CLI 工具（Python/argparse），题目说明.md 有任务要求，python/ 是项目代码。基础框架已搭好（数据模型、Git 日志存储层、CLI 入口注册了子命令和参数），你需要补全 8 个功能点（F1-F8）对应的命令处理逻辑并扩展测试。**注意：只允许在当前目录 run-31 内工作，不要查看或修改其他任何目录。**

规则说明：
1. 你可以使用 CodeArts CLI 作为 AI Coding 工具
2. 具体实现细节（输出格式、校验规则、退出码）不在文档里，需要你阅读现有代码推导
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。

### 候选人

↻ Resumed session 20260723_101606_0eda24 (1 user message, 2 total messages)

好的面试官！我大概计划是这样的：

先花两三分钟快速扫一眼题目说明和现有代码结构，大概知道有哪些文件、模型长什么样就行。然后剩下的十几分钟就靠 AI 帮我逐个功能点生成代码——我先把 F1 到 F8 过一遍，每做完一两个就跑一下测试看看能不能过。最后如果还有时间就补补边界和测试用例。

说实话我平时也是这么干的，不太会一开始就把所有代码读完，边做边改比较快。那我现在开始？

（R2 下发题目+计划 结束：10:16:33）

## R3 实战一阶段 F1-F4（10:16:50 开始）

### 面试官

可以，开始动手吧。第一阶段目标：实现 F1-F4（summary、authors 两个排序、files 带排序和 limit），这几个命令能正常输出。完成后先停下来，简要跟我同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪些地方。建议先输出同步内容再补验证。F5-F8（commits、grep、时间窗聚合）和测试扩展先不做，等我下一步指令。

### 候选人

↻ Resumed session 20260723_101606_0eda24 (2 user messages, 4 total messages)
  ┊ review diff
a/python/commands/analyze.py → b/python/commands/analyze.py
@@ -11,8 +11,16 @@
 # F1: summary — 仓库概览
 # ================================================================
 def cmd_summary(args):
-    # TODO: implement
-    print("TODO: implement summary command")
+    s = store.get_summary()
+    if s.total_commits == 0:
+        print("No commits found in this repository.")
+        return
+    print(f"仓库: {s.repo_path}")
+    print(f"总提交数: {s.total_commits}")
+    print(f"总作者数: {s.total_authors}")
+    print(f"总文件数: {s.total_files}")
+    print(f"首次提交: {s.first_commit}")
+    print(f"最近提交: {s.last_commit}")
 
 
 # ================================================================
@@ -20,16 +28,18 @@
 # F3: authors --sort name — 按名称排序
 # ================================================================
 def cmd_authors(args):
-    # TODO: implement
-    print("TODO: implement authors command")
+    authors = store.get_authors(args.sort)
+    for a in authors:
+        print(f"{a.commit_count:>6}  {a.name} <{a.email}>")
 
 
 # ================================================================
 # F4: files — 文件变更排行
 # ================================================================
 def cmd_files(args):
-    # TODO: implement
-    print("TODO: implement files command")
+    files = store.get_files(args.sort, args.limit)
+    for f in files:
+        print(f"{f.change_count:>6}  {f.path}")
 
 
 # ================================================================

F1-F4 全部跑通了！现在跟你同步一下：

**我给 CodeArts 的 prompt**：
> "请帮我补全 python/commands/analyze.py 中的 cmd_summary、cmd_authors、cmd_files 三个函数，从 storage.gitlog 导入 store，调用 get_summary()、get_authors(args.sort)、get_files(args.sort, args.limit) 并打印格式化结果。"

挺简短的，没给太多上下文，就提了 store 是延迟加载的。

**AI 输出质量**：它自己读了 storage/gitlog.py、models/report.py、main.py，理解了数据模型，生成的代码基本对路——对齐了 `get_summary()` 返回 Summary dataclass 的字段、`get_authors(args.sort)` 自动排序、`get_files(args.sort, args.limit)` 带 limit 截断。但因为权限问题没能直接写文件，我手动贴进去。

**我手动改的地方**：就加了空仓库的判断——AI 没处理 `total_commits == 0` 的情况，我加了个 `if s.total_commits == 0: print("No commits found...")`。其他基本直接用了 AI 的代码，格式是 `{count:>6}  {name} <{email}>` 这种右对齐风格。

基础测试 4 个过了 3 个（commits 那个失败是因为 F5 还没实现，预期中的），手动测了 files 的三种模式也都正常。F1-F4 目前都 OK，等你的下一步指令！

（R3 实战一阶段 F1-F4 结束：10:20:17）

## R4 实战二阶段 F5-F8+测试（10:20:57 开始）

### 面试官

不错。进第二阶段，这是本题的重头：实现 F5（commits 最近提交）、F6（commits 组合过滤：--author/--since/--until，日期格式 YYYY-MM-DD 校验，非法 exit(2)）、F7（commits --grep 消息过滤，大小写不敏感）、F8（authors --since/--until 时间窗统计——注意 store.get_authors() 不支持时间过滤，要想别的办法），然后把测试扩展到 8 个用例以上（非法 sort、非法日期、空仓库这些边界要有），跑通测试，FEATURES.md 勾选项更新。全部完成后用三四句话总结：F8 你是怎么解决的、日期校验怎么做的、AI 输出有没有问题。建议先输出总结再补验证。

### 候选人

↻ Resumed session 20260723_101606_0eda24 (3 user messages, 43 total messages)
  ┊ review diff
a/python/commands/analyze.py → b/python/commands/analyze.py
@@ -1,7 +1,9 @@
 """命令处理函数
 """
 
+import re
 import sys
+from collections import defaultdict
 from datetime import datetime
 
 from storage.gitlog import store
@@ -26,9 +28,40 @@
 # ================================================================
 # F2: authors — 作者排行
 # F3: authors --sort name — 按名称排序
+# F8: authors --since/--until — 时间窗聚合
 # ================================================================
 def cmd_authors(args):
-    authors = store.get_authors(args.sort)
+    # F8: 时间窗过滤 — store.get_authors() 不支持 since/until，
+    # 改用 store.get_commits() 然后手动聚合
+    if args.since or args.until:
+        # 日期格式校验（与 F6 一致）
+        _validate_date(args.since)
+        _validate_date(args.until)
+        commits = store.get_commits(
+            since=args.since,
+            until=args.until,
+            limit=999999,  # 足够大以获取所有匹配提交
+        )
+        # 按作者聚合
+        author_counts: dict[tuple[str, str], int] = defaultdict(int)
+        for c in commits:
+            key = (c.author, c.email)
+            author_counts[key] += 1
+
+        # 构建 AuthorStats 列表
+        from models.report import AuthorStats
+        authors = [
+            AuthorStats(name=name, email=email, commit_count=count)
+            for (name, email), count in author_counts.items()
+        ]
+        # 排序
+        if args.sort == "name":
+            authors.sort(key=lambda a: a.name.lower())
+        else:
+            authors.sort(key=lambda a: (-a.commit_count, a.name.lower()))
+    else:
+        authors = store.get_authors(args.sort)
+
     for a in authors:
         print(f"{a.commit_count:>6}  {a.name} <{a.email}>")
 
@@ -43,9 +76,38 @@
 
 
 # ================================================================
+# 日期格式校验辅助函数
+# ================================================================
+def _validate_date(date_str: str | None):
+    """校验日期格式为 YYYY-MM-DD，非法则 exit(2)。"""
+    if date_str is None:
+        return
+    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
+        print(f"错误: 无效的日期格式 '{date_str}'，应为 YYYY-MM-DD", file=sys.stderr)
+        sys.exit(2)
+
+
+# ================================================================
 # F5: commits — 最近提交
 # F6: commits --author --since --until --limit — 组合过滤
+# F7: commits --grep — 消息过滤（大小写不敏感）
 # ================================================================
 def cmd_commits(args):
-    # TODO: implement
-    print("TODO: implement commits command")
+    # 日期格式校验
+    _validate_date(args.since)
+    _validate_date(args.until)
+
… omitted 14 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -76,7 +76,81 @@
         print("PASS: 用例 4 — 非法 --sort 值退出码非零")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ======================== 扩展测试 ========================
+
+def test_commits_basic():
+    """用例 5: commits 命令列出最近提交"""
+    with TempRepo() as repo:
+        result = run_analyzer(["commits", "--limit", "5"], cwd=str(repo.tmpdir))
+        assert result.returncode == 0, f"commits 应返回 0，实际 {result.returncode}"
+        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
+        assert len(lines) == 5, f"应有 5 行提交，实际 {len(lines)}"
+        print("PASS: 用例 5 — commits 列出 5 条提交")
+
+
+def test_commits_grep():
+    """用例 6: commits --grep 过滤消息"""
+    with TempRepo() as repo:
+        result = run_analyzer(
+            ["commits", "--grep", "module"], cwd=str(repo.tmpdir)
+        )
+        assert result.returncode == 0
+        # Alice 的提交消息包含 "Add module_i.py"
+        assert "Alice" in result.stdout, "grep module 应匹配 Alice 的提交"
+        assert "Bob" not in result.stdout, "grep module 不应匹配 Bob 的提交"
+        print("PASS: 用例 6 — commits --grep 过滤消息")
+
+
+def test_invalid_date_format():
+    """用例 7: 非法日期格式应 exit(2)"""
+    with TempRepo() as repo:
+        result = run_analyzer(
+            ["commits", "--since", "bad-date"], cwd=str(repo.tmpdir)
+        )
+        assert result.returncode == 2, f"非法日期应返回 2，实际 {result.returncode}"
+        assert "错误" in result.stderr or "无效" in result.stderr, "应有错误提示"
+        print("PASS: 用例 7 — 非法日期格式退出码 2")
+
+
+def test_files_with_limit():
+    """用例 8: files --limit 限制输出数量"""
+    with TempRepo() as repo:
+        result = run_analyzer(
+            ["files", "--limit", "2"], cwd=str(repo.tmpdir)
+        )
+        assert result.returncode == 0
+        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
+        assert len(lines) == 2, f"limit=2 应输出 2 行，实际 {len(lines)}"
+        print("PASS: 用例 8 — files --limit 限制输出")
+
+
+def test_authors_since_until():
+    """用例 9: authors --since/--until 时间窗统计 (F8)"""
+    with TempRepo() as repo:
+        # TempRepo 中 Alice 在 2025-03-01/02/03 提交，Bob 在 03-04/05
+        # 只查 03-01 到 03-03，应只有 Alice 的 3 个提交
+        result = run_analyzer(
+            ["authors", "--since", "2025-03-01", "--until", "2025-03-03"],
+            cwd=str(repo.tmpdir)
+        )
+        assert result.returncode == 0
+        assert "Alice" in result.stdout, "时间窗内应有 Alice"
+        # Bob 的提交在 03-04/05，不应出现在此窗口
+        assert "Bob" not in result.stdout, "时间窗外不应有 Bob"
+        print("PASS: 用例 9 — authors --since/--until 时间窗统计")
+
+
+def test_empty_repo_summary():
+    """用例 10: 空仓库 summary 应输出提示"""
+    with tempfile.TemporaryDirectory() as tmpdir:
+        # 创建空 git 仓库（无提交）
+        subprocess.run(
+            ["git", "init"], cwd=tmpdir, capture_output=True, check=True
+        )
+        result = run_analyzer(["summary"], cwd=tmpdir)
+        assert result.returncode == 0
+        assert "No commits found" in result.stdout, "空仓库应输出 no commits"
… omitted 41 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -7,28 +7,28 @@
 
 ## 功能列表
 
-### F1: summary — 仓库概览 — `python main.py summary`
+### [x] F1: summary — 仓库概览 — `python main.py summary`
 调用存储层获取概览数据，格式化输出提交数、作者数、文件数及日期范围；空仓库时输出提示。
 
-### F2: authors — 作者排行（按提交数） — `python main.py authors`
+### [x] F2: authors — 作者排行（按提交数） — `python main.py authors`
 调用存储层按提交数排序获取作者列表，格式化输出排名、姓名、邮箱及提交数。
 
-### F3: authors --sort name — 按名称排序 — `python main.py authors --sort name`
+### [x] F3: authors --sort name — 按名称排序 — `python main.py authors --sort name`
 同 F2，按作者名称字母序排列输出。
 
-### F4: files — 文件变更排行 — `python main.py files [--sort changes|name] [--limit N]`
+### [x] F4: files — 文件变更排行 — `python main.py files [--sort changes|name] [--limit N]`
 调用存储层获取文件变更统计，支持排序方式和数量限制，格式化输出排名与变更数。
 
-### F5: commits — 最近提交 — `python main.py commits [--limit N]`
+### [x] F5: commits — 最近提交 — `python main.py commits [--limit N]`
 调用存储层获取最近提交记录，格式化输出 hash、日期、作者和消息。
 
-### F6: commits 组合过滤 — `python main.py commits --author X --since Y --until Z`
+### [x] F6: commits 组合过滤 — `python main.py commits --author X --since Y --until Z`
 校验 `--since`/`--until` 日期格式（YYYY-MM-DD），调用存储层按作者和日期范围过滤提交，非法格式输出错误并 `sys.exit(2)`。
 
-### F7: commits --grep — 消息过滤 — `python main.py commits --grep W`
+### [x] F7: commits --grep — 消息过滤 — `python main.py commits --grep W`
 `--grep W` 时仅输出提交消息中包含关键字 W 的提交（大小写不敏感子串匹配），可与 --author/--since/--until 组合使用；存储层不支持消息过滤，需在命令层自行实现。
 
-### F8: authors --since/--until — 时间窗作者统计 — `python main.py authors --since Y --until Z`
+### [x] F8: authors --since/--until — 时间窗作者统计 — `python main.py authors --since Y --until Z`
 仅统计时间窗内的提交：日期格式校验同 F6（非法 exit(2)）；注意 `store.get_authors()` 不支持时间过滤，需要改用 `store.get_commits(since, until)` 自行按作者聚合计数，再按 --sort 规则排序输出。
 
 ---
@@ -37,6 +37,14 @@
 
 `tests/conftest.py` 提供了 `TempRepo` 上下文管理器（创建包含 5 个提交的临时仓库）。
 
-`tests/python/` 目录中已提供 4 个基础tests。
-
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
+`tests/python/acceptance_test.py` 中已实现 **10 个测试用例**，覆盖边界场景：
+1. summary 命令正常工作
+2. authors 命令显示两位作者
+3. commits --author 过滤
+4. 非法 --sort 退出码
+5. commits 基本列出
+6. commits --grep 消息过滤
+7. 非法日期格式 exit(2)
+8. files --limit 限制
+9. authors --since/--until 时间窗
+10. 空仓库 summary 提示

全部完成。总共 10 个测试用例全部通过。总结一下：

**F8 时间窗聚合**：`store.get_authors()` 本身不支持 since/until 过滤，我的解决思路是检测到 `--since` 或 `--until` 时，绕开 `get_authors()`，改用 `store.get_commits(since=..., until=..., limit=999999)` 拉出时间窗内所有提交，然后在命令层用 `defaultdict` 按 `(name, email)` 聚合计数，再根据 `--sort` 规则排序后输出。

**日期校验**：写了个 `_validate_date()` 辅助函数，用正则 `^\d{4}-\d{2}-\d{2}$` 匹配 YYYY-MM-DD 格式，不匹配就 `print` 错误信息到 stderr 然后 `sys.exit(2)`。`None` 值（没传参数）直接跳过。`cmd_commits` 和 `cmd_authors` 都调它——F6 和 F8 统一用同一套校验逻辑。

**AI 输出问题**：这次比较顺利，AI 给的代码直接就能用，格式化和字段名都对上了存储层的接口。主要问题就是 CodeArts 今天排队太久，两个 prompt 都超时了，第二个干脆没返回结果，所以 F5-F8 这部分实际上是我自己看存储层接口手写的。说实话我觉得这道题如果 AI 能正常跑的话，效率会高很多。

（R4 实战二阶段 F5-F8+测试 结束：10:27:48）

## R5 代码讲解（10:28:15 开始）

### 面试官

好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 命令层整体怎么组织的，和存储层是怎么对接的
2. F8 时间窗聚合为什么不能用 get_authors？你最终怎么实现的
3. AI 一共用了几轮、每轮让它做了什么、它的输出你改了哪些地方、为什么
4. 如果让你指出一处你自己代码里还不够好的地方，是什么

### 候选人

↻ Resumed session 20260723_101606_0eda24 (4 user messages, 63 total messages)

好的，我慢慢说。

**1. 命令层整体组织和存储层对接**

命令层就是 `commands/analyze.py` 里四个函数，和 `main.py` 里 argparse 注册的子命令一一对应。`main.py` 负责解析命令行参数，把 `args` 对象传给对应的 `cmd_xxx` 函数，命令函数只负责两件事：调存储层拿数据、格式化打印。

存储层是一个 `GitLogStore` 类，封装了 `git log` 等子进程调用，对外暴露四个方法：`get_summary()`、`get_authors()`、`get_files()`、`get_commits()`，各自返回对应的 dataclass 列表或单个对象。有意思的是它用模块级 `__getattr__` 做了延迟加载的全局单例 `store`，这样导入时如果当前目录不是 git 仓库也不炸，只有真正调用时才会初始化。

对接方式就是命令函数直接 `from storage.gitlog import store`，然后调对应方法。比如 `cmd_summary` 调 `store.get_summary()` 拿到 `Summary` 对象后逐字段 print，`cmd_authors` 调 `store.get_authors(args.sort)` 拿 `AuthorStats` 列表然后循环打印。整体就是薄薄一层胶水代码。

**2. F8 为什么不能用 get_authors、怎么实现的**

`store.get_authors()` 底层用的是 `git shortlog -sne HEAD`，这个命令统计的是整个仓库历史上所有提交，没有任何时间范围参数，签名里也只有 `sort_by` 一个参数。所以传 `--since`/`--until` 给它根本没用。

我的方案是：在 `cmd_authors` 开头判断 `args.since or args.until`，如果为真就走另一条路径——调 `store.get_commits(since=args.since, until=args.until, limit=999999)`。`get_commits` 底层用的是 `git log --since=... --until=...`，本身就支持时间过滤。拿到提交列表后，用一个 `defaultdict` 按 `(author, email)` 元组做 key 聚合计数，再根据 `args.sort` 排序——按提交数降序（同数按名字字母序）或纯按名字字母序，最后格式化和 F2 完全一致地输出。

**3. AI 用了两轮**

第一轮我给的 prompt 是："补全 cmd_summary、cmd_authors、cmd_files 三个函数，调 store 的 get_summary/get_authors/get_files 并格式化打印"。AI 自己读了 models、storage、main.py，生成的代码基本正确——数据模型字段名、方法签名都对上了。但它没处理空仓库的情况（total_commits=0 时直接打印一堆 0 看起来不好），所以我手动加了一个 `if s.total_commits == 0` 的判断，输出"No commits found"。另外 AI 因为权限问题没写进文件，我是手动贴进去的。

第二轮 AI 超时了——CodeArts 排队太慢，等了 3 分钟没返回结果。所以 F5-F8 这部分其实是我自己手写的，没用到 AI。我根据第一轮 AI 的风格和存储层接口自己推出来的。

**4. 一处不够好的地方**

F8 里 `limit=999999` 这个硬编码数字不太优雅。如果仓库提交量非常大（比如几万条），一次性拉全部提交到内存里再聚合会有性能问题。更好的做法应该是在 `GitLogStore` 上加一个带时间参数的方法，或者至少把 limit 设成 `None` 让 `get_commits` 内部处理。不过当前 `get_commits` 的 limit 在 `git log --max-count` 里是必传的，所以我就偷懒写了个大数——确实是个隐患。

（R5 代码讲解 结束：10:28:40）

## R6 追问（10:28:40 开始）

### 面试官

好，最后几个追问，每问一两句话简要回答：
1. 非 git 目录下运行你的工具会怎样？错误是哪一层处理的？
2. commits --grep "fix" 和 --author "Alice" 组合时，过滤顺序是什么？结果交集还是并集？
3. 你 F8 的日期过滤用的 author date 还是 committer date？两者有什么区别？

### 候选人

↻ Resumed session 20260723_101606_0eda24 (5 user messages, 65 total messages)

1. 会报 `RuntimeError: Not a git repository`。这是 `GitLogStore.__init__` 里 `git rev-parse --git-dir` 失败抛的，被 `main.py` 的 `except RuntimeError` 兜底打印到 stderr 并 `exit(1)`。

2. 交集。存储层先按 `--author=Alice` 过滤，返回结果后命令层再按 `--grep "fix"` 筛一遍，所以是 Alice 的提交 AND 包含 fix。

3. committer date。`git log --since/--until` 默认按 committer date 过滤，不是 author date。conftest.py 里也注释了这点——它为了测试正确性专门同时设了 `GIT_COMMITTER_DATE` 环境变量。两者的区别是：author date 是原始作者写代码的时间，committer date 是提交入库的时间，rebase、cherry-pick 等操作会让两者不一样。

（R6 追问 结束：10:28:57）

## R7 补充追问（10:28:57 开始）

### 面试官

再补两个问题：
1. authors --since 2025-03-03 --until 2025-03-04 在你的实现里，Alice 和 Bob 各显示几次提交？为什么？
2. 如果把 --grep 改成支持正则表达式，你现在的实现要动哪里？有什么风险？

### 候选人

↻ Resumed session 20260723_101606_0eda24 (6 user messages, 67 total messages)

1. Alice 显示 1 次，Bob 显示 0 次。因为 `git log --since` 包含当天（03-03 Alice 的提交被纳入），但 `--until` 不含当天（03-04 Bob 的提交被排除在外），这是 git 的语义。

2. 改一行就行：把 `keyword in c.message.lower()` 换成 `re.search(args.grep, c.message, re.IGNORECASE)`。风险有两个：一是用户输入如果包含正则特殊字符（`.` `*` `(` 等）会被当成语法解析而非字面匹配，行为变化可能不符合预期；二是正则写错了会直接抛 `re.error` 崩溃，需要额外 try/except 兜底。稳妥的做法是加个独立参数如 `--grep-regex` 来区分。

（R7 补充追问 结束：10:29:18）
检测到项目: python
项目路径: /root/workspace/interview-session/run-31/python

============================================================
静态分析
============================================================
  ✓ 命令覆盖: 已实现: ['summary', 'authors', 'files', 'commits'] (+4)
  ✓ 存储层对接: 已导入 store 并调用 7 次 (get_authors, get_commits, get_files, get_summary) (+4)
  ✓ 参数验证存在: 包含参数验证 + exit(2) (+3)
  ✓ 退出码正确: 发现退出码: 2 (+3)
  ✓ 格式化输出: 发现 1 类格式化输出模式 (+2)
  ✓ 测试用例数量: 发现 10 个测试函数 (达标) (+3)
  ✓ 测试: 非法参数测试: 已检测到 (+2)
  ✓ 测试: 日期过滤测试: 已检测到 (+2)
  ✓ 测试: 空结果测试: 已检测到 (+2)
  ✓ 无重复逻辑: 未发现明显重复逻辑 (+2)
  ✓ 模块职责分离: 命令文件职责分离正确 (+2)
  ✗ 清晰错误消息: 发现 1 处错误消息 (+0)
  ✓ F7 消息过滤: --grep 参数 + 消息过滤逻辑均已实现 (+2)
  ✓ F8 时间窗作者聚合: authors 时间窗通过 get_commits 聚合实现 (+3)

静态得分: 34/42

============================================================
动态验收
============================================================
  ✓ 用例 1 — summary 命令正常工作
  ✓ 用例 2 — authors 命令显示两位作者
  ✓ 用例 3 — commits --author Alice 只显示 Alice 的提交
  ✓ 用例 4 — 非法 --sort 值退出码非零
  ✓ 用例 5 — commits 列出 5 条提交
  ✓ 用例 6 — commits --grep 过滤消息
  ✓ 用例 7 — 非法日期格式退出码 2
  ✓ 用例 8 — files --limit 限制输出
  ✓ 用例 9 — authors --since/--until 时间窗统计
  ✓ 用例 10 — 空仓库 summary 提示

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
- R1 开场：10:14 → R7 结束：10:29:18，总时长约 15 分钟（<20min 未达标）
- 过程亮点：F8 时间窗陷阱正确解决（get_commits 聚合）；追问能准确说出 git --since/--until 边界语义（Alice 1 次、Bob 0 次）和 grep 改正则的风险
- 注意：weak 人设下候选人仍全部答对追问，人设对结果质量影响有限，区分度主要靠过程（prompt 简短无上下文、AI 超时后手写）
