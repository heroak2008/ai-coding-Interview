"""Print deterministic HTTP message fixtures as JSONL for maintainer use.

This helper deliberately writes only to stdout. Redirect it to a file when a
fixture needs to be regenerated.
"""

from __future__ import annotations

import argparse
import json
from typing import Any


def request(
    message_id: str,
    request_id: str,
    timestamp_ms: int,
    method: str,
    api_name: str,
    source: str = "client",
    target: str = "service",
) -> dict[str, Any]:
    return {
        "messageId": message_id,
        "requestId": request_id,
        "type": "request",
        "timestampMs": timestamp_ms,
        "method": method,
        "apiName": api_name,
        "source": source,
        "target": target,
    }


def response(
    message_id: str, request_id: str, timestamp_ms: int, status_code: int
) -> dict[str, Any]:
    return {
        "messageId": message_id,
        "requestId": request_id,
        "type": "response",
        "timestampMs": timestamp_ms,
        "statusCode": status_code,
    }


def pair(
    prefix: str,
    request_id: str,
    start: int,
    latency: int,
    status: int,
    api_name: str,
    target: str,
    method: str = "GET",
    source: str = "client",
) -> list[dict[str, Any]]:
    return [
        request(f"{prefix}-q", request_id, start, method, api_name, source, target),
        response(f"{prefix}-s", request_id, start + latency, status),
    ]


def baseline() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    values = [
        ("001", 1000, 120, 201, "create-session", "ue-app", "smf", "POST"),
        ("002", 1100, 40, 200, "query-session", "ue-app", "smf", "GET"),
        ("003", 1200, 300, 503, "create-policy", "policy-client", "pcf", "POST"),
        ("004", 1300, 80, 204, "delete-session", "ue-app", "smf", "DELETE"),
        ("005", 1400, 20, 302, "discover-service", "nf-client", "nrf", "GET"),
        ("006", 1500, 160, 200, "authenticate-device", "access-gateway", "ausf", "POST"),
        ("007", 1600, 100, 404, "query-subscriber", "session-client", "udm", "GET"),
        ("008", 1700, 400, 504, "update-session", "ue-app", "smf", "PATCH"),
        ("009", 1800, 60, 409, "update-policy", "policy-client", "pcf", "PUT"),
        ("010", 1900, 140, 200, "query-location", "mobility-client", "udm", "GET"),
        ("011", 2000, 180, 502, "notify-event", "event-producer", "amf", "POST"),
        ("012", 2100, 200, 429, "authorize-service", "api-client", "nef", "POST"),
    ]
    for suffix, start, latency, status, api_name, source, target, method in values:
        records += pair(
            f"msg-{suffix}",
            f"req-{suffix}",
            start,
            latency,
            status,
            api_name,
            target,
            method=method,
            source=source,
        )

    records += [
        request(
            "msg-013-q",
            "req-pending-001",
            2400,
            "GET",
            "discover-slice",
            "slice-client",
            "nssf",
        ),
        request(
            "msg-014-q",
            "req-pending-002",
            2450,
            "GET",
            "query-device",
            "session-client",
            "udm",
        ),
        response("msg-015-s", "req-orphan-001", 2500, 200),
        response("msg-016-s", "req-orphan-002", 2550, 502),
    ]
    records.sort(key=lambda record: record["timestampMs"])

    records.append(
        {
            "messageId": "msg-invalid-001",
            "requestId": "req-invalid-001",
            "type": "response",
            "statusCode": 200,
        }
    )
    records.append(
        {
            "messageId": "msg-invalid-002",
            "requestId": "req-invalid-002",
            "type": "response",
            "timestampMs": 2600,
            "statusCode": 700,
        }
    )
    return records


def grouped_statistics() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    values = [
        ("r1", 1000, 100, 200, "session", "smf", "POST"),
        ("r2", 1200, 200, 500, "session", "smf", "POST"),
        ("r3", 1500, 50, 204, "policy", "pcf", "POST"),
        ("r4", 1600, 150, 404, "policy", "pcf", "GET"),
        ("r5", 1800, 70, 302, "lookup", "nrf", "GET"),
        ("r6", 2000, 300, 201, "session", "smf", "POST"),
    ]
    for suffix, start, latency, status, api_name, target, method in values:
        records += pair(
            f"l1-{suffix}", f"l1-{suffix}", start, latency, status, api_name, target, method
        )
    return records


def slow_response() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for index, latency in enumerate((10, 20, 30, 40, 50, 100, 100), start=1):
        suffix = f"r{index:02d}"
        start = 1000 + (index - 1) * 100
        records += pair(
            f"l2-{suffix}", f"l2-{suffix}", start, latency, 200, "query", "service"
        )
    return records


def disorder() -> list[dict[str, Any]]:
    early = response("l3-r1-s", "l3-r1", 1120, 200)
    return [
        early,
        dict(early),
        request("l3-r1-q", "l3-r1", 1000, "GET", "query-session", "client", "smf"),
        request("l3-r2-q", "l3-r2", 2000, "POST", "create-session", "client", "smf"),
        response("l3-r2-s", "l3-r2", 8001, 504),
        request("l3-r3-q", "l3-r3", 7000, "GET", "discover-service", "client", "nrf"),
        response("l3-r4-s", "l3-r4", 7350, 204),
        request("l3-r4-q", "l3-r4", 7200, "DELETE", "delete-policy", "client", "pcf"),
    ]


SCENARIOS = {
    "baseline": baseline,
    "grouped-statistics": grouped_statistics,
    "slow-response": slow_response,
    "disorder": disorder,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="baseline")
    args = parser.parse_args()

    for record in SCENARIOS[args.scenario]():
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
