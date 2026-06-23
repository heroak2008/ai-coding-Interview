"""csv-query tests (Python)

在临时 CSV 文件上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
MAIN_PY = PYTHON_DIR / "main.py"

# 将项目 python 目录加入 path 以便导入 TempCSV
sys.path.insert(0, str(PYTHON_DIR))
from tests.conftest import TempCSV


def run_query(args: list[str]) -> subprocess.CompletedProcess:
    """运行 csv-query CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )


# ============================================================
# 用例 1: select columns
# ============================================================
def test_select_columns():
    """用例 1: select 选择列正常工作"""
    with TempCSV() as ctx:
        result = run_query([
            "select", "--csv", str(ctx.csv_path), "--columns", "name,age"
        ])
        assert result.returncode == 0, f"select 应返回 0，实际 {result.returncode}"
        assert "Alice" in result.stdout, "应包含 Alice"
        assert "30" in result.stdout, "应包含年龄 30"
        assert "city" not in result.stdout, "不应包含 city 列"
        assert "score" not in result.stdout, "不应包含 score 列"
        print("PASS: 用例 1 — select 选择列正常工作")


# ============================================================
# 用例 2: filter with condition
# ============================================================
def test_filter_condition():
    """用例 2: filter --where 过滤条件正常工作"""
    with TempCSV() as ctx:
        result = run_query([
            "filter", "--csv", str(ctx.csv_path), "--where", "age>25"
        ])
        assert result.returncode == 0, f"filter 应返回 0，实际 {result.returncode}"
        # Bob (25) 不应在输出中，Eve (22) 不应在输出中
        assert "Bob" not in result.stdout, "Bob (age=25) 不应在 age>25 的结果中"
        assert "Eve" not in result.stdout, "Eve (age=22) 不应在 age>25 的结果中"
        assert "Alice" in result.stdout, "Alice (age=30) 应在结果中"
        assert "Charlie" in result.stdout, "Charlie (age=35) 应在结果中"
        assert "Diana" in result.stdout, "Diana (age=28) 应在结果中"
        print("PASS: 用例 2 — filter --where 过滤条件正常工作")


# ============================================================
# 用例 3: sort desc
# ============================================================
def test_sort_desc():
    """用例 3: sort --by score --order desc 降序排列"""
    with TempCSV() as ctx:
        result = run_query([
            "sort", "--csv", str(ctx.csv_path), "--by", "score", "--order", "desc"
        ])
        assert result.returncode == 0, f"sort 应返回 0，实际 {result.returncode}"
        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
        # 第一行应为表头
        assert len(lines) >= 2, f"应有表头和至少1行数据"
        first_data = lines[1]
        last_data = lines[-1]
        assert "Eve" in first_data, f"第一行应为 Eve (score=95)，实际: {first_data}"
        assert "Charlie" in last_data, f"最后一行应为 Charlie (score=78)，实际: {last_data}"
        print("PASS: 用例 3 — sort --by score --order desc 降序排列")


# ============================================================
# 用例 4: invalid column name
# ============================================================
def test_invalid_column():
    """用例 4: 非法列名返回非零退出码"""
    with TempCSV() as ctx:
        result = run_query([
            "select", "--csv", str(ctx.csv_path), "--columns", "nonexistent"
        ])
        assert result.returncode != 0, "非法列名应返回非零退出码"
        # 期望 exit code 2
        assert result.returncode == 2, f"非法列名应返回 2，实际 {result.returncode}"
        print("PASS: 用例 4 — 非法列名返回非零退出码")


# ================================================================
# TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
#
# 建议补充：
# - select 选择单列
# - select 列顺序应按照 --columns 指定的顺序
# - filter 多条件 AND (如 age>25,city=Beijing)
# - filter 无匹配结果时输出 "No rows match the filter."
# - filter 支持 >= 和 <= 操作符
# - sort --order asc 升序
# - sort 按字符串列排序（--by name）
# - sort --order 非法值返回退出码 2
# - stats 数值列输出 min/max/mean
# - stats 文本列输出 value counts
# - stats 不指定 --column 时统计所有列
# - stats 非法列名返回退出码 2
# - 文件不存在返回退出码 1
# ================================================================


def run():
    """运行所有tests。"""
    print("Running acceptance tests for csv-query (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("select columns", test_select_columns),
        ("filter condition", test_filter_condition),
        ("sort desc", test_sort_desc),
        ("invalid column", test_invalid_column),
    ]:
        total += 1
        try:
            fn()
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {name} — {e}")
        except Exception as e:
            print(f"FAIL: {name} — unexpected error: {e}")

    print(f"\n通过: {passed}/{total}")
    if passed < total:
        print("注意：以上仅为基础用例，请继续补充扩展测试。")
        sys.exit(1)
    else:
        print("基础tests全部通过。")
        print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    run()
