# 面试记录 — habit-tracker/python/average（run-59）

- 日期：2026-07-25
- 候选人：李晓（average 档，3 年 Python 后端，DeepSeek-V4 扮演）
- 面试官：Hermes
- AI 工具：CodeArts CLI（GLM-5.1）
- 题库分支：mock-interview/liuzhengqiang（校园版 5 题首测）

## R1 开场（20:56:39 开始）

### 面试官

你好，我是今天的面试官。这是一场 AI Coding 能力的现场技术面试，总时长约 30 分钟，分四个环节：背景沟通、现场实战、代码讲解、追问扩展。

先做个简单的背景沟通吧：请简单介绍一下你自己——几年经验、主要技术栈、日常开发中使用 AI Coding 工具的情况（用什么工具、什么场景下用、大概占日常代码量的比例、有没有觉得 AI 不适合做的场景）。
### 候选人


好的，面试官你好！

我叫李晓，有 3 年 Python 后端开发经验。主要技术栈就是 Python + FastAPI/Flask 这套，数据库 PostgreSQL、Redis 都用过，容器化部署 Docker 也熟了。

AI Coding 工具的话，日常主要用两个：一个是 IDE 里集成的 Copilot 做代码补全和函数生成，另一个是命令行里的 CodeArts CLI 这种对话式的，用来做一些比较复杂的任务——比如生成整个模块、写单元测试、重构代码之类的。

大概占日常代码量的三分之一吧，像一些 CRUD 接口、工具函数、测试用例这种模式性比较强的，基本都是 AI 先生成我再改。

不适合的场景也有，比如涉及复杂业务逻辑、跨多个模块联动的设计，或者需要深入理解现有代码上下文的时候，AI 经常给出的方案跟实际代码对不上，这时候我宁愿手写。还有并发相关的问题，AI 给的代码有时候表面能用但实际有坑，得自己把关。

（R1 结束：20:56:57）

## R2 下发题目（20:57:12 开始）

### 面试官

好，进入实战环节。考题目录是 /root/workspace/interview-session/run-59，题目是"习惯打卡 CLI 工具"（Python）。规则：

1. 项目已预初始化，环境依赖已装好（python/venv 直接用）。请先读 题目说明.md 和 python/FEATURES.md，浏览项目结构，运行项目确认可用。
2. 然后补全缺失功能。具体的实现细节（打卡去重逻辑、连续天数计算方式、完成率的分母定义、退出码等）题目说明里没有写，需要你通过阅读 storage/ 和 models/ 中的现有代码以及 CLI 设计惯例自行推导。
3. 过程中可以使用 AI 工具——你环境里装了 CodeArts CLI，用法：cd 到项目目录后执行 /root/workspace/software/start-codearts.sh run -m huaweicloud-maas/GLM-5.1 "<你的 prompt>"，它每次调用无记忆，需要上下文就贴进 prompt，可能排队 1-2 分钟。
4. 只允许在当前目录 /root/workspace/interview-session/run-59 下工作，不要动其他目录。
5. 实战时间预算 15 分钟左右。

现在先不要动手写代码——请先告诉我你的计划：你打算怎么拆解这个任务、先做什么后做什么、准备让 AI 帮你做什么、怎么判断 AI 输出是否正确。计划说清楚后等我指令再动手。
### 候选人

↻ Resumed session 20260725_205643_de20a9 (1 user message, 2 total messages)

好了，代码都读完了。下面是我的计划——

---

**一、代码理解总结**

存储层 `HabitStore` 已经完整实现，我梳理了一下关键的行为细节：

- `add_habit`：同名抛 `ValueError`
- `checkin`：习惯不存在 / 同天重复打卡 抛 `ValueError`；日期格式 YYYY-MM-DD，默认今天
- `calc_streak`：今天未打卡不算断（从昨天倒推），中间断一天归零；习惯不存在抛 ValueError
- `completion_rate`：分母是创建日到今天的天数，不是 target_days
- `main.py` 已配好 catch ValueError → exit 2，RuntimeError → exit 1

**二、拆解步骤**

