"""gpa-calculator tests (Python)

候选人需要将测试从 4 个扩展到 8+ 个。
"""

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
MAIN_PY = PYTHON_DIR / "main.py"


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True, text=True, cwd=str(PYTHON_DIR),
    )


def test_calc_gpa():
    """用例 1: calc 计算 GPA 正常工作"""
    result = run_cli(["calc"])
    assert result.returncode == 0, f"calc 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 1 — calc 计算 GPA 正常工作")


def test_detail():
    """用例 2: detail 逐门课展示"""
    result = run_cli(["detail"])
    assert result.returncode == 0, f"detail 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 2 — detail 逐门课展示")


def test_predict():
    """用例 3: predict 预测 GPA"""
    result = run_cli(["predict", "--plan", "OS:4:A"])
    assert result.returncode == 0, f"predict 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 3 — predict 预测 GPA")


def test_invalid_grade():
    """用例 4: 非法成绩返回非零退出码"""
    result = run_cli(["predict", "--plan", "OS:4:Z"])
    assert result.returncode != 0, "非法成绩应返回非零退出码"

    print("PASS: 用例 4 — 非法成绩返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print("Running acceptance tests for gpa-calculator (Python)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("calc gpa", test_calc_gpa),
        ("detail", test_detail),
        ("predict", test_predict),
        ("invalid grade", test_invalid_grade),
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
        sys.exit(1)


if __name__ == "__main__":
    run()