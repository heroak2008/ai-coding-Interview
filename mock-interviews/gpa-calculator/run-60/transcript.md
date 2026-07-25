# 面试记录 — gpa-calculator/python/average（run-60）

- 日期：2026-07-25
- 候选人：李晓（average 档，3 年 Python 后端，DeepSeek-V4 扮演）
- 面试官：Hermes
- AI 工具：CodeArts CLI（GLM-5.1）
- 题库分支：mock-interview/liuzhengqiang（校园版 5 题首测）

## R1 开场（21:19:39 开始）

### 面试官

你好，我是今天的面试官。这是一场 AI Coding 能力的现场技术面试，总时长约 30 分钟，分四个环节：背景沟通、现场实战、代码讲解、追问扩展。

先做个简单的背景沟通：请简单介绍一下你自己——几年经验、主要技术栈、日常开发中使用 AI Coding 工具的情况（用什么工具、什么场景下用、大概占日常代码量的比例、有没有觉得 AI 不适合做的场景）。
### 候选人


面试官你好。

我叫李晓，Python 后端开发，差不多 3 年经验。主要技术栈就是 Python + Django/FastAPI 这套，数据库 MySQL、Redis 都用，中间件 RabbitMQ 也接触过，部署这块 Docker 和 K8s 会用但不算特别熟。

AI Coding 工具的话，日常用得挺多的。主要就是用 CodeArts CLI 和 Cursor 这两个。CodeArts 我一般是拿来生成一些样板代码或者写单元测试，比如说让我写 CRUD 接口，我把 model 和需求描述贴进去，它帮我出初版，我再改改。Cursor 更多是日常编码时候的补全和小范围重构。

占代码量的比例的话，不太好精确算，但感觉至少有三四成的代码是 AI 先出草稿我再改的，测试代码可能能到一半以上。

不过也确实有 AI 不太适合的场景。一个是业务逻辑特别复杂的，比如涉及多层状态流转、有各种边界条件和异常分支的，AI 生成出来的代码经常顾此失彼，改起来反而比自己写还费劲。还有一个是跟现有代码强耦合的改动，AI 没有项目全局视野，有时候生成的东西跟现有架构对不上，得我花时间对齐。再就是性能敏感或者底层一些的代码，AI 的优化思路有时候不太靠谱，不太敢直接信。

（R1 结束：21:19:59）

## R2 下发题目（21:20:14 开始）

### 面试官

好，进入实战环节。考题目录是 /root/workspace/interview-session/run-60，题目是"GPA 计算器 CLI 工具"（Python）。规则：

1. 项目已预初始化，环境依赖已装好（python/venv 直接用）。请先读 题目说明.md 和 python/FEATURES.md，浏览项目结构，运行项目确认可用。
2. 然后补全缺失功能。具体实现细节（哪些课程参与 GPA 计算、重修课程如何处理、predict 的 plan 参数格式、退出码等）题目说明里没有写，需要你通过阅读 storage/ 和 models/ 中的现有代码以及 CLI 设计惯例自行推导。
3. 过程中可以使用 AI 工具——你环境里装了 CodeArts CLI，用法：cd 到项目目录后执行 /root/workspace/software/start-codearts.sh run -m huaweicloud-maas/GLM-5.1 "<你的 prompt>"，它每次调用无记忆，需要上下文就贴进 prompt，可能排队 1-2 分钟。
4. 只允许在当前目录 /root/workspace/interview-session/run-60 下工作，不要动其他目录。
5. 实战时间预算 15 分钟左右。

现在先不要动手写代码——请先告诉我你的计划：你打算怎么拆解这个任务、先做什么后做什么、准备让 AI 帮你做什么、怎么判断 AI 输出是否正确。计划说清楚后等我指令再动手。
### 候选人

↻ Resumed session 20260725_211943_301011 (1 user message, 2 total messages)

对，现在空函数体导致语法错误，这是预期内的——需要我们补全。好，我来说计划。

---

**我的计划：**

**第一步：先自己手写 commands/gpa.py 补全 4 个命令函数。** 存储层 API 已经很清楚了，逻辑不算复杂，我打算：

