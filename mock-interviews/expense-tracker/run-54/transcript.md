# 面试记录 — expense-tracker/python/average（run-54）

题目：记账分析器（fanfan 新题，L1→L2→L3 逐级闯关，基线完整可运行）
候选人档位：average（3 年经验中等水平人设）
面试日期：2026-07-25

## R1 开场（15:43:49 开始）
### 面试官
你好，我是今天的面试官。这场 AI Coding 能力面试大约 30 分钟：先简单聊聊背景，然后现场实战一道题，最后讲解和追问。先简单介绍一下你自己，以及你平时用 AI Coding 工具的情况吧。

### 候选人


session_id: 20260725_154353_56183f
好的，面试官你好。

我叫李晓，做了 3 年 Python 后端开发。主要用 Django 和 FastAPI 做 web 服务，数据库方面 PostgreSQL 和 Redis 用得比较多，也写过一些数据处理和定时任务的模块。目前在团队里属于能独立负责一个模块的水平，不算特别资深的那批。

AI Coding 工具的话，我最近半年用得挺多的。日常开发主要用 CodeArts CLI 这个工具，搭配 GLM 或者 DeepSeek 的模型。一般的工作流是：自己在编辑器里把项目结构、数据模型搭好，然后用 AI 来生成一些重复性的 CRUD 代码、写单元测试、或者帮我改 bug。感觉效率确实提升不少，尤其是写测试和做一些格式化的模板代码。

不过也不是每次都好用，有时候 AI 生成的代码跟现有代码风格对不上，或者漏掉一些边界情况，还是得自己过一遍再合。大概就是这个情况吧。

（R1 结束：15:45:20）

## R2 下发题目（15:45:20 开始）
### 面试官
好的。下面进入实战环节。题目就在你当前目录下：这是一个完整可运行的记账分析器 CLI（Python/argparse），题目说明.md 有任务要求，python/ 是项目基线代码，sample-data/expenses.csv 是示例数据，change-requests/ 下有 L1/L2/L3 三级需求变更单。

规则说明：
1. 先确认基线可运行，然后按 L1 → L2 → L3 顺序逐级完成变更，不要跳级；每一级必须不破坏已有功能（回归）
2. 你可以使用 CodeArts CLI 作为 AI Coding 工具；如果它排队太久就手写，别干等
3. 过程中我会问你给了 AI 什么 prompt、如何判断输出正确性
4. 每级至少新增 3 个测试用例（tests/python/ 下扩展）；只允许在当前考题目录下工作
5. 整个实战环节约 20 分钟

先别动手，用三两句话跟我说说你的解题计划和时间分配。

### 候选人

↻ Resumed session 20260725_154353_56183f (1 user message, 2 total messages)

session_id: 20260725_154353_56183f
好的。我的计划是：

**时间分配**：先用 2-3 分钟确认基线能跑通，顺便摸清代码结构；然后 L1/L2/L3 每级大概各 5 分钟，最后留 2 分钟做整体回归检查。

**思路**：每一级先读变更单理解需求，再决定是让 AI 生成还是手写（简单的自己改，复杂的丢给 AI），改完立刻补至少 3 个测试用例，跑一遍确认不破坏已有功能再进入下一级。过程中如果 AI 排队太久不干等，直接手写。

可以开始了吗？

（R2 结束：15:47:12）

## R3 实战一阶段 L1（15:47:12 开始）
### 面试官
可以，开始吧。第一阶段：确认基线可运行 + 完成 L1（--group-by 分组统计）+ 至少 3 个新测试用例，跑通后停下来跟我同步：你给了 AI 什么 prompt（或者为什么手写）、输出你改了哪些地方。

### 候选人

↻ Resumed session 20260725_154353_56183f (2 user messages, 4 total messages)
  ┊ review diff
a//root/workspace/interview-session/run-54/python/services/analyzer.py → b//root/workspace/interview-session/run-54/python/services/analyzer.py
@@ -6,10 +6,10 @@
 from models.expense import Expense, Summary, DateRange
 
 
-def analyze(expenses: list[Expense]) -> dict:
-    """分析消费记录，返回统计摘要和明细。"""
+def analyze(expenses: list[Expense], group_by: str | None = None) -> dict:
+    """分析消费记录，返回统计摘要和明细。支持可选分组统计。"""
     if not expenses:
-        return {
+        result = {
             "summary": {
                 "total": 0.0,
                 "count": 0,
@@ -18,6 +18,9 @@
             },
             "expenses": [],
         }
+        if group_by:
+            result["groups"] = []
+        return result
 
     total = sum(e.amount for e in expenses)
     count = len(expenses)
@@ -30,7 +33,7 @@
             "to": sorted_dates[-1],
         }
 
-    return {
+    result = {
         "summary": {
             "total": round(total, 2),
             "count": count,
@@ -48,4 +51,41 @@
             }
             for e in expenses
         ],
-    }+    }
+
+    if group_by:
+        result["groups"] = _group_expenses(expenses, group_by)
+
+    return result
+
+
+def _group_expenses(expenses: list[Expense], group_by: str) -> list[dict]:
+    """按指定维度分组统计消费记录，按 total 降序排列。"""
+    groups: dict[str, list[Expense]] = {}
+
+    for e in expenses:
+        if group_by == "category":
+            key = e.category if e.category else "unknown"
+        elif group_by == "payment":
+            key = e.payment_method if e.payment_method else "unknown"
+        else:
+            key = "unknown"
+
+        if key not in groups:
+            groups[key] = []
+        groups[key].append(e)
+
+    result = []
+    for name, items in groups.items():
+        group_total = round(sum(i.amount for i in items), 2)
+        group_count = len(items)
+        result.append({
+            "name": name,
+            "total": group_total,
+            "count": group_count,
+            "avgAmount": round(group_total / group_count, 2),
+        })
+
+    # 按 total 降序排列
+    result.sort(key=lambda g: g["total"], reverse=True)
+    return result
  ┊ review diff
