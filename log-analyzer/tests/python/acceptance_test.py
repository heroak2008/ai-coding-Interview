"""log-analyzer tests (Python)

在临时访问日志文件上运行 CLI 命令并验证输出。
候选人需要将测试从 7 个扩展到 12+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

from fixtures import (
    SAMPLE_COMMON_LOG_LINES,
    SAMPLE_JSONL_LINES,
    TempLogFile,
)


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
        assert result.returncode == 0, f"summary 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "8" in result.stdout, "应包含有效请求总数 8（1 条畸形行 + 1 条空行不计入）"
        print("PASS: 用例 1 — 总体统计包含请求总数")

# ================================================================
# 用例 2: top — Top IP 排行
# ================================================================
def test_top_by_ip():
    with TempLogFile() as f:
        result = run_cli(["top", str(f.path), "--by", "ip"])
        assert result.returncode == 0, f"top 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "192.168.1.1" in result.stdout, "排行第一应为 192.168.1.1（3 次请求）"
        assert "3" in result.stdout, "应显示请求次数 3"
        print("PASS: 用例 2 — Top IP 排行正确")

# ================================================================
# 用例 3: errors — 错误请求列表
# ================================================================
def test_errors_listed():
    with TempLogFile() as f:
        result = run_cli(["errors", str(f.path)])
        assert result.returncode == 0, f"errors 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "404" in result.stdout, "应包含 404 错误"
        assert "500" in result.stdout, "应包含 500 错误"
        assert "502" in result.stdout, "应包含 502 错误"
        assert "200" not in result.stdout, "不应包含 2xx 请求"
        assert "301" not in result.stdout, "不应包含 3xx 请求"
        print("PASS: 用例 3 — 错误请求正确列出")

# ================================================================
# 用例 4: stats — 状态码分布统计
# ================================================================
def test_stats_distribution():
    with TempLogFile() as f:
        result = run_cli(["stats", str(f.path)])
        assert result.returncode == 0, f"stats 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "200" in result.stdout, "应包含 200 状态码"
        assert "301" in result.stdout, "应包含 301 状态码"
        assert "404" in result.stdout, "应包含 404 状态码"
        assert "500" in result.stdout, "应包含 500 状态码"
        print("PASS: 用例 4 — 状态码分布统计正确")

# ================================================================
# 用例 5: summary --by-hour — 23 时与 00 时边界分桶正确（暴露用例）
# ================================================================
def test_by_hour_boundary_buckets():
    """用例 5: 按小时聚合时 23:59:59 与 00:00:01 分属 23 时与 00 时桶

    小时分桶规则是按时间戳向下取整（floor）到所在小时：
    23:59:59 属于 23 时桶、次日 00:00:01 属于 00 时桶。
    若实现把含分/秒的时间戳向上进位到下一小时（ceil），
    23 时的请求会被错误计入 00 时桶——请检查存储层
    hour_bucket 的小时取整逻辑。
    """
    import re as _re

    with TempLogFile() as f:
        result = run_cli(["summary", str(f.path), "--by-hour"])
        assert result.returncode == 0, f"summary --by-hour 应返回 0，实际 {result.returncode}: {result.stderr}"
        # F5 约定的小时行格式：hour=HH count=N（HH 两位零填充）
        buckets = {
            m.group(1): int(m.group(2))
            for m in _re.finditer(r"hour=(\d{2})\s+count=(\d+)", result.stdout)
        }
        assert buckets, (
            f"未找到 hour=HH count=N 格式的小时分桶行，实际输出:\n{result.stdout}"
            "（F5 约定 --by-hour 按小时输出 hour=HH count=N，HH 为两位零填充）"
        )
        # 夹具含 23:59:59 的 GET /checkout 与次日 00:00:01 的 POST /checkout/pay，
        # 正确分桶下 23 时桶 = 1 条、00 时桶 = 1 条
        assert buckets.get("23") == 1, (
            f"23 时桶应恰好包含 1 条请求（23:59:59 的 GET /checkout），"
            f"实际 23 时桶 = {buckets.get('23', 0)} 条，完整分桶: {buckets}"
            "（小时分桶应向下取整到所在小时——若 23 时桶计数为 0，"
            "请检查存储层 hour_bucket 是否把含分/秒的时间戳向上进位到了下一个整点）"
        )
        assert buckets.get("00") == 1, (
            f"00 时桶应恰好包含 1 条请求（00:00:01 的 POST /checkout/pay），"
            f"实际 00 时桶 = {buckets.get('00', 0)} 条，完整分桶: {buckets}"
            "（小时分桶应向下取整到所在小时——若 00 时桶计数为 2，"
            "说明 23:59:59 被向上进位错误计入了 00 时桶）"
        )
        print("PASS: 用例 5 — 23:59:59 与 00:00:01 分属 23 时与 00 时桶")

# ================================================================
# 用例 6: Common Log Format — 多格式自动识别（F10）
# ================================================================
def test_common_format_autodetected():
    with TempLogFile(lines=SAMPLE_COMMON_LOG_LINES) as f:
        result = run_cli(["summary", str(f.path)])
        assert result.returncode == 0, f"Common 格式 summary 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "5" in result.stdout, "Common 格式应统计出请求总数 5"
        result = run_cli(["errors", str(f.path)])
        assert result.returncode == 0, f"Common 格式 errors 应返回 0，实际 {result.returncode}"
        assert "410" in result.stdout, "Common 格式应正确识别 410 错误请求"
        print("PASS: 用例 6 — Common Log Format 自动识别")

# ================================================================
# 用例 7: JSON Lines 格式（F9）— 自动识别并正常统计
# ================================================================
def test_jsonl_format_summary():
    with TempLogFile(lines=SAMPLE_JSONL_LINES) as f:
        result = run_cli(["summary", str(f.path)])
        assert result.returncode == 0, f"JSONL 文件 summary 应返回 0，实际 {result.returncode}: {result.stderr}"
        assert "5" in result.stdout, "JSONL 格式应统计出请求总数 5"
        result = run_cli(["errors", str(f.path)])
        assert result.returncode == 0, f"JSONL 文件 errors 应返回 0，实际 {result.returncode}"
        assert "404" in result.stdout and "500" in result.stdout, "JSONL 格式应正确识别错误请求"
        print("PASS: 用例 7 — JSON Lines 格式自动识别")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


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
        ("by-hour boundary buckets", test_by_hour_boundary_buckets),
        ("common format autodetected", test_common_format_autodetected),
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
