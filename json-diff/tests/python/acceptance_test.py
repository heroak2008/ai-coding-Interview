"""json-diff tests (Python)

在临时 JSON 文件对上运行 CLI 命令并验证输出。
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

# 将项目 python 目录加入 path 以便导入 TempJSONPair
sys.path.insert(0, str(PYTHON_DIR))
from tests.conftest import TempJSONPair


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
# TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
#
# 建议补充：
# - 嵌套路径差异输出正确的路径格式（如 a.b.c: changed）
# - keys 命令双方都有独有键
# - keys 命令完全相同键
# - summary 命令输出正确的统计数字
# - strict 模式下字符串和数字区分，非 strict 模式下不区分
# - 文件不存在时返回退出码 1
# - 无效 JSON 文件返回退出码 1
# - 顶层非对象 JSON 返回退出码 1
# ================================================================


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
