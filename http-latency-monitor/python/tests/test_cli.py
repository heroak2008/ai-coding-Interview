from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PYTHON_DIR = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def test_analyze_prints_machine_readable_json(self) -> None:
        content = "\n".join(
            [
                '{"messageId":"m1","requestId":"r1","type":"request",'
                '"timestampMs":1000,"method":"GET","apiName":"profile",'
                '"source":"amf","target":"udm"}',
                '{"messageId":"m2","requestId":"r1","type":"response",'
                '"timestampMs":1042,"statusCode":200}',
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "messages.jsonl"
            path.write_text(content, encoding="utf-8")
            process = subprocess.run(
                [sys.executable, "main.py", "analyze", "--input", str(path)],
                cwd=PYTHON_DIR,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )

        self.assertEqual(0, process.returncode, process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(1, result["summary"]["completed"])
        self.assertEqual(42, result["transactions"][0]["latencyMs"])

    def test_missing_file_returns_nonzero(self) -> None:
        process = subprocess.run(
            [sys.executable, "main.py", "analyze", "--input", "missing.jsonl"],
            cwd=PYTHON_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(2, process.returncode)
        self.assertIn("cannot read input file", process.stderr)


if __name__ == "__main__":
    unittest.main()
