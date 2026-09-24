"""Interviewer-only regressions for score arithmetic and reporting."""

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch


SCORER_DIR = Path(__file__).resolve().parents[1]
ROOT = SCORER_DIR.parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


scorer = load_module("rent_agent_scorer", SCORER_DIR / "auto_score.py")
runner = load_module("rent_agent_test_runner", SCORER_DIR / "run_candidate_tests.py")


class ScoringTests(unittest.TestCase):
    def test_weights_total_42(self):
        self.assertEqual(14, len(scorer.TASK_CASES))
        self.assertEqual(34, sum(points for _, points, _ in scorer.TASK_CASES))
        self.assertEqual(37, scorer.CHECK_MAX)
        self.assertEqual(42, scorer.CHECK_MAX + scorer.DYNAMIC_MAX)

    def test_test_count_thresholds_match_other_questions(self):
        for count, points in [(0, 0), (3, 0), (4, 1), (5, 1), (7, 1), (8, 3), (9, 3)]:
            with self.subTest(count=count):
                self.assertEqual(points, scorer.test_count_points(count))

    def test_dynamic_pass_ratio_truncates(self):
        for passed, total, expected in [(0, 0, 0), (0, 4, 0), (1, 4, 1),
                                        (2, 3, 3), (4, 5, 4), (8, 8, 5)]:
            with self.subTest(passed=passed, total=total):
                self.assertEqual(expected, scorer.dynamic_points(passed, total))

    def run_main(self, *, count=8, base=None, failed_cases=(), import_error=False, level="task"):
        base = base or scorer.BaselineResult([("compile", True, ""), ("tests", True, "")], 5, 5)
        cases = [
            (label, points, Mock(side_effect=AssertionError("bad output")
                                if index in failed_cases else None))
            for index, (label, points, _) in enumerate(scorer.TASK_CASES)
        ]
        output = io.StringIO()
        with patch.object(sys, "argv", ["auto_score.py", str(ROOT), "--level", level]), \
             patch.object(scorer, "baseline_checks", return_value=base), \
             patch.object(scorer, "CandidateHarness", side_effect=ImportError("broken candidate")
                          if import_error else None), \
             patch.object(scorer, "TASK_CASES", cases), \
             patch.object(scorer, "count_candidate_tests", return_value=count), \
             redirect_stdout(output):
            code = scorer.main()
        return code, output.getvalue(), cases

    def test_full_automatic_score_is_not_a_final_pass(self):
        code, output, _ = self.run_main()
        self.assertEqual(0, code)
        self.assertIn("专项检查: 37/37", output)
        self.assertIn("动态验收: 5/5", output)
        # 共享 print_summary 输出归一化分值；rent-agent 满分折算后为 42.0
        self.assertIn("自动评分建议: 42/42 分", output.replace("42.0", "42"))
        self.assertIn("剩余 58 分需面试官人工评定", output)
        self.assertNotIn("Score:", output)
        self.assertNotIn("Result: PASS", output)

    def test_one_failed_group_deducts_only_its_own_points(self):
        _, output, cases = self.run_main(failed_cases=(0,))
        self.assertIn("自动评分建议: 39/42 分", output.replace("39.0", "39"))
        self.assertTrue(all(fn.call_count == 1 for _, _, fn in cases))

    def test_baseline_failure_keeps_independent_scores(self):
        base = scorer.BaselineResult([("compile", True, ""), ("tests", False, "failed")], 4, 5)
        code, output, cases = self.run_main(base=base)
        self.assertEqual(0, code)
        self.assertIn("自动评分建议: 41/42 分", output.replace("41.0", "41"))
        self.assertTrue(all(fn.call_count == 1 for _, _, fn in cases))

    def test_import_failure_still_reports_other_scores(self):
        base = scorer.BaselineResult([("compile", False, "syntax error"), ("tests", False, "")], 0, 5)
        code, output, cases = self.run_main(base=base, import_error=True)
        self.assertEqual(0, code)
        self.assertIn("自动评分建议: 3/42 分", output.replace("3.0", "3"))
        self.assertTrue(all(fn.call_count == 0 for _, _, fn in cases))

    def test_zero_automatic_score_still_requires_manual_assessment(self):
        base = scorer.BaselineResult([("compile", False, ""), ("tests", False, "")], 0, 0)
        code, output, _ = self.run_main(base=base, count=0, import_error=True)
        self.assertEqual(0, code)
        self.assertIn("自动评分建议: 0/42 分", output.replace("0.0/42", "0/42"))
        self.assertIn("剩余 58 分", output)

    def test_baseline_mode_remains_a_strict_unscored_gate(self):
        for ok in (True, False):
            with self.subTest(ok=ok):
                base = scorer.BaselineResult([("compile", ok, ""), ("tests", True, "")], 5, 5)
                code, output, cases = self.run_main(base=base, level="baseline")
                self.assertEqual(0 if ok else 1, code)
                self.assertIn("环境检查，不计候选人得分", output)
                self.assertNotIn("自动评分建议", output)
                self.assertTrue(all(fn.call_count == 0 for _, _, fn in cases))

    def test_invalid_candidate_path_returns_configuration_error(self):
        with patch.object(sys, "argv", ["auto_score.py", str(SCORER_DIR / "no-candidate")]), \
             patch.object(sys, "stderr", io.StringIO()):
            self.assertEqual(2, scorer.main())

    def test_shared_summary_default_output_is_unchanged(self):
        output = io.StringIO()
        with redirect_stdout(output):
            scorer.print_summary(30, 4, 37)
        text = output.getvalue()
        self.assertIn("静态分析: 30/37", text)
        # 共享汇总按权重归一化（30+4)/42*42 = 34；rent-agent 全程使用整数权重，
        # 归一化结果仍为整数值，两种格式都视为兼容。
        self.assertTrue(
            "自动评分建议: 34/42 分" in text or "自动评分建议: 34.0/42 分" in text,
            text,
        )

    def test_mother_repo_keeps_its_five_regression_test_methods(self):
        # 母库 tests/ 仍保留 5 个回归方法（动态分来源）；数量统计只数
        # test_* 函数，不为夹具文件加分。
        self.assertEqual(5, scorer.count_candidate_tests(ROOT))

    def test_subprocess_timeout_is_reported_not_raised(self):
        with patch.object(scorer.subprocess, "run", side_effect=subprocess.TimeoutExpired("tests", 25)):
            result = scorer.run_process(["tests"], ROOT)
        self.assertEqual(1, result.returncode)
        self.assertIn("timed out", result.stderr)

    def test_candidate_case_timeout_is_scored_as_failure(self):
        def hang(harness):
            while True:
                pass

        cases = [(label, points, Mock(side_effect=scorer.CaseTimeout("timed out")))
                 for label, points, _ in scorer.TASK_CASES]
        base = scorer.BaselineResult([("compile", True, "")], 5, 5)
        output = io.StringIO()
        with patch.object(sys, "argv", ["auto_score.py", str(ROOT)]), \
             patch.object(scorer, "baseline_checks", return_value=base), \
             patch.object(scorer, "run_bounded",
                          side_effect=scorer.CaseTimeout("case timed out")), \
             patch.object(scorer, "TASK_CASES", cases), \
             patch.object(scorer, "count_candidate_tests", return_value=8), \
             redirect_stdout(output):
            code = scorer.main()
        self.assertEqual(0, code)
        self.assertIn("0/42", output.getvalue().replace("0.0/42", "0/42"))
        self.assertIn("case timed out", output.getvalue())

    def test_run_bounded_interrupts_hung_candidate_code(self):
        def hang():
            start = time.monotonic()
            while time.monotonic() - start < 60:
                pass

        started = time.monotonic()
        with self.assertRaises(scorer.CaseTimeout):
            scorer.run_bounded("hung case", hang, timeout=1)
        self.assertLess(time.monotonic() - started, 30)

    def test_run_bounded_returns_values_and_reraises_errors(self):
        self.assertEqual(7, scorer.run_bounded("add", lambda a, b: a + b, 3, 4))
        with self.assertRaises(ValueError):
            scorer.run_bounded("boom", Mock(side_effect=ValueError("candidate bug")))

    def test_import_timeout_is_reported_as_import_failure(self):
        base = scorer.BaselineResult([("compile", True, "")], 5, 5)
        output = io.StringIO()
        with patch.object(sys, "argv", ["auto_score.py", str(ROOT)]), \
             patch.object(scorer, "baseline_checks", return_value=base), \
             patch.object(scorer, "CandidateHarness",
                          side_effect=scorer.CaseTimeout("import timed out")), \
             patch.object(scorer, "count_candidate_tests", return_value=8), \
             redirect_stdout(output):
            code = scorer.main()
        self.assertEqual(0, code)
        text = output.getvalue()
        self.assertIn("FAIL import candidate: import timed out", text)
        self.assertIn("candidate import failed", text)

    def test_unparseable_test_files_score_no_count_points(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / "candidate" / "tests"
            package.mkdir(parents=True)
            (package / "test_good.py").write_text(
                "def test_one():\n    pass\n\n\ndef test_two():\n    pass\n",
                encoding="utf-8")
            (package / "test_broken.py").write_text(
                "def test_three(:\n    pass\n", encoding="utf-8")
            root = package.parent
            self.assertEqual(2, scorer.count_candidate_tests(root))
            self.assertEqual(["test_broken.py"], scorer.unparseable_test_files(root))
        self.assertEqual([], scorer.unparseable_test_files(ROOT))

    def test_baseline_parses_partial_successes_even_with_nonzero_exit(self):
        result = subprocess.CompletedProcess([], 1, scorer.TEST_RESULT_PREFIX +
                                             json.dumps({"passed": 4, "total": 5}), "failed test")
        with patch.object(scorer, "run_process", side_effect=[subprocess.CompletedProcess([], 0, "", ""), result, result]):
            base = scorer.baseline_checks(ROOT)
        self.assertFalse(base.ok)
        self.assertEqual((4, 5), (base.passed, base.total))

    def test_missing_empty_or_invalid_test_report_has_no_credit(self):
        reports = ["", "not json", json.dumps({"passed": 0, "total": 0}),
                   json.dumps({"passed": 6, "total": 5}), json.dumps({"passed": True, "total": 1})]
        for report in reports:
            with self.subTest(report=report):
                result = subprocess.CompletedProcess([], 0, scorer.TEST_RESULT_PREFIX + report, "")
                with patch.object(scorer, "run_process", side_effect=[subprocess.CompletedProcess([], 0, "", ""), result, result]):
                    base = scorer.baseline_checks(ROOT)
                self.assertFalse(base.ok)
                self.assertEqual(0, scorer.dynamic_points(base.passed, base.total))

    def test_nonzero_exit_invalidates_apparent_full_success(self):
        result = subprocess.CompletedProcess([], 1, scorer.TEST_RESULT_PREFIX +
                                             json.dumps({"passed": 5, "total": 5}), "process failed")
        with patch.object(scorer, "run_process", side_effect=[subprocess.CompletedProcess([], 0, "", ""), result, result]):
            base = scorer.baseline_checks(ROOT)
        self.assertFalse(base.ok)
        self.assertEqual(0, scorer.dynamic_points(base.passed, base.total))

    def test_dynamic_score_uses_trusted_counts_not_candidate_counts(self):
        own = subprocess.CompletedProcess([], 0, scorer.TEST_RESULT_PREFIX +
                                          json.dumps({"passed": 99, "total": 99}), "")
        trusted = subprocess.CompletedProcess([], 1, scorer.TEST_RESULT_PREFIX +
                                              json.dumps({"passed": 4, "total": 5}), "")
        with patch.object(scorer, "run_process", side_effect=[
            subprocess.CompletedProcess([], 0, "", ""), own, trusted,
        ]) as process:
            base = scorer.baseline_checks(ROOT)
        self.assertEqual((4, 5), (base.passed, base.total))
        self.assertIn("--trusted", process.call_args.args[0])


class TestRunnerTests(unittest.TestCase):
    def test_counts_success_not_skips_failures_or_expected_failures(self):
        class Example(unittest.TestCase):
            def test_pass(self):
                self.assertEqual(1, 1)

            def test_fail(self):
                self.fail("intentional fixture failure")

            @unittest.skip("intentional fixture skip")
            def test_skip(self):
                pass

            @unittest.expectedFailure
            def test_expected_failure(self):
                self.fail("intentional expected failure")

            @unittest.expectedFailure
            def test_unexpected_success(self):
                pass

            def test_subtest_failure(self):
                for number in (1, 2):
                    with self.subTest(number=number):
                        self.assertEqual(1, number)

            def test_all_subtests_pass(self):
                for number in (1, 2):
                    with self.subTest(number=number):
                        self.assertGreater(number, 0)

        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Example)
        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=runner.CountingResult).run(suite)
        self.assertEqual(7, result.testsRun)
        self.assertEqual(2, result.passed)


if __name__ == "__main__":
    unittest.main()
