"""测试辅助工具

提供临时日志文件创建函数，用于测试各个命令的输出。
"""

import tempfile
from pathlib import Path


SAMPLE_PLAIN_LINES = [
    '[2024-01-15T10:30:00] INFO [app] Application started',
    '[2024-01-15T10:30:01] WARN [db] Connection timeout',
    '[2024-01-15T10:30:02] ERROR [auth] Login failed for user admin',
    '[2024-01-15T10:30:03] INFO [app] Request processed',
    '[2024-01-15T10:30:04] DEBUG [cache] Cache miss for key user:123',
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

SAMPLE_MIXED_LINES = SAMPLE_PLAIN_LINES[:2] + SAMPLE_JSON_LINES[1:2] + SAMPLE_KV_LINES[2:3] + SAMPLE_PLAIN_LINES[3:]


class TempLogFile:
    """Context manager that creates a temp log file with given lines.

    Usage:
        with TempLogFile() as f:
            # f.path is a Path object
    """

    def __init__(self, lines: list[str] | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="incr_parser_test_"))
        self.path = self.tmpdir / "events.log"
        self._lines = lines if lines is not None else SAMPLE_PLAIN_LINES

    def __enter__(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("\n".join(self._lines) + "\n")
        return self

    def __exit__(self, *args):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)