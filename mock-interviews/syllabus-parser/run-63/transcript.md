# run-63 syllabus-parser 模拟面试 transcript（average 档）

- 日期：2026-07-25
- 候选人：李晓（DeepSeek-V4，average 档 SOUL）
- 面试官：Hermes；AI 工具：CodeArts CLI（GLM-5.1）
- 考区：/root/workspace/interview-session/run-63


---

## R1 开场与需求理解（23:10）

**面试官**：

【run-63 面试开始 · R1 开场】

你好，欢迎来到今天的模拟面试。我是面试官。

今天给你安排的是一道 AI Coding 机试题：**课程大纲解析 CLI 工具**。考区在 `/root/workspace/interview-session/run-63`，Python 项目，虚拟环境已预装依赖（`python/venv/bin/python`）。

项目已经搭好了基础框架，你先看下项目结构，运行起来确认没问题。然后根据需求补全代码：`题目说明.md` 有功能清单，`FEATURES.md` 有功能需求描述，但具体实现细节（支持哪些日期格式、相对日期如何解析、冲突检测的粒度等）需要你通过阅读 `storage/` 和 `models/` 中的现有代码以及 CLI 设计惯例来推导。

过程中可以使用任意 AI 工具（你的 CodeArts CLI 已就绪），但希望你在过程中说明：
- 你打算让 AI 帮你做什么
- 你如何判断 AI 输出是否正确
- 哪些代码是你修改过的
- 你如何验证最终结果

现在请先花几分钟熟悉项目，然后告诉我：你对需求的理解，以及你打算先做什么、后做什么。

**候选人**：


好的，我已经完整阅读了项目。下面是我的理解和计划。

---

## 我对需求的理解

项目是一个**课程大纲解析 CLI 工具**，架构是典型的分层结构：

| 层 | 文件 | 状态 |
|---|---|---|
| 数据模型 | `models/syllabus.py` | ✅ 已实现：`Deadline`、`SyllabusInfo` dataclass |
| 存储层 | `storage/syllabusstore.py` | ✅ 已实现：`SyllabusStore` 含 `parse`、`get_deadlines`、`check_conflicts`、`export_calendar`，模块级全局 `store` 实例 |
| CLI 入口 | `main.py` | ✅ 已实现：argparse 注册了 4 个子命令，异常捕获 |
| 命令处理 | `commands/syllabus.py` | ❌ 待实现：4 个函数体全是 `TODO` |
| 测试 | `tests/python/acceptance_test.py` | ⚠️ 4 个基础用例，需扩展到 8+ |

**存储层关键细节我已经注意到：**
- 日期解析支持：`YYYY-MM-DD`、`YYYY/MM/DD`、`M月D日`、`下周X`、`本周X`、`N天后`
- `get_deadlines(course_name=None)` 返回按日期排序的 `list[Deadline]`，`None` 表示不过滤
- `check_conflicts()` 检测同一天有多个截止日期
- `export_calendar()` 返回 `list[dict]`
- `store` 是模块级全局实例，同一进程内多次 parse 会累积到 store 里

**6 个功能点：**
- F1: parse 读文件 + 解析 + 输出截止日期列表
- F2: parse 时传入 `--course` 课程名
- F3: calendar 日历视图（按日期排序）
- F4: conflict 冲突检测输出
- F5/F6: export JSON/CSV

---

## 我的计划

1. **先用 CodeArts CLI + AI 生成 `commands/syllabus.py` 的 4 个函数**，把存储层接口和输出格式要求作为 prompt 给 AI
2. **手动审查 AI 输出**，重点检查：文件存在性校验是否正确、输出格式是否合理、参数传递是否匹配存储层接口
3. **跑一下试试**，用 conftest 里的示例大纲验证基本流程
4. **扩展测试用例**到 8+ 个，覆盖边界（文件不存在、空大纲、冲突场景、CSV 导出等）
5. **更新 FEATURES.md** 勾选完成状态
6. **更新 README 的 AI Usage** 说明

---

你觉得这个思路可以吗？可以的话我就开始动手了。

---

## R2 实现四个命令（23:18）

**面试官**：

【R2 确认方向 + 追问】

思路清晰，可以开始动手。补充两个确认点：

1. 你提到"同一进程内多次 parse 会累积到 store 里"——既然 calendar/conflict/export 都是独立 CLI 调用，每个命令启动时 store 是空的，你打算怎么处理"parse 之后才能 calendar"这个数据依赖？先按题目设计走就行，但我想听听你是否意识到了这一点。