a//root/workspace/interview-session/run-54/python/main.py → b//root/workspace/interview-session/run-54/python/main.py
@@ -13,8 +13,9 @@
     description="Expense tracker and analyzer",
 )
 
-parser.add_argument("command", choices=["analyze"], help="Command to run")
-parser.add_argument("--input", type=str, required=True, help="Path to CSV expense file")
+parser.add_argument(\"command\", choices=[\"analyze\"], help=\"Command to run\")
+parser.add_argument(\"--input\", type=str, required=True, help=\"Path to CSV expense file\")
+parser.add_argument(\"--group-by\", type=str, choices=[\"category\", \"payment\"], default=None, help=\"Group expenses by category or payment method\")
 
 args = parser.parse_args()
 
  ┊ review diff
a/python/main.py → b/python/main.py
@@ -13,9 +13,9 @@
     description="Expense tracker and analyzer",
 )
 
-parser.add_argument(\"command\", choices=[\"analyze\"], help=\"Command to run\")
-parser.add_argument(\"--input\", type=str, required=True, help=\"Path to CSV expense file\")
-parser.add_argument(\"--group-by\", type=str, choices=[\"category\", \"payment\"], default=None, help=\"Group expenses by category or payment method\")
+parser.add_argument("command", choices=["analyze"], help="Command to run")
+parser.add_argument("--input", type=str, required=True, help="Path to CSV expense file")
+parser.add_argument("--group-by", type=str, choices=["category", "payment"], default=None, help="Group expenses by category or payment method")
 
 args = parser.parse_args()
 
@@ -23,10 +23,10 @@
     if args.command == "analyze":
         loader = CsvLoader(args.input)
         expenses = loader.load()
-        result = analyze(expenses)
+        result = analyze(expenses, group_by=args.group_by)
         print(json.dumps(result, indent=2, ensure_ascii=False))
     else:
         parser.print_help()
 except (FileNotFoundError, ValueError) as e:
     print(f"错误: {e}", file=sys.stderr)
-    sys.exit(1)+    sys.exit(1)
  ┊ review diff
a/tests/python/test_l1.py → b/tests/python/test_l1.py
@@ -0,0 +1,76 @@
+"""L1 分组统计测试用例"""
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+PROJECT_ROOT = Path(__file__).resolve().parents[2]
+MAIN_PY = str(PROJECT_ROOT / "python" / "main.py")
+SAMPLE_CSV = str(PROJECT_ROOT / "sample-data" / "expenses.csv")
+PYTHON = sys.executable
+
+
+def run_cmd(*args):
+    result = subprocess.run(
+        [PYTHON, MAIN_PY, *args],
+        capture_output=True, text=True, timeout=30,
+    )
+    return result.returncode, result.stdout, result.stderr
+
+
+def test_l1_baseline_regression():
+    """用例1: 不使用 --group-by 时输出与基线一致（无 groups 字段）"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV)
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "summary" in result
+    assert "expenses" in result
+    assert "groups" not in result, "不带 --group-by 时不应有 groups 字段"
+
+
+def test_l1_group_by_category():
+    """用例2: --group-by category 按分类分组"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--group-by", "category")
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "groups" in result, "应有 groups 字段"
+    groups = result["groups"]
+    assert len(groups) == 4  # food, transport, shopping, entertainment
+
+    # 每组应包含 name, total, count, avgAmount
+    for g in groups:
+        assert "name" in g
+        assert "total" in g
+        assert "count" in g
+        assert "avgAmount" in g
+
+    # 验证 food 分组数据
+    food = next(g for g in groups if g["name"] == "food")
+    assert food["count"] == 7
+    assert food["total"] == 321.5
+
+
+def test_l1_group_by_payment():
+    """用例3: --group-by payment 按支付方式分组"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--group-by", "payment")
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    groups = result["groups"]
+    assert len(groups) == 4  # cash, credit_card, alipay, wechat
+
+    # 按 total 降序排列
+    totals = [g["total"] for g in groups]
+    assert totals == sorted(totals, reverse=True), "groups 应按 total 降序排列"
+
+
+def test_l1_group_by_empty_has_no_groups():
+    """用例4: 空 CSV 使用 --group-by 不报错"""
+    empty_csv = str(PROJECT_ROOT / "sample-data" / "empty.csv")
+    Path(empty_csv).write_text("id,date,amount,category,description,paymentMethod\n")
+    try:
+        rc, out, err = run_cmd("analyze", "--input", empty_csv, "--group-by", "category")
+        assert rc == 0, f"空文件不应报错: {err}"
+        result = json.loads(out)
+        assert result["groups"] == []
+    finally:
+        Path(empty_csv).unlink(missing_ok=True)
  ┊ review diff
a/tests/python/acceptance_test.py → b/tests/python/acceptance_test.py
@@ -1,10 +1,19 @@
 import subprocess
 import sys
 import json
+from pathlib import Path
 
 
-def run_cmd(cmd):
-    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
+PROJECT_ROOT = Path(__file__).resolve().parents[1]
+MAIN_PY = str(PROJECT_ROOT / "python" / "main.py")
+SAMPLE_CSV = str(PROJECT_ROOT / "sample-data" / "expenses.csv")
+
+
+def run_cmd(*args):
+    result = subprocess.run(
+        [sys.executable, MAIN_PY, *args],
+        capture_output=True, text=True, timeout=30,
+    )
     return result.returncode, result.stdout, result.stderr
 
 
@@ -12,7 +21,7 @@
     print("Running expense-tracker acceptance tests\n")
 
     # 用例 1: 基线 analyze 命令
-    rc, out, err = run_cmd([sys.executable, "expense-tracker/python/main.py", "analyze", "--input", "expense-tracker/sample-data/expenses.csv"])
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV)
     assert rc == 0, f"analyze command failed: {err}"
     result = json.loads(out)
     assert result["summary"]["count"] > 0, "Should have expenses"
@@ -26,10 +35,35 @@
     assert "count" in result["summary"]
     print("PASS: 用例 2 — 输出结构正确")
 
-    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）
+    # 用例 3: L1 --group-by category
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--group-by", "category")
+    assert rc == 0, f"group-by category failed: {err}"
+    result = json.loads(out)
+    assert "groups" in result
+    assert len(result["groups"]) == 4
+    print("PASS: 用例 3 — L1 --group-by category")
 
-    print("\n基础tests全部通过。")
-    print("注意：以上仅为基础用例，请继续补充扩展测试。")
+    # 用例 4: L1 --group-by payment
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--group-by", "payment")
+    assert rc == 0, f"group-by payment failed: {err}"
+    result = json.loads(out)
+    assert len(result["groups"]) == 4
+    print("PASS: 用例 4 — L1 --group-by payment")
+
+    # 用例 5: 不带 --group-by 时不输出 groups
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV)
+    result = json.loads(out)
+    assert "groups" not in result
+    print("PASS: 用例 5 — 基线无 groups 字段")
+
+    # 用例 6: groups 按 total 降序
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--group-by", "category")
+    result = json.loads(out)
+    totals = [g["total"] for g in result["groups"]]
+    assert totals == sorted(totals, reverse=True)
+    print("PASS: 用例 6 — groups 按 total 降序")
+
+    print("\n全部 tests 通过。")
 
 
 if __name__ == "__main__":
@@ -37,4 +71,4 @@
         run()
     except AssertionError as e:
         print(f"\ntests失败。\n{e}")
-        sys.exit(1)+        sys.exit(1)
  ┊ review diff
a//root/workspace/interview-session/run-54/tests/python/acceptance_test.py → b//root/workspace/interview-session/run-54/tests/python/acceptance_test.py
@@ -4,7 +4,7 @@
 from pathlib import Path
 
 
-PROJECT_ROOT = Path(__file__).resolve().parents[1]
+PROJECT_ROOT = Path(__file__).resolve().parents[2]
 MAIN_PY = str(PROJECT_ROOT / "python" / "main.py")
 SAMPLE_CSV = str(PROJECT_ROOT / "sample-data" / "expenses.csv")
 

session_id: 20260725_154353_56183f
（说明：R3 候选人末尾同步消息在终端输出中被切断，以下为会话存档原文补录，15:52:24）

L1 完成了。跟你同步一下：

---

**关于 AI 使用**：这个需求没用到 AI，手写的。因为 L1 需求很明确——按字段分组求和然后排序，没有复杂逻辑，手写比写 prompt 快。如果需求再复杂些（比如多级嵌套分组、或者需要兼顾后续 L2/L3 扩展），我会考虑丢给 AI。

**我改了哪些地方**：

1. `python/services/analyzer.py` — `analyze()` 加了可选参数 `group_by`，新增 `_group_expenses()` 私有函数做分组逻辑。不传 `group_by` 时行为完全不变，回归零影响。分组键为空字符串的归入 "unknown"，结果按 total 降序。

2. `python/main.py` — 新增 `--group-by` 参数，choices 限定 `category|payment`，传给 `analyze()`。

3. `tests/python/test_l1.py` — 新增 4 个 pytest 用例：
   - 基线回归（不带 `--group-by` 无 groups 字段）
   - `--group-by category` 分组 + 数据验证
   - `--group-by payment` 降序排列验证
   - 空 CSV 边界 case

4. `tests/python/acceptance_test.py` — 修复了原有路径 bug（原文件指向不存在的 `expense-tracker/`），并补充了 4 个 L1 用例，共 6 个。

可以继续 L2 吗？

（R3 结束：15:52:24，注意候选人回复末尾追问'可以继续 L2 吗'已收到）

## R4 实战二阶段 L2+L3（15:52:24 开始）
### 面试官
收到，L1 可以。继续第二阶段：依次完成 L2（--budget 预算对比 + --trend 趋势分析）和 L3（--dedup 重复检测 + --overflow 溢出告警，注意 --overflow 必须与 --budget 联动），每级至少 3 个新测试用例，L3 完成后跑整体回归（基线+L1+L2+L3 全部测试），然后跟我同步最终结果：两级分别怎么用的 AI、改了哪些地方、回归有没有抓到问题。

### 候选人

↻ Resumed session 20260725_154353_56183f (3 user messages, 65 total messages)
  ┊ review diff
a/python/services/analyzer.py → b/python/services/analyzer.py
@@ -3,11 +3,20 @@
 提供基线分析功能。已完整实现，无需修改。
 """
 
+import json
+from collections import defaultdict
+from datetime import datetime
+
 from models.expense import Expense, Summary, DateRange
 
 
-def analyze(expenses: list[Expense], group_by: str | None = None) -> dict:
-    """分析消费记录，返回统计摘要和明细。支持可选分组统计。"""
+def analyze(
+    expenses: list[Expense],
+    group_by: str | None = None,
+    budget: dict[str, float] | None = None,
+    trend: str | None = None,
+) -> dict:
+    """分析消费记录，返回统计摘要和明细。支持可选分组/预算/趋势。"""
     if not expenses:
         result = {
             "summary": {
@@ -20,6 +29,10 @@
         }
         if group_by:
             result["groups"] = []
+        if budget is not None:
+            result["budget"] = []
+        if trend:
+            result["trend"] = []
         return result
 
     total = sum(e.amount for e in expenses)
@@ -55,6 +68,10 @@
 
     if group_by:
         result["groups"] = _group_expenses(expenses, group_by)
+    if budget is not None:
+        result["budget"] = _analyze_budget(expenses, budget)
+    if trend:
+        result["trend"] = _analyze_trend(expenses, trend)
 
     return result
 
@@ -86,6 +103,63 @@
             "avgAmount": round(group_total / group_count, 2),
         })
 
-    # 按 total 降序排列
     result.sort(key=lambda g: g["total"], reverse=True)
-    return result+    return result
+
+
+def _analyze_budget(expenses: list[Expense], budget: dict[str, float]) -> list[dict]:
+    """预算对比：按分类统计实际支出并与预算对比。"""
+    # 按分类汇总实际支出
+    category_totals: dict[str, float] = defaultdict(float)
+    for e in expenses:
+        category_totals[e.category] += e.amount
+
+    result = []
+    for category, budget_amount in budget.items():
+        actual = round(category_totals.get(category, 0), 2)
+        over_budget = actual > budget_amount
+        over_amount = round(actual - budget_amount, 2) if over_budget else 0.0
+        result.append({
+            "category": category,
+            "budget": budget_amount,
+            "actual": actual,
+            "overBudget": over_budget,
+            "overAmount": over_amount,
+        })
+
+    return result
+
+
+def _analyze_trend(expenses: list[Expense], trend: str) -> list[dict]:
+    """趋势分析：按月或按周分组统计消费。"""
… omitted 31 diff line(s) across 1 additional file(s)/section(s)
  ┊ review diff
a/python/main.py → b/python/main.py
@@ -16,6 +16,8 @@
 parser.add_argument("command", choices=["analyze"], help="Command to run")
 parser.add_argument("--input", type=str, required=True, help="Path to CSV expense file")
 parser.add_argument("--group-by", type=str, choices=["category", "payment"], default=None, help="Group expenses by category or payment method")
+parser.add_argument("--budget", type=str, default=None, help="Budget JSON string, e.g. '{\"food\":500}'")
+parser.add_argument("--trend", type=str, choices=["monthly", "weekly"], default=None, help="Trend analysis by month or week")
 
 args = parser.parse_args()
 
@@ -23,10 +25,23 @@
     if args.command == "analyze":
         loader = CsvLoader(args.input)
         expenses = loader.load()
-        result = analyze(expenses, group_by=args.group_by)
+
+        budget_dict = None
+        if args.budget:
+            budget_dict = json.loads(args.budget)
+
+        result = analyze(
+            expenses,
+            group_by=args.group_by,
+            budget=budget_dict,
+            trend=args.trend,
+        )
         print(json.dumps(result, indent=2, ensure_ascii=False))
     else:
         parser.print_help()
 except (FileNotFoundError, ValueError) as e:
     print(f"错误: {e}", file=sys.stderr)
     sys.exit(1)
+except json.JSONDecodeError as e:
+    print(f"错误: 无效的 JSON 格式: {e}", file=sys.stderr)
+    sys.exit(1)
  ┊ review diff
a/tests/python/test_l2.py → b/tests/python/test_l2.py
@@ -0,0 +1,75 @@
+"""L2 预算对比与趋势分析测试用例"""
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+PROJECT_ROOT = Path(__file__).resolve().parents[2]
+MAIN_PY = str(PROJECT_ROOT / "python" / "main.py")
+SAMPLE_CSV = str(PROJECT_ROOT / "sample-data" / "expenses.csv")
+PYTHON = sys.executable
+
+
+def run_cmd(*args):
+    result = subprocess.run(
+        [PYTHON, MAIN_PY, *args],
+        capture_output=True, text=True, timeout=30,
+    )
+    return result.returncode, result.stdout, result.stderr
+
+
+def test_l2_budget_not_over():
+    """用例1: --budget 预算未超支"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--budget", '{"food":500}')
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "budget" in result
+    food = result["budget"][0]
+    assert food["category"] == "food"
+    assert food["overBudget"] is False
+    assert food["overAmount"] == 0.0
+
+
+def test_l2_budget_over():
+    """用例2: --budget 预算超支"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--budget", '{"food":200}')
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    food = result["budget"][0]
+    assert food["overBudget"] is True
+    assert food["overAmount"] == 121.5
+
+
+def test_l2_trend_monthly():
+    """用例3: --trend monthly 按月分组"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--trend", "monthly")
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "trend" in result
+    assert len(result["trend"]) == 2  # 2024-01, 2024-02
+    assert result["trend"][0]["period"] == "2024-01"
+    assert result["trend"][1]["period"] == "2024-02"
+
+
+def test_l2_trend_weekly():
+    """用例4: --trend weekly 按周分组"""
+    rc, out, err = run_cmd("analyze", "--input", SAMPLE_CSV, "--trend", "weekly")
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "trend" in result
+    # 2024-01-05 ~ 2024-02-20 跨 8 个 ISO 周
+    assert len(result["trend"]) == 8
+
+
+def test_l2_budget_with_group_by():
+    """用例5: budget + group-by 组合使用"""
+    rc, out, err = run_cmd(
+        "analyze", "--input", SAMPLE_CSV,
+        "--budget", '{"food":500}',
+        "--group-by", "category",
+    )
+    assert rc == 0, f"命令失败: {err}"
+    result = json.loads(out)
+    assert "budget" in result
+    assert "groups" in result
+    assert "trend" not in result
  ┊ review diff
a//root/workspace/interview-session/run-54/python/storage/csv_loader.py → b//root/workspace/interview-session/run-54/python/storage/csv_loader.py
@@ -4,6 +4,7 @@
 """
 
 import csv
+from collections import defaultdict
 from pathlib import Path
 
 from models.expense import Expense
@@ -36,4 +37,27 @@
                     expenses.append(expense)
                 except (ValueError, KeyError):
                     continue
-        return expenses+        return expenses
+
+    def detect_duplicates(self, expenses: list[Expense]) -> list[dict]:
+        """检测重复消费记录：同金额 + 同分类 + 同日。"""
+        groups: dict[tuple[float, str, str], list[Expense]] = defaultdict(list)
+
+        for e in expenses:
+            key = (e.amount, e.category, e.date)
+            groups[key].append(e)
+
+        result = []
+        for (amount, category, date), items in groups.items():
+            if len(items) > 1:
+                result.append({
+                    "amount": amount,
+                    "category": category,
+                    "date": date,
+                    "count": len(items),
+                    "ids": [i.id for i in items],
+                })
+
+        # 按 count 降序排列
+        result.sort(key=lambda g: g["count"], reverse=True)
+        return result
  ┊ review diff
a/python/services/analyzer.py → b/python/services/analyzer.py
@@ -1,6 +1,6 @@
 """消费分析服务
 
-提供基线分析功能。已完整实现，无需修改。
+提供基线分析功能。
 """
 
 import json
@@ -15,8 +15,11 @@
     group_by: str | None = None,
     budget: dict[str, float] | None = None,
     trend: str | None = None,
+    dedup: bool = False,
+    overflow: bool = False,
+    dedup_fn=None,
 ) -> dict:
-    """分析消费记录，返回统计摘要和明细。支持可选分组/预算/趋势。"""
+    """分析消费记录，返回统计摘要和明细。"""
     if not expenses:
         result = {
             "summary": {
@@ -33,6 +36,10 @@
             result["budget"] = []
         if trend:
             result["trend"] = []
+        if dedup:
+            result["duplicates"] = []
+        if overflow:
+            result["overflow"] = []
         return result
 
     total = sum(e.amount for e in expenses)
@@ -72,6 +79,10 @@
         result["budget"] = _analyze_budget(expenses, budget)
     if trend:
         result["trend"] = _analyze_trend(expenses, trend)
+    if dedup and dedup_fn:
+        result["duplicates"] = dedup_fn(expenses)
+    if overflow and budget is not None:
+        result["overflow"] = _analyze_overflow(result.get("budget", []))
 
     return result
 
@@ -109,7 +120,6 @@
 
 def _analyze_budget(expenses: list[Expense], budget: dict[str, float]) -> list[dict]:
     """预算对比：按分类统计实际支出并与预算对比。"""
-    # 按分类汇总实际支出
     category_totals: dict[str, float] = defaultdict(float)
     for e in expenses:
         category_totals[e.category] += e.amount
@@ -145,7 +155,6 @@
         if trend == "monthly":
             period = dt.strftime("%Y-%m")
         elif trend == "weekly":
-            # ISO 周：YYYY-Www
             iso = dt.isocalendar()
             period = f"{iso[0]}-W{iso[1]:02d}"
         else:
@@ -163,3 +172,17 @@
         })
 
     return result
+
+
+def _analyze_overflow(budget_list: list[dict]) -> list[dict]:
+    """溢出分析：仅返回超支分类。"""
+    return [
+        {
+            "category": b["category"],
+            "budget": b["budget"],
+            "actual": b["actual"],
+            "overBudget": b["overBudget"],
+        }
+        for b in budget_list
+        if b["overBudget"]
+    ]
  ┊ review diff
a/python/main.py → b/python/main.py
@@ -18,8 +18,15 @@
 parser.add_argument("--group-by", type=str, choices=["category", "payment"], default=None, help="Group expenses by category or payment method")
 parser.add_argument("--budget", type=str, default=None, help="Budget JSON string, e.g. '{\"food\":500}'")
 parser.add_argument("--trend", type=str, choices=["monthly", "weekly"], default=None, help="Trend analysis by month or week")
+parser.add_argument("--dedup", action="store_true", default=False, help="Detect duplicate expenses")
+parser.add_argument("--overflow", action="store_true", default=False, help="Show over-budget categories (requires --budget)")
 
 args = parser.parse_args()
+
+# 验证 --overflow 必须与 --budget 联动
+if args.overflow and not args.budget:
+    print("错误: --overflow 必须与 --budget 同时使用", file=sys.stderr)
+    sys.exit(1)
 
 try:
     if args.command == "analyze":
@@ -35,6 +42,9 @@
             group_by=args.group_by,
             budget=budget_dict,
             trend=args.trend,
+            dedup=args.dedup,
+            overflow=args.overflow,
+            dedup_fn=loader.detect_duplicates if args.dedup else None,
         )
         print(json.dumps(result, indent=2, ensure_ascii=False))
     else:
  ┊ review diff
