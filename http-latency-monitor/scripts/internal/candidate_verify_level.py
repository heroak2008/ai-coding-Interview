"""使用公开固定样例累计验证 HTTP 时延统计题的实现。"""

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

BASELINE_TRANSACTIONS = [
    ("req-001", 120),
    ("req-002", 40),
    ("req-004", 80),
    ("req-005", 20),
    ("req-003", 300),
    ("req-006", 160),
    ("req-007", 100),
    ("req-009", 60),
    ("req-010", 140),
    ("req-008", 400),
    ("req-011", 180),
    ("req-012", 200),
]

L1_TRANSACTIONS = [
    ("l1-r1", 100),
    ("l1-r2", 200),
    ("l1-r3", 50),
    ("l1-r4", 150),
    ("l1-r5", 70),
    ("l1-r6", 300),
]

L2_TRANSACTIONS = [
    ("l2-r01", 10),
    ("l2-r02", 20),
    ("l2-r03", 30),
    ("l2-r04", 40),
    ("l2-r05", 50),
    ("l2-r06", 100),
    ("l2-r07", 100),
]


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


def assert_exact(actual: Any, expected: Any, path: str) -> None:
    """递归比较公开契约；数值允许整数与等值浮点数互换，但拒绝布尔值。"""
    if isinstance(expected, dict):
        value = require_object(actual, path)
        assert_keys(value, set(expected), path)
        for key, expected_item in expected.items():
            assert_exact(value[key], expected_item, f"{path}.{key}")
        return

    if isinstance(expected, list):
        value = require_list(actual, path)
        if len(value) != len(expected):
            raise VerificationError(
                f"{path} 长度应为 {len(expected)}，实际为 {len(value)}"
            )
        for index, expected_item in enumerate(expected):
            assert_exact(value[index], expected_item, f"{path}[{index}]")
        return

    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if (
            isinstance(actual, bool)
            or not isinstance(actual, (int, float))
            or actual != expected
        ):
            raise VerificationError(f"{path} 应为 {expected!r}，实际为 {actual!r}")
        return

    if actual != expected or type(actual) is not type(expected):
        raise VerificationError(f"{path} 应为 {expected!r}，实际为 {actual!r}")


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


def run_cli(fixture_name: str, arguments: list[str]) -> dict[str, Any]:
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
    result = run_process(command, cwd=QUESTION_ROOT)
    if result.returncode != 0:
        detail = short_output(result.stderr) or short_output(result.stdout) or "无诊断信息"
        raise VerificationError(f"CLI 退出码为 {result.returncode}：{detail}")

    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise VerificationError(
            "CLI 标准输出必须只包含一个合法 JSON 文档："
            f"{error.msg}；输出为 {short_output(result.stdout)!r}"
        ) from error
    return require_object(output, "$")


def assert_transactions(
    output: dict[str, Any], expected: list[tuple[str, int]]
) -> None:
    transactions = require_list(output.get("transactions"), "$.transactions")
    if len(transactions) != len(expected):
        raise VerificationError(
            f"$.transactions 长度应为 {len(expected)}，实际为 {len(transactions)}"
        )

    actual_pairs: list[tuple[Any, Any]] = []
    for index, item in enumerate(transactions):
        transaction = require_object(item, f"$.transactions[{index}]")
        assert_keys(transaction, TRANSACTION_FIELDS, f"$.transactions[{index}]")
        actual_pairs.append((transaction.get("requestId"), transaction.get("latencyMs")))

        request_time = transaction.get("requestTimestampMs")
        response_time = transaction.get("responseTimestampMs")
        latency_ms = transaction.get("latencyMs")
        if any(isinstance(value, bool) for value in (request_time, response_time, latency_ms)):
            raise VerificationError(
                f"$.transactions[{index}] 的时间字段必须是数值，不能是布尔值"
            )
        if not all(isinstance(value, (int, float)) for value in (request_time, response_time, latency_ms)):
            raise VerificationError(f"$.transactions[{index}] 的时间字段必须是数值")
        if response_time - request_time != latency_ms:
            raise VerificationError(
                f"$.transactions[{index}].latencyMs 与响应、请求时间差不一致"
            )

    assert_exact(actual_pairs, expected, "$.transactions 的 requestId/latencyMs 顺序")


def assert_report(
    output: dict[str, Any],
    *,
    summary: dict[str, Any],
    transactions: list[tuple[str, int]],
    extra_top_level: set[str] | None = None,
) -> None:
    top_level = {"summary", "transactions"}
    if extra_top_level:
        top_level.update(extra_top_level)
    assert_keys(output, top_level, "$")
    assert_exact(output.get("summary"), summary, "$.summary")
    assert_transactions(output, transactions)


def check_cli_case(
    label: str,
    fixture_name: str,
    arguments: list[str],
    validator: Callable[[dict[str, Any]], None],
) -> None:
    try:
        output = run_cli(fixture_name, arguments)
        validator(output)
    except VerificationError as error:
        raise VerificationError(f"{label}：{error}") from error
    print(f"[通过] {label}")


def baseline_summary() -> dict[str, Any]:
    return {
        "completed": 12,
        "unmatched": 4,
        "invalid": 2,
        "latency": {"minMs": 20, "maxMs": 400, "avgMs": 150.0},
    }


def l1_summary() -> dict[str, Any]:
    return {
        "completed": 6,
        "unmatched": 0,
        "invalid": 0,
        "latency": {"minMs": 50, "maxMs": 300, "avgMs": 145.0},
    }


