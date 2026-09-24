"""incremental-parser tests (Python)

在临时日志文件上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 6+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

from fixtures import (
    SAMPLE_JSON_LINES,
    SAMPLE_KV_LINES,
    SAMPLE_MIXED_LINES,
    SAMPLE_PLAIN_LINES,
    TempLogFile,
)


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )


# ================================================================
# 用例 1: parse — 纯文本格式解析
# ================================================================
def test_parse_plain():
    with TempLogFile(lines=SAMPLE_PLAIN_LINES) as f:
        result = run_cli(["parse", str(f.path)])
        assert result.returncode == 0, f"parse 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "INFO" in result.stdout, "应包含 INFO 级别"
        assert "ERROR" in result.stdout, "应包含 ERROR 级别"
        assert "Application started" in result.stdout, "应包含消息内容"
        print("PASS: 用例 1 — 纯文本格式解析正确")


# ================================================================
# 用例 2: parse — JSON 格式解析（F1）
# ================================================================
def test_parse_json():
    with TempLogFile(lines=SAMPLE_JSON_LINES) as f:
        result = run_cli(["parse", str(f.path)])
        assert result.returncode == 0, f"parse JSON 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "INFO" in result.stdout, "JSON 格式应包含 INFO 级别"
        assert "ERROR" in result.stdout, "JSON 格式应包含 ERROR 级别"
        print("PASS: 用例 2 — JSON 格式解析正确")


# ================================================================
# 用例 3: parse — 混合格式自动探测（F3）
# ================================================================
def test_parse_mixed():
    with TempLogFile(lines=SAMPLE_MIXED_LINES) as f:
        result = run_cli(["parse", str(f.path)])
        assert result.returncode == 0, f"parse 混合格式应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "INFO" in result.stdout, "混合格式应包含 INFO 级别"
        assert "WARN" in result.stdout, "混合格式应包含 WARN 级别"
        assert "ERROR" in result.stdout, "混合格式应包含 ERROR 级别"
        print("PASS: 用例 3 — 混合格式自动探测正确")


# ================================================================
# 用例 4: stats — 统计命令（F4）
# ================================================================
def test_stats():
    with TempLogFile(lines=SAMPLE_PLAIN_LINES) as f:
        result = run_cli(["stats", str(f.path)])
        assert result.returncode == 0, f"stats 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "plain" in result.stdout.lower() or "5" in result.stdout, "stats 应包含格式分布信息"
        print("PASS: 用例 4 — 统计命令正确")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 6 个）


def run():
    print("Running acceptance tests for incremental-parser (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("parse plain format", test_parse_plain),
        ("parse json format", test_parse_json),
        ("parse mixed format", test_parse_mixed),
        ("stats command", test_stats),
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
        print("基础用例全部通过。")
        print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    run()