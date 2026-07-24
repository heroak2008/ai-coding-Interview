"""syllabus-parser tests (Java)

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


def test_parse():
    sample = SCRIPT_DIR / "sample.txt"
    sample.write_text("作业1 截止 2025-03-15\n考试 2025-04-01 30%\n", encoding="utf-8")
    result = run_cli(["parse", "--file", str(sample), "--course", "测试"])
    assert result.returncode == 0
    print("PASS: 用例 1 — parse 解析大纲")


def test_calendar():
    result = run_cli(["calendar"])
    assert result.returncode == 0
    print("PASS: 用例 2 — calendar 日历视图")


def test_conflict():
    result = run_cli(["conflict"])
    assert result.returncode == 0
    print("PASS: 用例 3 — conflict 冲突检测")


def test_export_json():
    result = run_cli(["export", "--format", "json"])
    assert result.returncode == 0
    print("PASS: 用例 4 — export JSON")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for syllabus-parser (Java)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("parse", test_parse),
        ("calendar", test_calendar),
        ("conflict", test_conflict),
        ("export json", test_export_json),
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