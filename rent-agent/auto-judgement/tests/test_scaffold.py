"""Interviewer-owned regressions; keep the starter's pipeline behaviour and
package-building rules stable (the package itself ships no starter tests)."""

import copy
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent.pipeline import Pipeline

SPEC = importlib.util.spec_from_file_location("prepare_rent", ROOT / "scripts" / "prepare_candidate.py")
prepare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare)


class PriceConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.pipeline = Pipeline({})
        self.pipeline.client = Mock()
        self.pipeline.client.rent.return_value = True
        self.pipeline.client.listing.return_value = [
            {"listing_platform": "链家", "price": 7500},
            {"listing_platform": "安居客", "price": 7600},
        ]
        self.item = {"id": "HF_101", "community": "测试小区", "price": 7600,
                     "platform": "安居客", "subway_distance": 500}
        self.state = {"last_results": [self.item], "rented": [], "rented_map": {}}

    def rent(self, platform):
        return self.pipeline._handle_action(self.state, "rent", {
            "house_ref": {"type": "index", "value": 0}, "platform": platform,
        }, [])[0]

    def test_cheapest_platform_and_confirmation_use_same_price(self):
        original = copy.deepcopy(self.item)
        message = self.rent("__cheapest__")
        self.assertIn("链家", message)
        self.assertIn("7500元/月", message)
        self.assertNotIn("7600元/月", message)
        self.assertEqual(original, self.item)
        self.pipeline.client.listing.assert_called_once_with("HF_101")
        self.pipeline.client.rent.assert_called_once_with("HF_101", "链家")
        self.assertEqual({"HF_101": "链家"}, self.state["rented_map"])

    def test_explicit_platform_does_not_report_cheapest_price(self):
        self.assertIn("7600元/月", self.rent("安居客"))
        self.pipeline.client.rent.assert_called_once_with("HF_101", "安居客")

    def test_current_listings_update_previous_comparison(self):
        self.item["prices"] = {"链家": 7500, "安居客": 7600}
        self.pipeline.client.listing.return_value[0]["price"] = 8000
        self.assertIn("7600元/月", self.rent("__cheapest__"))
        self.pipeline.client.rent.assert_called_once_with("HF_101", "安居客")

    def test_missing_selected_price_is_not_another_platforms_price(self):
        self.pipeline.client.listing.return_value = []
        message = self.rent("链家")
        self.assertIn("租金待确认", message)
        self.assertNotIn("7600元/月", message)

    def test_same_platform_aggregate_price_can_be_used(self):
        self.pipeline.client.listing.return_value = []
        self.assertIn("7600元/月", self.rent("安居客"))

    def test_failed_action_does_not_record_a_rental(self):
        self.pipeline.client.rent.return_value = False
        before = copy.deepcopy(self.state)
        message = self.rent("__cheapest__")
        self.assertNotIn("已为您", message)
        self.assertEqual(before, self.state)


class CandidatePackageTests(unittest.TestCase):
    def test_hidden_regression_sources_never_ship_in_candidate_package(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / "candidate"
            prepare.build_package(package)
            shipped = sorted(path.name for path in (package / "tests").iterdir())
            # 恰好排除动态分使用的两个 trusted 源文件；夹具保留（演示脚本
            # 依赖 e2e_scenario，候选人自写测试也需要 mock 夹具）。
            self.assertNotIn("test_baseline.py", shipped)
            self.assertNotIn("test_end_to_end.py", shipped)
            self.assertIn("e2e_scenario.py", shipped)
            self.assertIn("fakes.py", shipped)
            self.assertIn("mock_services.py", shipped)
            self.assertNotIn("auto-judgement", [p.name for p in package.iterdir()])

    def test_optional_demo_does_not_imply_task_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / "candidate"
            prepare.build_package(package)
            statement = (package / "题目说明.md").read_text(encoding="utf-8")
            verification, example = statement.split("### 可选：查看固定正常流程示例", 1)
            self.assertNotIn("run_mock_conversation.py", verification)
            self.assertIn("run_mock_conversation.py", example)
            demo = subprocess.run([
                sys.executable, "-B", str(package / "scripts" / "run_mock_conversation.py"),
            ], cwd=package, capture_output=True, text=True, encoding="utf-8", timeout=25)
            self.assertEqual(0, demo.returncode, demo.stderr)
            self.assertIn("固定三轮正常流程", demo.stdout)
            self.assertIn("不注入模型异常", demo.stdout)
            self.assertIn("未完成本题也可能跑通", demo.stdout)
            self.assertIn("不代表本题完成或验收通过", demo.stdout)
            self.assertIn("verify_level.py --level task", demo.stdout)
            self.assertNotIn("三轮端到端对话成功", demo.stdout)
            self.assertEqual(3, demo.stdout.count("--- 第 "))
            self.assertIn("最终动作：rent HF_101", demo.stdout)
            task = subprocess.run([
                sys.executable, "-B", str(package / "scripts" / "verify_level.py"), "--level", "task",
            ], cwd=package, capture_output=True, text=True, encoding="utf-8", timeout=25)
            self.assertEqual(1, task.returncode, task.stdout + task.stderr)
            self.assertIn("schema 非法后应只重试一次", task.stderr)

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(prepare, "build_package") as build:
            with self.assertRaises(FileExistsError):
                prepare.prepare(Path(directory))
            build.assert_not_called()

    def test_output_inside_mother_is_rejected(self):
        with self.assertRaises(ValueError):
            prepare.prepare(ROOT / "must-not-create-candidate")

    def test_copy_failure_removes_only_new_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate"
            def build(path):
                path.mkdir()
            with patch.object(prepare, "build_package", side_effect=build), \
                 patch.object(prepare, "validate_package"), \
                 patch.object(prepare.shutil, "copytree", side_effect=OSError("copy failed")):
                with self.assertRaises(OSError):
                    prepare.prepare(output)
            self.assertFalse(output.exists())
            self.assertTrue(Path(directory).exists())

    def test_trusted_regression_survives_missing_candidate_tests(self):
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / "candidate"
            prepare.build_package(package)
            # These are newly-created disposable fixtures, not user submissions.
            shutil.rmtree(package / "tests")
            result = subprocess.run([
                sys.executable, "-B", str(ROOT / "auto-judgement" / "run_candidate_tests.py"),
                str(package), "--trusted",
            ], capture_output=True, text=True, encoding="utf-8", timeout=25)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn('"passed": 5, "total": 5', result.stdout)
            # A broken submitted agent must fail, even though the mother passes.
            (package / "agent" / "parser.py").write_text("raise RuntimeError('broken submission')\n", encoding="utf-8")
            result = subprocess.run([
                sys.executable, "-B", str(ROOT / "auto-judgement" / "run_candidate_tests.py"),
                str(package), "--trusted",
            ], capture_output=True, text=True, encoding="utf-8", timeout=25)
            self.assertNotEqual(0, result.returncode)
            self.assertIn("broken submission", result.stderr)


if __name__ == "__main__":
    unittest.main()