def l2_summary(*, percentiles: bool) -> dict[str, Any]:
    latency: dict[str, Any] = {"minMs": 10, "maxMs": 100, "avgMs": 50.0}
    if percentiles:
        latency.update({"p50Ms": 40, "p95Ms": 100, "p99Ms": 100})
    return {
        "completed": 7,
        "unmatched": 0,
        "invalid": 0,
        "latency": latency,
    }


def verify_baseline() -> None:
    def validate(output: dict[str, Any]) -> None:
        assert_report(
            output,
            summary=baseline_summary(),
            transactions=BASELINE_TRANSACTIONS,
        )

    check_cli_case("基线固定样例", "baseline.jsonl", [], validate)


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
    api_groups = [
        {
            "key": "lookup",
            "count": 1,
            "latency": {"minMs": 70, "maxMs": 70, "avgMs": 70.0},
        },
        {
            "key": "policy",
            "count": 2,
            "latency": {"minMs": 50, "maxMs": 150, "avgMs": 100.0},
        },
        {
            "key": "session",
            "count": 3,
            "latency": {"minMs": 100, "maxMs": 300, "avgMs": 200.0},
        },
    ]
    target_groups = [
        {
            "key": "nrf",
            "count": 1,
            "latency": {"minMs": 70, "maxMs": 70, "avgMs": 70.0},
        },
        {
            "key": "pcf",
            "count": 2,
            "latency": {"minMs": 50, "maxMs": 150, "avgMs": 100.0},
        },
        {
            "key": "smf",
            "count": 3,
            "latency": {"minMs": 100, "maxMs": 300, "avgMs": 200.0},
        },
    ]

    def validate_group(output: dict[str, Any], group_by: str, groups: list[dict[str, Any]]) -> None:
        assert_report(
            output,
            summary=l1_summary(),
            transactions=L1_TRANSACTIONS,
            extra_top_level={"groupBy", "groups"},
        )
        assert_exact(output.get("groupBy"), group_by, "$.groupBy")
        assert_exact(output.get("groups"), groups, "$.groups")

    check_cli_case(
        "L1 按 apiName 分组",
        "grouped-statistics.jsonl",
        ["--group-by", "apiName"],
        lambda output: validate_group(output, "apiName", api_groups),
    )
    check_cli_case(
        "L1 按 target 分组",
        "grouped-statistics.jsonl",
        ["--group-by", "target"],
        lambda output: validate_group(output, "target", target_groups),
    )


def verify_l2() -> None:
    slow_requests = {
        "thresholdMs": 100,
        "count": 2,
        "items": [
            {"requestId": "l2-r06", "latencyMs": 100},
            {"requestId": "l2-r07", "latencyMs": 100},
        ],
    }

    def validate_percentiles(output: dict[str, Any]) -> None:
        assert_report(
            output,
            summary=l2_summary(percentiles=True),
            transactions=L2_TRANSACTIONS,
        )

    def validate_slow_requests(output: dict[str, Any]) -> None:
        assert_report(
            output,
            summary=l2_summary(percentiles=False),
            transactions=L2_TRANSACTIONS,
            extra_top_level={"slowRequests"},
        )
        assert_exact(output.get("slowRequests"), slow_requests, "$.slowRequests")

    def validate_combined(output: dict[str, Any]) -> None:
        assert_report(
            output,
            summary=l2_summary(percentiles=True),
            transactions=L2_TRANSACTIONS,
            extra_top_level={"slowRequests"},
        )
        assert_exact(output.get("slowRequests"), slow_requests, "$.slowRequests")

    check_cli_case(
        "L2 分位数",
        "slow-response.jsonl",
        ["--percentiles"],
        validate_percentiles,
    )
    check_cli_case(
        "L2 慢请求",
        "slow-response.jsonl",
        ["--slow-threshold-ms", "100"],
        validate_slow_requests,
    )
    check_cli_case(
        "L2 分位数与慢请求组合",
        "slow-response.jsonl",
        ["--percentiles", "--slow-threshold-ms", "100"],
        validate_combined,
    )


def verify_l3() -> None:
    expected_summary = {
        "completed": 2,
        "unmatched": 1,
        "invalid": 0,
        "latency": {"minMs": 120, "maxMs": 150, "avgMs": 135.0},
        "timedOut": 1,
        "ignoredDuplicates": 1,
        "lateResponses": 1,
    }
    expected_timeouts = [
        {
            "requestId": "l3-r2",
            "apiName": "create-session",
            "target": "smf",
            "requestTimestampMs": 2000,
            "deadlineMs": 7000,
        }
    ]

    def validate(output: dict[str, Any]) -> None:
        assert_report(
            output,
            summary=expected_summary,
            transactions=[("l3-r1", 120), ("l3-r4", 150)],
            extra_top_level={"timeouts"},
        )
        assert_exact(output.get("timeouts"), expected_timeouts, "$.timeouts")

    check_cli_case(
        "L3 乱序、去重与超时",
        "disorder-timeout.jsonl",
        ["--timeout-ms", "5000", "--now-ms", "10000"],
        validate,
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
    except Exception as error:  # 防止环境异常被误认为验证通过。
        print(f"[失败] 验证脚本执行异常：{error}", file=sys.stderr)
        return 1

    print(
        f"[完成] {args.level} 公开验证全部通过。"
        "公开样例通过不代表隐藏验收全部通过，请继续补充边界测试。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
