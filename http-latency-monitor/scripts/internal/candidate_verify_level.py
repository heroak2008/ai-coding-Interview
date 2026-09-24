"""使用公开样例做结构、字段契约和数值自洽检查。

本脚本 deliberately 不暴露隐藏评分器使用的精确预期输出。
它帮助候选人发现明显错误（如字段缺失、自洽性违反、参数错误），
但无法替代候选人自己编写的边界测试；隐藏验收仍由面试官侧评分器执行。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent


def find_question_root() -> Path:
    """同时支持题库模板位置和复制到候选包 scripts/ 后的位置。"""
    for candidate in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent):
        if (candidate / "python" / "main.py").is_file():
            return candidate
    return SCRIPT_DIR.parent


QUESTION_ROOT = find_question_root()
PYTHON_ROOT = QUESTION_ROOT / "python"
PROGRAM = PYTHON_ROOT / "main.py"
FIXTURE_ROOT = QUESTION_ROOT / "fixtures"
COMMAND_TIMEOUT_SECONDS = 10
LEVEL_INDEX = {"baseline": 0, "L1": 1, "L2": 2, "L3": 3}

TRANSACTION_FIELDS = {
    "requestId",
    "method",
    "apiName",
    "source",
    "target",
    "statusCode",
    "requestTimestampMs",
    "responseTimestampMs",
    "latencyMs",
}

TIMEOUT_FIELDS = {
    "requestId",
    "apiName",
    "target",
    "requestTimestampMs",
    "deadlineMs",
}


class VerificationError(AssertionError):
    """公开验证失败。"""


class VerificationArgumentParser(argparse.ArgumentParser):
    """让参数错误与样例验证失败统一使用退出码 1。"""

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        print(f"[失败] 参数错误：{message}", file=sys.stderr)
        raise SystemExit(1)


def short_output(value: str, limit: int = 1200) -> str:
    value = value.strip()
    if len(value) <= limit:
        return value
    return "..." + value[-limit:]


def require_object(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise VerificationError(f"{path} 应为 JSON 对象，实际为 {type(value).__name__}")
    return value


def require_list(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise VerificationError(f"{path} 应为 JSON 数组，实际为 {type(value).__name__}")
    return value


def require_int(value: Any, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise VerificationError(f"{path} 应为整数，实际为 {value!r}")
    return value


def require_number(value: Any, path: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise VerificationError(f"{path} 应为数值，实际为 {value!r}")
    return value


def assert_keys(value: dict[str, Any], expected: set[str], path: str) -> None:
    actual = set(value)
    if actual == expected:
        return

    details: list[str] = []
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        details.append(f"缺少字段 {missing}")
    if extra:
        details.append(f"多出字段 {extra}")
    raise VerificationError(f"{path} 字段不符合契约：{'；'.join(details)}")


def run_process(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise VerificationError(
            f"命令运行超过 {COMMAND_TIMEOUT_SECONDS} 秒：{' '.join(command)}"
        ) from error
    except OSError as error:
        raise VerificationError(f"无法启动命令：{error}") from error


def run_cli(
    fixture_name: str,
    arguments: list[str],
    *,
    expect_success: bool = True,
) -> subprocess.CompletedProcess[str]:
    fixture = FIXTURE_ROOT / fixture_name
    command = [
        sys.executable,
        "-B",
        str(PROGRAM),
        "analyze",
        "--input",
        str(fixture),
        *arguments,
    ]
    return run_process(command, cwd=QUESTION_ROOT)


def parse_json_output(process: subprocess.CompletedProcess[str], label: str) -> dict[str, Any]:
    if process.returncode != 0:
        detail = short_output(process.stderr) or short_output(process.stdout) or "无诊断信息"
        raise VerificationError(f"{label}：CLI 退出码为 {process.returncode}：{detail}")
    try:
        output = json.loads(process.stdout)
    except json.JSONDecodeError as error:
        raise VerificationError(
            f"{label}：CLI 标准输出必须只包含一个合法 JSON 文档："
            f"{error.msg}；输出为 {short_output(process.stdout)!r}"
        ) from error
    return require_object(output, f"{label} 顶层输出")


def check_summary_structure(output: dict[str, Any], *, latency_extra: set[str] | None = None) -> dict[str, Any]:
    """检查 summary 字段集合，返回 summary 对象。"""
    expected_latency = {"minMs", "maxMs", "avgMs"}
    if latency_extra:
        expected_latency.update(latency_extra)
    expected_summary = {"completed", "unmatched", "invalid", "latency"}

    summary = require_object(output.get("summary"), "$.summary")
    assert_keys(summary, expected_summary, "$.summary")
    latency = require_object(summary.get("latency"), "$.summary.latency")
    assert_keys(latency, expected_latency, "$.summary.latency")
    return summary


def check_core_summary(summary: dict[str, Any]) -> None:
    completed = require_int(summary.get("completed"), "$.summary.completed")
    unmatched = require_int(summary.get("unmatched"), "$.summary.unmatched")
    invalid = require_int(summary.get("invalid"), "$.summary.invalid")
    if completed < 0 or unmatched < 0 or invalid < 0:
        raise VerificationError("$.summary 计数字段不能为负数")


def check_transactions(output: dict[str, Any], *, expected_count: int | None = None) -> list[dict[str, Any]]:
    transactions = require_list(output.get("transactions"), "$.transactions")
    if expected_count is not None and len(transactions) != expected_count:
        raise VerificationError(
            f"$.transactions 长度应为 {expected_count}，实际为 {len(transactions)}"
        )

    for index, item in enumerate(transactions):
        transaction = require_object(item, f"$.transactions[{index}]")
        assert_keys(transaction, TRANSACTION_FIELDS, f"$.transactions[{index}]")
        request_time = require_number(transaction.get("requestTimestampMs"), f"$.transactions[{index}].requestTimestampMs")
        response_time = require_number(transaction.get("responseTimestampMs"), f"$.transactions[{index}].responseTimestampMs")
        latency_ms = require_number(transaction.get("latencyMs"), f"$.transactions[{index}].latencyMs")
        if response_time - request_time != latency_ms:
            raise VerificationError(
                f"$.transactions[{index}].latencyMs 与响应、请求时间差不一致"
            )
    return transactions


def check_baseline_output(output: dict[str, Any]) -> None:
    """基线输出结构检查：字段集合正确、summary 自洽、transactions 自洽。"""
    assert_keys(output, {"summary", "transactions"}, "$")
    summary = check_summary_structure(output)
    check_core_summary(summary)
    completed = summary["completed"]
    check_transactions(output, expected_count=completed)


def check_l1_output(output: dict[str, Any]) -> None:
    """L1 结构检查：新增 groupBy/groups，且 groups 自洽。"""
    assert_keys(output, {"summary", "transactions", "groupBy", "groups"}, "$")
    group_by = output.get("groupBy")
    if group_by not in ("apiName", "target"):
        raise VerificationError(f"$.groupBy 应为 'apiName' 或 'target'，实际为 {group_by!r}")

    summary = check_summary_structure(output)
    completed = require_int(summary.get("completed"), "$.summary.completed")
    check_transactions(output, expected_count=completed)

    groups = require_list(output.get("groups"), "$.groups")
    keys = []
    total_grouped = 0
    for index, item in enumerate(groups):
        group = require_object(item, f"$.groups[{index}]")
        assert_keys(group, {"key", "count", "latency"}, f"$.groups[{index}]")
        keys.append(group["key"])
        count = require_int(group.get("count"), f"$.groups[{index}].count")
        if count <= 0:
            raise VerificationError(f"$.groups[{index}].count 必须大于 0")
        total_grouped += count
        latency = require_object(group.get("latency"), f"$.groups[{index}].latency")
        assert_keys(latency, {"minMs", "maxMs", "avgMs"}, f"$.groups[{index}].latency")
        min_ms = require_number(latency.get("minMs"), f"$.groups[{index}].latency.minMs")
        max_ms = require_number(latency.get("maxMs"), f"$.groups[{index}].latency.maxMs")
        avg_ms = latency.get("avgMs")
        if avg_ms is not None:
            require_number(avg_ms, f"$.groups[{index}].latency.avgMs")
        if min_ms > max_ms:
            raise VerificationError(f"$.groups[{index}].latency.minMs 不能大于 maxMs")
        if avg_ms is not None and not (min_ms <= avg_ms <= max_ms):
            raise VerificationError(f"$.groups[{index}].latency.avgMs 应介于 minMs 与 maxMs 之间")

    if keys != sorted(keys):
        raise VerificationError(f"$.groups 未按 key 升序排列：{keys}")
    if len(keys) != len(set(keys)):
        raise VerificationError("$.groups 中存在重复的 key")
    if total_grouped != completed:
        raise VerificationError(
            f"groups 中 count 之和 {total_grouped} 不等于 completed {completed}"
        )


def check_l2_output(output: dict[str, Any], *, percentiles: bool, slow_threshold: int | None) -> None:
    """L2 结构检查：percentiles 和 slowRequests 自洽。"""
    latency_extra: set[str] = set()
    top_level_extra: set[str] = set()
    if percentiles:
        latency_extra = {"p50Ms", "p95Ms", "p99Ms"}
    if slow_threshold is not None:
        top_level_extra = {"slowRequests"}

    assert_keys(output, {"summary", "transactions", *top_level_extra}, "$")
    summary = check_summary_structure(output, latency_extra=latency_extra)
    completed = require_int(summary.get("completed"), "$.summary.completed")
    transactions = check_transactions(output, expected_count=completed)

    if percentiles:
        latency = require_object(summary.get("latency"), "$.summary.latency")
        for key in ("p50Ms", "p95Ms", "p99Ms"):
            value = latency.get(key)
            if value is not None:
                require_number(value, f"$.summary.latency.{key}")

    if slow_threshold is not None:
        slow = require_object(output.get("slowRequests"), "$.slowRequests")
        assert_keys(slow, {"thresholdMs", "count", "items"}, "$.slowRequests")
        if slow["thresholdMs"] != slow_threshold:
            raise VerificationError(
                f"$.slowRequests.thresholdMs 应为 {slow_threshold}，实际为 {slow['thresholdMs']!r}"
            )
        count = require_int(slow.get("count"), "$.slowRequests.count")
        items = require_list(slow.get("items"), "$.slowRequests.items")
        if len(items) > 5:
            raise VerificationError("$.slowRequests.items 长度不能超过 5")
        if len(items) > count:
            raise VerificationError("$.slowRequests.items 长度不能大于 count")
        actual_count = 0
        for index, item in enumerate(items):
            entry = require_object(item, f"$.slowRequests.items[{index}]")
            assert_keys(entry, {"requestId", "latencyMs"}, f"$.slowRequests.items[{index}]")
            latency_ms = require_int(entry.get("latencyMs"), f"$.slowRequests.items[{index}].latencyMs")
            if latency_ms < slow_threshold:
                raise VerificationError(
                    f"$.slowRequests.items[{index}].latencyMs {latency_ms} 小于阈值 {slow_threshold}"
                )
        for transaction in transactions:
            if transaction["latencyMs"] >= slow_threshold:
                actual_count += 1
        if count != actual_count:
            raise VerificationError(
                f"$.slowRequests.count {count} 与实际达到阈值的 completed 事务数 {actual_count} 不一致"
            )


def check_l3_output(output: dict[str, Any], *, timeout_ms: int, now_ms: int) -> None:
    """L3 结构检查：timeouts 自洽、transactions+timeouts 唯一、completed latency 在窗口内。"""
    assert_keys(output, {"summary", "transactions", "timeouts"}, "$")
    summary = check_summary_structure(
        output,
        summary_extra={"timedOut", "ignoredDuplicates", "lateResponses"},
    )
    completed = require_int(summary.get("completed"), "$.summary.completed")
    timed_out = require_int(summary.get("timedOut"), "$.summary.timedOut")
    ignored = require_int(summary.get("ignoredDuplicates"), "$.summary.ignoredDuplicates")
    late = require_int(summary.get("lateResponses"), "$.summary.lateResponses")
    if timed_out < 0 or ignored < 0 or late < 0:
        raise VerificationError("$.summary 计数字段不能为负数")

    transactions = check_transactions(output, expected_count=completed)
    timeouts = require_list(output.get("timeouts"), "$.timeouts")
    if len(timeouts) != timed_out:
        raise VerificationError(
            f"$.timeouts 长度 {len(timeouts)} 不等于 summary.timedOut {timed_out}"
        )

    all_ids: set[str] = set()
    for transaction in transactions:
        request_id = transaction["requestId"]
        if request_id in all_ids:
            raise VerificationError(f"requestId {request_id!r} 在 transactions 和 timeouts 中重复")
        all_ids.add(request_id)
        if transaction["latencyMs"] > timeout_ms:
            raise VerificationError(
                f"completed 事务 latencyMs {transaction['latencyMs']} 超过 timeoutMs {timeout_ms}"
            )
    for index, item in enumerate(timeouts):
        timeout = require_object(item, f"$.timeouts[{index}]")
        assert_keys(timeout, TIMEOUT_FIELDS, f"$.timeouts[{index}]")
        request_id = timeout["requestId"]
        if request_id in all_ids:
            raise VerificationError(f"requestId {request_id!r} 在 transactions 和 timeouts 中重复")
        all_ids.add(request_id)
        request_time = require_int(timeout.get("requestTimestampMs"), f"$.timeouts[{index}].requestTimestampMs")
        deadline = require_int(timeout.get("deadlineMs"), f"$.timeouts[{index}].deadlineMs")
        if deadline != request_time + timeout_ms:
            raise VerificationError(
                f"$.timeouts[{index}].deadlineMs {deadline} 不等于 requestTimestampMs + timeoutMs"
            )
        if now_ms < deadline:
            raise VerificationError(
                f"$.timeouts[{index}] 的 deadlineMs {deadline} 大于 nowMs {now_ms}，不应超时"
            )


def check_cli_case(
    label: str,
    fixture_name: str,
    arguments: list[str],
    validator: Callable[[dict[str, Any]], None],
) -> None:
    try:
        process = run_cli(fixture_name, arguments)
        output = parse_json_output(process, label)
        validator(output)
    except VerificationError as error:
        raise VerificationError(f"{label}：{error}") from error
    print(f"[通过] {label}")


def verify_baseline() -> None:
    check_cli_case("基线固定样例结构", "baseline.jsonl", [], check_baseline_output)


def verify_unit_tests() -> None:
    command = [
        sys.executable,
        "-B",
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests",
        "-v",
    ]
    result = run_process(command, cwd=PYTHON_ROOT)
    if result.returncode != 0:
        detail = short_output(result.stderr) or short_output(result.stdout) or "无诊断信息"
        raise VerificationError(f"公开单元测试失败：{detail}")
    print("[通过] 基线公开单元测试")


def verify_l1() -> None:
    check_cli_case("L1 按 apiName 分组结构", "grouped-statistics.jsonl", ["--group-by", "apiName"], check_l1_output)
    check_cli_case("L1 按 target 分组结构", "grouped-statistics.jsonl", ["--group-by", "target"], check_l1_output)


def verify_l2() -> None:
    check_cli_case(
        "L2 分位数结构",
        "slow-response.jsonl",
        ["--percentiles"],
        lambda output: check_l2_output(output, percentiles=True, slow_threshold=None),
    )
    check_cli_case(
        "L2 慢请求结构",
        "slow-response.jsonl",
        ["--slow-threshold-ms", "100"],
        lambda output: check_l2_output(output, percentiles=False, slow_threshold=100),
    )
    check_cli_case(
        "L2 分位数与慢请求结构",
        "slow-response.jsonl",
        ["--percentiles", "--slow-threshold-ms", "100"],
        lambda output: check_l2_output(output, percentiles=True, slow_threshold=100),
    )


def verify_l3() -> None:
    check_cli_case(
        "L3 乱序、去重与超时结构",
        "disorder-timeout.jsonl",
        ["--timeout-ms", "5000", "--now-ms", "10000"],
        lambda output: check_l3_output(output, timeout_ms=5000, now_ms=10000),
    )


def main() -> int:
    parser = VerificationArgumentParser(description=__doc__)
    parser.add_argument(
        "--level",
        choices=tuple(LEVEL_INDEX),
        default="baseline",
        help="累计验证到指定级别，默认只验证 baseline",
    )
    args = parser.parse_args()

    try:
        verify_baseline()
        verify_unit_tests()
        if LEVEL_INDEX[args.level] >= LEVEL_INDEX["L1"]:
            verify_l1()
        if LEVEL_INDEX[args.level] >= LEVEL_INDEX["L2"]:
            verify_l2()
        if LEVEL_INDEX[args.level] >= LEVEL_INDEX["L3"]:
            verify_l3()
    except VerificationError as error:
        print(f"[失败] {error}", file=sys.stderr)
        return 1
    except Exception as error:
        print(f"[失败] 验证脚本执行异常：{error}", file=sys.stderr)
        return 1

    print(f"[完成] {args.level} 公开验证通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
