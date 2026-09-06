"""Candidate-authored contract tests. All model calls are scripted locally."""

import copy
import json
import unittest
from unittest.mock import patch

from agent.normalizer import Normalizer
from agent.parser import Parser
from tests.fakes import ScriptedModel


class ModelContractTests(unittest.TestCase):
    def setUp(self):
        self.norm = Normalizer()
        self.parser = Parser({"prompt_token_budget": 950}, self.norm)
        # These unit tests must never silently call an actual HTTP service.
        guard = patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network call"))
        guard.start()
        self.addCleanup(guard.stop)

    @staticmethod
    def reply(value, tokens=20):
        return json.dumps(value, ensure_ascii=False), {"total_tokens": tokens}

    def parse(self, replies, state=None):
        model = ScriptedModel(replies)
        self.parser._call_model = model
        result = self.parser.parse("unused.invalid", "candidate-session", "海淀两居", state or {"slots": {}})
        return result, model

    def assert_rejected(self, value, reason="invalid_schema"):
        result, model = self.parse([self.reply(value), self.reply(value)])
        self.assertIs(result.get("_fallback"), True)
        self.assertEqual(reason, result.get("_fallback_reason"))
        self.assertEqual(2, result.get("_attempts"))
        self.assertEqual(2, len(model.calls))
        return result

    def test_missing_optional_fields_have_fresh_defaults(self):
        result, model = self.parse([self.reply({"intent": "query"})])
        self.assertEqual({"intent": "query", "set": {}, "clear": [], "reset": False,
                          "sort": {}, "action": {}, "chat_reply": ""}, result)
        self.assertEqual(1, len(model.calls))
        result["clear"].append("district")
        other, _ = self.parse([self.reply({"intent": "query"})])
        self.assertEqual([], other["clear"])

    def test_invalid_json_and_top_level_array_fall_back(self):
        for raw in ("bad json", '{"intent":', "[]", '[{"intent":"query"}]', "null"):
            with self.subTest(raw=raw):
                result, model = self.parse([(raw, {}), (raw, {})])
                self.assertEqual("invalid_json", result.get("_fallback_reason"))
                self.assertEqual(2, len(model.calls))
                self.assertEqual(["海淀"], result["set"]["district"])

    def test_all_declared_intents_are_accepted(self):
        for intent in ("query", "chat", "more", "compare", "rent", "terminate", "offline"):
            value = {"intent": intent}
            if intent in ("rent", "terminate", "offline"):
                value["action"] = {"house_ref": {"type": "index", "value": 0}}
            with self.subTest(intent=intent):
                result, model = self.parse([self.reply(value)])
                self.assertEqual(intent, result["intent"])
                self.assertEqual(1, len(model.calls))

    def test_wrong_field_types_and_missing_intent_are_rejected(self):
        invalid = [{}, {"intent": "destroy"}, {"intent": []}, {"intent": {}}]
        for key, values in {
            "set": [[], None], "clear": ["district", [1], [{}]],
            "reset": [0, 1, "false", None], "sort": [[], None],
            "action": [[], None], "chat_reply": [[], None, 1],
        }.items():
            invalid.extend({"intent": "query", key: value} for value in values)
        for value in invalid:
            with self.subTest(value=value):
                self.assert_rejected(value)

    def test_unknown_and_internal_fields_cannot_be_injected(self):
        for key in ("extra", "_fallback", "_fallback_reason", "_attempts"):
            with self.subTest(key=key):
                self.assert_rejected({"intent": "query", key: True})

    def test_unknown_slots_reject_whole_output_in_each_location(self):
        for value in (
            {"intent": "query", "set": {"district": ["朝阳"], "unknown_slot": 1}},
            {"intent": "query", "clear": ["unknown_slot"]},
            {"intent": "rent", "action": {"house_ref": {"type": "predicate", "set": {"unknown_slot": 1}}}},
        ):
            with self.subTest(value=value):
                result = self.assert_rejected(value)
                self.assertNotIn("unknown_slot", result.get("set", {}))

    def test_whitelist_tracks_all_three_configuration_sources(self):
        self.norm.defs = copy.deepcopy(self.norm.defs)
        self.norm.defs["api_param"]["new_api_slot"] = "new_api_param"
        self.norm.defs["local_only"].append("new_local_slot")
        self.norm.defs["mirror_extra"].append("new_mirror_slot")
        for key in ("new_api_slot", "new_local_slot", "new_mirror_slot"):
            with self.subTest(key=key):
                value = {"intent": "query", "set": {key: "untouched"}, "clear": [key],
                         "action": {"house_ref": {"type": "predicate", "set": {key: "untouched"}}}}
                result, model = self.parse([self.reply(value)])
                self.assertEqual(value["set"], result["set"])
                self.assertEqual([key], result["clear"])
                self.assertEqual(1, len(model.calls))
        del self.norm.defs["api_param"]["new_api_slot"]
        self.assert_rejected({"intent": "query", "set": {"new_api_slot": 1}})

    def test_clear_dedup_preserves_first_occurrence_order(self):
        result, _ = self.parse([self.reply({"intent": "query", "clear": ["max_price", "district", "max_price"]})])
        self.assertEqual(["max_price", "district"], result["clear"])

    def test_sort_contract_including_unhashable_values(self):
        for by in ("subway_distance", "price", "area"):
            for order in ("asc", "desc"):
                result, model = self.parse([self.reply({"intent": "query", "sort": {"by": by, "order": order}})])
                self.assertEqual({"by": by, "order": order}, result["sort"])
                self.assertEqual(1, len(model.calls))
        for sort in ({"by": "price"}, {"by": "price", "order": "up"},
                     {"by": "price", "order": "asc", "extra": 1}, {"by": [], "order": {}},
                     {"by": "district", "order": "asc"}):
            with self.subTest(sort=sort):
                self.assert_rejected({"intent": "query", "sort": sort})

    def test_valid_references_and_platforms(self):
        refs = [{"type": "index", "value": -1}, {"type": "index", "value": 2},
                {"type": "id", "value": "HF_238"}, {"type": "predicate", "set": {"district": ["海淀"]}}]
        for ref in refs:
            for platform in ("链家", "安居客", "58同城", "__cheapest__"):
                with self.subTest(ref=ref, platform=platform):
                    action = {"house_ref": ref, "platform": platform}
                    result, model = self.parse([self.reply({"intent": "rent", "action": action})])
                    self.assertEqual(action, result["action"])
                    self.assertEqual(1, len(model.calls))

    def test_invalid_action_references_are_rejected(self):
        refs = [None, [], {}, {"type": []}, {"type": "index", "value": True},
                {"type": "index", "value": -2}, {"type": "index", "value": 1.0},
                {"type": "id", "value": "hf_12"}, {"type": "id", "value": "HF_A"},
                {"type": "id", "value": "HF_12\n"}, {"type": "predicate", "set": []},
                {"type": "id", "value": "HF_12", "extra": 1}]
        for ref in refs:
            with self.subTest(ref=ref):
                self.assert_rejected({"intent": "rent", "action": {"house_ref": ref}})
        for action in ({}, {"platform": "链家"},
                       {"house_ref": {"type": "index", "value": 0}, "platform": []},
                       {"house_ref": {"type": "index", "value": 0}, "confirm": True}):
            with self.subTest(action=action):
                self.assert_rejected({"intent": "rent", "action": action})

    def test_non_action_intents_still_validate_nonempty_action(self):
        self.assert_rejected({"intent": "query", "action": {"platform": "链家"}})
        action = {"house_ref": {"type": "id", "value": "HF_56"}}
        result, _ = self.parse([self.reply({"intent": "query", "action": action})])
        self.assertEqual(action, result["action"])

    def test_bad_first_output_then_valid_second_is_accepted(self):
        for first in (self.reply({"intent": "query", "set": []}), ("not json", {})):
            with self.subTest(first=first):
                result, model = self.parse([first, self.reply({"intent": "chat", "chat_reply": "你好"})])
                self.assertEqual("chat", result["intent"])
                self.assertNotIn("_fallback", result)
                self.assertEqual(2, len(model.calls))

    def test_final_failure_reason_follows_last_response(self):
        for first, second, reason in ((self.reply({"intent": "bad"}), ("bad json", {}), "invalid_json"),
                                      (("bad json", {}), self.reply({"intent": "bad"}), "invalid_schema")):
            with self.subTest(reason=reason):
                result, model = self.parse([first, second])
                self.assertEqual(reason, result["_fallback_reason"])
                self.assertEqual(2, result["_attempts"])
                self.assertEqual(2, len(model.calls))

    def test_unavailable_at_either_attempt_stops_immediately(self):
        for replies in ([(None, None)], [("bad json", {}), (None, None)]):
            with self.subTest(replies=replies):
                result, model = self.parse(replies)
                self.assertEqual("model_unavailable", result["_fallback_reason"])
                self.assertEqual(len(replies), result["_attempts"])
                self.assertEqual(len(replies), len(model.calls))

    def test_token_retry_really_crops_digest_and_stops_at_two(self):
        state = {"slots": {}, "last_results": [{"id": "HF_%d" % i} for i in range(1, 7)]}
        before = copy.deepcopy(state)
        result, model = self.parse([self.reply({"intent": "query"}, 951), self.reply({"intent": "chat"}, 2000)], state)
        self.assertEqual("chat", result["intent"])
        self.assertEqual(2, len(model.calls))
        prompts = [item["user_content"] for item in model.calls]
        self.assertIn("HF_5", prompts[0])
        self.assertNotIn("HF_6", prompts[0])
        self.assertIn("HF_3", prompts[1])
        self.assertNotIn("HF_4", prompts[1])
        self.assertEqual(before, state)

    def test_retry_causes_share_one_budget_and_boundary_is_inclusive(self):
        result, model = self.parse([self.reply({"intent": "query"}, 950)])
        self.assertEqual(1, len(model.calls))
        result, model = self.parse([("bad json", {}), self.reply({"intent": "query"}, 2000)])
        self.assertNotIn("_fallback", result)
        self.assertEqual(2, len(model.calls))

    def test_normalizer_remains_responsible_for_values(self):
        value = {"intent": "query", "set": {"district": ["海淀区"], "bedrooms": ["两"]}}
        result, _ = self.parse([self.reply(value)])
        self.assertEqual(value["set"], result["set"])
        merged = self.norm.merge({}, result)
        self.assertEqual(["海淀"], merged["district"])
        self.assertEqual([2], merged["bedrooms"])


if __name__ == "__main__":
    unittest.main()
