from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from models.message import RequestMessage, ResponseMessage
from storage.jsonl_loader import load_jsonl


class JsonlLoaderTests(unittest.TestCase):
    def test_loads_valid_records_and_counts_invalid_lines(self) -> None:
        content = "\n".join(
            [
                '{"messageId":"m1","requestId":"r1","type":"request",'
                '"timestampMs":1000,"method":"GET","apiName":"profile",'
                '"source":"amf","target":"udm"}',
                '{"messageId":"m2","requestId":"r1","type":"response",'
                '"timestampMs":1040,"statusCode":200}',
                "not-json",
                '{"messageId":"m3","requestId":"r2","type":"response",'
                '"timestampMs":1050}',
                "[]",
                "",
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "messages.jsonl"
            path.write_text(content, encoding="utf-8")
            result = load_jsonl(path)

        self.assertEqual(2, len(result.messages))
        self.assertIsInstance(result.messages[0], RequestMessage)
        self.assertIsInstance(result.messages[1], ResponseMessage)
        self.assertEqual(3, result.invalid_count)

    def test_rejects_boolean_integer_fields(self) -> None:
        content = (
            '{"messageId":"m1","requestId":"r1","type":"response",'
            '"timestampMs":true,"statusCode":200}\n'
            '{"messageId":"m2","requestId":"r2","type":"response",'
            '"timestampMs":1,"statusCode":true}\n'
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "messages.jsonl"
            path.write_text(content, encoding="utf-8")
            result = load_jsonl(path)

        self.assertEqual([], result.messages)
        self.assertEqual(2, result.invalid_count)


if __name__ == "__main__":
    unittest.main()
