"""Correlate HTTP request/response records and calculate latency statistics."""

from __future__ import annotations

from collections import defaultdict, deque
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable

from models.message import HttpMessage, RequestMessage, ResponseMessage


def _average_ms(latencies: list[int]) -> float | None:
    if not latencies:
        return None
    average = Decimal(sum(latencies)) / Decimal(len(latencies))
    return float(average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def analyze(
    messages: Iterable[HttpMessage], *, invalid_count: int = 0
) -> dict[str, Any]:
    """Analyze valid messages in their input order.

    The baseline intentionally supports only a request followed later by its
    response. A response that appears before its request is unmatched. A
    response whose timestamp precedes its request timestamp is also unmatched,
    and the pending request remains unmatched at end of input.
    """

    pending: defaultdict[str, deque[RequestMessage]] = defaultdict(deque)
    transactions: list[dict[str, Any]] = []
    unmatched = 0

    for message in messages:
        if isinstance(message, RequestMessage):
            pending[message.request_id].append(message)
            continue

        if not isinstance(message, ResponseMessage):
            # analyze() is public and may be called directly by an integrator.
            # Invalid decoded objects are accounted for consistently.
            invalid_count += 1
            continue

        request_queue = pending.get(message.request_id)
        if not request_queue:
            unmatched += 1
            continue

        request = request_queue[0]
        if message.timestamp_ms < request.timestamp_ms:
            unmatched += 1
            continue

        request_queue.popleft()
        if not request_queue:
            del pending[message.request_id]
        latency_ms = message.timestamp_ms - request.timestamp_ms
        transactions.append(
            {
                "requestId": request.request_id,
                "method": request.method,
                "apiName": request.api_name,
                "source": request.source,
                "target": request.target,
                "requestTimestampMs": request.timestamp_ms,
                "responseTimestampMs": message.timestamp_ms,
                "statusCode": message.status_code,
                "latencyMs": latency_ms,
            }
        )

    unmatched += sum(len(request_queue) for request_queue in pending.values())
    latencies = [transaction["latencyMs"] for transaction in transactions]

    return {
        "summary": {
            "completed": len(transactions),
            "unmatched": unmatched,
            "invalid": invalid_count,
            "latency": {
                "minMs": min(latencies) if latencies else None,
                "maxMs": max(latencies) if latencies else None,
                "avgMs": _average_ms(latencies),
            },
        },
        "transactions": transactions,
    }
