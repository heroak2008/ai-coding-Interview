import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.e2e_scenario import run_complete_conversation


class EndToEndConversationTests(unittest.TestCase):
    def test_query_compare_and_rent_conversation(self):
        result = run_complete_conversation()
        first, second, third = result["turns"]

        self.assertEqual(200, first["status"])
        self.assertEqual(["HF_101", "HF_102"], first["response"]["houses"])
        self.assertIn("共命中2套", first["response"]["message"])
        self.assertIn("price asc", first["response"]["message"])

        self.assertEqual(200, second["status"])
        self.assertEqual(["HF_101", "HF_102"], second["response"]["houses"])
        self.assertIn("多平台价格对比", second["response"]["message"])
        self.assertIn("最低链家7500元/月", second["response"]["message"])

        self.assertEqual(200, third["status"])
        self.assertEqual(["HF_101"], third["response"]["houses"])
        self.assertIn("已为您在链家锁定房源 HF_101", third["response"]["message"])
        self.assertIn("7500元/月", third["response"]["message"])
        self.assertNotIn("7600元/月", third["response"]["message"])

        self.assertEqual(3, result["model_calls"])
        self.assertIn("init", result["house_calls"])
        self.assertIn("query", result["house_calls"])
        self.assertIn("listing:HF_101", result["house_calls"])
        self.assertIn("listing:HF_102", result["house_calls"])
        self.assertEqual(1, len(result["actions"]))
        self.assertEqual("HF_101", result["actions"][0]["house_id"])
        self.assertEqual("rent", result["actions"][0]["action"])
        self.assertIn("listing_platform=%E9%93%BE%E5%AE%B6", result["actions"][0]["query"])


if __name__ == "__main__":
    unittest.main()
