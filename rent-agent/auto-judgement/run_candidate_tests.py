"""Run candidate unittest tests and report actual successes for partial credit."""

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path


class CountingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1


def trusted_suite(root):
    """Use interviewer test sources, but import the submitted agent implementation.

    This prevents accidental deletion/replacement of public tests changing the
    denominator. It is not a security sandbox for hostile Python submissions.
    """
    trusted_root = Path(__file__).resolve().parents[1]
    # Public test modules must not prepend the mother project ahead of root.
    if str(trusted_root) not in sys.path:
        sys.path.append(str(trusted_root))
    for name in list(sys.modules):
        if name == "tests" or name.startswith("tests."):
            del sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        "tests", trusted_root / "tests" / "__init__.py",
        submodule_search_locations=[str(trusted_root / "tests")],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["tests"] = module
    spec.loader.exec_module(module)
    import agent
    if Path(agent.__file__).resolve().parent != root / "agent":
        raise RuntimeError("trusted regression did not import the candidate agent")
    return unittest.defaultTestLoader.loadTestsFromNames([
        "tests.test_baseline", "tests.test_end_to_end",
    ])


def main():
    root = Path(sys.argv[1]).resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    suite = (trusted_suite(root) if "--trusted" in sys.argv[2:] else
             unittest.defaultTestLoader.discover("tests", top_level_dir=str(root)))
    result = unittest.TextTestRunner(verbosity=2, resultclass=CountingResult).run(suite)
    print("RENT_AGENT_TEST_RESULT=" + json.dumps({
        "passed": result.passed,
        "total": result.testsRun,
    }), flush=True)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
