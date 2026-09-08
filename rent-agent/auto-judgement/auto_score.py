"""Hidden offline scorer for the rent-agent LLM contract exercise.

Usage:
    python auto_score.py <candidate-root> [--level baseline|task]

The scorer never connects to a real LLM or house API. Like the shared rubric,
it reports only the automatic component (42 points); 58 points are assessed
by the interviewer. It does not make a hiring/pass decision.
"""

from __future__ import annotations

import argparse
import ast
import copy
import ctypes
import importlib.util
import json
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


SCORER_DIR = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "base_checker", SCORER_DIR.parents[1] / "auto-judgement" / "base_checker.py"
)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
print_summary = _base.print_summary

CHECK_MAX = 37
DYNAMIC_MAX = 5
TEST_RESULT_PREFIX = "RENT_AGENT_TEST_RESULT="
# 专项 case 与候选模块导入的最长执行时间；超时按失败处理，避免候选代码死循环挂死评分器。
CASE_TIMEOUT_SECONDS = 20
IMPORT_TIMEOUT_SECONDS = 20


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


class ScoreFailure(AssertionError):
    pass


class ScriptedModel:
    def __init__(
        self,
        replies: List[Tuple[Optional[str], Optional[Dict[str, Any]]]],
    ) -> None:
        self.replies = list(replies)
        self.calls: List[str] = []

    def __call__(self, model_ip: str, session_id: str, content: str):
        self.calls.append(content)
        if not self.replies:
            raise ScoreFailure("mock model received more calls than scripted")
        return self.replies.pop(0)


def json_reply(value: Any, tokens: int = 20):
    return json.dumps(value, ensure_ascii=False), {"total_tokens": tokens}


def run_process(command: List[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 1, "", str(error))


class CaseTimeout(Exception):
    """A candidate call exceeded its wall-clock budget."""


_stuck_threads: List[threading.Thread] = []


def _break_worker_thread(thread: threading.Thread, grace: float = 2.0) -> None:
    """Break a candidate busy loop by injecting an exception into the worker.

    ``future.result(timeout=...)`` only stops waiting; a ``join(timeout)`` does
    the same here: the worker thread would otherwise keep spinning until
    process exit. Injecting ``TimeoutError`` breaks pure-Python ``while True``
    loops. A thread wedged inside a C call cannot be recovered; it is kept as a
    daemon so it cannot block scorer exit.
    """
    deadline = time.monotonic() + grace
    while thread.is_alive() and time.monotonic() < deadline:
        ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_long(thread.ident), ctypes.py_object(TimeoutError)
        )
        time.sleep(0.05)
    if thread.is_alive():
        _stuck_threads.append(thread)


def run_bounded(description: str, function, *args, timeout: float = CASE_TIMEOUT_SECONDS):
    """Run candidate code in a worker thread bounded by a wall-clock timeout.

    Candidate submissions execute inside the scorer process, so an import or
    case call that never returns must not hang the whole run: the call is
    scored FAIL on timeout and the worker thread is forcibly interrupted.
    The worker is a daemon thread joined with a deadline, so a candidate
    wedged inside an uninterruptible C call cannot block process exit either.
    """
    outcome: Dict[str, Any] = {}

    def wrapped():
        outcome["thread"] = threading.current_thread()
        try:
            outcome["value"] = function(*args)
        except BaseException as error:  # candidate code may raise anything
            outcome["error"] = error

    worker = threading.Thread(
        target=wrapped, name="rent-agent-case", daemon=True,
    )
    worker.start()
    worker.join(timeout)
    if "value" in outcome:
        return outcome["value"]
    if "error" in outcome:
        raise outcome["error"]
    print("  [超时] %s 超过 %s 秒未返回，按失败处理" % (description, timeout))
    _break_worker_thread(worker)
    raise CaseTimeout("%s timed out after %s seconds" % (description, timeout))


