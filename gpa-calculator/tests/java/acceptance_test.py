"""gpa-calculator tests (Java)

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


def test_calc_gpa():
    result = run_cli(["calc"])
    assert result.returncode == 0, f"calc 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 1 — calc 计算 GPA 正常工作")


def test_detail():
    result = run_cli(["detail"])
    assert result.returncode == 0, f"detail 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 2 — detail 逐门课展示")


def test_predict():
    result = run_cli(["predict", "--plan", "OS:4:A"])
    assert result.returncode == 0, f"predict 应返回 0，实际 {result.returncode}"
    print("PASS: 用例 3 — predict 预测 GPA")


def test_invalid_grade():
    result = run_cli(["predict", "--plan", "OS:4:Z"])
    assert result.returncode != 0, "非法成绩应返回非零退出码"

    print("PASS: 用例 4 — 非法成绩返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for gpa-calculator (Java)\n")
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