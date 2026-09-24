"""Trusted fixtures for the interviewer-side acceptance tests."""

import shutil
import tempfile
from pathlib import Path


SAMPLE_PLAIN_LINES = [
    "[2024-01-15T10:30:00] INFO [app] Application started",
    "[2024-01-15T10:30:01] WARN [db] Connection timeout",
    "[2024-01-15T10:30:02] ERROR [auth] Login failed for user admin",
    "[2024-01-15T10:30:03] INFO [app] Request processed",
    "[2024-01-15T10:30:04] DEBUG [cache] Cache miss for key user:123",
]

SAMPLE_JSON_LINES = [
    '{"ts":"2024-01-15T10:30:00","level":"INFO","src":"app","msg":"Application started"}',
    '{"ts":"2024-01-15T10:30:01","level":"WARN","src":"db","msg":"Connection timeout","retry":3}',
    '{"ts":"2024-01-15T10:30:02","level":"ERROR","src":"auth","msg":"Login failed for user admin"}',
]

SAMPLE_KV_LINES = [
    'ts=2024-01-15T10:30:00 level=INFO src=app msg="Application started"',
    'ts=2024-01-15T10:30:01 level=WARN src=db msg="Connection timeout" retry=3',
    'ts=2024-01-15T10:30:02 level=ERROR src=auth msg="Login failed for user admin"',
]

SAMPLE_MIXED_LINES = (
    SAMPLE_PLAIN_LINES[:2]
    + SAMPLE_JSON_LINES[1:2]
    + SAMPLE_KV_LINES[2:3]
    + SAMPLE_PLAIN_LINES[3:]
)


class TempLogFile:
    def __init__(self, lines: list[str] | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="incr_parser_test_"))
        self.path = self.tmpdir / "events.log"
        self._lines = lines if lines is not None else SAMPLE_PLAIN_LINES

    def __enter__(self):
        self.path.write_text("\n".join(self._lines) + "\n", encoding="utf-8")
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
