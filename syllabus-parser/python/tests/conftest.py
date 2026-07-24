"""测试辅助工具"""

import tempfile
from pathlib import Path

SAMPLE_SYLLABUS = """\
课程：数据结构
教师：张教授

作业安排：
- 第一次作业 2025-03-15 10%
- 第二次作业 2025-04-01 15%
- 期中考试 2025-04-15 30%
- 课程项目 2025-05-20 25%
- 期末考试 2025-06-10 20%
"""


class TempSyllabusFile:
    """Context manager that creates a temp syllabus file."""

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="syllabus_test_"))
        self.file_path = self.tmpdir / "sample.txt"

    def __enter__(self):
        self.file_path.write_text(SAMPLE_SYLLABUS, encoding="utf-8")
        return self

    def __exit__(self, *args):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)