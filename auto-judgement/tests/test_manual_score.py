import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("manual_score", ROOT / "score_interview.py")
score = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(score)


class ManualScoreTests(unittest.TestCase):
    def form(self, rating=1):
        return {key: {"rating": rating, "evidence": "观察记录 12:00 / 提交代码与解释"}
                for key in score.blank_form()}

    def test_weights_and_full_score(self):
        self.assertEqual(58, sum(item["weight"] for item in score.RUBRIC["items"]))
        result = score.calculate(42, self.form())
        self.assertEqual(58, result["manual"])
        self.assertEqual(100, result["total"])
        self.assertEqual({"需求拆解": 12, "AI 使用": 20, "代码理解": 10,
                          "验证与调试": 10, "沟通表达": 6}, result["dimensions"])

    def test_half_credit_and_zero(self):
        self.assertEqual(63, score.calculate(34, self.form(0.5))["total"])
        self.assertEqual(0, score.calculate(0, self.form(0))["total"])

    def test_documented_77_example(self):
        form = self.form()
        for key in ("A1", "C1", "V1"):
            form[key]["rating"] = 0
        self.assertEqual(77, score.calculate(34, form)["total"])

    def test_unobserved_does_not_become_zero(self):
        for form in ({}, score.blank_form()):
            result = score.calculate(42, form)
            self.assertEqual(13, len(result["pending"]))
            self.assertIsNone(result["manual"])
            self.assertIsNone(result["total"])

    def test_invalid_automatic_score(self):
        for number in (-1, 43, True, "42", None, float("nan"), float("inf")):
            with self.subTest(number=number), self.assertRaises(ValueError):
                score.calculate(number, self.form())

    def test_invalid_manual_ratings_and_evidence(self):
        for entry in ({"rating": 2}, {"rating": True}, {"rating": "1"},
                      {"rating": 0.25}, {"rating": float("nan")},
                      {"rating": 1, "evidence": " "},
                      {"rating": 0}, {"rating": 1, "evidence": []}, []):
            form = self.form()
            form["A1"] = entry
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                score.calculate(42, form)

    def test_unknown_ids_or_fields_rejected(self):
        for form in ({"typo": {}}, {"A1": {"ratings": 1}}, []):
            with self.assertRaises(ValueError):
                score.calculate(42, form)


if __name__ == "__main__":
    unittest.main()
