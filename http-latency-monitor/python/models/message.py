"""Validated HTTP message models.

The input represents records that have already been parsed from a packet capture.
This project deliberately does not parse pcap files or HTTP wire formats.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Union


def _required_string(record: Mapping[str, Any], name: str) -> str:
    value = record.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _required_integer(
    record: Mapping[str, Any],
    name: str,
    *,
    minimum: int,
    maximum: int | None = None,
) -> int:
    value = record.get(name)
    # bool is an int subclass in Python, but is not a valid JSON integer here.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < minimum or (maximum is not None and value > maximum):
        if maximum is None:
            raise ValueError(f"{name} must be greater than or equal to {minimum}")
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


@dataclass(frozen=True)
class RequestMessage:
    message_id: str
    request_id: str
    timestamp_ms: int
    method: str
    api_name: str
    source: str
    target: str
    type: str = "request"


@dataclass(frozen=True)
class ResponseMessage:
    message_id: str
    request_id: str
    timestamp_ms: int
    status_code: int
    type: str = "response"


HttpMessage = Union[RequestMessage, ResponseMessage]


def parse_message(record: Mapping[str, Any]) -> HttpMessage:
    """Validate one decoded JSON object and return a typed message."""

    if not isinstance(record, Mapping):
        raise ValueError("each JSONL record must be an object")

    message_id = _required_string(record, "messageId")
    request_id = _required_string(record, "requestId")
    message_type = _required_string(record, "type")
    timestamp_ms = _required_integer(record, "timestampMs", minimum=0)

    if message_type == "request":
        return RequestMessage(
            message_id=message_id,
            request_id=request_id,
            timestamp_ms=timestamp_ms,
            method=_required_string(record, "method"),
            api_name=_required_string(record, "apiName"),
            source=_required_string(record, "source"),
            target=_required_string(record, "target"),
        )
    if message_type == "response":
        return ResponseMessage(
            message_id=message_id,
            request_id=request_id,
            timestamp_ms=timestamp_ms,
            status_code=_required_integer(
                record, "statusCode", minimum=100, maximum=599
            ),
        )

    raise ValueError("type must be either 'request' or 'response'")