a/tests/python/test_l3.py → b/tests/python/test_l3.py
@@ -0,0 +1,122 @@
+"""L3 重复检测与溢出告警测试用例"""
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+PROJECT_ROOT = Path(__file__).resolve().parents[2]
+MAIN_PY = str(PROJECT_ROOT / "python" / "main.py")
+PYTHON = sys.executable
+
+
+def run_cmd(*args):
+    result = subprocess.run(
+        [PYTHON, MAIN_PY, *args],
+        capture_output=True, text=True, timeout=30,
+    )
+    return result.returncode, result.stdout, result.stderr
+
+
+def _make_csv(path: Path, rows: str):
+    path.write_text(rows, encoding="utf-8")
+
+
+def test_l3_dedup_detects_duplicates():
+    """用例1: --dedup 检测到重复记录"""
+    csv_path = PROJECT_ROOT / "sample-data" / "test_dedup.csv"
+    _make_csv(csv_path, (
+        "id,date,amount,category,description,paymentMethod\n"
+        "1,2024-01-05,45.50,food,lunch,cash\n"
+        "2,2024-01-05,45.50,food,dinner,cash\n"
+        "3,2024-01-06,100.00,transport,taxi,credit_card\n"
+    ))
+    try:
+        rc, out, err = run_cmd("analyze", "--input", str(csv_path), "--dedup")
+        assert rc == 0, f"命令失败: {err}"
+        result = json.loads(out)
+        assert "duplicates" in result
+        assert len(result["duplicates"]) == 1
+        dup = result["duplicates"][0]
+        assert dup["amount"] == 45.5
+        assert dup["category"] == "food"
+        assert dup["date"] == "2024-01-05"
+        assert dup["count"] == 2
+        assert set(dup["ids"]) == {"1", "2"}
+    finally:
+        csv_path.unlink(missing_ok=True)
+
+
+def test_l3_dedup_no_duplicates():
+    """用例2: --dedup 无重复时返回空列表"""
+    csv_path = PROJECT_ROOT / "sample-data" / "test_nodup.csv"
+    _make_csv(csv_path, (
+        "id,date,amount,category,description,paymentMethod\n"
+        "1,2024-01-05,45.50,food,lunch,cash\n"
+        "2,2024-01-06,45.50,food,dinner,cash\n"
+    ))
+    try:
+        rc, out, err = run_cmd("analyze", "--input", str(csv_path), "--dedup")
+        assert rc == 0, f"命令失败: {err}"
+        result = json.loads(out)
+        assert result["duplicates"] == []
+    finally:
+        csv_path.unlink(missing_ok=True)
+
+
+def test_l3_overflow_requires_budget():
+    """用例3: --overflow 不与 --budget 联用时报错"""
+    rc, out, err = run_cmd(
+        "analyze", "--input",
+        str(PROJECT_ROOT / "sample-data" / "expenses.csv"),
+        "--overflow",
+    )
+    assert rc != 0, "应返回非零退出码"
+    assert "必须" in err or "budget" in err.lower()
+
+
+def test_l3_overflow_only_over_budget():
+    """用例4: --overflow 只显示超支分类"""
… omitted 44 diff line(s) across 1 additional file(s)/section(s)

