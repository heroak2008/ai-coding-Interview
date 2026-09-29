"""Trusted fixtures for the interviewer-side acceptance tests."""

import shutil
import tempfile
from pathlib import Path

# stats/errors/timeline 共用的核心日志样本：
# - INFO x2 / DEBUG x1 / ERROR x3 / WARN x0（invalid 行不计入统计）
# - 09:59:59 与 10:00:01 落在 1m 桶的两侧（边界样本）
# - 两条 ERROR 的用户 id 为数字（1001/2002），归一化后聚合为
#   "Login failed for user <N>" 同一模式（normalize_message 只替换数字/UUID）
CORE_LOG = "\n".join([
    "2024-01-15 09:59:59 INFO [app] Application started",
    "2024-01-15 10:00:01 ERROR [auth] Login failed for user 1001",
    "2024-01-15 10:00:30 ERROR [auth] Login failed for user 2002",
    "2024-01-15 10:01:00 DEBUG [db] Connecting to database",
    "2024-01-15 10:02:00 INFO [app] User login successful",
    "this line is not a valid log entry",
    "2024-01-15 11:00:00 ERROR [db] Query failed: table not found",
])

# timeline 1m 桶边界样本：09:59:59 与 10:00:01 分属 09:59 与 10:00 两个桶
BOUNDARY_LOG = "\n".join([
    "2024-01-15 09:59:59 INFO [app] before boundary",
    "2024-01-15 10:00:01 INFO [app] after boundary",
])


class TempLog:
    """在临时目录中写入字面量日志数据供 CLI 用例使用。"""

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="log_parser_test_"))

    def write(self, name: str, content: str) -> Path:
        path = self.tmpdir / name
        path.write_text(content, encoding="utf-8")
        return path

    def missing_path(self, name: str = "no-such-file.log") -> Path:
        return self.tmpdir / name

    def __enter__(self):
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
