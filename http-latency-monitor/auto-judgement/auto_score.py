"""Black-box scorer for the HTTP latency monitor question.

The scorer invokes only the documented Python CLI and never inspects candidate
source.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence


class CaseFailure(AssertionError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CaseFailure(message)


def equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise CaseFailure(f"{label}: expected {expected!r}, got {actual!r}")


def require_cli_error(invocation: "Invocation", label: str) -> None:
    require(invocation.process.returncode != 0, f"{label} must exit non-zero")
    require(bool(invocation.process.stderr.strip()), f"{label} must explain the error on stderr")


def request(
    request_id: str,
    timestamp_ms: int,
    *,
    message_id: str | None = None,
    method: str = "GET",
    api_name: str = "query",
    source: str = "client",
    target: str = "service",
) -> dict[str, Any]:
    return {
        "messageId": message_id or f"{request_id}-q",
        "requestId": request_id,
        "type": "request",
        "timestampMs": timestamp_ms,
        "method": method,
        "apiName": api_name,
        "source": source,
        "target": target,
    }


def response(
    request_id: str,
    timestamp_ms: int,
    status_code: int = 200,
    *,
    message_id: str | None = None,
) -> dict[str, Any]:
    return {
        "messageId": message_id or f"{request_id}-s",
        "requestId": request_id,
        "type": "response",
        "timestampMs": timestamp_ms,
        "statusCode": status_code,
    }


def pair(
    request_id: str,
    start: int,
    latency: int,
    status: int = 200,
    *,
    api_name: str = "query",
    target: str = "service",
) -> list[dict[str, Any]]:
    return [
        request(request_id, start, api_name=api_name, target=target),
        response(request_id, start + latency, status),
    ]


@dataclass
class Invocation:
    process: subprocess.CompletedProcess[str]
    elapsed_seconds: float


class CliRunner:
    def __init__(self, target: Path) -> None:
        self.target = target.resolve()
        if (self.target / "main.py").is_file():
            self.command = [sys.executable, str(self.target / "main.py")]
            self.runtime = "python"
        else:
            raise RuntimeError("target must contain the Python entry point main.py")

    @staticmethod
    def _write_jsonl(path: Path, records: Iterable[dict[str, Any] | str]) -> None:
        lines: list[str] = []
        for record in records:
            if isinstance(record, str):
                lines.append(record)
            else:
                lines.append(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                )
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    def invoke(
        self,
        records: Iterable[dict[str, Any] | str],
        extra_args: Sequence[str] = (),
    ) -> Invocation:
        with tempfile.TemporaryDirectory(prefix="http-latency-score-") as temp:
            input_path = Path(temp) / "input.jsonl"
            self._write_jsonl(input_path, records)
            started = time.monotonic()
            process = subprocess.run(
                [
                    *self.command,
                    "analyze",
                    "--input",
                    str(input_path),
                    *extra_args,
                ],
                cwd=self.target,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            return Invocation(process, time.monotonic() - started)

    def run(
        self,
        records: Iterable[dict[str, Any] | str],
        extra_args: Sequence[str] = (),
    ) -> tuple[dict[str, Any], float]:
        invocation = self.invoke(records, extra_args)
        process = invocation.process
        if process.returncode != 0:
            raise CaseFailure(
                f"CLI exited {process.returncode}; stderr={process.stderr.strip()!r}"
            )
        try:
            output = json.loads(process.stdout)
        except json.JSONDecodeError as exc:
            raise CaseFailure(
                f"stdout is not one JSON document: {process.stdout[:300]!r}"
            ) from exc
        require(isinstance(output, dict), "top-level JSON must be an object")
        return output, invocation.elapsed_seconds


def summary(output: dict[str, Any]) -> dict[str, Any]:
    value = output.get("summary")
    require(isinstance(value, dict), "summary must be an object")
    return value


def latency(output: dict[str, Any]) -> dict[str, Any]:
    value = summary(output).get("latency")
    require(isinstance(value, dict), "summary.latency must be an object")
    return value


def transactions(output: dict[str, Any]) -> list[dict[str, Any]]:
    value = output.get("transactions")
    require(isinstance(value, list), "transactions must be an array")
    require(all(isinstance(item, dict) for item in value), "each transaction must be an object")
    return value


def check_report_schema(
    output: dict[str, Any],
    *,
    top_level_extra: Iterable[str] = (),
    summary_extra: Iterable[str] = (),
    latency_extra: Iterable[str] = (),
) -> None:
    """Require exactly the fields documented for the selected CLI mode."""

    equal(
        set(output),
        {"summary", "transactions", *top_level_extra},
        "top-level fields",
    )
    equal(
        set(summary(output)),
        {"completed", "unmatched", "invalid", "latency", *summary_extra},
        "summary fields",
    )
    equal(
        set(latency(output)),
        {"minMs", "maxMs", "avgMs", *latency_extra},
        "summary.latency fields",
    )


def check_core_counts(
    output: dict[str, Any], *, completed: int, unmatched: int, invalid: int
) -> None:
    check_report_schema(output)
    value = summary(output)
    equal(value.get("completed"), completed, "summary.completed")
    equal(value.get("unmatched"), unmatched, "summary.unmatched")
    equal(value.get("invalid"), invalid, "summary.invalid")
    equal(len(transactions(output)), completed, "transaction count")


def baseline_statistics(runner: CliRunner) -> None:
    records: list[dict[str, Any] | str] = []
    records += pair("base-a", 1000, 120, 201, api_name="create", target="smf")
    records += pair("base-b", 1300, 80, 503, api_name="policy", target="pcf")
    records.append(request("base-pending", 1500))
    records.append(response("base-orphan", 1600, 200))
    records.append("{not-json")
    output, _ = runner.run(records)
    check_core_counts(output, completed=2, unmatched=2, invalid=1)
    equal(latency(output), {"minMs": 80, "maxMs": 120, "avgMs": 100.0}, "latency")

    rounding_records: list[dict[str, Any]] = []
    for index, delay in enumerate((1, 0, 0, 0, 0, 0, 0, 0)):
        rounding_records += pair(f"round-{index}", 2000 + index * 10, delay)
    rounded, _ = runner.run(rounding_records)
    equal(latency(rounded).get("avgMs"), 0.13, "decimal half-up average")


def baseline_transaction_schema(runner: CliRunner) -> None:
    output, _ = runner.run(
        pair("schema", 2000, 0, 503, api_name="health", target="nrf")
    )
    check_core_counts(output, completed=1, unmatched=0, invalid=0)
    item = transactions(output)[0]
    expected_keys = {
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
    equal(set(item), expected_keys, "transaction fields")
    equal(item["requestId"], "schema", "transaction.requestId")
    equal(item["statusCode"], 503, "4xx/5xx response must still complete")
    equal(item["latencyMs"], 0, "zero latency")
    equal(latency(output), {"minMs": 0, "maxMs": 0, "avgMs": 0.0}, "zero latency stats")


def baseline_invalid_and_early_response(runner: CliRunner) -> None:
    records: list[dict[str, Any] | str] = [
        "",
        request("early", 100),
        response("early", 90),
        "{broken",
        {
            "messageId": "bad-status",
            "requestId": "bad-status",
            "type": "response",
            "timestampMs": 200,
            "statusCode": 99,
        },
    ]
    output, _ = runner.run(records)
    check_core_counts(output, completed=0, unmatched=2, invalid=2)
    equal(
        latency(output),
        {"minMs": None, "maxMs": None, "avgMs": None},
        "empty latency after invalid input",
    )


def baseline_empty(runner: CliRunner) -> None:
    output, _ = runner.run([])
    check_core_counts(output, completed=0, unmatched=0, invalid=0)
    equal(
        latency(output),
        {"minMs": None, "maxMs": None, "avgMs": None},
        "empty latency",
    )


def l1_records() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    specs = [
        ("g1", 1000, 100, 200, "session", "smf"),
        ("g2", 1200, 200, 500, "session", "smf"),
        ("g3", 1500, 50, 204, "policy", "pcf"),
        ("g4", 1600, 150, 404, "policy", "pcf"),
        ("g5", 1800, 70, 302, "lookup", "nrf"),
        ("g6", 2000, 300, 201, "session", "smf"),
    ]
    for request_id, start, delay, status, api_name, target in specs:
        records += pair(
            request_id,
            start,
            delay,
            status,
            api_name=api_name,
            target=target,
        )
    return records


def groups_by_key(output: dict[str, Any], group_by: str) -> dict[str, dict[str, Any]]:
    check_report_schema(output, top_level_extra={"groupBy", "groups"})
    equal(output.get("groupBy"), group_by, "groupBy")
    values = output.get("groups")
    require(isinstance(values, list), "groups must be an array")
    require(all(isinstance(item, dict) for item in values), "each group must be an object")
    keys = [item.get("key") for item in values]
    equal(keys, sorted(keys), "groups key order")
    require(len(set(keys)) == len(keys), "group keys must be unique")
    return {item["key"]: item for item in values}


def check_group(
    item: dict[str, Any],
    *,
    count: int,
    min_ms: int,
    max_ms: int,
    avg_ms: float,
) -> None:
    equal(
        set(item),
        {"key", "count", "latency"},
        "group fields",
    )
    equal(item.get("count"), count, "group.count")
    equal(
        item.get("latency"),
        {"minMs": min_ms, "maxMs": max_ms, "avgMs": avg_ms},
        "group.latency",
    )


def l1_api_name(runner: CliRunner) -> None:
    output, _ = runner.run(l1_records(), ["--group-by", "apiName"])
    groups = groups_by_key(output, "apiName")
    equal(set(groups), {"lookup", "policy", "session"}, "apiName group keys")
    check_group(
        groups["session"],
        count=3,
        min_ms=100,
        max_ms=300,
        avg_ms=200.0,
    )


def l1_target(runner: CliRunner) -> None:
    output, _ = runner.run(l1_records(), ["--group-by", "target"])
    groups = groups_by_key(output, "target")
    equal(set(groups), {"nrf", "pcf", "smf"}, "target group keys")
    check_group(
        groups["pcf"],
        count=2,
        min_ms=50,
        max_ms=150,
        avg_ms=100.0,
    )


def l1_completed_transactions_only(runner: CliRunner) -> None:
    records: list[dict[str, Any] | str] = [*l1_records()]
    records.extend(
        [
            request("pending", 3000, api_name="must-not-be-grouped"),
            response("orphan", 3100),
            "{broken-json",
        ]
    )
    output, _ = runner.run(records, ["--group-by", "apiName"])
    groups = groups_by_key(output, "apiName")
    require("must-not-be-grouped" not in groups, "unmatched request entered a group")
    equal(sum(item["count"] for item in groups.values()), 6, "grouped completed count")
    equal(summary(output).get("unmatched"), 2, "unmatched remains in summary")
    equal(summary(output).get("invalid"), 1, "invalid remains in summary")


def l1_empty_and_invalid_key(runner: CliRunner) -> None:
    output, _ = runner.run([], ["--group-by", "apiName"])
    equal(output.get("groups"), [], "empty groups")
    invocation = runner.invoke([], ["--group-by", "method"])
    require_cli_error(invocation, "invalid group key")


def l2_records() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for index, delay in enumerate((10, 20, 30, 40, 50, 100, 100), start=1):
        records += pair(f"slow-{index:02d}", index * 1000, delay)
    return records


def l2_percentiles(runner: CliRunner) -> None:
    output, _ = runner.run(l2_records(), ["--percentiles"])
    check_report_schema(
        output, latency_extra={"p50Ms", "p95Ms", "p99Ms"}
    )
    values = latency(output)
    equal(values.get("p50Ms"), 40, "p50 nearest-rank")
    equal(values.get("p95Ms"), 100, "p95 nearest-rank")
    equal(values.get("p99Ms"), 100, "p99 nearest-rank")


def slow_requests(output: dict[str, Any]) -> dict[str, Any]:
    value = output.get("slowRequests")
    require(isinstance(value, dict), "slowRequests must be an object")
    equal(set(value), {"thresholdMs", "count", "items"}, "slowRequests fields")
    items = value.get("items")
    require(isinstance(items, list), "slowRequests.items must be an array")
    for item in items:
        require(isinstance(item, dict), "slow request item must be an object")
        equal(set(item), {"requestId", "latencyMs"}, "slow request item fields")
    return value


def l2_threshold_inclusive(runner: CliRunner) -> None:
    output, _ = runner.run(l2_records(), ["--slow-threshold-ms", "50"])
    check_report_schema(output, top_level_extra={"slowRequests"})
    value = slow_requests(output)
    equal(value.get("thresholdMs"), 50, "thresholdMs")
    equal(value.get("count"), 3, "slow count includes threshold")
    equal(
        [(item["requestId"], item["latencyMs"]) for item in value["items"]],
        [("slow-06", 100), ("slow-07", 100), ("slow-05", 50)],
        "slow item order",
    )


def l2_top_five(runner: CliRunner) -> None:
    output, _ = runner.run(l2_records(), ["--slow-threshold-ms", "20"])
    check_report_schema(output, top_level_extra={"slowRequests"})
    value = slow_requests(output)
    equal(value.get("count"), 6, "slow count before top-five truncation")
    equal(len(value["items"]), 5, "top-five size")
    equal(
        [item["requestId"] for item in value["items"]],
        ["slow-06", "slow-07", "slow-05", "slow-04", "slow-03"],
        "top-five stable order",
    )


def l2_boundaries(runner: CliRunner) -> None:
    output, _ = runner.run([], ["--percentiles", "--slow-threshold-ms", "0"])
    check_report_schema(
        output,
        top_level_extra={"slowRequests"},
        latency_extra={"p50Ms", "p95Ms", "p99Ms"},
    )
    values = latency(output)
    equal(values.get("p50Ms"), None, "empty p50")
    equal(values.get("p95Ms"), None, "empty p95")
    equal(values.get("p99Ms"), None, "empty p99")
    slow = slow_requests(output)
    equal(slow.get("count"), 0, "empty slow count")
    equal(slow.get("items"), [], "empty slow items")

    one, _ = runner.run(pair("single", 100, 7), ["--percentiles"])
    equal(
        [latency(one).get(key) for key in ("p50Ms", "p95Ms", "p99Ms")],
        [7, 7, 7],
        "single-sample percentiles",
    )
    invalid = runner.invoke([], ["--slow-threshold-ms", "-1"])
    require_cli_error(invalid, "negative threshold")
    non_integer = runner.invoke([], ["--slow-threshold-ms", "1.5"])
    require_cli_error(non_integer, "non-integer threshold")


def check_l3_summary(
    output: dict[str, Any],
    *,
    completed: int,
    timed_out: int,
    unmatched: int,
    invalid: int,
    duplicates: int,
    late: int,
) -> None:
    check_report_schema(
        output,
        top_level_extra={"timeouts"},
        summary_extra={"timedOut", "ignoredDuplicates", "lateResponses"},
    )
    value = summary(output)
    equal(value.get("completed"), completed, "summary.completed")
    equal(value.get("timedOut"), timed_out, "summary.timedOut")
    equal(value.get("unmatched"), unmatched, "summary.unmatched")
    equal(value.get("invalid"), invalid, "summary.invalid")
    equal(value.get("ignoredDuplicates"), duplicates, "summary.ignoredDuplicates")
    equal(value.get("lateResponses"), late, "summary.lateResponses")
    equal(len(transactions(output)), completed, "L3 transaction count")
    values = output.get("timeouts")
    require(isinstance(values, list), "timeouts must be an array")
    equal(len(values), timed_out, "timeout item count")


def l3_out_of_order_and_dedup(runner: CliRunner) -> None:
    early = response("order", 1120, 200, message_id="order-response")
    records = [
        {
            "messageId": "order-response",
            "requestId": "order",
            "type": "response",
            "timestampMs": 1120,
        },
        early,
        dict(early),
        request("order", 1000, message_id="order-request", target="smf"),
    ]
    output, _ = runner.run(records, ["--timeout-ms", "5000", "--now-ms", "10000"])
    check_l3_summary(
        output,
        completed=1,
        timed_out=0,
        unmatched=0,
        invalid=1,
        duplicates=1,
        late=0,
    )
    equal(transactions(output)[0]["latencyMs"], 120, "out-of-order latency")


def l3_timeout_and_late_response(runner: CliRunner) -> None:
    records = [
        request("late", 1000, api_name="create", target="smf"),
        response("late", 7001, 504),
    ]
    output, _ = runner.run(records, ["--timeout-ms", "5000", "--now-ms", "10000"])
    check_l3_summary(
        output,
        completed=0,
        timed_out=1,
        unmatched=0,
        invalid=0,
        duplicates=0,
        late=1,
    )
    item = output["timeouts"][0]
    equal(
        item,
        {
            "requestId": "late",
            "apiName": "create",
            "target": "smf",
            "requestTimestampMs": 1000,
            "deadlineMs": 6000,
        },
        "timeout item",
    )
    equal(
        latency(output),
        {"minMs": None, "maxMs": None, "avgMs": None},
        "timeouts excluded from latency",
    )


def l3_boundaries_and_unique_result(runner: CliRunner) -> None:
    records: list[dict[str, Any]] = []
    records += pair("boundary-complete", 1000, 5000)
    records.append(request("boundary-timeout", 5000, api_name="policy", target="pcf"))
    records.append(request("late-at-boundary", 2000, api_name="session", target="smf"))
    records.append(response("late-at-boundary", 7001, 504))
    output, _ = runner.run(records, ["--timeout-ms", "5000", "--now-ms", "10000"])
    check_l3_summary(
        output,
        completed=1,
        timed_out=2,
        unmatched=0,
        invalid=0,
        duplicates=0,
        late=1,
    )
    completed_ids = {item["requestId"] for item in transactions(output)}
    timeout_ids = {item["requestId"] for item in output["timeouts"]}
    require(completed_ids.isdisjoint(timeout_ids), "one requestId produced two final results")
    equal(completed_ids, {"boundary-complete"}, "completion boundary is inclusive")
    equal(
        timeout_ids,
        {"boundary-timeout", "late-at-boundary"},
        "now equal to deadline times out and late response stays timed out",
    )
    zero, _ = runner.run(
        pair("zero-timeout", 1000, 0),
        ["--timeout-ms", "0", "--now-ms", "1000"],
    )
    check_l3_summary(
        zero,
        completed=1,
        timed_out=0,
        unmatched=0,
        invalid=0,
        duplicates=0,
        late=0,
    )
    equal(transactions(zero)[0]["latencyMs"], 0, "zero-timeout boundary")

    invalid_argument_sets = [
        (["--timeout-ms", "5000"], "missing --now-ms"),
        (["--now-ms", "10000"], "missing --timeout-ms"),
        (["--timeout-ms", "-1", "--now-ms", "10000"], "negative timeout"),
        (["--timeout-ms", "5000", "--now-ms", "-1"], "negative now"),
        (["--timeout-ms", "x", "--now-ms", "10000"], "non-integer timeout"),
        (["--timeout-ms", "5000", "--now-ms", "x"], "non-integer now"),
    ]
    for arguments, label in invalid_argument_sets:
        invocation = runner.invoke([], arguments)
        require_cli_error(invocation, label)


def l3_stable_order_unmatched_and_no_sleep(runner: CliRunner) -> None:
    records = [
        response("orphan", 400, 200),
        request("pending", 9000),
        request("too-early", 6000),
        response("too-early", 5999),
        response("second", 2300, 200),
        request("second", 2000),
        request("timeout-b", 4000, api_name="b", target="smf"),
        request("timeout-a", 3000, api_name="a", target="pcf"),
        response("first", 1200, 200),
        request("first", 1000),
    ]
    output, _ = runner.run(
        records, ["--timeout-ms", "5000", "--now-ms", "10000"]
    )
    check_l3_summary(
        output,
        completed=2,
        timed_out=2,
        unmatched=4,
        invalid=0,
        duplicates=0,
        late=0,
    )
    equal(
        [item["requestId"] for item in transactions(output)],
        ["first", "second"],
        "enhanced transaction order",
    )
    equal(
        [item["requestId"] for item in output["timeouts"]],
        ["timeout-a", "timeout-b"],
        "timeout order",
    )




def baseline_zero_latency(runner: CliRunner) -> None:
    output, _ = runner.run(pair("zero", 1000, 0, 204))
    check_core_counts(output, completed=1, unmatched=0, invalid=0)
    item = transactions(output)[0]
    equal(item["latencyMs"], 0, "zero latency transaction")
    equal(latency(output), {"minMs": 0, "maxMs": 0, "avgMs": 0.0}, "zero latency stats")


def baseline_all_invalid(runner: CliRunner) -> None:
    records: list[dict[str, Any] | str] = [
        "{not-json",
        {"messageId": "", "requestId": "r1", "type": "request", "timestampMs": 100},
        {"messageId": "m1", "requestId": "r1", "type": "response", "timestampMs": 100},
        [],
    ]
    output, _ = runner.run(records)
    check_core_counts(output, completed=0, unmatched=0, invalid=4)
    equal(
        latency(output),
        {"minMs": None, "maxMs": None, "avgMs": None},
        "all invalid latency",
    )

BASELINE_CASES: list[tuple[str, Callable[[CliRunner], None]]] = [
    ("baseline statistics and unmatched records", baseline_statistics),
    ("baseline transaction schema and HTTP failures", baseline_transaction_schema),
    ("baseline invalid input and early response", baseline_invalid_and_early_response),
    ("baseline empty input", baseline_empty),
    ("baseline zero latency", baseline_zero_latency),
    ("baseline all invalid input", baseline_all_invalid),
]



def l1_invalid_group_key_stderr(runner: CliRunner) -> None:
    invocation = runner.invoke([], ["--group-by", "method"])
    require_cli_error(invocation, "invalid group key must exit non-zero")
    require(
        "method" in invocation.process.stderr.lower()
        or "group" in invocation.process.stderr.lower(),
        "stderr should mention the invalid group key",
    )


def l1_empty_groups_with_unmatched(runner: CliRunner) -> None:
    records = [
        request("pending", 1000, api_name="only-request"),
        response("orphan", 1100),
    ]
    output, _ = runner.run(records, ["--group-by", "apiName"])
    groups = groups_by_key(output, "apiName")
    equal(groups, {}, "only unmatched requests/responses produce no groups")
    equal(summary(output).get("completed"), 0, "completed is zero")
    equal(summary(output).get("unmatched"), 2, "unmatched counts both messages")


def l2_zero_threshold(runner: CliRunner) -> None:
    records = pair("a", 1000, 0) + pair("b", 2000, 5)
    output, _ = runner.run(records, ["--slow-threshold-ms", "0"])
    check_report_schema(output, top_level_extra={"slowRequests"})
    value = slow_requests(output)
    equal(value.get("thresholdMs"), 0, "zero threshold preserved")
    equal(value.get("count"), 2, "zero threshold includes all completed transactions")
    equal(len(value["items"]), 2, "items includes all when count <= 5")


def l2_single_sample_percentiles(runner: CliRunner) -> None:
    output, _ = runner.run(pair("single", 1000, 42), ["--percentiles"])
    check_report_schema(output, latency_extra={"p50Ms", "p95Ms", "p99Ms"})
    equal(latency(output).get("p50Ms"), 42, "single sample p50")
    equal(latency(output).get("p95Ms"), 42, "single sample p95")
    equal(latency(output).get("p99Ms"), 42, "single sample p99")


def l3_duplicate_with_first_invalid(runner: CliRunner) -> None:
    """An invalid record with a messageId must not block a later valid record with the same id."""
    records = [
        {"messageId": "dup", "requestId": "r1", "type": "response", "timestampMs": 100},
        request("r1", 1000, message_id="dup"),
        response("r1", 1100, 200, message_id="dup-s"),
    ]
    output, _ = runner.run(records, ["--timeout-ms", "5000", "--now-ms", "10000"])
    check_l3_summary(
        output,
        completed=1,
        timed_out=0,
        unmatched=0,
        invalid=1,
        duplicates=0,
        late=0,
    )


def l3_orphan_response_only(runner: CliRunner) -> None:
    records = [response("only", 1000, 200)]
    output, _ = runner.run(records, ["--timeout-ms", "5000", "--now-ms", "10000"])
    check_l3_summary(
        output,
        completed=0,
        timed_out=0,
        unmatched=1,
        invalid=0,
        duplicates=0,
        late=0,
    )

LEVEL_CASES: dict[str, list[tuple[str, Callable[[CliRunner], None]]]] = {
    "L1": [
        ("L1 group by apiName", l1_api_name),
        ("L1 group by target", l1_target),
        ("L1 completed transactions only", l1_completed_transactions_only),
        ("L1 empty groups and invalid key", l1_empty_and_invalid_key),
        ("L1 invalid group key explains on stderr", l1_invalid_group_key_stderr),
        ("L1 empty groups with only unmatched records", l1_empty_groups_with_unmatched),
    ],
    "L2": [
        ("L2 nearest-rank percentiles", l2_percentiles),
        ("L2 inclusive slow threshold", l2_threshold_inclusive),
        ("L2 top five and deterministic ties", l2_top_five),
        ("L2 empty, single sample, and invalid threshold", l2_boundaries),
        ("L2 zero slow threshold", l2_zero_threshold),
        ("L2 single sample percentiles", l2_single_sample_percentiles),
    ],
    "L3": [
        ("L3 out-of-order correlation and message dedup", l3_out_of_order_and_dedup),
        ("L3 timeout and late response", l3_timeout_and_late_response),
        ("L3 inclusive boundaries and unique result", l3_boundaries_and_unique_result),
        ("L3 stable output, unmatched records, and fake clock", l3_stable_order_unmatched_and_no_sleep),
        ("L3 duplicate id with first record invalid", l3_duplicate_with_first_invalid),
        ("L3 orphan response only", l3_orphan_response_only),
    ],
}

LEVEL_ORDER = ("L1", "L2", "L3")
STAGE_WEIGHTS = {
    "baseline": 1.0,
    "L1": 1.5,
    "L2": 2.5,
    "L3": 2.5,
}


def safe_text(value: object) -> str:
    return str(value).encode("ascii", "backslashreplace").decode("ascii")


def run_case(
    runner: CliRunner, name: str, function: Callable[[CliRunner], None]
) -> tuple[bool, str]:
    try:
        function(runner)
        return True, ""
    except (CaseFailure, subprocess.TimeoutExpired) as exc:
        return False, safe_text(exc)
    except Exception as exc:  # keep one broken case from hiding the rest
        return False, f"unexpected {type(exc).__name__}: {safe_text(exc)}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Python candidate directory")
    parser.add_argument(
        "--level", required=True, choices=["baseline", "auto", "L1", "L2", "L3"]
    )
    args = parser.parse_args()

    try:
        runner = CliRunner(args.project)
    except RuntimeError as exc:
        print(f"Configuration error: {safe_text(exc)}", file=sys.stderr)
        return 2

    print(f"Runtime: {runner.runtime}")
    print(f"Target: {runner.target}")
    print(f"Target level: {args.level}")

    if args.level == "baseline":
        stage_names = ["baseline"]
        max_score = len(BASELINE_CASES) * 2.5
    elif args.level == "auto":
        stage_names = ["baseline", *LEVEL_ORDER]
        max_score = 30.0
    else:
        target_index = LEVEL_ORDER.index(args.level)
        stage_names = ["baseline", *LEVEL_ORDER[: target_index + 1]]
        max_score = 10.0 * (target_index + 1)

    score = 0.0
    failed = 0
    passed_count = 0
    skipped = 0
    prerequisites_passed = True
    achieved_level = "none"
    target_reached = False

    for stage_name in stage_names:
        stage_cases = (
            BASELINE_CASES if stage_name == "baseline" else LEVEL_CASES[stage_name]
        )
        if args.level == "baseline":
            weight = 2.5
        elif args.level == "auto":
            stage_totals = {"baseline": 4.0, "L1": 6.0, "L2": 10.0, "L3": 10.0}
            weight = stage_totals[stage_name] / len(stage_cases)
        else:
            weight = STAGE_WEIGHTS[stage_name]
        stage_max = len(stage_cases) * weight

        if not prerequisites_passed:
            skipped += len(stage_cases)
            print(
                f"[STAGE SKIP] {stage_name}: requires the previous stage to pass"
            )
            continue

        print(f"\nStage {stage_name}:")
        stage_score = 0.0
        stage_failed = 0
        for name, function in stage_cases:
            passed, detail = run_case(runner, name, function)
            if passed:
                passed_count += 1
                score += weight
                stage_score += weight
                print(f"[PASS] {name} (+{weight:g})")
            else:
                failed += 1
                stage_failed += 1
                print(f"[FAIL] {name} (+0/{weight:g})")
                print(f"       {detail}")

        if stage_failed == 0:
            achieved_level = stage_name
            target_reached = stage_name == args.level
            print(f"[STAGE PASS] {stage_name}: {stage_score:g}/{stage_max:g}")
        else:
            prerequisites_passed = False
            print(f"[STAGE FAIL] {stage_name}: {stage_score:g}/{stage_max:g}")

    if args.level == "auto":
        required_reached = achieved_level in LEVEL_ORDER
        result_text = "reached" if required_reached else "not reached"
        result_label = f"required L1 {result_text}"
        success = required_reached
    else:
        result_text = "reached" if target_reached else "not reached"
        result_label = f"target {args.level} {result_text}"
        success = target_reached

    print(f"\nScore: {score:g}/{max_score:g}")
    print(f"Achieved level: {achieved_level}")
    print(f"Cases: {passed_count} passed, {failed} failed, {skipped} skipped")
    print(f"Result: {result_label}")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
