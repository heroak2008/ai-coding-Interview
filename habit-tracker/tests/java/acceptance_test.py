"""habit-tracker tests (Java)

通过 mvn exec:java 运行 Java CLI 并验证输出。
"""

import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
JAVA_DIR = PROJECT_DIR / "java"


def _resolve_mvn():
    mvn_home = os.environ.get("MAVEN_HOME", "")
    if mvn_home:
        if os.name == "nt":
            candidate = os.path.join(mvn_home, "bin", "mvn.cmd")
        else:
            candidate = os.path.join(mvn_home, "bin", "mvn")
        if os.path.exists(candidate):
            return candidate
    return "mvn"


MVN_CMD = _resolve_mvn()


def run_cli(args):
    return subprocess.run(
        [MVN_CMD, "exec:java", f"-Dexec.args={' '.join(args)}"],
        capture_output=True, text=True, cwd=str(JAVA_DIR),
        encoding="utf-8", errors="replace",
    )


def test_add_habit():
    result = run_cli(["add", "--name", "背单词", "--target", "30"])
    assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
    assert "背单词" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 1 — add 添加习惯正常工作")


def test_checkin():
    run_cli(["add", "--name", "运动", "--target", "21"])
    result = run_cli(["checkin", "--habit", "运动"])
    assert result.returncode == 0, f"checkin 应返回 0，实际 {result.returncode}"
    assert "运动" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 2 — checkin 打卡正常工作")


def test_streak():
    run_cli(["add", "--name", "早睡", "--target", "14"])
    run_cli(["checkin", "--habit", "早睡"])
    result = run_cli(["streak", "--habit", "早睡"])
    assert result.returncode == 0, f"streak 应返回 0，实际 {result.returncode}"
    assert "1" in result.stdout, "连续天数应包含 1"
    print("PASS: 用例 3 — streak 显示连续天数")


def test_habit_not_found():
    result = run_cli(["checkin", "--habit", "不存在的习惯"])
    assert result.returncode != 0, "不存在的习惯应返回非零退出码"

    print("PASS: 用例 4 — 不存在的习惯返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for habit-tracker (Java)\n")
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
        sys.exit(1)


if __name__ == "__main__":
    run()