"""schedule-checker tests (Java)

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


def test_check_no_conflict():
    result = run_cli(["check", "--date", "2025-12-01", "--start", "08:00", "--end", "09:00"])
    assert result.returncode == 0
    print("PASS: 用例 1 — check 无冲突")


def test_add_schedule():
    result = run_cli(["add", "--title", "测试", "--date", "2025-12-01", "--start", "08:00", "--end", "09:00"])
    assert result.returncode == 0
    print("PASS: 用例 2 — add 添加日程")


def test_free_slots():
    result = run_cli(["free", "--date", "2025-12-01"])
    assert result.returncode == 0
    print("PASS: 用例 3 — free 查找空闲时段")


def test_invalid_date():
    result = run_cli(["add", "--title", "测试", "--date", "2025-13-45", "--start", "08:00", "--end", "09:00"])
    assert result.returncode != 0
    print("PASS: 用例 4 — 非法日期格式返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for schedule-checker (Java)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("check no conflict", test_check_no_conflict),
        ("add schedule", test_add_schedule),
        ("free slots", test_free_slots),
        ("invalid date", test_invalid_date),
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