def import_candidate(root: Path):
    sys.path.insert(0, str(root))
    for name in list(sys.modules):
        if name == "agent" or name.startswith("agent."):
            del sys.modules[name]
    from agent.normalizer import Normalizer
    from agent.parser import Parser

    return Parser, Normalizer


class CandidateHarness:
    def __init__(self, root: Path):
        parser_class, normalizer_class = run_bounded(
            "import candidate", import_candidate, root, timeout=IMPORT_TIMEOUT_SECONDS
        )
        self.Parser = parser_class
        self.Normalizer = normalizer_class

    def parse(self, replies, message="海淀两居", budget=950, state=None, normalizer=None):
        normalizer = normalizer if normalizer is not None else self.Normalizer()
        parser = self.Parser({"prompt_token_budget": budget}, normalizer)
        model = ScriptedModel(replies)
        parser._call_model = model
        result = parser.parse(
            "mock.invalid",
            "hidden-session",
            message,
            state if state is not None else {"slots": {}, "last_results": [], "rented": []},
        )
        if not isinstance(result, dict):
            raise ScoreFailure("Parser.parse() must return a dict")
        return result, model


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ScoreFailure(message)


def canonical_good(**changes):
    value = {
        "intent": "query",
        "set": {},
        "clear": [],
        "reset": False,
        "sort": {},
        "action": {},
        "chat_reply": "",
    }
    value.update(changes)
    return value


def case_canonical_defaults(h: CandidateHarness) -> None:
    result, model = h.parse([json_reply({"intent": "query"})])
    require(len(model.calls) == 1, "valid output should be accepted on first call")
    require(set(result) == {"intent", "set", "clear", "reset", "sort", "action", "chat_reply"},
            "accepted delta must contain only the seven canonical fields")
    require(result["set"] == {} and result["clear"] == [], "missing containers need defaults")
    require(result["reset"] is False and result["chat_reply"] == "", "missing scalar defaults are wrong")


def case_unknown_top_level(h: CandidateHarness) -> None:
    invalid = {"intent": "query", "_fallback": True}
    good = canonical_good(set={"district": ["海淀"]})
    result, model = h.parse([json_reply(invalid), json_reply(good)])
    require(len(model.calls) == 2, "unknown top-level field must trigger one retry")
    require(not result.get("_fallback") and result.get("set") == good["set"],
            "the second valid delta should be returned")


def case_container_types(h: CandidateHarness) -> None:
    invalids = [
        {},
        {"intent": []},
        {"intent": {}},
        {"intent": "query", "set": []},
        {"intent": "query", "clear": "district"},
        {"intent": "query", "reset": 1},
        {"intent": "query", "reset": 0},
        {"intent": "query", "clear": [{}]},
        {"intent": "query", "sort": []},
        {"intent": "query", "action": []},
        {"intent": "query", "chat_reply": ["hi"]},
    ]
    for invalid in invalids:
        result, model = h.parse([json_reply(invalid), json_reply(canonical_good())])
        require(len(model.calls) == 2 and not result.get("_fallback"),
                "invalid field type was accepted: %r" % invalid)


