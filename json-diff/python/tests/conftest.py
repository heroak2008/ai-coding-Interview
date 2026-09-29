"""测试辅助工具

提供临时 JSON 文件对创建函数，用于测试各个命令的输出。
"""

import json
import tempfile
from pathlib import Path


class TempJSONPair:
    """Context manager that creates two temp JSON files with given data.
    
    Usage:
        with TempJSONPair({"a": 1}, {"a": 2}) as pair:
            # pair.file1, pair.file2 are Path objects
    """

    def __init__(self, data1: dict, data2: dict):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="json_diff_test_"))
        self.file1 = self.tmpdir / "a.json"
        self.file2 = self.tmpdir / "b.json"
        self._data1 = data1
        self._data2 = data2

    def __enter__(self):
        with open(self.file1, "w", encoding="utf-8") as f:
            json.dump(self._data1, f)
        with open(self.file2, "w", encoding="utf-8") as f:
            json.dump(self._data2, f)
        return self

    def __exit__(self, *args):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)
