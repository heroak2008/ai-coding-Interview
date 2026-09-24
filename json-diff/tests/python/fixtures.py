"""Trusted fixtures for the interviewer-side acceptance tests."""

import json
import shutil
import tempfile
from pathlib import Path


class TempJSONPair:
    def __init__(self, data1: dict, data2: dict):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="json_diff_test_"))
        self.file1 = self.tmpdir / "a.json"
        self.file2 = self.tmpdir / "b.json"
        self._data1 = data1
        self._data2 = data2

    def __enter__(self):
        self.file1.write_text(json.dumps(self._data1), encoding="utf-8")
        self.file2.write_text(json.dumps(self._data2), encoding="utf-8")
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