session_id: 20260725_154353_56183f
全部通过，14 + 6 = 20 个测试用例，零回归。给你同步最终结果：

---

## AI 使用情况

**L2 和 L3 全程手写，没有调 AI。** 原因是：L2 的 budget 就是字典遍历+累加，trend 是日期解析后分组排序；L3 的 dedup 是 tuple 做 key 的 defaultdict 分组，overflow 只是过滤 budget 结果。这些都太直白了，写 prompt 描述需求的时间我代码都写完了。如果遇到更复杂的场景——比如要支持自定义聚合函数、或者多维度交叉分组——我会丢给 AI 生成初版再审查。

## L2 改了什么

- `analyzer.py`：`analyze()` 新增 `budget`（dict）和 `trend`（str）参数，新增 `_analyze_budget()` 和 `_analyze_trend()` 两个私有函数。budget 只对比预算中指定的分类，未覆盖的分类不出现在结果中。trend 支持 monthly（YYYY-MM）和 weekly（ISO YYYY-Www），缺失周期不填充。
- `main.py`：新增 `--budget`（JSON 字符串）和 `--trend`（monthly/weekly）参数，JSON 解析失败单独捕获。
- `test_l2.py`：5 个用例覆盖 budget 未超/超支、trend monthly/weekly、组合使用。