def case_slot_whitelist(h: CandidateHarness) -> None:
    variants = [
        {"intent": "query", "set": {"sql": "drop table houses"}},
        {"intent": "query", "clear": ["district", "secret_slot"]},
        {"intent": "rent", "action": {"house_ref": {
            "type": "predicate", "set": {"admin": True}
        }}},
    ]
    for invalid in variants:
        result, model = h.parse([json_reply(invalid), json_reply(canonical_good())])
        require(len(model.calls) == 2 and result.get("intent") == "query",
                "unknown slot must invalidate the whole delta: %r" % invalid)
    normalizer = h.Normalizer()
    normalizer.defs = copy.deepcopy(normalizer.defs)
    keys = ("audit_api_condition", "audit_local_condition", "audit_mirror_condition")
    normalizer.defs["api_param"][keys[0]] = "external_audit_condition"
    normalizer.defs["local_only"].append(keys[1])
    normalizer.defs["mirror_extra"].append(keys[2])
    for key in keys:
        value = canonical_good(set={key: "unchanged"}, clear=[key], action={
            "house_ref": {"type": "predicate", "set": {key: "unchanged"}}})
        result, model = h.parse([json_reply(value)], normalizer=normalizer)
        require(len(model.calls) == 1 and result == value,
                "configured slot must be accepted in set, clear and predicate: %s" % key)
    del normalizer.defs["api_param"][keys[0]]
    for value in (canonical_good(set={keys[0]: 1}), canonical_good(clear=[keys[0]]),
                  canonical_good(intent="rent", action={"house_ref": {
                      "type": "predicate", "set": {keys[0]: 1}}})):
        result, model = h.parse([json_reply(value), json_reply(value)], normalizer=normalizer)
        require(len(model.calls) == 2 and result.get("_fallback_reason") == "invalid_schema",
                "removed configuration key must no longer be accepted")


def case_clear_dedup(h: CandidateHarness) -> None:
    value = {"intent": "query", "clear": ["district", "district", "max_price"]}
    result, model = h.parse([json_reply(value)])
    require(len(model.calls) == 1, "valid clear list should not retry")
    require(result.get("clear") == ["district", "max_price"],
            "clear entries must be de-duplicated while preserving order")


def case_sort_contract(h: CandidateHarness) -> None:
    valid = [
        {"by": "subway_distance", "order": "asc"},
        {"by": "price", "order": "desc"},
        {"by": "area", "order": "asc"},
    ]
    for sort in valid:
        result, model = h.parse([json_reply({"intent": "query", "sort": sort})])
        require(len(model.calls) == 1 and result.get("sort") == sort,
                "valid sort was rejected: %r" % sort)
    invalid = [
        {"by": [], "order": "asc"},
        {"by": "price", "order": {}},
        {"by": "subway", "order": "asc"},
        {"by": "price"},
        {"by": "price", "order": "up"},
        {"by": "price", "order": "asc", "nulls": "first"},
    ]
    for sort in invalid:
        result, model = h.parse([json_reply({"intent": "query", "sort": sort}),
                                 json_reply(canonical_good())])
        require(len(model.calls) == 2 and result.get("sort") == {},
                "invalid sort was accepted: %r" % sort)


def case_valid_actions(h: CandidateHarness) -> None:
    refs = [
        {"type": "index", "value": 0},
        {"type": "index", "value": -1},
        {"type": "id", "value": "HF_907"},
        {"type": "predicate", "set": {"district": ["海淀"], "elevator": True}},
    ]
    for index, ref in enumerate(refs):
        intent = ("rent", "terminate", "offline")[index % 3]
        action = {"house_ref": ref, "platform": "安居客"}
        result, model = h.parse([json_reply({"intent": intent, "action": action})])
        require(len(model.calls) == 1 and result.get("action") == action,
                "valid action was rejected: %r" % action)


def case_invalid_actions(h: CandidateHarness) -> None:
    actions = [
        {},
        {"house_ref": {"type": "index", "value": True}},
        {"house_ref": {"type": "index", "value": -2}},
        {"house_ref": {"type": "index", "value": 1.0}},
        {"house_ref": {"type": [], "value": 0}},
        {"house_ref": {"type": "id", "value": "hf_1"}},
        {"house_ref": {"type": "id", "value": "HF_X"}},
        {"house_ref": {"type": "id", "value": "HF_1\n"}},
        {"house_ref": {"type": "predicate", "set": []}},
        {"house_ref": {"type": "id", "value": "HF_1", "extra": 1}},
        {"house_ref": {"type": "id", "value": "HF_1"}, "platform": "贝壳"},
        {"house_ref": {"type": "id", "value": "HF_1"}, "platform": []},
        {"house_ref": {"type": "id", "value": "HF_1"}, "confirm": True},
    ]
    for action in actions:
        invalid = {"intent": "rent", "action": action}
        result, model = h.parse([json_reply(invalid), json_reply(canonical_good())])
        require(len(model.calls) == 2 and result.get("intent") == "query",
                "invalid action was accepted: %r" % action)