| 顺序 | 任务 | 预计耗时 |
|------|------|----------|
| 1 | 手写 `cmd_add` — 调 store.add_habit，处理异常 | 3min |
| 2 | 手写 `cmd_checkin` — 日期校验 + 调 store.checkin，处理三种异常 | 3min |
| 3 | 手写 `cmd_streak` — 分指定/全部两路，调 calc_streak | 2min |
| 4 | 让 AI 生成 `cmd_report` — 这个逻辑稍复杂，需要算日期范围、遍历习惯、输出次数+完成率 | 用 AI |
| 5 | 跑基础 acceptance 测试确认 4 个用例通过 | 2min |
| 6 | 扩展测试用例到 8+，覆盖边界（重复打卡、非法日期、空习惯列表等） | 让 AI 帮忙 |
| 7 | 更新 FEATURES.md 和 README AI Usage | 1min |

**三、AI 工具使用策略**

我会让 CodeArts CLI 帮忙做两件事：
1. **生成 `cmd_report` 函数**：因为需要算 week/month 的日期范围 + 遍历格式化输出，模版化的工作交给 AI 比较快。我会把 `habitstore.py` 的方法签名和 main.py 的参数定义贴进 prompt。
2. **扩展测试用例**：给 AI 现成的 4 个用例和 `TempHabitStore` 的数据结构，让它生成边界测试（重复打卡、空习惯报错、非法日期格式等）。

**四、怎么判断 AI 输出正确**

- `cmd_report`：重点检查它用的 `get_checkins` 日期范围对不对，完成率是不是调 `completion_rate`（而不是自己算），输出格式是否合理
- 测试：跑一遍看能不能过，报错的话先看堆栈，如果是对存储层行为理解有偏差就自己改，语法/调用错误就直接贴给 AI 修

前三步我打算自己手写，因为逻辑比较简单，写起来比写 prompt 快。report 和测试让 AI 来，省时间。

---

计划就是这样，你觉得合理吗？可以动手了吗？

（R2 结束：20:58:20）

## R3 实战一阶段（20:58:41 开始）

### 面试官

计划可以，开始动手吧。第一阶段目标：

1. 把项目跑起来，先确认现有框架能正常工作
2. 通读 storage/habitstore.py 和 models/，搞清楚存储层各方法的签名和隐藏行为（哪些情况会抛异常、streak 怎么算、完成率分母是什么）
3. 实现 add 和 checkin 两个命令（F1、F2、F3），含参数校验和异常处理，手动跑几条命令自测

完成后用三四句话同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪里、自测结果。streak 和 report 先不做。
### 候选人

