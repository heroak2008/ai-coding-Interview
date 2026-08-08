"""测试辅助工具

提供临时访问日志文件创建函数，用于测试各个命令的输出。
"""

import tempfile
from pathlib import Path


SAMPLE_LOG_LINES = [
    '192.168.1.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"',
    '192.168.1.1 - - [23/Jul/2026:10:15:02 +0800] "GET /style.css HTTP/1.1" 200 512 "-" "Mozilla/5.0"',
    '10.0.0.2 - - [23/Jul/2026:11:02:10 +0800] "POST /api/login HTTP/1.1" 404 128 "-" "curl/8.0"',
    '10.0.0.3 - - [23/Jul/2026:11:05:44 +0800] "GET /api/users HTTP/1.1" 500 256 "-" "Mozilla/5.0"',
    '192.168.1.1 - - [23/Jul/2026:12:30:00 +0800] "GET /missing HTTP/1.1" 404 64 "-" "Mozilla/5.0"',
]

# F9: JSON Lines 格式样例（与 SAMPLE_LOG_LINES 等价的 5 条请求）
SAMPLE_JSONL_LINES = [
    '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:01+08:00", "method": "GET", "path": "/index.html", "status": 200, "bytes": 1024}',
    '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:02+08:00", "method": "GET", "path": "/style.css", "status": 200, "bytes": 512}',
    '{"ip": "10.0.0.2", "time": "2026-07-23T11:02:10+08:00", "method": "POST", "path": "/api/login", "status": 404, "bytes": 128}',
    '{"ip": "10.0.0.3", "time": "2026-07-23T11:05:44+08:00", "method": "GET", "path": "/api/users", "status": 500, "bytes": 256}',
    '{"ip": "192.168.1.1", "time": "2026-07-23T12:30:00+08:00", "method": "GET", "path": "/missing", "status": 404, "bytes": 64}',
]


class TempLogFile:
    """Context manager that creates a temp access log file with given lines.

    Usage:
        with TempLogFile() as f:
            # f.path is a Path object
    """

    def __init__(self, lines: list[str] | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="log_analyzer_test_"))
        self.path = self.tmpdir / "access.log"
        self._lines = lines if lines is not None else SAMPLE_LOG_LINES

    def __enter__(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("\n".join(self._lines) + "\n")
        return self

    def __exit__(self, *args):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)