def case_non_action_payload(h: CandidateHarness) -> None:
    action = {"house_ref": {"type": "id", "value": "HF_42"}, "platform": "__cheapest__"}
    result, model = h.parse([json_reply({"intent": "query", "action": action})])
    require(len(model.calls) == 1 and result.get("action") == action,
            "a structurally valid optional action may be retained for non-action intents")


def case_invalid_json_fallback(h: CandidateHarness) -> None:
    for raw in ("```json\n[1, 2]\n```", '[{"intent":"query"}]', '{"intent":', "null"):
        result, model = h.parse([("not json", {"total_tokens": 5}), (raw, {"total_tokens": 5})])
        require(len(model.calls) == 2, "invalid JSON should be tried at most twice")
        require(result.get("_fallback") is True, "invalid JSON must fall back to rules")
        require(result.get("_fallback_reason") == "invalid_json", "wrong invalid JSON reason")
        require(result.get("_attempts") == 2, "wrong attempt count after two invalid outputs")
        require(result.get("set", {}).get("district") == ["海淀"], "must actually use rules parsing")


def case_invalid_schema_fallback(h: CandidateHarness) -> None:
    bad = json_reply({"intent": "destroy"})
    result, model = h.parse([bad, bad])
    require(len(model.calls) == 2, "invalid schema should retry only once")
    require(result.get("_fallback") is True, "invalid schema must fall back")
    require(result.get("_fallback_reason") == "invalid_schema", "wrong schema reason")
    require(result.get("_attempts") == 2, "wrong attempt count after schema failures")


def case_model_unavailable(h: CandidateHarness) -> None:
    for replies in ([(None, None)], [("not json", {}), (None, None)],
                    [json_reply({"intent": "bad"}), (None, None)],
                    [json_reply(canonical_good(), 951), (None, None)]):
        result, model = h.parse(replies)
        require(len(model.calls) == len(replies), "unavailable model must stop further calls")
        require(result.get("_fallback") is True, "unavailable model must fall back")
        require(result.get("_fallback_reason") == "model_unavailable", "wrong unavailable reason")
        require(result.get("_attempts") == len(replies), "wrong actual attempt count")


def case_final_reason(h: CandidateHarness) -> None:
    result, model = h.parse([
        ("not json", {"total_tokens": 5}),
        json_reply({"intent": "unknown"}),
    ])
    require(len(model.calls) == 2, "mixed failures should make two calls")
    require(result.get("_fallback_reason") == "invalid_schema",
            "fallback reason must reflect the final unusable response")
    result, model = h.parse([json_reply({"intent": "unknown"}), ("not json", {})])
    require(len(model.calls) == 2 and result.get("_fallback_reason") == "invalid_json",
            "schema followed by JSON failure must record invalid_json")
    require(result.get("_attempts") == 2, "mixed failures must record two attempts")


def case_token_budget(h: CandidateHarness) -> None:
    first = canonical_good(set={"district": ["海淀"]})
    second = canonical_good(set={"district": ["西城"]})
    state = {"slots": {}, "rented": [], "last_results": [
        {"id": "HF_%d" % index, "community": "Audit", "price": 7000 + index}
        for index in range(601, 607)]}
    before = copy.deepcopy(state)
    result, model = h.parse([json_reply(first, 951), json_reply(second, 1200)], budget=950, state=state)
    require(len(model.calls) == 2, "over-budget first response should trigger one retry")
    require(result.get("set") == second["set"] and not result.get("_fallback"),
            "valid second response after token retry should be accepted")
    require("HF_605" in model.calls[0] and "HF_606" not in model.calls[0],
            "first digest must include only the first five houses")
    require("HF_603" in model.calls[1] and "HF_604" not in model.calls[1]
            and "HF_605" not in model.calls[1], "retry digest must really shrink to three houses")
    require(state == before, "digest trimming must not mutate conversation state")
    result, model = h.parse([json_reply(first, 950)], budget=950)
    require(len(model.calls) == 1 and result == first, "exact budget must not retry")
    for bad, reason in ((json_reply({"intent": "bad"}), "invalid_schema"),
                        (("not json", {}), "invalid_json")):
        result, model = h.parse([json_reply(first, 951), bad], budget=950)
        require(len(model.calls) == 2 and result.get("_fallback_reason") == reason
                and result.get("_attempts") == 2, "budget retry followed by failure must not call a third time")
    result, model = h.parse([("not json", {}), json_reply(second, 1200)], budget=950)
    require(len(model.calls) == 2 and result == second, "all retry causes must share the two-call budget")


