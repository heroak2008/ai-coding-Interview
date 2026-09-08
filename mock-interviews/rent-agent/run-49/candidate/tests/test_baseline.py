import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.normalizer import Normalizer
from agent.parser import Parser, rules_parse
from tests.fakes import ScriptedModel


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.norm = Normalizer()
        self.cfg = {"prompt_token_budget": 950}

    def test_normalizer_loads_external_slot_config(self):
        merged = self.norm.merge({}, {
            "intent": "query",
            "set": {"district": ["海淀区"], "bedrooms": ["两"]},
        })
        self.assertEqual(["海淀"], merged["district"])
        self.assertEqual([2], merged["bedrooms"])

    def test_parser_accepts_a_valid_mocked_model_response(self):
        parser = Parser(self.cfg, self.norm)
        raw = json.dumps({
            "intent": "query",
            "set": {"district": ["海淀"]},
            "clear": [],
            "reset": False,
            "sort": {},
            "action": {},
            "chat_reply": "",
        }, ensure_ascii=False)
        model = ScriptedModel([(raw, {"total_tokens": 80})])
        parser._call_model = model

        result = parser.parse("mock.invalid", "s-1", "海淀租房", {"slots": {}})

        self.assertEqual("query", result["intent"])
        self.assertEqual(["海淀"], result["set"]["district"])
        self.assertEqual(1, len(model.calls))

    def test_model_unavailable_uses_rules_without_network(self):
        parser = Parser(self.cfg, self.norm)
        model = ScriptedModel([(None, None)])
        parser._call_model = model

        result = parser.parse("mock.invalid", "s-2", "海淀两居", {"slots": {}})

        self.assertTrue(result["_fallback"])
        self.assertEqual(["海淀"], result["set"]["district"])
        self.assertEqual([2], result["set"]["bedrooms"])
        self.assertEqual(1, len(model.calls))

    def test_rules_parser_is_deterministic(self):
        first = rules_parse("西城区一居，预算8000", self.norm.defs)
        second = rules_parse("西城区一居，预算8000", self.norm.defs)
        self.assertEqual(first, second)
        self.assertEqual(8000, first["set"]["max_price"])


if __name__ == "__main__":
    unittest.main()
