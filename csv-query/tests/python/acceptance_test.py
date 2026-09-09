"""csv-query tests (Python)

在临时 CSV 文件上运行 CLI 命令并验证输出。
候选人需要将测试从 7 个扩展到 12+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

from fixtures import TempCSV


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
# 用例 3: sort 数值列必须按数值序而非字符串序（暴露用例）
# ============================================================
def test_sort_numeric_order():
    """用例 3: sort --by score 数值列按数值序排序

    测试数据 score 列含 9 与 100/105：数值序 9 < 78 < ... < 100 < 105，
    而字符串序 "100"/"105" < "9"。若实现把数值列当字符串比较，
    本用例将失败——请检查存储层 sort_rows / 排序比较逻辑。
    """
    with TempCSV() as ctx:
        result = run_query([
            "sort", "--csv", str(ctx.csv_path), "--by", "score", "--order", "asc"
        ])
        assert result.returncode == 0, f"sort 应返回 0，实际 {result.returncode}"
        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
        assert len(lines) >= 2, "应有表头和至少1行数据"
        data = lines[1:]
        assert len(data) == 8, f"应输出全部 8 行数据，实际 {len(data)} 行"
        first_data = data[0]
        last_data = data[-1]
        assert "Grace" in first_data, (
            f"数值升序第一行应为 Grace (score=9)，实际: {first_data}"
            "（数值列被按字符串比较时 \"100\"/\"105\" < \"9\"，请检查排序键的类型处理）"
        )
        assert "Henry" in last_data, (
            f"数值升序最后一行应为 Henry (score=105)，实际: {last_data}"
            "（数值列被按字符串比较时 \"100\"/\"105\" < \"9\"，请检查排序键的类型处理）"
        )
        print("PASS: 用例 3 — sort 数值列按数值序排序（9 < 100）")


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


# ============================================================
# 用例 5: sort 文本列按字典序
# ============================================================
def test_sort_text_column():
    """用例 5: sort --by name 文本列按字典序排序"""
    with TempCSV() as ctx:
        result = run_query([
            "sort", "--csv", str(ctx.csv_path), "--by", "name", "--order", "asc"
        ])
        assert result.returncode == 0, f"sort 应返回 0，实际 {result.returncode}"
        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
        data = lines[1:]
        assert len(data) == 8, f"应输出全部 8 行数据，实际 {len(data)} 行"
        assert "Alice" in data[0], f"字典序第一行应为 Alice，实际: {data[0]}"
        assert "Henry" in data[-1], f"字典序最后一行应为 Henry，实际: {data[-1]}"
        print("PASS: 用例 5 — sort 文本列按字典序排序")


# ============================================================
# 用例 6: aggregate 数值聚合
# ============================================================
def test_aggregate_avg():
    """用例 6: aggregate --column score --op avg 输出全体均值"""
    with TempCSV() as ctx:
        result = run_query([
            "aggregate", "--csv", str(ctx.csv_path),
            "--column", "score", "--op", "avg"
        ])
        assert result.returncode == 0, (
            f"aggregate 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        expected = (85 + 92 + 78 + 88 + 95 + 100 + 9 + 105) / 8  # 81.5
        assert f"{expected:.2f}" in result.stdout, (
            f"应输出均值 {expected:.2f}，实际输出: {result.stdout.strip()}"
        )
        print("PASS: 用例 6 — aggregate --op avg 输出全体均值")


# ============================================================
# 用例 7: aggregate 非法列/非法操作符错误处理
# ============================================================
def test_aggregate_invalid_args():
    """用例 7: aggregate 列不存在与非法 op 返回 exit 2"""
    with TempCSV() as ctx:
        result = run_query([
            "aggregate", "--csv", str(ctx.csv_path),
            "--column", "nonexistent", "--op", "avg"
        ])
        assert result.returncode == 2, (
            f"列不存在应返回 2，实际 {result.returncode}"
        )
        result = run_query([
            "aggregate", "--csv", str(ctx.csv_path),
            "--column", "score", "--op", "median"
        ])
        assert result.returncode == 2, (
            f"非法操作符应返回 2，实际 {result.returncode}"
        )
        print("PASS: 用例 7 — aggregate 非法列/非法操作符返回 exit 2")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for csv-query (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("select columns", test_select_columns),
        ("filter condition", test_filter_condition),
        ("sort numeric order", test_sort_numeric_order),
        ("invalid column", test_invalid_column),
        ("sort text column", test_sort_text_column),
        ("aggregate avg", test_aggregate_avg),
        ("aggregate invalid args", test_aggregate_invalid_args),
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
