"""log-parser tests (Python)

在临时日志文件上运行 CLI 命令并验证输出内容（而非仅退出码）。
候选人需要将测试从 7 个扩展到 8+ 个。
"""

import os
import importlib.util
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

from fixtures import CORE_LOG, BOUNDARY_LOG, TempLog

_spec = importlib.util.spec_from_file_location('log_parser_cli_runner', PROJECT_DIR / 'auto-judgement/cli_runner.py')
_runtime = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_runtime)
_runner = None


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 log-parser CLI。"""
    global _runner
    if _runner is None:
        _runner = _runtime.CandidateRunner(PYTHON_DIR, os.environ.get('CANDIDATE_LANGUAGE'))
    return _runner.run(args)


# ============================================================
# 用例 1: parse 输出结构化条目并标记 invalid 行
# ============================================================
def test_parse_output():
    """用例 1: parse 输出结构化条目，无效行标记为 invalid"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["parse", str(path)])
        assert result.returncode == 0, (
            f"parse 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "2024-01-15 09:59:59" in result.stdout, "输出应包含时间戳"
        assert "ERROR" in result.stdout, "输出应包含日志级别"
        assert "auth" in result.stdout, "输出应包含来源（如 auth/db）"
        assert "Login failed for user 1001" in result.stdout, "输出应包含消息内容"
        assert "invalid" in result.stdout.lower(), (
            "格式不匹配的行应以 invalid 标记出现在输出中，而不是被静默丢弃或导致崩溃"
        )
        print("PASS: 用例 1 — parse 输出结构化条目并标记 invalid 行")


# ============================================================
# 用例 2: stats 各级别计数与占比
# ============================================================
def test_stats_counts():
    """用例 2: stats 输出各级别数量（invalid 行不计入）"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["stats", str(path)])
        assert result.returncode == 0, (
            f"stats 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "ERROR" in result.stdout, "输出应包含 ERROR 级别"
        assert "DEBUG" in result.stdout, "输出应包含 DEBUG 级别"
        assert "3" in result.stdout, "ERROR 有 3 条，输出应包含计数 3"
        assert "2" in result.stdout, "INFO 有 2 条，输出应包含计数 2"
        assert "6" in result.stdout or "50" in result.stdout, (
            "应输出有效条目总数或百分比（6 条有效，invalid 行不计入统计）"
        )
        print("PASS: 用例 2 — stats 各级别计数与占比（invalid 行不计入）")


# ============================================================
# 用例 3: stats --level 过滤
# ============================================================
def test_stats_level_filter():
    """用例 3: stats --level error 时 ERROR 计数为 3、非目标级别为 0"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["stats", str(path), "--level", "error"])
        assert result.returncode == 0, (
            f"stats --level 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "ERROR" in result.stdout, "输出应包含 ERROR 级别"
        lines = [l.strip() for l in result.stdout.strip().split("\n") if l.strip()]
        debug_line = next((l for l in lines if l.startswith("DEBUG")), "")
        assert "0" in debug_line, (
            f"--level error 时 DEBUG 计数应为 0，实际: {debug_line!r} "
            "（存储层 get_stats(level) 已过滤，请检查命令层是否把 level 透传给存储层）"
        )
        error_line = next((l for l in lines if l.startswith("ERROR")), "")
        assert "3" in error_line, f"--level error 时 ERROR 计数应为 3，实际: {error_line!r}"
        print("PASS: 用例 3 — stats --level error 只统计 ERROR")


# ============================================================
# 用例 4: stats 非法级别返回非零退出码
# ============================================================
def test_stats_invalid_level():
    """用例 4: stats --level 非法值返回非零退出码"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["stats", str(path), "--level", "fatal"])
        assert result.returncode != 0, "非法日志级别应返回非零退出码"
        assert "TODO" not in result.stdout, "TODO 桩不应作为合法输出"
        print("PASS: 用例 4 — stats --level 非法值返回非零退出码")


# ============================================================
# 用例 5: errors 模式聚合（数字替换为占位符）
# ============================================================
def test_errors_pattern_grouping():
    """用例 5: errors 聚合相似错误，数字归一化为占位符"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["errors", str(path)])
        assert result.returncode == 0, (
            f"errors 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "Login failed for user" in result.stdout, (
            "应输出 Login failed 错误模式（默认 pattern 覆盖 ERROR 级别消息）"
        )
        assert "Login failed for user <N>" in result.stdout, (
            "两条数字用户 id 的错误应归一化聚合为 'Login failed for user <N>' 模式"
            "（请检查命令层是否调用存储层 normalize_message 聚合）"
        )
        assert "1001" not in result.stdout and "2002" not in result.stdout, (
            "聚合后的模式不应再保留原始数字 id"
        )
        assert "2" in result.stdout, "Login failed 模式出现 2 次，应输出计数 2"
        print("PASS: 用例 5 — errors 相似错误聚合，数字归一化为 <N>")


# ============================================================
# 用例 6: errors --pattern 自定义正则 + --limit
# ============================================================
def test_errors_custom_pattern():
    """用例 6: errors --pattern 自定义匹配，--limit 限制条数"""
    with TempLog() as ctx:
        path = ctx.write("app.log", CORE_LOG)
        result = run_cli(["errors", str(path), "--pattern", "Query failed"])
        assert result.returncode == 0, (
            f"errors --pattern 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "Query failed" in result.stdout, "自定义 pattern 匹配的消息应出现在输出中"
        assert "Login failed" not in result.stdout, "不匹配自定义 pattern 的错误不应出现"

        limited = run_cli(["errors", str(path), "--pattern", "Login failed", "--limit", "1"])
        assert limited.returncode == 0, (
            f"errors --limit 应返回 0，实际 {limited.returncode}（stderr: {limited.stderr.strip()}）"
        )
        assert "Login failed for user <N>" in limited.stdout, (
            "--limit 1 应输出计数最高的聚合模式（Login failed 归一化后出现 2 次）"
        )
        assert "Query failed" not in limited.stdout, (
            "--limit 1 时计数更少的模式不应出现（请检查命令层是否按计数降序截断）"
        )
        print("PASS: 用例 6 — errors 自定义 --pattern 与 --limit")


# ============================================================
# 用例 7: timeline 1m 桶边界（09:59:59 与 10:00:01 分属不同桶）
# ============================================================
def test_timeline_bucket_boundary():
    """用例 7: timeline --interval 1m 桶边界对齐

    09:59:59 floor 到 09:59 桶，10:00:01 floor 到 10:00 桶——
    相邻两秒的日志必须落在不同桶。若实现直接截断字符串或把
    边界秒归入后一桶，本用例将失败——请检查命令层调用存储层
    floor_dt 的分桶逻辑。
    """
    with TempLog() as ctx:
        path = ctx.write("boundary.log", BOUNDARY_LOG)
        result = run_cli(["timeline", str(path), "--interval", "1m"])
        assert result.returncode == 0, (
            f"timeline 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "09:59" in result.stdout, (
            "09:59:59 应落入 09:59 桶（桶边界按 floor 向下取整）"
        )
        assert "10:00" in result.stdout, (
            "10:00:01 应落入 10:00 桶（与 09:59:59 分属不同桶，请检查 floor_dt 分桶）"
        )
        print("PASS: 用例 7 — timeline 1m 桶边界：09:59:59 与 10:00:01 分属不同桶")


def run():
    """运行所有tests。"""
    global _runner
    try:
        _runner = _runtime.CandidateRunner(PYTHON_DIR, os.environ.get('CANDIDATE_LANGUAGE'))
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        print('ENVIRONMENT_ERROR: ' + str(exc))
        sys.exit(2)
    print(f"Running acceptance tests for log-parser ({_runner.language})\n")
    passed = 0
    total = 0

    for name, fn in [
        ("parse output", test_parse_output),
        ("stats counts", test_stats_counts),
        ("stats level filter", test_stats_level_filter),
        ("stats invalid level", test_stats_invalid_level),
        ("errors pattern grouping", test_errors_pattern_grouping),
        ("errors custom pattern", test_errors_custom_pattern),
        ("timeline bucket boundary", test_timeline_bucket_boundary),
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
    _runner.close()
    if passed < total:
        print("注意：以上仅为基础用例，请继续补充扩展测试。")
        sys.exit(1)
    else:
        print("基础tests全部通过。")
        print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    run()
