"""Load validated HTTP messages from a UTF-8 JSON Lines file."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from models.message import HttpMessage, parse_message


@dataclass(frozen=True)
class LoadResult:
    messages: list[HttpMessage]
    invalid_count: int


def load_jsonl(path: str | Path) -> LoadResult:
    """Load a JSONL file.

    Empty lines are ignored. Malformed JSON, non-object JSON values and records
    that violate the message contract are counted as invalid and skipped.
    File access and UTF-8 decoding errors are intentionally propagated to the
    CLI so it can report a non-zero process exit.
    """

    messages: list[HttpMessage] = []
    invalid_count = 0

    with Path(path).open("r", encoding="utf-8") as stream:
        for raw_line in stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                decoded = json.loads(line)
                messages.append(parse_message(decoded))
            except (json.JSONDecodeError, ValueError, TypeError):
                invalid_count += 1

    return LoadResult(messages=messages, invalid_count=invalid_count)