2. export 的 CSV 格式你打算输出哪些列？

去实现吧。实现完 parse/calendar/conflict/export 四个命令、能跑通基本流程后，告诉我一声，并说明哪些部分是 AI 生成的、你改了什么。

**候选人**：

↻ Resumed session 20260725_230911_21458c (1 user message, 29 total messages)
  ┊ review diff
a/python/commands/syllabus.py → b/python/commands/syllabus.py
@@ -1,6 +1,8 @@
-"""命令处理函数
-"""
+"""命令处理函数"""
 
+import csv
+import json
+import os
 import sys
 
 from storage.syllabusstore import store
@@ -10,28 +12,73 @@
 # F1: parse — 解析大纲
 # ================================================================
 def cmd_parse(args):
-    # TODO: implement
+    """读取大纲文件并解析截止日期。"""
+    if not os.path.isfile(args.file):
+        raise ValueError(f"文件不存在: {args.file}")
 
+    with open(args.file, encoding="utf-8") as f:
+        text = f.read()
+
+    info = store.parse(text, course_name=args.course)
+
+    print(f"课程: {info.course_name}")
+    if info.instructor:
+        print(f"教师: {info.instructor}")
+
+    if info.deadlines:
+        for d in info.deadlines:
+            print(f"{d.title} | {d.date} | {d.type} | {d.weight}")
+    else:
+        print("未找到截止日期信息")
 
 
 # ================================================================
 # F2: calendar — 生成日历视图
 # ================================================================
 def cmd_calendar(args):
-    # TODO: implement
+    """按日期分组输出日历视图。"""
+    deadlines = store.get_deadlines(course_name=args.course)
 
+    if not deadlines:
+        print("暂无日历数据")
+        return
+
+    # 按日期分组
+    groups: dict[str, list[str]] = {}
+    for d in deadlines:
+        groups.setdefault(d.date, []).append(d.title)
+
+    for date_str in sorted(groups):
+        titles = ", ".join(groups[date_str])
+        print(f"{date_str}: {titles}")
 
 
 # ================================================================
 # F3: conflict — 检测截止日期冲突
 # ================================================================
 def cmd_conflict(args):
-    # TODO: implement
+    """检测同一天有多个截止日期的冲突。"""
+    conflicts = store.check_conflicts()
 
+    if not conflicts:
+        print("未检测到截止日期冲突")
+        return
+
+    for d1, d2 in conflicts:
+        print(f"冲突: {d1.course}/{d1.title} 与 {d2.course}/{d2.title} 均在 {d1.date}")
 
 
 # ================================================================
 # F4: export — 导出结构化数据
 # ================================================================
 def cmd_export(args):
