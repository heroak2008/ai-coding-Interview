from __future__ import annotations

import unittest

from models.message import parse_message
from services.analyzer import analyze


def request(
    message_id: str, request_id: str, timestamp_ms: int
) -> dict[str, object]:
    return {
        "messageId": message_id,
        "requestId": request_id,
        "type": "request",
        "timestampMs": timestamp_ms,
        "method": "POST",
        "apiName": "create-session",
        "source": "amf",
        "target": "smf",
    }


def response(
    message_id: str, request_id: str, timestamp_ms: int, status_code: int = 200
) -> dict[str, object]:
    return {
        "messageId": message_id,
        "requestId": request_id,
        "type": "response",
        "timestampMs": timestamp_ms,
        "statusCode": status_code,
    }


class AnalyzerTests(unittest.TestCase):
    def test_correlates_in_order_messages_and_calculates_summary(self) -> None:
        records = [
            request("m1", "r1", 1000),
            request("m2", "r2", 1100),
            response("m3", "r1", 1120, 201),
            response("m4", "r2", 1161, 503),
            request("m5", "r3", 1200),
            response("m6", "missing", 1250, 404),
        ]
        result = analyze([parse_message(record) for record in records], invalid_count=2)

        self.assertEqual(
            {
                "completed": 2,
                "unmatched": 2,
                "invalid": 2,
                "latency": {"minMs": 61, "maxMs": 120, "avgMs": 90.5},
            },
            result["summary"],
        )
        self.assertEqual(["r1", "r2"], [item["requestId"] for item in result["transactions"]])
        self.assertEqual(503, result["transactions"][1]["statusCode"])
        self.assertEqual(
            {
                "requestId",
                "method",
                "apiName",
                "source",
                "target",
                "statusCode",
                "requestTimestampMs",
                "responseTimestampMs",
                "latencyMs",
            },
            set(result["transactions"][0]),
        )

    def test_empty_input_has_null_latency_values(self) -> None:
        result = analyze([])
        self.assertEqual(
            {
                "completed": 0,
                "unmatched": 0,
                "invalid": 0,
                "latency": {"minMs": None, "maxMs": None, "avgMs": None},
            },
            result["summary"],
        )
        self.assertEqual([], result["transactions"])

    def test_average_uses_decimal_half_up_to_two_places(self) -> None:
        records: list[dict[str, object]] = []
        for index, latency_ms in enumerate([1, 0, 0, 0, 0, 0, 0, 0]):
            request_id = f"round-{index}"
            timestamp_ms = 1000 + index * 10
            records.extend(
                [
                    request(f"q-{index}", request_id, timestamp_ms),
                    response(
                        f"s-{index}",
                        request_id,
                        timestamp_ms + latency_ms,
                    ),
                ]
            )

        result = analyze([parse_message(record) for record in records])

        self.assertEqual(0.13, result["summary"]["latency"]["avgMs"])

    def test_early_response_does_not_match_a_later_request(self) -> None:
        records = [
            response("m1", "r1", 900),
            request("m2", "r1", 1000),
        ]
        result = analyze([parse_message(record) for record in records])
        self.assertEqual(0, result["summary"]["completed"])
        self.assertEqual(2, result["summary"]["unmatched"])

    def test_response_timestamp_before_request_leaves_both_unmatched(self) -> None:
        records = [
            request("m1", "r1", 1000),
            response("m2", "r1", 999),
        ]
        result = analyze([parse_message(record) for record in records])
        self.assertEqual(0, result["summary"]["completed"])
        self.assertEqual(2, result["summary"]["unmatched"])

    def test_repeated_request_ids_are_correlated_in_fifo_order(self) -> None:
        records = [
            request("m1", "r1", 1000),
            request("m2", "r1", 1100),
            response("m3", "r1", 1050),
            response("m4", "r1", 1175),
            request("m5", "r1", 1200),
            response("m6", "r1", 1225),
        ]
        result = analyze([parse_message(record) for record in records])

        self.assertEqual(3, result["summary"]["completed"])
        self.assertEqual(0, result["summary"]["unmatched"])
        self.assertEqual(
            [50, 75, 25],
            [item["latencyMs"] for item in result["transactions"]],
        )


if __name__ == "__main__":
    unittest.main()
