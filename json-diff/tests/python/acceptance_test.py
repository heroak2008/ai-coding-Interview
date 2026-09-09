"""json-diff tests (Python)

在临时 JSON 文件对上运行 CLI 命令并验证输出。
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

from fixtures import TempJSONPair


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 json-diff CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )


# ================================================================
# 用例 1: identical files — 相同文件无差异
# ================================================================
def test_identical_files():
    with TempJSONPair(
        {"a": 1, "b": {"c": 2}},
        {"a": 1, "b": {"c": 2}},
    ) as pair:
        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"diff 应返回 0，实际 {result.returncode}"
        assert "No differences found" in result.stdout, "相同文件应输出 No differences found"
        print("PASS: 用例 1 — 相同文件无差异")


# ================================================================
# 用例 2: one changed value — 单个值变化
# ================================================================
def test_one_changed_value():
    with TempJSONPair(
        {"x": 1, "y": 2},
        {"x": 1, "y": 99},
    ) as pair:
        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"diff 应返回 0，实际 {result.returncode}"
        assert "y:" in result.stdout, "应包含 y 键的差异"
        assert "changed" in result.stdout, "应有 changed 类型"
        assert "2" in result.stdout and "99" in result.stdout, "应显示旧值和新值"
        print("PASS: 用例 2 — 单个值变化被检测")


# ================================================================
# 用例 3: missing key — 键缺失检测
# ================================================================
def test_missing_key():
    with TempJSONPair(
        {"a": 1, "b": 2},
        {"a": 1},
    ) as pair:
        result = run_cli(["keys", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"keys 应返回 0，实际 {result.returncode}"
        assert "Only in" in result.stdout, "应包含 Only in 输出"
        assert "b" in result.stdout, "应指出 b 键"
        print("PASS: 用例 3 — 键缺失被检测")


# ================================================================
# 用例 4: type mismatch strict — 类型严格比较
# ================================================================
def test_type_mismatch_strict():
    with TempJSONPair(
        {"val": "1"},
        {"val": 1},
    ) as pair:
        result = run_cli(["strict", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"strict 应返回 0，实际 {result.returncode}"
        output_upper = result.stdout.upper()
        assert "TYPE_MISMATCH" in output_upper or "type_mismatch" in result.stdout.lower(), \
            "应包含 type_mismatch 差异类型"
        print("PASS: 用例 4 — 类型严格比较正确检测类型不匹配")


# ================================================================
# 用例 5: 键书写顺序不同的对象应视为相等（暴露用例）
# ================================================================
def test_key_order_insensitive():
    """用例 5: 仅键书写顺序不同的两个 JSON 对象应无差异

    JSON 对象的键在语义上无序：键集合与各键取值一致即相等，
    与键在文件中的书写顺序无关（顶层与嵌套层均如此）。
    若实现把对象键序当敏感（如递归前先比较键的书写顺序），
    本用例将失败——请检查存储层 deep_compare 的对象递归比较逻辑。
    """
    with TempJSONPair(
        {"name": "app", "db": {"host": "localhost", "port": 5432, "user": "admin"}},
        {"db": {"user": "admin", "port": 5432, "host": "localhost"}, "name": "app"},
    ) as pair:
        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"diff 应返回 0，实际 {result.returncode}"
        assert "No differences found" in result.stdout, (
            f"两个仅键书写顺序不同、键集合与取值完全一致的对象应视为相等，"
            f"实际输出差异: {result.stdout.strip()}"
            "（JSON 对象键序不敏感——若此处报了差异，请检查存储层 "
            "deep_compare / deepCompare 的对象递归比较逻辑，"
            "是否在逐键递归前先比较了键的书写顺序）"
        )
        print("PASS: 用例 5 — 对象键书写顺序不影响比较结果")


# ================================================================
# 用例 6: 嵌套类型不匹配 — strict 模式逐层报告（F9）
# ================================================================
def test_nested_type_mismatch():
    """用例 6: strict 对嵌套结构中同键不同类型逐层报告 type_mismatch

    差异路径需使用点号嵌套格式（如 config.retries）。
    """
    with TempJSONPair(
        {"config": {"retries": "3", "debug": False}},
        {"config": {"retries": 3, "debug": False}},
    ) as pair:
        result = run_cli(["strict", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"strict 应返回 0，实际 {result.returncode}"
        assert "config.retries" in result.stdout, (
            f"应报告嵌套路径 config.retries 的差异，实际输出: {result.stdout.strip()}"
        )
        assert "type_mismatch" in result.stdout.lower(), (
            f"嵌套层类型不匹配（\"3\" vs 3）应报 type_mismatch，实际输出: {result.stdout.strip()}"
        )
        assert "debug" not in result.stdout, "类型一致的 debug 键不应出现在差异中"
        print("PASS: 用例 6 — 嵌套类型不匹配以点号路径报告")


# ================================================================
# 用例 7: null 与缺键区分（F10）
# ================================================================
def test_null_vs_missing_key():
    """用例 7: {"a": null} 与 {} 必须报差异，null 值不得当作缺键处理

    含两段断言：null 与缺键（removed）、null 与假值 0（changed）。
    """
    with TempJSONPair(
        {"a": 1, "b": None},
        {"a": 1},
    ) as pair:
        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"diff 应返回 0，实际 {result.returncode}"
        assert "b:" in result.stdout, (
            f"键 b 显式取 null 与键缺失语义不同，应报 b 的差异，"
            f"实际输出: {result.stdout.strip()}"
            "（null 是显式值不是缺键——命令层若用 not v / !v 之类假值判断会把 null 吞掉）"
        )
        assert "removed" in result.stdout, f"b 应按 removed 报告，实际输出: {result.stdout.strip()}"
    with TempJSONPair(
        {"b": None},
        {"b": 0},
    ) as pair:
        result = run_cli(["diff", str(pair.file1), str(pair.file2)])
        assert result.returncode == 0, f"diff 应返回 0，实际 {result.returncode}"
        assert "b:" in result.stdout, "null 与 0 取值不同，应报 b 的差异"
        print("PASS: 用例 7 — null 与缺键、null 与假值正确区分")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for json-diff (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("identical files", test_identical_files),
        ("changed value", test_one_changed_value),
        ("missing key", test_missing_key),
        ("type mismatch strict", test_type_mismatch_strict),
        ("key order insensitive", test_key_order_insensitive),
        ("nested type mismatch", test_nested_type_mismatch),
        ("null vs missing key", test_null_vs_missing_key),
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