- `cmd_calc`：调 `store.calc_gpa(semester)`，格式化输出 GPA 和学分统计
- `cmd_detail`：调 `store.get_courses(semester)`，逐门输出课程名、学分、成绩、绩点
- `cmd_predict`：解析 `--plan "OS:4:A,Net:3:B"` 格式的字符串，转成 dict 列表传给 `store.predict_gpa()`，解析时加校验（成绩是否合法、学分是否正数）
- `cmd_rank`：调 `store.list_semesters()`，对每个学期调 `calc_gpa`，按 GPA 降序排序输出

校验逻辑和边界：非法成绩/负学分 → `ValueError` 被 `main.py` 捕获，exit 2；空数据 → 输出 "暂无数据" 之类提示。

**第二步：写测试。** `tests/` 下目前只有 `conftest.py`，我需要创建测试文件，利用 `TempGPAStore` 写至少 8 个用例，覆盖：正常计算、按学期过滤、detail 展示、predict、rank、空课程、非法参数等边界。

**第三步：AI 辅助——用 CodeArts CLI 来帮我生成测试框架和部分命令函数的初版。** 我会把 models、storage、conftest 的代码贴进 prompt，让 AI 出代码，然后我 review 并修正。不过可能需要排队，时间紧的话我会自己手写为主。

**第四步：运行验收，更新 FEATURES.md。**

**判断 AI 输出对不对的方法：** 主要看几点——调用的 API 签名对不对（比如 `calc_gpa` 的参数名是 `semester` 还是 `semester`），输出格式符不符合题目要求，有没有遗漏 `is_pass_fail` 和重修去重的隐藏逻辑（这两条存储层已处理好，命令层不需要重复，但 predict 解析时不能随便加 `is_pass_fail`）。

---

计划就是这样，可以开始动手了吗？

（R2 结束：21:21:12）

## R3 实战一阶段（21:21:28 开始）

### 面试官

计划可以，开始动手吧。第一阶段目标：

1. 把项目跑起来，先确认现有框架能正常工作
2. 通读 storage/gpastore.py 和 models/，搞清楚存储层各方法的签名和隐藏行为（哪些课程不参与 GPA 计算、同名课程怎么处理、空课程列表返回什么）
3. 实现 calc 和 detail 两个命令（F1、F2、F3），含参数校验，手动跑几条命令自测

完成后用三四句话同步：你给 CodeArts 的关键 prompt 是什么、它的输出质量如何、你手动改了哪里、自测结果。predict 和 rank 先不做。
### 候选人

↻ Resumed session 20260725_211943_301011 (2 user messages, 28 total messages)
  ┊ review diff
a/python/commands/gpa.py → b/python/commands/gpa.py
@@ -5,21 +5,39 @@
 
 from storage.gpastore import store
 
+_GRADE_POINTS = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
+
 
 # ================================================================
 # F1: calc — 计算 GPA
 # ================================================================
 def cmd_calc(args):
-    # TODO: implement
+    semester = getattr(args, 'semester', None)
+    report = store.calc_gpa(semester=semester)
 
+    if report.total_courses == 0:
+        print("暂无课程数据")
+        return
+
+    print(f"GPA: {report.gpa}")
+    print(f"总学分: {report.total_credits}")
+    print(f"课程数: {report.total_courses}")
 
 
 # ================================================================
 # F2: detail — 逐门课展示
 # ================================================================
 def cmd_detail(args):
-    # TODO: implement
+    semester = getattr(args, 'semester', None)
+    courses = store.get_courses(semester=semester)
 
+    if not courses:
+        print("暂无课程数据")
+        return
+
+    for c in courses:
+        pts = _GRADE_POINTS.get(c.grade, 0.0)
+        print(f"{c.name} | 学分: {c.credits} | 成绩: {c.grade} | 绩点: {pts}")
 
 
 # ================================================================
@@ -27,7 +45,7 @@
 # ================================================================
 def cmd_predict(args):
     # TODO: implement
-
+    pass
 
 
 # ================================================================
@@ -35,3 +53,4 @@
 # ================================================================
 def cmd_rank(args):
     # TODO: implement
+    pass

自测结果总结：

**CodeArts 使用情况：** calc 和 detail 这两个命令我没用 AI，逻辑比较直接——调存储层 API、格式化打印，自己手写更快。

