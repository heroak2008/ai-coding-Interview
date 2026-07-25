"""log-analyzer tests (Python)

在临时访问日志文件上运行 CLI 命令并验证输出。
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

# 将项目 python 目录加入 path 以便导入 TempLogFile
sys.path.insert(0, str(PYTHON_DIR))
from tests.conftest import TempLogFile, SAMPLE_JSONL_LINES


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 log-analyzer CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )

# ================================================================
# 用例 1: summary — 总体统计摘要
# ================================================================
def test_summary_total_requests():
    with TempLogFile() as f:
        result = run_cli(["summary", str(f.path)])
        assert result.returncode == 0, f"summary 应返回 0，实际 {result.returncode}"
        assert "5" in result.stdout, "应包含请求总数 5"
        print("PASS: 用例 1 — 总体统计包含请求总数")

# ================================================================
# 用例 2: top — Top IP 排行
# ================================================================
def test_top_by_ip():
    with TempLogFile() as f:
        result = run_cli(["top", str(f.path), "--by", "ip"])
        assert result.returncode == 0, f"top 应返回 0，实际 {result.returncode}"
        assert "192.168.1.1" in result.stdout, "排行第一应为 192.168.1.1（3 次请求）"
        assert "3" in result.stdout, "应显示请求次数 3"
        print("PASS: 用例 2 — Top IP 排行正确")

# ================================================================
# 用例 3: errors — 错误请求列表
# ================================================================
def test_errors_listed():
    with TempLogFile() as f:
        result = run_cli(["errors", str(f.path)])
        assert result.returncode == 0, f"errors 应返回 0，实际 {result.returncode}"
        assert "404" in result.stdout, "应包含 404 错误"
        assert "500" in result.stdout, "应包含 500 错误"
        assert "200" not in result.stdout, "不应包含 2xx 请求"
        print("PASS: 用例 3 — 错误请求正确列出")

# ================================================================
# 用例 4: stats — 状态码分布统计
# ================================================================
def test_stats_distribution():
    with TempLogFile() as f:
        result = run_cli(["stats", str(f.path)])
        assert result.returncode == 0, f"stats 应返回 0，实际 {result.returncode}"
        assert "200" in result.stdout, "应包含 200 状态码"
        assert "404" in result.stdout, "应包含 404 状态码"
        assert "500" in result.stdout, "应包含 500 状态码"
        print("PASS: 用例 4 — 状态码分布统计正确")

# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

# ================================================================
# 用例 5: JSON Lines 格式（F9）— 自动识别并正常统计
# ================================================================
def test_jsonl_format_summary():
    with TempLogFile(lines=SAMPLE_JSONL_LINES) as f:
        result = run_cli(["summary", str(f.path)])
        assert result.returncode == 0, f"JSONL 文件 summary 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "5" in result.stdout, "JSONL 格式应统计出请求总数 5"
        result = run_cli(["errors", str(f.path)])
        assert result.returncode == 0, f"JSONL 文件 errors 应返回 0，实际 {result.returncode}"
        assert "404" in result.stdout and "500" in result.stdout, "JSONL 格式应正确识别错误请求"
        print("PASS: 用例 5 — JSON Lines 格式自动识别")


def run():
    """运行所有tests。"""
    print("Running acceptance tests for log-analyzer (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("summary total requests", test_summary_total_requests),
        ("top by ip", test_top_by_ip),
        ("errors listed", test_errors_listed),
        ("stats distribution", test_stats_distribution),
        ("jsonl format summary", test_jsonl_format_summary),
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