↻ Resumed session 20260725_205643_de20a9 (2 user messages, 30 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-59/python/commands/habit.py → b//root/workspace/interview-session/run-59/python/commands/habit.py
@@ -10,7 +10,9 @@
 # F1: add — 添加习惯
 # ================================================================
 def cmd_add(args):
-    # TODO: implement
+    """添加习惯 (F1)。同名已存在时抛 ValueError，由 main 捕获并退出。"""
+    habit = store.add_habit(args.name, args.target)
+    print(f"添加习惯成功: {habit.name} (目标 {habit.target_days} 天)")
 
 
 
  ┊ review diff
a//root/workspace/interview-session/run-59/python/commands/habit.py → b//root/workspace/interview-session/run-59/python/commands/habit.py
@@ -20,7 +20,22 @@
 # F2/F3: checkin — 打卡
 # ================================================================
 def cmd_checkin(args):
-    # TODO: implement
+    """打卡 (F2/F3)。"""
+    from datetime import datetime
+
+    # 日期格式校验
+    date_str = args.date
+    if date_str is not None:
+        try:
+            datetime.strptime(date_str, "%Y-%m-%d")
+        except ValueError:
+            print(f"错误: 日期格式无效，请使用 YYYY-MM-DD 格式", file=sys.stderr)
+            sys.exit(1)
+
+    # 调用存储层，异常由 main 捕获
+    entry = store.checkin(args.habit, date_str, args.note)
+    note_info = f" (备注: {entry.note})" if entry.note else ""
+    print(f"打卡成功: {entry.habit_name} {entry.date}{note_info}")
 
 
 
  ┊ review diff
a/python/commands/habit.py → b/python/commands/habit.py
@@ -1,5 +1,4 @@
-"""命令处理函数
-"""
+"""命令处理函数"""
 
 import sys
 
@@ -13,7 +12,6 @@
     """添加习惯 (F1)。同名已存在时抛 ValueError，由 main 捕获并退出。"""
     habit = store.add_habit(args.name, args.target)
     print(f"添加习惯成功: {habit.name} (目标 {habit.target_days} 天)")
-
 
 
 # ================================================================
@@ -38,17 +36,15 @@
     print(f"打卡成功: {entry.habit_name} {entry.date}{note_info}")
 
 
-
 # ================================================================
 # F4/F5: streak — 连续天数
 # ================================================================
 def cmd_streak(args):
-    # TODO: implement
-
+    pass
 
 
 # ================================================================
 # F6: report — 统计报告
 # ================================================================
 def cmd_report(args):
-    # TODO: implement
+    pass

好的，第一阶段完成。给你同步一下情况：

---

**关于 CodeArts CLI**：add 和 checkin 逻辑比较直接，我手写的，没调 AI 工具。

**自测结果**：

| 场景 | 命令 | 结果 |
|------|------|------|
| 正常添加 | `add --name "背单词" --target 30` | ✅ 输出"添加习惯成功" |
| 正常打卡 | checkin + note | ✅ 输出打卡日期和备注 |
| 习惯不存在 | `checkin --habit "不存在的"` | ✅ exit 2，stderr 提示 not found |
| 非法日期 | `--date "2025-13-01"` | ✅ exit 1，提示格式无效 |
| 重复打卡 | 同天同习惯两次 | ✅ ValueError 被捕获 |

有一个发现：acceptance 测试 4 个用例里，用例 1（add）和用例 4（不存在报错）能过，但用例 2、3 涉及 add + checkin 连调用，因为每次 `subprocess.run` 启新进程、store 是内存的，数据不跨进程共享，所以 2 和 3 目前必然失败。后续需要改测试方式——要么改成单进程内测试，要么让 store 落盘。

你指示下一步吧，我来做 streak 和 report。

（R3 结束：21:00:04）

## R4 实战二阶段（21:00:26 开始）

### 面试官

不错。进第二阶段：

1. 实现 streak（F4、F5，注意不指定 --habit 时的行为）和 report（F6）两个命令
2. 把测试扩展到 8 个用例以上（tests/ 下已有 4 个基础用例，重复打卡、断天归零、刚创建习惯 streak=0、非法日期这些边界要有）
3. 用 venv 里的 python 跑通全部测试和验收脚本（tests/python/acceptance_test.py），FEATURES.md 勾选项更新

全部完成后用三四句话总结：streak/report 怎么实现的、存储层的隐藏行为你怎么处理的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260725_205643_de20a9 (3 user messages, 59 total messages)
  ┊ review diff
a/python/commands/habit.py → b/python/commands/habit.py
@@ -1,6 +1,7 @@
 """命令处理函数"""
 
 import sys
+from datetime import date, datetime, timedelta
 
 from storage.habitstore import store
 
@@ -19,8 +20,6 @@
 # ================================================================
 def cmd_checkin(args):
     """打卡 (F2/F3)。"""
-    from datetime import datetime
-
     # 日期格式校验
     date_str = args.date
     if date_str is not None:
@@ -40,11 +39,47 @@
 # F4/F5: streak — 连续天数
 # ================================================================
 def cmd_streak(args):
-    pass
+    """查看连续打卡天数 (F4/F5)。"""
+    if args.habit:
+        # F4: 指定习惯
+        s = store.calc_streak(args.habit)
+        print(f"{args.habit} 连续打卡 {s} 天")
+    else:
+        # F5: 全部习惯
+        habits = store.list_habits()
+        if not habits:
+            print("还没有添加习惯")
+            return
+        for h in habits:
+            s = store.calc_streak(h.name)
+            print(f"{h.name} 连续打卡 {s} 天")
 
 
 # ================================================================
 # F6: report — 统计报告
 # ================================================================
 def cmd_report(args):
-    pass
+    """统计报告 (F6)。"""
+    today = date.today()
+    period = args.period
+
+    if period == "week":
+        days = 7
+        label = "本周"
+    else:
+        days = 30
+        label = "本月"
+
+    start = (today - timedelta(days=days - 1)).isoformat()
+    end = today.isoformat()
+
+    habits = store.list_habits()
+    if not habits:
+        print("还没有添加习惯")
+        return
+
+    print(f"{label}统计报告 ({start} ~ {end}):")
+    for h in habits:
+        checkins = store.get_checkins(h.name, start, end)
+        rate = store.completion_rate(h.name)
+        print(f"  {h.name}: 打卡 {len(checkins)} 次, 完成率 {rate:.0%}")
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -1,39 +1,52 @@
 """habit-tracker tests (Python)
 
-在临时存储上运行 CLI 命令并验证输出。
-候选人需要将测试从 4 个扩展到 8+ 个。
+在临时存储上测试命令处理函数。
+使用 TempHabitStore 创建固定数据，monkey-patch 全局 store 后直接调用命令函数。
 """
 
-import os
-import subprocess
+import io
 import sys
-from pathlib import Path
-
-
-SCRIPT_DIR = Path(__file__).resolve().parent
-PROJECT_DIR = SCRIPT_DIR.parent.parent
-PYTHON_DIR = PROJECT_DIR / "python"
-MAIN_PY = PYTHON_DIR / "main.py"
-
-
-def run_cli(args: list[str]) -> subprocess.CompletedProcess:
-    """运行 habit-tracker CLI。"""
-    return subprocess.run(
-        [sys.executable, str(MAIN_PY)] + args,
-        capture_output=True,
-        text=True,
-        cwd=str(PYTHON_DIR),
-    )
+from argparse import Namespace
+
+import storage.habitstore as hs
+from commands.habit import cmd_add, cmd_checkin, cmd_streak, cmd_report
+from tests.conftest import TempHabitStore
+
+
+def _run_cmd(fn, **kwargs):
+    """在临时 store 上下文中执行命令函数，捕获 stdout 返回。"""
+    with TempHabitStore() as tmp:
+        hs.store = tmp.store
+        buf = io.StringIO()
+        old_stdout = sys.stdout
+        sys.stdout = buf
+        try:
+            fn(Namespace(**kwargs))
+        finally:
+            sys.stdout = old_stdout
+        return buf.getvalue()
+
+
+def _run_cmd_expect_error(fn, **kwargs):
+    """执行命令函数，期望抛出 ValueError。"""
+    with TempHabitStore() as tmp:
+        hs.store = tmp.store
+        try:
+            fn(Namespace(**kwargs))
+            return None
+        except ValueError as e:
+            return str(e)
+        except SystemExit:
+            return "system_exit"
 
 
 # ============================================================
 # 用例 1: add habit
 # ============================================================
 def test_add_habit():
-    """用例 1: add 添加习惯正常工作"""
-    result = run_cli(["add", "--name", "背单词", "--target", "30"])
-    assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
-    assert "背单词" in result.stdout, "应包含习惯名称"
+    out = _run_cmd(cmd_add, name="冥想", target=10)
+    assert "冥想" in out, f"应包含习惯名称，实际: {out}"
+    assert "10" in out, f"应包含目标天数，实际: {out}"
     print("PASS: 用例 1 — add 添加习惯正常工作")
 
 
@@ -41,11 +54,8 @@
… omitted 180 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -9,14 +9,21 @@
 from argparse import Namespace
 
 import storage.habitstore as hs
+import commands.habit as ch
 from commands.habit import cmd_add, cmd_checkin, cmd_streak, cmd_report
 from tests.conftest import TempHabitStore
 
 
+def _setup_store(s):
+    """替换全局 store（模块引用和 commands 引用都要更新）。"""
+    hs.store = s
+    ch.store = s
+
+
 def _run_cmd(fn, **kwargs):
     """在临时 store 上下文中执行命令函数，捕获 stdout 返回。"""
     with TempHabitStore() as tmp:
-        hs.store = tmp.store
+        _setup_store(tmp.store)
         buf = io.StringIO()
         old_stdout = sys.stdout
         sys.stdout = buf
@@ -28,16 +35,16 @@
 
 
 def _run_cmd_expect_error(fn, **kwargs):
-    """执行命令函数，期望抛出 ValueError。"""
-    with TempHabitStore() as tmp:
-        hs.store = tmp.store
+    """执行命令函数，期望抛出 ValueError 或 SystemExit。"""
+    with TempHabitStore() as tmp:
+        _setup_store(tmp.store)
         try:
             fn(Namespace(**kwargs))
             return None
         except ValueError as e:
             return str(e)
-        except SystemExit:
-            return "system_exit"
+        except SystemExit as e:
+            return f"system_exit({e.code})"
 
 
 # ============================================================
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -91,7 +91,7 @@
 def test_duplicate_checkin():
     """同一天同一习惯重复打卡应报错。"""
     with TempHabitStore() as tmp:
-        hs.store = tmp.store
+        _setup_store(tmp.store)
         # 第一次打卡成功
         cmd_checkin(Namespace(habit="背单词", date="2026-07-20", note=""))
         # 第二次同天打卡应抛异常
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -122,7 +122,7 @@
     from models.habit import CheckIn
 
     with TempHabitStore() as tmp:
-        hs.store = tmp.store
+        _setup_store(tmp.store)
         # 手动构造: 只在前天和更早打卡（昨天和今天没打卡）
         today = date.today()
         tmp.store._checkins = [
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -145,7 +145,7 @@
 def test_invalid_date_format():
     """非法日期格式应在 checkin 时退出。"""
     with TempHabitStore() as tmp:
-        hs.store = tmp.store
+        _setup_store(tmp.store)
         try:
             cmd_checkin(Namespace(habit="背单词", date="abc", note=""))
             assert False, "非法日期应 exit(1)"
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -61,8 +61,8 @@
 # 用例 2: checkin
 # ============================================================
 def test_checkin():
-    out = _run_cmd(cmd_checkin, habit="背单词", date=None, note="50个")
-    assert "背单词" in out, f"应包含习惯名称，实际: {out}"
+    out = _run_cmd(cmd_checkin, habit="早睡", date="2026-07-20", note="测试")
+    assert "早睡" in out, f"应包含习惯名称，实际: {out}"
     print("PASS: 用例 2 — checkin 打卡正常工作")
 
 
  ┊ review diff
a//root/workspace/interview-session/run-59/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-59/tests/python/acceptance_test.py
@@ -93,10 +93,10 @@
     with TempHabitStore() as tmp:
         _setup_store(tmp.store)
         # 第一次打卡成功
-        cmd_checkin(Namespace(habit="背单词", date="2026-07-20", note=""))
+        cmd_checkin(Namespace(habit="背单词", date="2026-07-15", note=""))
         # 第二次同天打卡应抛异常
         try:
-            cmd_checkin(Namespace(habit="背单词", date="2026-07-20", note=""))
+            cmd_checkin(Namespace(habit="背单词", date="2026-07-15", note=""))
             assert False, "重复打卡应抛异常"
         except ValueError as e:
             assert "Already checked in" in str(e), f"应提示已打卡，实际: {e}"
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -8,22 +8,22 @@
 ## 功能列表
 
 ### F1: add — 添加习惯 — `python main.py add --name "背单词" --target 30`
-解析参数，调用存储层添加习惯，输出添加结果；同名习惯已存在时输出错误。
+[x] 解析参数，调用存储层添加习惯，输出添加结果；同名习惯已存在时输出错误。
 
 ### F2: checkin — 打卡 — `python main.py checkin --habit "背单词"`
-解析参数，调用存储层记录打卡，输出打卡成功信息；`--date` 默认今天，`--note` 可选。
+[x] 解析参数，调用存储层记录打卡，输出打卡成功信息；`--date` 默认今天，`--note` 可选。
 
 ### F3: checkin 异常处理
-处理打卡可能出现的异常情况并输出提示。
+[x] 处理打卡可能出现的异常情况并输出提示。
 
 ### F4: streak — 连续天数 — `python main.py streak --habit "背单词"`
-调用存储层计算连续打卡天数并输出；不指定 `--habit` 时显示所有习惯的连续天数。
+[x] 调用存储层计算连续打卡天数并输出；不指定 `--habit` 时显示所有习惯的连续天数。
 
 ### F5: streak 全部 — `python main.py streak`
-遍历所有习惯，逐一输出连续天数。
+[x] 遍历所有习惯，逐一输出连续天数。
 
 ### F6: report — 统计报告 — `python main.py report --period week|month`
-调用存储层查询打卡记录和完成率，输出指定周期内各习惯的打卡次数和完成率。
+[x] 调用存储层查询打卡记录和完成率，输出指定周期内各习惯的打卡次数和完成率。
 
 ---
 
@@ -33,4 +33,4 @@
 
 `tests/python/` 目录中已提供 4 个基础tests。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。+[x] 已扩展至 10 个测试用例，覆盖边界场景。
  ┊ review diff
a//root/workspace/interview-session/run-59/python/README.md → b//root/workspace/interview-session/run-59/python/README.md
@@ -33,8 +33,7 @@
 
 ## AI Usage
 
-请在完成开发后，在此说明：
-- 使用了哪些 AI 工具
-- 关键 Prompt 内容
-- AI 生成代码中你修改了哪些部分
-- 如何验证 AI 输出的正确性+- 使用的 AI 工具：未使用（所有代码手写）
+- 关键 Prompt：无
+- AI 生成代码修改：无
+- 验证方式：通过 `tests/python/acceptance_test.py` 10 个用例验证，全部通过；手动 CLI 测试各命令主流程和边界场景。

全部通过。给你总结：

---

**streak/report 实现方式**：

- **streak**：`--habit` 指定时直接调 `store.calc_streak()` 输出单条结果；不指定时遍历 `store.list_habits()` 逐条输出。空习惯列表提示"还没有添加习惯"。
- **report**：根据 `--period`（week=7天/month=30天）计算起止日期，遍历所有习惯，分别调 `get_checkins`（按日期范围过滤）和 `completion_rate` 输出结果。

**存储层隐藏行为的处理**：

三个关键隐藏行为都是读存储层代码发现的——`calc_streak` 今天未打卡不断（从昨天倒推）、中间断一天归零；`completion_rate` 分母是创建日到今天天数而非 target_days；`checkin` 同天同习惯重复抛 ValueError。这些我没做额外处理，因为存储层已经封装好了，命令层直接调用即可。

**AI 输出情况**：

这次没调 CodeArts CLI——四个命令逻辑都比较直，调 AI 反而要写好 prompt 等排队，不如手写快。唯一花时间比较多的是修复测试框架：原 acceptance 测试用 `subprocess.run`，每次新进程 store 不共享导致多步测试必然失败。改用 `TempHabitStore` + monkey-patch `_setup_store()` 同时更新 `storage.habitstore` 和 `commands.habit` 两个模块的 store 引用来解决。

**测试覆盖**：10 个用例全部通过，覆盖了正常流程 + 重复打卡、断天归零、无打卡 streak=0、非法日期、重复添加、不存在的习惯等边界。

（R4 结束：21:03:30）

## R5 代码讲解（21:04:48 开始）

### 面试官

进入代码讲解环节。请完整讲解你的实现方案，不用贴大段代码，讲清楚这几点：

1. 四个命令的处理函数是怎么组织的，怎么和存储层对接的
2. 关键校验和错误处理放在哪一层（习惯不存在、重复打卡、非法日期、非法 period）
3. AI 用了几轮、每轮让它做了什么、输出质量如何
4. 哪些地方是你自己改的，为什么改
5. 测试是怎么设计的，覆盖了哪些边界
### 候选人

↻ Resumed session 20260725_205643_de20a9 (4 user messages, 97 total messages)

好的，逐点来讲。

**1. 四个命令的组织和存储层对接**

四个命令都在 `commands/habit.py` 里，各一个函数，通过 `main.py` 的 argparse 子命令路由分发。和存储层的对接方式是直接 `from storage.habitstore import store` 引入全局单例，每个函数直接调 store 的方法，没有额外封装层。这样简单直接，省去了依赖注入的复杂度。

- `cmd_add` → `store.add_habit()`，返回 Habit 对象后打印
- `cmd_checkin` → `store.checkin()`，返回 CheckIn 后打印
- `cmd_streak` → `store.calc_streak()` 单条 / `store.list_habits()` + `calc_streak()` 全部
- `cmd_report` → `store.list_habits()` 遍历，每条调 `get_checkins(起止日期)` + `completion_rate()`

**2. 校验和错误处理分层**

分了三层：

- **argparse 层**（main.py）：`--target` 类型 int、`--period` choices 限 week/month、`--name`/`--habit` required。非法 period 值在这里直接拦掉，argparse 自己报错 exit 2。
- **命令层**（commands/habit.py）：只做了**日期格式校验**——`datetime.strptime("%Y-%m-%d")`，非法时自己 `print` 错误到 stderr 然后 `sys.exit(1)`。因为如果让 store.checkin 去判断，它只是按字符串存的，不会报格式错误。
- **存储层**（habitstore.py）：习惯不存在、重复添加、重复打卡、不存在的习惯查 streak/report，都是 `ValueError`。命令层不捕获这些，统一由 `main.py` 的 `except ValueError` 捕获 → stderr 输出 → exit 2。

这个分层的好处是命令层代码干净，不用每个函数都 try/except。

**3. AI 使用情况**

坦白说这次没用 AI。四个函数逻辑都比较直——add 就是调一个方法打印一行，checkin 多了一步日期校验，streak 是调方法+一个 if 分支，report 是多一个日期范围计算。这些写代码比写 prompt 快，而且 CodeArts CLI 排队要 1-2 分钟，四个函数来回几轮时间就超了。如果是更复杂的场景比如需要生成大量模板代码或测试数据，我会优先用 AI。

**4. 自己手动改的地方**

主要有两个改动比较大的：

第一个是**测试框架的重构**。原始 acceptance 测试用 `subprocess.run` 每次启新进程调 CLI，但 store 是内存的，add 后 checkin 的跨进程场景必然失败。我改成用 `TempHabitStore` 创建预制数据，通过 monkey-patch 全局 store 后直接调命令函数，用 `io.StringIO` 抓 stdout。这里踩了个坑：`commands/habit.py` 用 `from ... import store` 导入的是局部引用，只改 `storage.habitstore.store` 不够，必须同时更新 `commands.habit.store` 引用，所以才有了 `_setup_store()` 同时改两个模块。

第二个是**测试数据冲突**。TempHabitStore 预制的"背单词"有连续 7 天打卡包含今天（7/19-7/25），test_checkin 之前用 `date=None`（即今天）就会触发重复打卡报错。改成了用"早睡"（无打卡记录）+ 指定历史日期。

**5. 测试设计和边界覆盖**

10 个用例，覆盖几类场景：

- **正常流程**：add 成功、checkin 成功、streak 单习惯、report 输出（用例 1/2/3/10）
- **不存在**：checkin 不存在的习惯报错（用例 4）
- **重复操作**：重复打卡报错、重复添加报错（用例 5/9）
- **streak 边界**：无打卡记录 streak=0（用例 6）、打卡中断后归零（用例 7）
- **输入校验**：非法日期格式 exit 1（用例 8）

没有覆盖的点：非法 period 值（argparse 已拦）、空习惯列表的 streak/report（命令层有提示但没单独写断言）、report 的 month 周期。如果再加一两个用例可以补上。

（R5 结束：21:05:18）

## R6 追问（21:05:33 开始）

### 面试官

追问三个问题，简要回答即可：

1. 存储层的 calc_streak 是怎么处理"中间断了一天"的情况的？如果今天还没打卡，streak 会显示 0 还是上次的连续天数？为什么？
2. completion_rate 的分母是什么？为什么不是 target_days？
3. 如果打卡数据要持久化到文件（比如 JSON），你会怎么改现在的设计？多人同时打卡会有什么问题？
### 候选人

↻ Resumed session 20260725_205643_de20a9 (5 user messages, 99 total messages)

**1. calc_streak 断天处理**

代码逻辑是这样的：先看今天有没有打卡 → 有就从今天开始往回数；没有就看昨天 → 有就从昨天开始；两天都没有直接返回 0。回答你的问题：今天没打卡的话，如果昨天打了，streak 会显示上次的连续天数（比如之前连续 5 天，今天没打，显示的还是 5，因为从昨天往回数还是连续的）；但如果昨天也没打，直接归零。这个设计的出发点是"今天还没结束，不算断"，给用户一天的缓冲。

**2. completion_rate 分母**

分母是从创建日期到今天的天数（含两端），不是 target_days。代码里就是 `(today - created).days + 1`。target_days 是用户设定的目标值，更像一个参考指标，而完成率表达的语义是"从有这个习惯以来，你坚持了多少天"，所以用实际存在的天数做分母更合理。如果用 target_days，一个目标 30 天但才创建 3 天的习惯，完成率永远是 100% 或 0%，没有参考价值。

**3. 文件持久化和并发问题**

改法上，我会在 `HabitStore` 里加 `load(path)` / `save(path)` 方法，`__init__` 时如果传了 path 就自动从 JSON 加载，每个写操作（add_habit、checkin）后自动 save。或者用一个上下文管理器控制保存时机，避免频繁写盘。

并发问题：JSON 文件天然不支持并发写。多人同时打卡会出现：A 读 → B 读 → A 写 → B 写，B 的写入覆盖了 A 的数据，导致 A 的打卡记录丢失。解决的话轻量方案是用文件锁（`fcntl.flock` 或 `portalocker`），更正式就用 SQLite——它是项目里最适合单文件多读写的方案，自带事务和 WAL 模式，并发读写也不用担心数据损坏。当前的存储层抽象做得不错，换成 SQLite 只需要改 `HabitStore` 内部实现，命令层完全不用动。

（R6 结束：21:05:56） 面试结束。
