"""habit-tracker tests (Python)

在临时存储上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
MAIN_PY = PYTHON_DIR / "main.py"


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 habit-tracker CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
        cwd=str(PYTHON_DIR),
    )


# ============================================================
# 用例 1: add habit
# ============================================================
def test_add_habit():
    """用例 1: add 添加习惯正常工作"""
    result = run_cli(["add", "--name", "背单词", "--target", "30"])
    assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
    assert "背单词" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 1 — add 添加习惯正常工作")


# ============================================================
# 用例 2: checkin
# ============================================================
def test_checkin():
    """用例 2: checkin 打卡正常工作"""
    run_cli(["add", "--name", "运动", "--target", "21"])
    result = run_cli(["checkin", "--habit", "运动"])
    assert result.returncode == 0, f"checkin 应返回 0，实际 {result.returncode}"
    assert "运动" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 2 — checkin 打卡正常工作")


# ============================================================
# 用例 3: streak
# ============================================================
def test_streak():
    """用例 3: streak 显示连续天数"""
    run_cli(["add", "--name", "早睡", "--target", "14"])
    run_cli(["checkin", "--habit", "早睡"])
    result = run_cli(["streak", "--habit", "早睡"])
    assert result.returncode == 0, f"streak 应返回 0，实际 {result.returncode}"
    assert "1" in result.stdout, "连续天数应包含 1"
    print("PASS: 用例 3 — streak 显示连续天数")


# ============================================================
# 用例 4: habit not found
# ============================================================
def test_habit_not_found():
    """用例 4: 不存在的习惯返回非零退出码"""
    result = run_cli(["checkin", "--habit", "不存在的习惯"])
    assert result.returncode != 0, "不存在的习惯应返回非零退出码"

    print("PASS: 用例 4 — 不存在的习惯返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for habit-tracker (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("add habit", test_add_habit),
        ("checkin", test_checkin),
        ("streak", test_streak),
        ("habit not found", test_habit_not_found),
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