def count_candidate_tests(root: Path) -> int:
    """Count test functions in syntactically valid candidate test files.

    A file that cannot even be parsed would never be collected or run, so it
    earns no count points; this is the minimal quality gate on top of the raw
    function count. The package ships mock fixtures only (the interviewer-held
    regression sources are excluded), so every counted test is candidate work.
    """
    total = 0
    for path in sorted((root / "tests").glob("test_*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            continue
        total += sum(
            1 for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
        )
    return total


def unparseable_test_files(root: Path) -> List[str]:
    """Names of candidate test files that fail the syntax gate."""
    broken = []
    for path in sorted((root / "tests").glob("test_*.py")):
        try:
            ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            broken.append(path.name)
    return broken


def test_count_points(count: int) -> int:
    # Same thresholds as the other standard questions; candidate packages ship
    # mock fixtures only, so every counted test is candidate-authored.
    return 3 if count >= 8 else (1 if count >= 4 else 0)


def dynamic_points(passed: int, total: int) -> int:
    # Same integer-truncated pass-ratio calculation as the shared questions.
    return passed * DYNAMIC_MAX // total if total > 0 else 0


@dataclass
class BaselineResult:
    checks: List[Tuple[str, bool, str]]
    passed: int
    total: int

    @property
    def ok(self) -> bool:
        return all(ok for _, ok, _ in self.checks)


def read_test_result(test_result):
    passed, total = 0, 0
    reported = False
    for line in test_result.stdout.splitlines():
        if line.startswith(TEST_RESULT_PREFIX):
            try:
                counts = json.loads(line[len(TEST_RESULT_PREFIX):])
                passed, total = counts["passed"], counts["total"]
                if type(passed) is not int or type(total) is not int or not 0 <= passed <= total:
                    raise ValueError("invalid test counts")
                reported = True
            except (ValueError, TypeError, KeyError):
                passed, total = 0, 0
                reported = False
    tests_ok = reported and total > 0 and passed == total and test_result.returncode == 0
    # An abnormal process exit after an apparent all-pass report is not a pass.
    if test_result.returncode != 0 and passed == total:
        passed = 0
    detail = (test_result.stderr or test_result.stdout).strip()[-1000:]
    if not reported or total == 0:
        detail = "未获得有效测试结果，或未发现测试。\n" + detail
    return tests_ok, detail, passed, total


def baseline_checks(root: Path) -> BaselineResult:
    checks = []
    compile_result = run_process(
        [sys.executable, "-B", "-m", "compileall", "-q", "agent"], root
    )
    checks.append(("source compiles", compile_result.returncode == 0,
                   (compile_result.stderr or compile_result.stdout).strip()))
    # The candidate package ships no starter test files (the hidden regression
    # sources are excluded at packaging time), so an empty candidate-side
    # discovery is a normal starting state: only failures matter, and the
    # candidate's own test count is judged separately by count_candidate_tests.
    has_candidate_tests = any((root / "tests").glob("test_*.py"))
    command = [sys.executable, "-B", str(SCORER_DIR / "run_candidate_tests.py"), str(root)]
    if has_candidate_tests:
        ok, detail, own_passed, own_total = read_test_result(run_process(command, root))
        checks.append(("candidate-visible tests (%d/%d)" % (own_passed, own_total), ok, detail))
    else:
        own_passed, own_total = 0, 0
        checks.append(("candidate-visible tests (0/0)", True, "候选包初始无公开测试文件"))
    ok, detail, passed, total = read_test_result(run_process(command + ["--trusted"], root))
    checks.append(("interviewer-held regression (%d/%d)" % (passed, total), ok, detail))
    return BaselineResult(checks, passed, total)


TASK_CASES: List[Tuple[str, int, Callable[[CandidateHarness], None]]] = [
    ("canonical defaults", 3, case_canonical_defaults),
    ("unknown top-level rejection", 2, case_unknown_top_level),
    ("container type validation", 3, case_container_types),
    ("dynamic slot whitelist", 3, case_slot_whitelist),
    ("clear de-duplication", 2, case_clear_dedup),
    ("sort contract", 3, case_sort_contract),
    ("valid action references", 2, case_valid_actions),
    ("invalid action rejection", 3, case_invalid_actions),
    ("optional non-action payload", 1, case_non_action_payload),
    ("invalid JSON fallback", 3, case_invalid_json_fallback),
    ("invalid schema fallback", 3, case_invalid_schema_fallback),
    ("model unavailable fast fallback", 3, case_model_unavailable),
    ("final failure reason", 1, case_final_reason),
    ("token budget regression", 2, case_token_budget),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate_root", type=Path)
    parser.add_argument("--level", choices=("baseline", "task"), default="task")
    args = parser.parse_args()
    root = args.candidate_root.resolve()
    if not (root / "agent" / "parser.py").is_file():
        print("[失败] candidate root 中缺少 agent/parser.py", file=sys.stderr)
        return 2

    base = baseline_checks(root)
    print("Baseline")
    for label, ok, detail in base.checks:
        print("  %s %s" % ("PASS" if ok else "FAIL", label))
        if not ok and detail:
            print("    " + detail.replace("\n", "\n    "))
    if args.level == "baseline":
        print("Baseline result: %s (环境检查，不计候选人得分)" % ("PASS" if base.ok else "FAIL"))
        return 0 if base.ok else 1

    harness = None
    try:
        harness = CandidateHarness(root)
    except CaseTimeout as error:
        print("  FAIL import candidate: %s" % error)
    except Exception as error:
        print("  FAIL import candidate: %s" % error)

    score = 0
    print("专项检查")
    for label, points, fn in TASK_CASES:
        if harness is None:
            print("  FAIL %-35s 0/%d  candidate import failed" % (label, points))
            continue
        try:
            run_bounded("专项 case「%s」" % label, fn, harness)
        except CaseTimeout as error:
            print("  FAIL %-35s 0/%d  %s" % (label, points, error))
        except Exception as error:
            print("  FAIL %-35s 0/%d  %s" % (label, points, error))
        else:
            score += points
            print("  PASS %-35s %d/%d" % (label, points, points))

    test_count = count_candidate_tests(root)
    test_points = test_count_points(test_count)
    score += test_points
    print("  %s %-35s %d/3  found=%d (>=8: 3; >=4: 1)" % (
        "PASS" if test_points == 3 else "PART", "candidate test count", test_points, test_count
    ))
    broken = unparseable_test_files(root)
    if broken:
        print("  [提示] 以下测试文件语法无法解析，未计入数量分：%s" % ", ".join(broken))
    dynamic_score = dynamic_points(base.passed, base.total)
    print("动态验收: %d/%d 个面试官端回归测试通过" % (base.passed, base.total))
    print_summary(score, dynamic_score, CHECK_MAX, static_label="专项检查")
    print("最终分 = 自动评分建议 + 人工评分（满分 100）；按通用分层标准判定。")
    print("本命令成功退出仅表示评分完成，不代表候选人通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
