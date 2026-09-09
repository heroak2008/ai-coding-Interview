"""Trusted fixtures for the interviewer-side acceptance tests."""

import shutil
import tempfile
from pathlib import Path


# 默认夹具：Combined/Common 混合格式 + 跨小时边界时间戳 + 畸形行/空行。
# 数据全部为固定字面量（不依赖时钟/随机）。8 条有效请求中：
# - 23:59:59 应归入 23 时桶、00:00:01 应归入 00 时桶（小时分桶边界）
# - 172.16.0.9 的 301 行为 Common 格式（无 referer/user-agent 尾部字段）
# - 状态码混合 200/301/404/500/502，覆盖 2xx/3xx/4xx/5xx 四个分组
# - 1 条残缺行 + 1 条空行：应跳过不崩溃（有效请求计数不受影响）
SAMPLE_LOG_LINES = [
    '192.168.1.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"',
    '192.168.1.1 - - [23/Jul/2026:10:15:02 +0800] "GET /style.css HTTP/1.1" 200 512 "-" "Mozilla/5.0"',
    '10.0.0.2 - - [23/Jul/2026:11:02:10 +0800] "POST /api/login HTTP/1.1" 404 128 "-" "curl/8.0"',
    '10.0.0.3 - - [23/Jul/2026:11:05:44 +0800] "GET /api/users HTTP/1.1" 500 256 "-" "Mozilla/5.0"',
    '192.168.1.1 - - [23/Jul/2026:12:30:00 +0800] "GET /missing HTTP/1.1" 404 64 "-" "Mozilla/5.0"',
    '172.16.0.9 - - [23/Jul/2026:09:45:30 +0800] "GET /old-page HTTP/1.1" 301 0',
    '203.0.113.7 - - [23/Jul/2026:23:59:59 +0800] "GET /checkout HTTP/1.1" 200 2048 "-" "Mozilla/5.0"',
    '203.0.113.7 - - [24/Jul/2026:00:00:01 +0800] "POST /checkout/pay HTTP/1.1" 502 320 "-" "Mozilla/5.0"',
    'this line is malformed and must be skipped',
    '',
]

# 纯 Common Log Format 夹具（F10 多格式自动识别）：5 条请求均无尾部字段
SAMPLE_COMMON_LOG_LINES = [
    '172.16.0.9 - - [23/Jul/2026:09:45:30 +0800] "GET /old-page HTTP/1.1" 301 0',
    '172.16.0.9 - - [23/Jul/2026:09:45:31 +0800] "GET /old-page?from=nav HTTP/1.1" 301 0',
    '172.16.0.4 - - [23/Jul/2026:09:46:02 +0800] "GET /home HTTP/1.1" 200 512',
    '172.16.0.4 - - [23/Jul/2026:09:47:15 +0800] "GET /about HTTP/1.1" 200 256',
    '172.16.0.9 - - [23/Jul/2026:09:48:40 +0800] "GET /gone HTTP/1.1" 410 96',
]

SAMPLE_JSONL_LINES = [
    '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:01+08:00", "method": "GET", "path": "/index.html", "status": 200, "bytes": 1024}',
    '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:02+08:00", "method": "GET", "path": "/style.css", "status": 200, "bytes": 512}',
    '{"ip": "10.0.0.2", "time": "2026-07-23T11:02:10+08:00", "method": "POST", "path": "/api/login", "status": 404, "bytes": 128}',
    '{"ip": "10.0.0.3", "time": "2026-07-23T11:05:44+08:00", "method": "GET", "path": "/api/users", "status": 500, "bytes": 256}',
    '{"ip": "192.168.1.1", "time": "2026-07-23T12:30:00+08:00", "method": "GET", "path": "/missing", "status": 404, "bytes": 64}',
]


class TempLogFile:
    def __init__(self, lines: list[str] | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="log_analyzer_test_"))
        self.path = self.tmpdir / "access.log"
        self._lines = lines if lines is not None else SAMPLE_LOG_LINES

    def __enter__(self):
        self.path.write_text("\n".join(self._lines) + "\n", encoding="utf-8")
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