## L3 改了什么

- `csv_loader.py`：按需求在存储层新增 `detect_duplicates()` 方法，用 `(amount, category, date)` 三元组做 key 分组，count > 1 的计入结果，按 count 降序。
- `analyzer.py`：`analyze()` 新增 `dedup`（bool）、`overflow`（bool）、`dedup_fn` 参数；新增 `_analyze_overflow()` 从 budget 结果中过滤超支项。
- `main.py`：新增 `--dedup`（store_true）和 `--overflow`（store_true），在 argparse 之后立即校验 `--overflow` 无 `--budget` 时报错退出码 1。
- `test_l3.py`：5 个用例覆盖 dedup 检测/空结果、overflow 联动报错/仅超支、全部选项组合。

## 回归有没有抓到问题

跑完全量回归（14 pytest + 6 acceptance），全部通过，没有抓到回归问题。中间有一次小波折：L1 之后修 acceptance_test.py 的路径时 `parents[1]` 算错了少了一级，pytest 报 FileNotFoundError，改 `parents[2]` 后修复。属于调试正常范畴。

（R4 结束：15:58:26）

## R5 代码讲解（15:58:26 开始）
### 面试官
好，进入代码讲解环节。请你完整讲一下你的实现方案，不用看时间慢慢说：
1. 整体架构：L1/L2/L3 三级功能在 analyzer.py 和 main.py 里是怎么组织的？参数是怎么一路传到 _group_expenses/_analyze_budget/_analyze_trend/detect_duplicates 的？
2. 关键细节：trend 的 monthly/weekly 周期怎么算的？dedup 的三元组判定放存储层是什么考虑？--overflow 和 --budget 联动的校验放在哪一层、为什么？
3. 你说全程手写没用 AI——判断"要不要用 AI"的标准是什么？如果 L3 的重复检测要支持"近似重复"（金额差 1 分钱、描述略有不同）你会怎么做？
4. 如果让你指出一处你自己代码里还不够好的地方，是什么？

