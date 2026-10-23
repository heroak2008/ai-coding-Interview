"""Smoke tests for provided code; add business tests in test_parse.py."""
import unittest
from pathlib import Path

from storage.logstore import LogStore


class EnvironmentTests(unittest.TestCase):
    def test_local_sample_has_valid_and_invalid_entries(self):
        sample = Path(__file__).resolve().parents[1] / 'sample-data/app.log'
        entries = LogStore(str(sample)).load()
        self.assertEqual(sum(entry.valid for entry in entries), 4)
        self.assertEqual(sum(not entry.valid for entry in entries), 1)

    def test_provided_stats_exclude_invalid_entries(self):
        sample = Path(__file__).resolve().parents[1] / 'sample-data/app.log'
        stats = LogStore(str(sample)).get_stats()
        counts = {item.level: item.count for item in stats}
        self.assertEqual(counts, {'DEBUG': 1, 'INFO': 1, 'WARN': 0, 'ERROR': 2})


    def test_provided_normalization_preserves_uuid_as_one_token(self):
        self.assertEqual(LogStore.normalize_message('request 123e4567-e89b-12d3-a456-426614174000 id 42'), 'request <UUID> id <N>')


if __name__ == '__main__':
    unittest.main()