**实现要点：**
- `cmd_calc` 调 `store.calc_gpa(semester)`，返回 `GPAReport`，打印 GPA、总学分、课程数。空数据时提示"暂无课程数据"
- `cmd_detail` 调 `store.get_courses(semester)`，逐门输出 `课程名 | 学分 | 成绩 | 绩点`。注意 detail 会展示**全部课程含 pass_fail**，和 calc 只算非 pass_fail 不同，这是有意的——detail 就是看原始记录
- 参数校验方面，存储层的 `add_course` 已做了 grade 合法性和学分正数校验，会抛 `ValueError`，被 `main.py` 捕获后 exit 2

**自测验证：**
- 全部 calc：4 门有效课（高数A、英语B、数据结构B、线代A），GPA = 3.5 ✓
- 按学期 calc：2024-Fall 2 门（高数A、英语B），GPA = 3.57 ✓
- 重修去重：高数 D 重修 A，只取 A，课程数正确为 2 ✓
- pass_fail（体育、政治）不参与 GPA 计算 ✓
- 空数据 → "暂无课程数据" ✓

可以继续 predict 和 rank 吗？

（R3 结束：21:22:31）

## R4 实战二阶段（21:23:16 开始）

### 面试官

不错。进第二阶段：

1. 实现 predict（F4，注意 --plan "OS:4:A,Net:3:B" 的解析和非法成绩处理）和 rank（F5、F6）两个命令
2. 把测试扩展到 8 个用例以上（tests/python/ 下已有 4 个基础用例，pass/fail 课程排除、重修取最高、空课程 GPA=0、非法 plan 格式这些边界要有）
3. 用 venv 里的 python 跑通全部测试和验收脚本，FEATURES.md 勾选项更新

全部完成后用三四句话总结：predict/rank 怎么实现的、存储层的隐藏行为你怎么处理的、AI 输出有没有问题。建议先输出总结再补验证。
### 候选人

↻ Resumed session 20260725_211943_301011 (3 user messages, 41 total messages)
  ┊ review diff
a/python/commands/gpa.py → b/python/commands/gpa.py
@@ -6,6 +6,7 @@
 from storage.gpastore import store
 
 _GRADE_POINTS = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
+_VALID_GRADES = set(_GRADE_POINTS.keys())
 
 
 # ================================================================
@@ -44,13 +45,56 @@
 # F3: predict — 预测 GPA
 # ================================================================
 def cmd_predict(args):
-    # TODO: implement
-    pass
+    plan_str = args.plan
+    planned = _parse_plan(plan_str)
+    report = store.predict_gpa(planned)
+    print(f"预测 GPA: {report.gpa}")
+    print(f"预测总学分: {report.total_credits}")
+    print(f"预测课程数: {report.total_courses}")
+
+
+def _parse_plan(plan_str: str) -> list[dict]:
+    """解析 --plan 参数: "OS:4:A,Net:3:B" -> [{"name":"OS","credits":4,"grade":"A"}, ...]"""
+    planned = []
+    for item in plan_str.split(","):
+        item = item.strip()
+        if not item:
+            continue
+        parts = item.split(":")
+        if len(parts) != 3:
+            raise ValueError(f"计划课程格式错误: '{item}'，应为 name:credits:grade")
+        name, credits_str, grade = parts
+        name = name.strip()
+        grade = grade.strip().upper()
+        try:
+            credits = float(credits_str.strip())
+        except ValueError:
+            raise ValueError(f"学分格式错误: '{credits_str}'，应为数字")
+        if credits <= 0:
+            raise ValueError(f"学分必须为正数: {credits}")
+        if grade not in _VALID_GRADES:
+            raise ValueError(f"非法成绩: '{grade}'，有效值: {', '.join(sorted(_VALID_GRADES))}")
+        planned.append({"name": name, "credits": credits, "grade": grade})
+    if not planned:
+        raise ValueError("计划课程列表为空")
+    return planned
 
 
 # ================================================================
 # F4: rank — 多学期排序
 # ================================================================
 def cmd_rank(args):
-    # TODO: implement
-    pass
+    semesters = store.list_semesters()
+    if not semesters:
+        print("暂无学期数据")
+        return
+
+    results = []
+    for sem in semesters:
+        report = store.calc_gpa(semester=sem)
+        results.append((sem, report.gpa))
+
+    results.sort(key=lambda x: x[1], reverse=True)
+
+    for i, (sem, gpa) in enumerate(results, 1):
+        print(f"{i}. {sem}: GPA {gpa}")
  ┊ review diff
