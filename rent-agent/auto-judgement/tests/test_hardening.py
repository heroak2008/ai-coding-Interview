"""Regression checks against the frozen run-49 solution and deliberate mutants.

The archived submission is a read-only fixture, never copied into the starter.
These tests are interviewer-only and are not shipped in candidate packages.
"""

import copy
import unittest
from pathlib import Path

from test_scoring import scorer

REPO = Path(__file__).resolve().parents[3]
REFERENCE = REPO / "mock-interviews" / "rent-agent" / "run-49" / "candidate"


class HiddenCoverageTests(unittest.TestCase):
    def setUp(self):
        self.harness = scorer.CandidateHarness(REFERENCE)

    def test_reference_passes_all_fourteen_expanded_groups(self):
        for label, _, case in scorer.TASK_CASES:
            with self.subTest(group=label):
                case(self.harness)

    def test_no_cropping_mutant_is_rejected(self):
        reference = self.harness.Parser

        class NoCroppingParser(reference):
            def _state_digest(self, state, max_results):
                return super()._state_digest(state, 5)

        self.harness.Parser = NoCroppingParser
        with self.assertRaisesRegex(scorer.ScoreFailure, "really shrink"):
            scorer.case_token_budget(self.harness)

    def test_hardcoded_config_mutant_is_rejected(self):
        reference = self.harness.Parser
        initial_defs = copy.deepcopy(self.harness.Normalizer().defs)

        class HardcodedParser(reference):
            def _validate_delta(self, value):
                actual = self.norm.defs
                try:
                    self.norm.defs = initial_defs
                    return super()._validate_delta(value)
                finally:
                    self.norm.defs = actual

        self.harness.Parser = HardcodedParser
        with self.assertRaises(scorer.ScoreFailure):
            scorer.case_slot_whitelist(self.harness)

    def test_array_extraction_mutant_is_rejected(self):
        reference = self.harness.Parser

        class ArrayParser(reference):
            def _extract_json(self, text):
                # Reproduce the old extraction bug: strip an enclosing array.
                if text.lstrip().startswith("["):
                    text = text.strip()[1:-1]
                return super()._extract_json(text)

        self.harness.Parser = ArrayParser
        with self.assertRaises(scorer.ScoreFailure):
            scorer.case_invalid_json_fallback(self.harness)


if __name__ == "__main__":
    unittest.main()
