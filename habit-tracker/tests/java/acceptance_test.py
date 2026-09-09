"""habit-tracker tests (Java)

通过 mvn exec:java --script 模式在同一 JVM 内顺序执行命令。
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
JAVA_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "java")
).resolve()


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


def run_script(commands):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        for cmd in commands:
            f.write(cmd + "\n")
        script_path = f.name
    try:
        result = subprocess.run(
            [MVN_CMD, "exec:java", f"-Dexec.args=--script {script_path}"],
            capture_output=True, text=True, cwd=str(JAVA_DIR),
            encoding="utf-8", errors="replace", timeout=30,
        )
        return result
    finally:
        os.unlink(script_path)


def test_add_habit():
    result = run_script(['add --name 背单词 --target 30'])
    assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
    assert "背单词" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 1 — add 添加习惯正常工作")


def test_checkin():
    result = run_script([
        'add --name 运动 --target 21',
        'checkin --habit 运动',
    ])
    assert result.returncode == 0, f"checkin 应返回 0，实际 {result.returncode}"
    assert "运动" in result.stdout, "应包含习惯名称"
    print("PASS: 用例 2 — checkin 打卡正常工作")


def test_report_density():
    commands = ['add --name 背单词 --target 30']
    for i in range(7):
        commands.append(f'checkin --habit 背单词 --date 2025-01-{i+1:02d}')
    commands.append('report --period week')
    result = run_script(commands)
    assert result.returncode == 0, f"report 应返回 0，实际 {result.returncode}"
    assert "0.23" in result.stdout, f"背单词打卡密度应约为0.23，实际: {result.stdout}"
    print("PASS: 用例 3 — report 打卡密度计算")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for habit-tracker (Java)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("add habit", test_add_habit),
        ("checkin", test_checkin),
        ("report density", test_report_density),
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