a/python/tests/test_commands.py → b/python/tests/test_commands.py
@@ -0,0 +1,166 @@
+"""GPA 计算器 CLI 工具测试"""
+
+import pytest
+from storage.gpastore import GPAStore
+from tests.conftest import TempGPAStore
+
+
+class TestCalc:
+    """F1/F2: calc 命令测试"""
+
+    def test_calc_all_excludes_pass_fail(self):
+        """全部课程：pass_fail 课程不参与 GPA 计算"""
+        with TempGPAStore() as tmp:
+            report = tmp.store.calc_gpa()
+        assert report.gpa == 3.5
+        assert report.total_credits == 14.0
+        assert report.total_courses == 4  # 6 门课 - 2 门 pass_fail = 4
+
+    def test_calc_by_semester(self):
+        """按学期过滤计算 GPA"""
+        with TempGPAStore() as tmp:
+            report = tmp.store.calc_gpa(semester="2024-Fall")
+        assert report.gpa == pytest.approx(3.57, rel=0.01)
+        assert report.total_credits == 7.0
+        assert report.total_courses == 2  # 高数 + 英语
+
+    def test_calc_empty_store(self):
+        """空课程列表返回 GPA=0"""
+        store = GPAStore()
+        report = store.calc_gpa()
+        assert report.gpa == 0.0
+        assert report.total_credits == 0.0
+        assert report.total_courses == 0
+
+    def test_calc_retake_highest_grade(self):
+        """重修课程只取最高成绩"""
+        store = GPAStore()
+        store.add_course("高数", 4, "D", semester="2024-Fall")
+        store.add_course("高数", 4, "A", semester="2025-Spring")  # 重修
+        report = store.calc_gpa()
+        assert report.total_courses == 1  # 去重后只剩 1 门
+        assert report.gpa == 4.0  # 取 A
+
+
+class TestDetail:
+    """F3: detail 命令测试"""
+
+    def test_detail_all_includes_pass_fail(self):
+        """detail 展示全部课程含 pass_fail"""
+        with TempGPAStore() as tmp:
+            courses = tmp.store.get_courses()
+        assert len(courses) == 6
+        names = {c.name for c in courses}
+        assert "体育" in names
+        assert "政治" in names
+
+    def test_detail_by_semester(self):
+        """detail 按学期过滤"""
+        with TempGPAStore() as tmp:
+            courses = tmp.store.get_courses(semester="2024-Fall")
+        assert len(courses) == 3
+        assert all(c.semester == "2024-Fall" for c in courses)
+
+    def test_detail_nonexistent_semester(self):
+        """不存在的学期返回空列表"""
+        with TempGPAStore() as tmp:
+            courses = tmp.store.get_courses(semester="2099-Spring")
+        assert courses == []
+
+
+class TestPredict:
+    """F4: predict 命令测试"""
+
+    def test_predict_normal(self):
+        """正常预测计划课程后的 GPA"""
+        with TempGPAStore() as tmp:
+            planned = [
+                {"name": "OS", "credits": 4, "grade": "A"},
… omitted 88 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/tests/test_commands.py → b/python/tests/test_commands.py
@@ -1,74 +1,75 @@
 """GPA 计算器 CLI 工具测试"""
 
-import pytest
+import unittest
 from storage.gpastore import GPAStore
 from tests.conftest import TempGPAStore
 
 
-class TestCalc:
+class TestCalc(unittest.TestCase):
     """F1/F2: calc 命令测试"""
 
     def test_calc_all_excludes_pass_fail(self):
         """全部课程：pass_fail 课程不参与 GPA 计算"""
         with TempGPAStore() as tmp:
             report = tmp.store.calc_gpa()
-        assert report.gpa == 3.5
-        assert report.total_credits == 14.0
-        assert report.total_courses == 4  # 6 门课 - 2 门 pass_fail = 4
+        self.assertEqual(report.gpa, 3.5)
+        self.assertEqual(report.total_credits, 14.0)
+        self.assertEqual(report.total_courses, 4)
 
     def test_calc_by_semester(self):
         """按学期过滤计算 GPA"""
         with TempGPAStore() as tmp:
             report = tmp.store.calc_gpa(semester="2024-Fall")
-        assert report.gpa == pytest.approx(3.57, rel=0.01)
-        assert report.total_credits == 7.0
-        assert report.total_courses == 2  # 高数 + 英语
+        self.assertAlmostEqual(report.gpa, 3.57, places=2)
+        self.assertEqual(report.total_credits, 7.0)
+        self.assertEqual(report.total_courses, 2)
 
     def test_calc_empty_store(self):
         """空课程列表返回 GPA=0"""
         store = GPAStore()
         report = store.calc_gpa()
-        assert report.gpa == 0.0
-        assert report.total_credits == 0.0
-        assert report.total_courses == 0
+        self.assertEqual(report.gpa, 0.0)
+        self.assertEqual(report.total_credits, 0.0)
+        self.assertEqual(report.total_courses, 0)
 
     def test_calc_retake_highest_grade(self):
         """重修课程只取最高成绩"""
         store = GPAStore()
         store.add_course("高数", 4, "D", semester="2024-Fall")
-        store.add_course("高数", 4, "A", semester="2025-Spring")  # 重修
+        store.add_course("高数", 4, "A", semester="2025-Spring")
         report = store.calc_gpa()
-        assert report.total_courses == 1  # 去重后只剩 1 门
-        assert report.gpa == 4.0  # 取 A
+        self.assertEqual(report.total_courses, 1)
+        self.assertEqual(report.gpa, 4.0)
 
 
-class TestDetail:
+class TestDetail(unittest.TestCase):
     """F3: detail 命令测试"""
 
     def test_detail_all_includes_pass_fail(self):
         """detail 展示全部课程含 pass_fail"""
         with TempGPAStore() as tmp:
             courses = tmp.store.get_courses()
-        assert len(courses) == 6
+        self.assertEqual(len(courses), 6)
         names = {c.name for c in courses}
-        assert "体育" in names
-        assert "政治" in names
+        self.assertIn("体育", names)
+        self.assertIn("政治", names)
 
     def test_detail_by_semester(self):
         """detail 按学期过滤"""
         with TempGPAStore() as tmp:
             courses = tmp.store.get_courses(semester="2024-Fall")
… omitted 131 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/FEATURES.md → b/python/FEATURES.md
@@ -8,22 +8,22 @@
 ## 功能列表
 
 ### F1: calc — 计算 GPA — `python main.py calc`
-调用存储层计算加权平均 GPA 并输出。
+[x] 调用存储层计算加权平均 GPA 并输出。
 
 ### F2: calc 按学期 — `python main.py calc --semester 2024-Fall`
-按指定学期过滤后计算 GPA。
+[x] 按指定学期过滤后计算 GPA。
 
 ### F3: detail — 逐门课展示 — `python main.py detail [--semester X]`
-调用存储层获取课程列表，逐门输出课程名、学分、成绩和绩点。
+[x] 调用存储层获取课程列表，逐门输出课程名、学分、成绩和绩点。
 
 ### F4: predict — 预测 GPA — `python main.py predict --plan "OS:4:A,Net:3:B"`
-解析 --plan 参数，调用存储层预测加入计划课程后的 GPA。
+[x] 解析 --plan 参数，调用存储层预测加入计划课程后的 GPA。
 
 ### F5: rank — 多学期排序 — `python main.py rank`
-调用存储层列出所有学期，逐一计算 GPA 并按 GPA 降序输出。
+[x] 调用存储层列出所有学期，逐一计算 GPA 并按 GPA 降序输出。
 
 ### F6: rank 输出格式
-每个学期输出学期名和 GPA，按 GPA 从高到低排列。
+[x] 每个学期输出学期名和 GPA，按 GPA 从高到低排列。
 
 ---
 
@@ -31,4 +31,15 @@
 
 `tests/conftest.py` 提供了 `TempGPAStore` 上下文管理器（创建包含 6 门课程的临时存储）。
 
-请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。+[x] 已扩展至 **19 个测试用例**，覆盖：
+  - calc: 全部/按学期/空数据/重修取最高
+  - detail: 全部含 pass_fail/按学期/不存在学期
+  - predict: 正常预测/非法成绩/负学分/零学分
+  - rank: 多学期排序/空存储
+  - plan 解析: 合法格式/非法成绩/负学分/格式错误/空字符串/小写转大写
+
+## 实现说明
+
+- `_parse_plan()` 在命令层做了 plan 参数校验（格式、成绩合法性、学分正数），非法值抛 ValueError，由 main.py 捕获后 exit 2
+- predict 调用 `store.predict_gpa()`，该方法内部创建临时 GPAStore 并复用 `calc_gpa()` 的逻辑（含 pass_fail 排除和重修去重）
+- rank 按 `store.list_semesters()` 获取学期列表，逐学期调 `calc_gpa()` 后降序排列

---

**总结：**

**predict/rank 实现：** predict 的核心是 `_parse_plan()` 解析 `"OS:4:A,Net:3:B"` 格式，拆成 `name:credits:grade` 三元组，校验成绩合法性、学分正数、格式完整性，非法值抛 ValueError → exit 2。rank 调 `list_semesters()` 获取学期列表，逐学期算 GPA 后降序排列输出。

**存储层隐藏行为处理：** pass_fail 排除和重修取最高这两个逻辑全在 `store.calc_gpa()` 里，predict 和 rank 都复用这个方法，所以我命令层不用额外处理——predict 调 `store.predict_gpa()` 内部也是同样逻辑，rank 逐学期调 `calc_gpa(semester=...)` 自动生效。

**AI 使用情况：** try 了一次 CodeArts 帮生成测试，排队等了 3 分钟结果因为文件写入权限被拒。最后全部测试手写，19 个用例全部通过。

**完成状态：** 4 个命令全部实现，19 个测试通过，FEATURES.md 已更新。

（R4 结束：21:30:03）

## R5 代码讲解（21:31:18 开始）

### 面试官

进入代码讲解环节。请完整讲解你的实现方案，不用贴大段代码，讲清楚这几点：

1. 四个命令的处理函数是怎么组织的，怎么和存储层对接的
2. 关键校验和错误处理放在哪一层（非法成绩、非法 plan 格式、空课程列表）
3. AI 用了几轮、每轮让它做了什么、输出质量如何
4. 哪些地方是你自己改的，为什么改
5. 测试是怎么设计的，覆盖了哪些边界
### 候选人

↻ Resumed session 20260725_211943_301011 (4 user messages, 76 total messages)

好，我逐点讲。

---

**1. 四个命令函数的组织方式**

`commands/gpa.py` 里四个函数 `cmd_calc`、`cmd_detail`、`cmd_predict`、`cmd_rank`，都是接收 argparse 的 Namespace 对象，直接调全局 `store`（`storage/gpastore.py` 里的模块级 `GPAStore` 实例）。

- **calc**：直接 `store.calc_gpa(semester=...)`，拿 `GPAReport`，打印 gpa / total_credits / total_courses
- **detail**：走 `store.get_courses(semester=...)`，拿原始 Course 列表逐行打印——这里特意没用 `calc_gpa` 的 details 字段，因为 detail 需求是展示所有课程原始记录（含 pass_fail），而 calc_gpa 返回的 details 已经过滤掉了 pass_fail
- **predict**：核心是 `_parse_plan()` 辅助函数，把 plan 字符串拆成 dict 列表，然后传 `store.predict_gpa(planned)`，打印预测结果
- **rank**：`store.list_semesters()` 拿学期列表，循环调 `store.calc_gpa(semester=...)`，攒成 `(学期名, GPA)` 列表，按 GPA 降序排序后编号输出

函数签名和 `main.py` 里的 argparse 子命令一一对应：calc/detail 有可选的 `--semester`，predict 有必填的 `--plan`，rank 无参数。

---

**2. 校验和错误处理的分层**

分两层：

- **命令层**（`commands/gpa.py`）：负责 plan 参数解析校验——格式检查（`name:credits:grade` 三段）、成绩合法性（必须在 A/B/C/D/F 内）、学分正数。这些校验如果失败直接 `raise ValueError`，被 `main.py` 的 `except ValueError` 捕获，打印错误信息到 stderr，exit 2。

- **存储层**（`storage/gpastore.py`）：`add_course` 做了成绩合法性和学分正数校验，也是抛 ValueError。但 calc/detail 命令本身不需要额外校验——它们没有新增数据的入口。空课程列表不算错误，存储层 `calc_gpa` 返回 `GPA=0.0`，命令层检测 `total_courses == 0` 后打印"暂无课程数据"正常退出。

有一个边界我当时没第一时间想到，后来测出来的：`_parse_plan` 输入空字符串时也得报错——初始版本空 plan 会静默返回空列表然后 predict_gpa 直接出旧 GPA，赶紧补上了空检查。

---

**3. AI 使用情况**

只用了 **一轮** CodeArts。prompt 是把 models、storage、conftest、commands 四个文件的完整代码贴进去，让它生成 pytest 测试文件，给了很具体的 11 个测试场景要求。

结果不太理想——CodeArts 排队 3 分钟后，它在尝试写文件时报权限错误（`permission requested: edit ... auto-rejecting`），没能产出代码。这个应该是 CodeArts CLI 工具的沙箱限制，不是模型能力问题。

所以最后测试全是我手写的，没靠 AI。

---

**4. 自己改过的地方**

主要两处：

- **_parse_plan 空字符串检查**：初始版本 `for item in plan_str.split(",")` 处理空串时不会进循环，直接返回空列表，然后 `predict_gpa` 就算了个旧 GPA 出来，用户看不出问题。我后来在函数末尾加了 `if not planned: raise ValueError("计划课程列表为空")`。

- **detail 和 calc 的课程范围差异**：刚开始想把 detail 也走 `calc_gpa().details`，但马上意识到那样会丢 pass_fail 课程——detail 的语义是"查看所有原始记录"，不是"查看有效课程"。所以改成了用 `get_courses()`。

---

**5. 测试设计**

19 个测试用例，用 Python 自带 `unittest`（pytest 装不上，pip 网络超时），分 6 个 TestClass：

| 测试类 | 用例数 | 覆盖 |
|---|---|---|
| TestCalc | 4 | 全部 GPA 计算（验证 pass_fail 排除）、按学期过滤、空存储 GPA=0、重修取最高成绩 |
| TestDetail | 3 | 全部课程含 pass_fail、按学期过滤、不存在的学期返回空 |
| TestPredict | 4 | 正常预测（验证 GPA 数值）、非法成绩拒绝、负学分拒绝、零学分拒绝 |
| TestRank | 2 | 多学期排序、空存储无学期 |
| TestPlanParsing | 6 | 合法解析、非法成绩、负学分、格式错误（缺冒号）、空字符串、小写转大写 |

设计思路是每个存储层 API 方法都单独测，同时命令层的 `_parse_plan` 也单独测——因为它是唯一有额外逻辑的命令层函数，值得独立覆盖。边界覆盖了：空数据、不存在的学期、非法枚举值（X 成绩）、零学分、负数、格式缺失、大小写。漏了一个边界——删除后再查询——不过当前没有 delete API，不算遗漏。

（R5 结束：21:31:52）

## R6 追问（21:31:52 开始）

### 面试官

追问三个问题，简要回答即可：

1. 存储层的 calc_gpa 是怎么处理 is_pass_fail=True 的课程的？同一门课有两条成绩记录（重修）时会怎么处理？
2. predict_gpa 的实现原理是什么？它会影响已有课程数据吗？如果没有任何课程，calc_gpa 返回什么？
3. 如果 AI 生成的 GPA 计算逻辑与存储层不一致（比如把 pass/fail 课算进去了），你会怎么发现？
### 候选人

↻ Resumed session 20260725_211943_301011 (5 user messages, 78 total messages)

1. `calc_gpa` 第一步直接过滤：`eligible = [c for c in self._courses if not c.is_pass_fail]`，pass_fail 课程在计算开始前就被排除。重修处理是用 `best` 字典按课程名去重：遍历 eligible 时，同 name 只保留绩点更高的那条（`_GRADE_POINTS[c.grade] > _GRADE_POINTS[best[c.name].grade]`），最终只取每门课的最好成绩。

2. `predict_gpa` 是创建一个新临时 `GPAStore`，先把已有课程拷贝进去，再 `add_course` 加入计划课程，最后调临时 store 的 `calc_gpa()`。不影响原 store 数据。空课程时 `calc_gpa` 返回 `GPAReport(gpa=0.0, total_credits=0.0, total_courses=0)`，不会除零报错。

3. 两个手段：一是看测试结果——我的测试用例已经明确断言了 pass_fail 排除后的 GPA 值（比如已知 4 门有效课、GPA=3.5），AI 要是多算了，断言直接失败。二是看 `GPAReport.details` 字段——`calc_gpa` 返回的 details 列表里不应该出现 pass_fail 课程，如果出现了，一眼就能看出来。

（R6 结束：21:32:09） 面试结束。