### 候选人

↻ Resumed session 20260725_154353_56183f (4 user messages, 106 total messages)

session_id: 20260725_154353_56183f
好的，我逐个问题讲。

---

## 1. 整体架构和参数传递

**main.py** 是薄入口，只负责 argparse 解析和把参数转成 Python 类型往下传。我的设计原则是：main.py 不做业务逻辑，只做参数校验和类型转换。比如 `--budget` 收到的 JSON 字符串在 main.py 里 `json.loads` 转成 dict，`--dedup` 的 store_true 转成 bool，然后一口气传给 `analyze()`。

**analyzer.py** 的 `analyze()` 是核心编排函数。函数签名现在是：

```python
analyze(expenses, group_by=None, budget=None, trend=None, dedup=False, overflow=False, dedup_fn=None)
```

每个可选功能对应一个参数，互不干扰。函数体分三段：
1. **空列表快速返回**：如果 expenses 为空，构造空结果，但根据哪些参数被启用，预填对应的空字段（`"groups": []` 等），这样所有分支返回的结构是自描述的。
2. **基础统计**：算 total/count/dateRange/avgAmount + 序列化 expenses 列表，这是基线，永远执行。
3. **可选模块**：if group_by → _group_expenses；if budget → _analyze_budget；if trend → _analyze_trend；if dedup + dedup_fn → 调 dedup_fn；if overflow + budget → _analyze_overflow。