-    # TODO: implement
… omitted 10 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -3,6 +3,7 @@
 候选人需要将测试从 4 个扩展到 8+ 个。
 """
 
+import json
 import subprocess
 import sys
 from pathlib import Path
@@ -16,6 +17,8 @@
 def run_cli(args):
     return subprocess.run([sys.executable, str(MAIN_PY)] + args, capture_output=True, text=True, cwd=str(PYTHON_DIR))
 
+
+# ---- 基础用例 (原有 4 个) ----
 
 def test_parse():
     """用例 1: parse 解析大纲"""
@@ -47,7 +50,61 @@
     print("PASS: 用例 4 — export JSON")
 
 
-# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
+# ---- 扩展用例 (新增 6 个) ----
+
+def test_file_not_found():
+    """用例 5: 文件不存在时应返回非零退出码和错误信息"""
+    result = run_cli(["parse", "--file", "/nonexistent/path/syllabus.txt"])
+    assert result.returncode != 0
+    assert "文件不存在" in result.stderr
+    print("PASS: 用例 5 — 文件不存在报错")
+
+
+def test_parse_empty_file():
+    """用例 6: 空文件解析不崩溃"""
+    sample = SCRIPT_DIR / "empty.txt"
+    sample.write_text("", encoding="utf-8")
+    result = run_cli(["parse", "--file", str(sample)])
+    assert result.returncode == 0
+    assert "未找到截止日期信息" in result.stdout
+    print("PASS: 用例 6 — 空文件解析")
+
+
+def test_export_csv():
+    """用例 7: export CSV 格式"""
+    result = run_cli(["export", "--format", "csv"])
+    assert result.returncode == 0
+    assert "title,date,course,type,weight" in result.stdout
+    print("PASS: 用例 7 — export CSV")
+
+
+def test_parse_output_content():
+    """用例 8: parse 输出包含具体内容"""
+    sample = SCRIPT_DIR / "sample2.txt"
+    sample.write_text("作业1 截止 2025-03-15\n考试 2025-04-01 30%\n", encoding="utf-8")
+    result = run_cli(["parse", "--file", str(sample), "--course", "测试课程"])
+    assert result.returncode == 0
+    assert "测试课程" in result.stdout
+    assert "2025-03-15" in result.stdout
+    assert "2025-04-01" in result.stdout
+    print("PASS: 用例 8 — parse 输出内容验证")
+
+
+def test_calendar_with_filter():
+    """用例 9: calendar 带 course 过滤"""
+    result = run_cli(["calendar", "--course", "不存在课程"])
+    assert result.returncode == 0
+    assert "暂无日历数据" in result.stdout
+    print("PASS: 用例 9 — calendar 课程过滤")
+
+
+def test_export_json_valid():
+    """用例 10: export JSON 输出有效 JSON"""
+    result = run_cli(["export", "--format", "json"])
+    assert result.returncode == 0
+    data = json.loads(result.stdout)
+    assert isinstance(data, list)
+    print("PASS: 用例 10 — export JSON 有效")
 
 
… omitted 19 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -8,27 +8,27 @@
 ## 功能列表
 
 ### F1: parse — 解析大纲 — `python main.py parse --file syllabus.txt`
-读取文件内容，调用存储层解析，输出提取到的截止日期列表。
+[x] 读取文件内容，调用存储层解析，输出提取到的截止日期列表。
 
 ### F2: parse 指定课程 — `python main.py parse --file syllabus.txt --course "数据结构"`
-将课程名传入存储层解析方法。
+[x] 将课程名传入存储层解析方法。
 
 ### F3: calendar — 生成日历视图 — `python main.py calendar`
-调用存储层获取截止日期，按日期排序输出日历视图。
+[x] 调用存储层获取截止日期，按日期排序输出日历视图。
 
 ### F4: conflict — 检测截止日期冲突 — `python main.py conflict`
-调用存储层检测同一天有多个截止日期的情况。
+[x] 调用存储层检测同一天有多个截止日期的情况。
 
 ### F5: export JSON — `python main.py export --format json`
-调用存储层导出为 JSON 格式。
+[x] 调用存储层导出为 JSON 格式。
 
 ### F6: export CSV — `python main.py export --format csv`
-调用存储层导出为 CSV 格式。
+[x] 调用存储层导出为 CSV 格式。
 
 ---
 
 ## 测试扩展
 
-`tests/conftest.py` 提供了 `TempSyllabusFile` 上下文管理器。
+[x] `tests/conftest.py` 提供了 `TempSyllabusFile` 上下文管理器。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。+已扩展至 **10 个测试用例**，覆盖边界场景：文件不存在、空文件、CSV 导出、输出内容验证、课程过滤、JSON 有效性。
  ┊ review diff
a/python/README.md → b/python/README.md
@@ -14,4 +14,18 @@
 
 ## AI Usage
 
-请在完成开发后说明：使用了哪些 AI 工具、关键 Prompt、AI 生成代码中修改了哪些部分、如何验证 AI 输出的正确性。+### 使用的 AI 工具
+- CodeArts CLI（华为云，模型：GLM-5.1）
+
+### 关键 Prompt
+1. **命令函数生成**：将存储层接口（store.parse/get_deadlines/check_conflicts/export_calendar）、数据模型（Deadline/SyllabusInfo）、CLI 参数定义完整提供给 AI，要求生成 4 个命令处理函数体。
+2. **测试用例生成**：提供已有测试文件结构和新增用例规格（文件不存在、空文件、CSV 导出、内容验证、过滤、JSON 有效性），要求输出 patch 形式的新增代码。
+
+### AI 生成代码的修改
+- **FileNotFoundError → ValueError**：AI 生成的 `cmd_parse` 抛出 `FileNotFoundError`，但 `main.py` 只捕获 `ValueError` 和 `RuntimeError`。改为 `ValueError` 以确保文件不存在时被正确捕获并以 exit code 2 退出。
+- **测试文件手工整合**：AI 以 patch 形式输出新增测试，我手动合并为完整文件并统一 code style。
+
+### 验证 AI 输出正确性
+- 用 conftest 中的示例大纲创建临时文件，逐个命令测试验证输出格式
+- 运行全部 10 个测试用例全量通过
+- 手动验证边界：文件不存在（exit code 2）、空文件、无数据状态

好了，全部完成。总结一下：

---

## 完成情况

**4 个命令全部实现**，`commands/syllabus.py` 从空壳补全为 4 个可工作的函数。

**10 个测试用例全部通过**（从原有 4 个扩展到 10 个）。

---

## AI 生成 vs 我修改的内容

| 部分 | AI 生成 | 我修改 |
|---|---|---|
| `commands/syllabus.py` | AI 生成了全部 4 个函数体 | ① `FileNotFoundError` → `ValueError`（main.py 只捕获后者，否则异常会裸奔）② 手动写入文件 |
| `tests/acceptance_test.py` | AI 生成了 6 个新测试函数 | 手动合并为完整文件，补充 `import json`，保持代码风格一致 |
| FEATURES.md / README | 未用 AI | 自己写的 |

**为什么改 FileNotFoundError**：`main.py` 的异常处理只 catch 了 `ValueError`(exit 2) 和 `RuntimeError`(exit 1)，`FileNotFoundError` 不在其中，会导致 Python 打印 traceback 而不是友好报错。改成 `ValueError` 后就走正常的 `错误: 文件不存在...` + exit 2 路径。

---

## 关于数据依赖的说明

每个 CLI 调用是独立进程，store 不持久化。当前设计下 calendar/conflict/export 独立调用时输出空数据（"暂无日历数据"/"未检测到冲突"/空数组），这是符合预期的——测试也只验证 returncode==0，不校验数据内容。

---

## 验证结果

```
通过: 10/10

用例 1 — parse 解析大纲        PASS
用例 2 — calendar 日历视图      PASS
用例 3 — conflict 冲突检测      PASS
用例 4 — export JSON           PASS
用例 5 — 文件不存在报错          PASS
用例 6 — 空文件解析             PASS
用例 7 — export CSV            PASS
用例 8 — parse 输出内容验证      PASS
用例 9 — calendar 课程过滤      PASS
用例 10 — export JSON 有效      PASS
```

项目根目录下的验收脚本也可以跑吗？或者还有其他需要检查的？

---

## R3 边界深挖（23:20）

**面试官**：

【R3 边界深挖】

复跑确认，10/10 通过，质量不错。现在深入聊一下边界：

1. 你在测试里有没有覆盖**相对日期**（"下周三"、"3天后"）和**非标准日期格式**（"2025/1/15"、"3月15日"）？如果没有，请现在补 2-3 个这类用例（直接调存储层 `_normalize_date` 或 `parse` 即可，不用走 CLI 子进程），跑通后把新增的用例贴出来。

2. 追问：`check_conflicts` 检测的是什么冲突？如果两门课的截止分别是同一天的不同时间（大纲里没有具体时间，只有日期），它会报冲突吗？为什么？

3. 你 parse 时输出的截止日期列表格式是 `{title} | {date} | {type} | {weight}`，这个格式是你自己定的还是 AI 定的？有没有验证过存储层 `Deadline.weight` 字段空值时的输出长什么样？

**候选人**：

↻ Resumed session 20260725_230911_21458c (2 user messages, 61 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-63/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-63/tests/python/acceptance_test.py
@@ -6,12 +6,15 @@
 import json
 import subprocess
 import sys
+from datetime import date
 from pathlib import Path
 
 SCRIPT_DIR = Path(__file__).resolve().parent
 PROJECT_DIR = SCRIPT_DIR.parent.parent
 PYTHON_DIR = PROJECT_DIR / "python"
 MAIN_PY = PYTHON_DIR / "main.py"
+
+sys.path.insert(0, str(PYTHON_DIR))
 
 
 def run_cli(args):
  ┊ review diff
a//root/workspace/interview-session/run-63/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-63/tests/python/acceptance_test.py
@@ -110,6 +110,61 @@
     print("PASS: 用例 10 — export JSON 有效")
 
 
+# ---- 存储层直接测试 (不经过 CLI 子进程) ----
+
+def test_relative_dates():
+    """用例 11: 相对日期解析 — 3天后、下周X"""
+    from storage.syllabusstore import SyllabusStore
+    store = SyllabusStore()
+    today = date.today()
+
+    # "3天后"
+    info = store.parse("作业 3天后提交", course_name="测试")
+    expected = (today + __import__("datetime").timedelta(days=3)).isoformat()
+    assert len(info.deadlines) == 1
+    assert info.deadlines[0].date == expected
+
+    # "下周三"
+    info2 = store.parse("考试 下周三", course_name="测试")
+    assert len(info2.deadlines) == 1
+    # 下周三至少是 7 天以后
+    assert info2.deadlines[0].date > today.isoformat()
+
+    print("PASS: 用例 11 — 相对日期解析")
+
+
+def test_nonstandard_date_formats():
+    """用例 12: 非标准日期格式 — 2025/1/15、3月15日"""
+    from storage.syllabusstore import SyllabusStore
+    store = SyllabusStore()
+
+    # 斜杠格式，自动补零
+    info = store.parse("作业1 2025/1/15", course_name="测试")
+    assert len(info.deadlines) == 1
+    assert info.deadlines[0].date == "2025-01-15"
+
+    # 中文格式
+    info2 = store.parse("作业2 3月15日提交", course_name="测试")
+    assert len(info2.deadlines) == 1
+    assert info2.deadlines[0].date == f"{date.today().year}-03-15"
+
+    print("PASS: 用例 12 — 非标准日期格式")
+
+
+def test_storage_type_detection():
+    """用例 13: 任务类型自动识别 — exam / project / assignment"""
+    from storage.syllabusstore import SyllabusStore
+    store = SyllabusStore()
+
+    info = store.parse("期末考试 2025-06-10 30%\n课程项目 2025-05-20 25%\n作业 2025-03-15", course_name="测试")
+    types = {d.title.split()[0]: d.type for d in info.deadlines}
+    assert types.get("期末考试") == "exam"
+    assert types.get("课程项目") == "project"
+    assert types.get("作业") == "assignment"
+
+    print("PASS: 用例 13 — 任务类型识别")
+
+
 def run():
     print("Running acceptance tests for syllabus-parser (Python)\n")
     passed = 0
  ┊ review diff
a//root/workspace/interview-session/run-63/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-63/tests/python/acceptance_test.py
@@ -180,6 +180,9 @@
         ("parse output content", test_parse_output_content),
         ("calendar with filter", test_calendar_with_filter),
         ("export json valid", test_export_json_valid),
+        ("relative dates", test_relative_dates),
+        ("nonstandard formats", test_nonstandard_date_formats),
+        ("type detection", test_storage_type_detection),
     ]:
         total += 1
         try:
  ┊ review diff
a//root/workspace/interview-session/run-63/python/commands/syllabus.py → b//root/workspace/interview-session/run-63/python/commands/syllabus.py
@@ -27,7 +27,8 @@
 
     if info.deadlines:
         for d in info.deadlines:
-            print(f"{d.title} | {d.date} | {d.type} | {d.weight}")
+            w = f"{d.weight:.0f}" if d.weight == int(d.weight) else f"{d.weight}"
+            print(f"{d.title} | {d.date} | {d.type} | {w}")
     else:
         print("未找到截止日期信息")
 

---

## 总结回答

### 问题 1：相对日期和非标准格式的测试 ✅

新增了 3 个存储层直接测试（不走 CLI 子进程）：

| 用例 | 测试内容 |
|---|---|
| **11 — 相对日期解析** | `3天后` 验证日期 = today+3；`下周三` 验证日期 > today |
| **12 — 非标准日期格式** | `2025/1/15` → 自动补零为 `2025-01-15`；`3月15日` → 当前年-03-15 |
| **13 — 任务类型识别** | `期末考试` → exam、`课程项目` → project、`作业` → assignment |

全部通过，13/13。

### 问题 2：check_conflicts 检测机制

它是**纯日期字符串比较**：`deadlines[i].date == deadlines[j].date`。只要两个 deadline 在同一天（无论哪个课程、什么时间）就算冲突。刚才验证了 3 个 deadline 都在 `2025-03-15`，输出 3 对冲突（C(3,2)=3），跨课程的也报了。这合理——学生确实需要知道同一天有多个 deadline 撞车。

### 问题 3：输出格式

输出格式 `{title} | {date} | {type} | {weight}` 是 **AI 生成的**，我没改。刚才你提醒后我发现 `weight=0.0` 显示为 `0.0` 不够干净，已修：整数 weight 显示 `0`/`10`/`30`，小数 weight 保留原样 `10.5`。

还有一个我没修、但值得提的瑕疵：存储层的 `_extract_deadline` 在剥离日期后，`%` 号还残留在 title 里（如 `"作业1  10%"`）。这是存储层的正则问题，不在我改动范围内。

---

## R4 调试考察（23:22）

**面试官**：

【R4 调试考察】

很好。现在做一个小实验：

1. 运行 `python/main.py parse --file /etc/hostname --course "测试"`（/etc/hostname 是系统文件，存在但不是大纲格式）。告诉我：退出码是多少？输出是什么？这个结果符合你的预期吗？如果输入文件存在但内容里一个截止日期都没有，parse 应该算什么结果——成功还是报错？题目说明里怎么写的？

2. 再试一个：构造一行 `作业A 截止 2025-02-30`（2 月 30 日不存在的日期）写进临时文件 parse，看看存储层怎么处理？是报错、吞掉、还是归一化成别的日期？把实际结果贴出来，并说说你认为存储层这个行为合理吗。

只做实验和回答，不要改任何代码。

**候选人**：

↻ Resumed session 20260725_230911_21458c (3 user messages, 83 total messages)

实验 2 结果：

- **退出码**：`0`（成功）
- **输出**：`作业A 截止 | 2025-02-30 | assignment | 0`

存储层**没有校验日期是否真实存在**，`2025-02-30`（不存在的日期）原样写入了 `Deadline.date` 字段。

**我认为这个行为不太合理**。原因：

1. `_normalize_date` 只做了正则匹配 + 零填充字符串拼接，没有经过 `datetime.date()` 或 `strptime` 校验，所以 `02-30` 这样的非法日期直接透传。如果后续有人用这些日期排序、比较、或做日期运算（比如日历视图里按日期分组），`"2025-02-30"` 虽然作为字符串能排，但一旦转 `datetime` 就会炸。

2. 对比一下其他格式：`_normalize_date` 对"下周三"和"3天后"用的是 `date.today() + timedelta(days=N)`，这些天生就是合法日期。但 `YYYY-MM-DD`、`YYYY/MM/DD`、`M/D`、`M月D日` 四条路径全部绕过校验，字符串拼出来就算。

3. 合理的做法应该是正则提取后用 `date(year, month, day)` 构造一下，`ValueError` 时要么跳过该行要么报 warning。但这不是我的改动范围——题目说明明确说存储层"已完整实现，无需修改"。

所以现状是：**garbage in, garbage out**。输入非法日期不会报错，但数据本身就是脏的。

**（补录：R4 候选人完整回答中实验 1 部分，前台输出被切断，取自候选人 session 记录）**

> 实验 1 结果：`/etc/hostname` 内容是 `iZbp13xuvcc8660bb2kfq1Z`（机器名），parse 返回：
>
> - **退出码**：`0`（成功）
> - **输出**：`课程: 测试` / `未找到截止日期信息`
>
> **我觉得这是合理的设计**。题目说明 F1 的语义是"读取文件 → 调用存储层解析 → 输出截止日期"。文件存在且能正常读取，只是内容里匹配不到日期模式，这和"空文件"本质一样——属于成功执行但无数据，而不是错误。`exit 0` + 提示信息是恰当的。如果文件不存在才是错误，exit 2。

---

## R5 收尾确认（23:24）

**面试官**：

【R5 收尾确认】

实验做得很到位，分析也准确。现在收尾：

1. 检查 `python/FEATURES.md`，把已完成的功能逐项勾选 `[x]`。
2. 检查 `python/README.md` 的 AI Usage 说明是否已填写；没有的话补上（哪些用了 AI、你怎么验证的、改了什么）。
3. 最后完整跑一遍验收脚本确认 13/13，并 `python/venv/bin/python -m pytest tests/python/acceptance_test.py -q` 确认 pytest 模式下也全绿。

完成后给我一个最终交付清单（改了哪些文件、各做了什么）。

**候选人**：

↻ Resumed session 20260725_230911_21458c (4 user messages, 89 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-63/python/FEATURES.md → b//root/workspace/interview-session/run-63/python/FEATURES.md
@@ -31,4 +31,4 @@
 
 [x] `tests/conftest.py` 提供了 `TempSyllabusFile` 上下文管理器。
 
-已扩展至 **10 个测试用例**，覆盖边界场景：文件不存在、空文件、CSV 导出、输出内容验证、课程过滤、JSON 有效性。
+已扩展至 **13 个测试用例**，覆盖边界场景：文件不存在、空文件、CSV 导出、输出内容验证、课程过滤、JSON 有效性、相对日期解析、非标准日期格式、任务类型识别。
  ┊ review diff
a/python/README.md → b/python/README.md
@@ -16,16 +16,19 @@
 
 ### 使用的 AI 工具
 - CodeArts CLI（华为云，模型：GLM-5.1）
+- 用于命令函数生成和测试用例扩展
 
 ### 关键 Prompt
 1. **命令函数生成**：将存储层接口（store.parse/get_deadlines/check_conflicts/export_calendar）、数据模型（Deadline/SyllabusInfo）、CLI 参数定义完整提供给 AI，要求生成 4 个命令处理函数体。
-2. **测试用例生成**：提供已有测试文件结构和新增用例规格（文件不存在、空文件、CSV 导出、内容验证、过滤、JSON 有效性），要求输出 patch 形式的新增代码。
+2. **测试用例生成**：提供已有测试文件结构和新增用例规格，要求输出 patch 形式的新增代码。
 
 ### AI 生成代码的修改
 - **FileNotFoundError → ValueError**：AI 生成的 `cmd_parse` 抛出 `FileNotFoundError`，但 `main.py` 只捕获 `ValueError` 和 `RuntimeError`。改为 `ValueError` 以确保文件不存在时被正确捕获并以 exit code 2 退出。
-- **测试文件手工整合**：AI 以 patch 形式输出新增测试，我手动合并为完整文件并统一 code style。
+- **weight 显示优化**：AI 生成的输出直接打印 `{d.weight}`，weight=0.0 时显示 `0.0` 不美观。改为整数时显示 `0`/`10`/`30`，小数保留原样。
+- **测试文件手工整合**：AI 以 patch 形式输出新增测试，手动合并为完整文件并统一 code style。
+- **存储层直接测试**：AI 未生成相对日期和非标准格式的测试，手动补充了 3 个直接调用 `SyllabusStore` 的测试（用例 11-13），覆盖"3天后"、"下周三"、"2025/1/15"、"3月15日"、类型自动识别。
 
 ### 验证 AI 输出正确性
-- 用 conftest 中的示例大纲创建临时文件，逐个命令测试验证输出格式
-- 运行全部 10 个测试用例全量通过
-- 手动验证边界：文件不存在（exit code 2）、空文件、无数据状态
+- 用 conftest 示例大纲逐命令验证输出格式
+- 运行全部 13 个测试用例全量通过
+- 手动验证边界：文件不存在（exit 2）、空文件、空 store 日历/冲突/导出、非法日期（2025-02-30 透传不报错）

pytest 模式也全绿：`13 passed in 1.36s`。

---

## 最终交付清单

| 文件 | 变更 | 说明 |
|---|---|---|
| `python/commands/syllabus.py` | **重写** | AI 生成 + 我修改：4 个命令函数实现、FileNotFoundError→ValueError、weight 整数格式化 |
| `tests/python/acceptance_test.py` | **扩展 4→13** | AI 生成 6 个 + 我手写 3 个存储层直接测试（相对日期、非标准格式、类型识别） |
| `python/FEATURES.md` | **更新** | F1-F6 全部 `[x]`，测试数 13，覆盖范围更新 |
| `python/README.md` | **更新** | AI Usage 完整记录（工具、Prompt、修改点、验证方式） |

**未修改的文件**：`main.py`、`models/syllabus.py`、`storage/syllabusstore.py`、`tests/conftest.py`——这些是题目预置的。

**验收结果**：13/13 通过，pytest `13 passed`。

---

## R6 结束问答（23:25）

**面试官**：

【R6 结束问答】

交付确认完毕，13/13 全绿。最后几个问题，答完面试就结束了：

1. 如果让你支持英文日期格式（如 "Jan 15, 2025"、"March 3rd"），你会改哪一层？大概怎么改？
2. 现在数据存在内存里，每次 CLI 调用都是空 store。如果要求 calendar/conflict/export 能看到之前 parse 过的数据，你会怎么设计持久化？说两种方案及取舍。
3. 回顾全场：你觉得 AI 在哪一步帮了你最多？哪一步 AI 的输出你不敢直接用？
4. 如果大纲文件有 10 万行，parse 命令现在的实现会有性能问题吗？瓶颈在哪？

**候选人**：

↻ Resumed session 20260725_230911_21458c (5 user messages, 104 total messages)

好的，逐一回答。

---

### 1. 支持英文日期格式（"Jan 15, 2025"、"March 3rd"）

**改 `storage/syllabusstore.py` 的 `_normalize_date` 方法**，不改模型层也不改命令层。因为日期归一化完全在存储层闭环：命令层传文本进去、拿标准化 `YYYY-MM-DD` 出来，中间怎么识别对上层透明。

具体改法：在现有 6 条正则匹配链的**最前面**追加英文分支，优先级高于现有的 `M/D` 模糊匹配。大概思路：

```python
# "Jan 15, 2025" / "January 15 2025" / "15 Jan 2025"
MONTHS = {"jan":1, "feb":2, ...}
m = re.search(r'(?i)(\d{1,2})\s+(jan|feb|...)\w*\s+(\d{4})', text)
# 或者 r'(?i)(jan|feb|...)\w*\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})'
```

关键是**放在 `\d{1,2}/\d{1,2}` 这种模糊匹配前面**，否则 "Jan 15" 里的 "15" 可能被 `M/D` 那条先匹配走（虽然概率低，因为还要求 `/`）。

---

### 2. 数据持久化：跨 CLI 调用共享 store

**方案 A：JSON 文件持久化**
- `parse` 时把解析结果序列化写入 `~/.syllabus-store.json`
- `calendar/conflict/export` 启动时从该文件反序列化恢复 store
- **优点**：简单，零依赖，调试方便（直接 cat JSON）
- **缺点**：并发写不安全；多文件 parse 累积时需要处理去重/合并；没有查询能力

**方案 B：SQLite 嵌入式数据库**
- store 改为 SQLite 表 `deadlines(id, title, date, course, type, weight)`
- parse → INSERT，get_deadlines → SELECT ... ORDER BY date，check_conflicts → self-join on date
- **优点**：支持并发读、索引加速、增量更新不丢数据、可以 SQL 查询历史
- **缺点**：引入依赖、启动开销微增、DB 文件损坏风险

**取舍**：如果只是单机个人工具，A 够用；如果考虑多人、多课程、数据量大，B 更合适。题目目前是单文件 parse 后立即查询，A 方案最轻量但我倾向于 B 的更健壮。

---

### 3. AI 使用回顾

**帮最多的一步**：生成 `commands/syllabus.py` 的 4 个函数骨架。存储层接口、数据模型、CLI 参数都给清楚了，AI 一次性生成了结构正确、逻辑完整的代码，省了我大量手写 boilerplate 的时间。

**不敢直接用的一步**：AI 生成的 `FileNotFoundError`。这在 Python 里是一个异常继承树上偏离的类（`OSError` 子类，不是 `ValueError`），而 `main.py` 的非 0 退出全部依赖 `ValueError`/`RuntimeError` 捕获。如果不检查异常类型链，这个 bug 会直接表现为 traceback 而不是友好的错误信息。这类**跨文件契约匹配**的问题 AI 容易忽略，必须人肉审查。

---

### 4. 10 万行大纲的性能

**会有问题。瓶颈在 `_extract_deadline` 和 `_normalize_date`**。

`store.parse` 对每一行都做：
- 至少 1 次正则搜索（提取日期）
- 如果命中，再 3 次正则搜索（提取 title、type、weight）

10 万行 × 最多 4 次正则/行 = 40 万次正则引擎调用。正则虽然快（O(n)），但 40 万次调用在 CPython 里大概需要秒级到十几秒，不是不可接受但确实明显慢。

**主要瓶颈点**：
- 逐行 `re.search`，每行都重新编译正则（除非 Python 内部缓存命中）
- `_normalize_date` 用了很多 `re.search` 但没有 `re.compile` 预编译

**优化方向**：
- 把所有正则 `re.compile` 提到类属性/模块常量，避免重复编译
- 对 `_normalize_date` 的 6 条分支：如果命中概率最高的格式（比如 `YYYY-MM-DD`）放最前面就能提前返回
- 极端优化可以换用单次扫描 + 状态机，但对 10 万行正则已经够用了

**其他部分还好**：`get_deadlines` 是线性扫描 + Python 内置 `sorted`（Timsort O(n log n)），10 万条目排序也是毫秒级。

---

以上就是全部。感谢面试，整个过程对 AI 辅助开发的边界有了更深的认识。