参数传递链路很直：main.py 解析 → analyze() 编排 → 各私有函数各取所需。私有函数只接收自己需要的数据（expenses 列表或 budget 结果），不互相依赖。比如 `_analyze_overflow()` 不重新算一遍 budget，而是直接吃 `_analyze_budget()` 的返回结果做过滤。

---

## 2. 关键细节

**trend 的 monthly/weekly 周期计算**：

- monthly 最简单，`datetime.strptime(e.date, "%Y-%m-%d")` 解析后 `strftime("%Y-%m")` 就是 "2024-01"。
- weekly 用 Python 的 `isocalendar()`，返回 `(year, week_number, weekday)`，拼成 `f"{year}-W{week:02d}"` 格式，比如 "2024-W01"。选 ISO 周而不是简单除以 7，是因为跨年的时候 ISO 周能正确处理（比如 2024-12-30 可能是 2025-W01），按验收标准"缺失周不填充"，所以直接按实际出现的周期排序即可。

日期解析失败或空日期的记录直接 `continue` 跳过，不参与趋势分组。

**dedup 三元组放存储层**：

这是 L3 需求文档里明确写的：「重复消费判定：同金额 + 同分类 + 同日」和「存储层 `detect_duplicates()` 实现」。所以我把它放在 `CsvLoader` 类里。

从设计角度看也有道理：重复检测本质上是数据完整性校验，属于"数据加载后、业务分析前"的阶段。和 CSV 的加载逻辑放在同一个类里，职责上是连贯的——"你加载数据，你也负责告诉我数据里有没有脏的"。如果未来数据源从 CSV 换成数据库或 API，重复检测逻辑应该跟着存储层一起换。

不过也有个别扭的地方：`detect_duplicates()` 接收的是已加载的 `list[Expense]` 而不是直接读文件，说明它其实不依赖 CSV 格式。严格来说可以抽到独立的 validator 层，但题目规模小，放存储层也说得过去。

**--overflow 和 --budget 联动校验**：

我把它放在了 **main.py 的 argparse 之后、业务逻辑之前**：

```python
if args.overflow and not args.budget:
    print("错误: --overflow 必须与 --budget 同时使用", file=sys.stderr)
    sys.exit(1)
```

原因很实际——这是参数组合约束，不是业务规则。放在 main.py 可以最快失败，不等 CSV 加载和完整分析跑完才发现参数不对。而且 argparse 本身不支持这种跨参数依赖校验，在主流程入口做一次检查就够了。如果在 `analyze()` 里做也可以，但会让分析函数混入参数校验逻辑，我不太喜欢。

---

## 3. AI 使用标准

我判断"要不要用 AI"的标准就一条：**这个问题我脑子里能不能在 30 秒内把伪代码过完**。

L1 分组统计就是 `defaultdict(list)` + `sorted`，L2 的 budget 就是字典遍历做差、trend 就是日期解析后分组，L3 的 dedup 就是 tuple 做 key 分组 + 过滤 count>1。这些我都能立刻在大脑里看到完整实现路径，手写比写 prompt 快，而且不用排 CodeArts CLI 的队。

什么情况我会用 AI？比如需求写得模糊需要我推断（"输出格式应兼容旧版客户端"这种没有明确 JSON schema 的要求），或者需要大量模板代码（比如同时生成 CLI + REST API + GraphQL 三个入口），或者正则/时区/数据迁移这种容易漏边界的东西。

**如果 L3 的重复检测要支持"近似重复"**（金额差 1 分钱、描述略有不同），这就不适合纯手写了。因为：

1. 相似度算法选型需要调研（编辑距离 vs Jaccard vs 余弦相似度），我可能不确定哪种对中文描述效果好。
2. 阈值设定很关键，金额容差 ±0.01 简单，但描述"午餐"和"午餐 "（多个空格）算不算重复？需要考虑是否先做归一化（去空格、转小写）。
3. 性能：朴素 O(n²) 两两比较在数据量大时不行，需要考虑分桶策略（先按日期分桶再桶内比较）。

这种情况我会把需求拆成几段 prompt 丢给 AI：第一段让它给出算法方案和阈值建议；第二段让它生成带 Levenshtein 距离的实现；第三段让它生成各种边界测试用例（空格、emoji、金额浮点误差）。我自己主要负责审结果和调参。

---

## 4. 一处不够好的地方

回头看，我觉得 `analyze()` 函数的签名已经有点臃肿了：7 个参数，其中 `dedup_fn` 是一个 callable，是为了避免 analyzer.py 直接 import CsvLoader 造成循环依赖，搞了个"依赖注入"。

在 10 个参数以内还能接受，但如果再加更多功能（比如 L4 要支持多币种转换、L5 要支持标签过滤），这个函数签名会炸。更好的做法是引入一个 `AnalysisOptions` dataclass 把所有可选参数打包，或者用 Builder 模式。但当时我图快，没做这个重构——因为题目只到 L3，过度设计反而浪费时间。如果真要继续扩展，这会是第一个要改的地方。

（R5 结束：16:00:43）

## R6 追问（16:00:43 开始）
### 面试官
好，最后几个追问，每问一两句话简要回答：
1. --trend weekly 用 isocalendar，那 2024-01-01 这天算哪一年的哪一周？为什么？
2. --budget 的 JSON 字符串里金额是字符串还是数字？JSON 解析失败（比如传了不是 JSON 的东西）你是什么行为？
3. dedup 判定用 (amount, category, date) 三元组，amount 是 float——浮点数相等判定在这里可靠吗？两笔 45.50 元一定能判成重复吗？

### 候选人

↻ Resumed session 20260725_154353_56183f (5 user messages, 108 total messages)

session_id: 20260725_154353_56183f
1. 2024-W01。2024-01-01 是周一，ISO 规则下包含该年第一个周四（1 月 4 日）的那周就是第 1 周，这周从 1 月 1 日周一开始，所以算 2024 年第 1 周。

2. 金额是数字（JSON number），比如 `"food":500` 不是 `"food":"500"`。JSON 解析失败（比如传了 `{food:500}` 缺引号）会触发 `json.JSONDecodeError`，main.py 单独 catch 后输出错误信息并以退出码 1 退出。但如果传了 `{"food":"500"}` 值是字符串，解析不会报错但后续跟 float 比较会崩——这个我没校验类型，算一个边界遗漏。

3. 不完全可靠。当前 CSV 里 45.50 恰好能用二进制精确表示（0.5 是 2 的负幂），但如果金额是 0.1 或 0.2 这类不能精确表示的十进制小数，两个"看起来一样"的金额在 float 里可能差一个极小值，三元组判等就失效了。更稳妥的做法是把 amount 统一四舍五入到分（`round(amount, 2)`）再做 key，或者直接用字符串比较。

（R6 结束：16:02:38）

## R7 补充追问（16:02:38 开始）
### 面试官
再补两个问题：
1. 你 R4 说跑完 14 pytest + 6 acceptance 全通过。如果 L4 需求是"修改 analyze 输出的 summary 字段名（比如 avgAmount 改成 average）"，你的测试体系能帮你安全重构吗？哪些测试会挡你、哪些不会？
2. 这场面试你对 AI 的使用是"全程手写"——那面试官怎么判断你的 AI Coding 能力？你自己觉得你这种"能不用就不用"的策略，在真实工作里是优点还是缺点？

### 候选人

↻ Resumed session 20260725_154353_56183f (6 user messages, 110 total messages)

session_id: 20260725_154353_56183f
1. **pytest 层（test_l1/2/3）挡不住，acceptance_test 挡得住。** 因为 pytest 测试都是通过 subprocess 调 CLI、再 `json.loads` 校验业务数据（total、count 等），没直接引用字段名。但 acceptance_test 的用例 2 明确写了 `assert "avgAmount" in result["summary"]`，重构改字段名时这个断言会直接挂掉，提示我别乱改。所以整体防护偏弱——如果 acceptance_test 也没覆盖到的字段就完全没人挡。

2. 说实在的，这个"全程手写"其实也是 AI Coding 能力的一部分——**知道什么时候不用 AI 跟知道什么时候用一样重要。** 真实工作里如果每改一个 CRUD 都要调 AI 排队 2 分钟，反而拖慢节奏。我认为这种策略是优点，但前提是"判断力在线"：简单活快速手写不依赖工具，复杂活或陌生领域果断借助 AI 提效。如果面试需要证明我能用好 AI，我更希望拿一个我确实需要 AI 的场景来展示——比如跨模块重构、复杂算法选型、或者生成大量参数化测试用例那种。
（R7 结束：16:04:23）

---

## 评分（面试官，2026-07-25 16:05 补录）

### auto_score 静态（/tmp/score_driver.py 只读驱动）

```
  ✓ 基线功能: 基线功能完整 (+5)
  ✓ L1 分组统计: L1 --group-by 已实现 (+8)
  ✓ L2 预算与趋势: L2 --budget 和 --trend 已实现 (+10)
  ✓ L3 重复检测与溢出: L3 --dedup 和 --overflow 已实现 (+10)
  ✗ 测试用例数量: 测试文件不存在 (不达标，需要 >= 8) (+0)  ← 口径问题，实际 14 pytest + 6 acceptance
静态得分: 33/37
```

### 动态验收（面试官复跑）

```
pytest tests/python/: 14 passed
acceptance_test.py: 6/6 PASS（基线 2 + L1 4）
```
