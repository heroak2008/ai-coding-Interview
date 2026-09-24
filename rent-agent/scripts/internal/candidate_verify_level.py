"""Public offline verification for the rent-agent interview exercise."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


SCRIPT_DIR = Path(__file__).resolve().parent


def find_root() -> Path:
    for candidate in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent):
        if (candidate / "agent" / "parser.py").is_file():
            return candidate
    return SCRIPT_DIR.parent


ROOT = find_root()

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


class VerificationError(AssertionError):
    pass


class VerificationArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        print(f"[失败] 参数错误：{message}", file=sys.stderr)
        raise SystemExit(1)


class ScriptedModel:
    def __init__(
        self,
        replies: List[Tuple[Optional[str], Optional[Dict[str, Any]]]],
    ):
        self.replies = list(replies)
        self.calls = 0

    def __call__(self, model_ip: str, session_id: str, content: str):
        self.calls += 1
        if not self.replies:
            raise AssertionError("mock model received too many calls")
        return self.replies.pop(0)


def run(command: List[str], label: str) -> None:
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )
    if result.returncode:
        details = (result.stderr or result.stdout).strip()
        raise VerificationError(f"{label}失败：{details[-1600:]}")
    print(f"[通过] {label}")


def load_parser():
    sys.path.insert(0, str(ROOT))
    from agent.normalizer import Normalizer
    from agent.parser import Parser

    normalizer = Normalizer()
    parser = Parser({"prompt_token_budget": 950}, normalizer)
    return parser


def parse_with(replies, message="海淀两居"):
    parser = load_parser()
    model = ScriptedModel(replies)
    parser._call_model = model
    result = parser.parse("mock.invalid", "public-session", message, {"slots": {}})
    return result, model.calls


def verify_baseline() -> None:
    run([sys.executable, "-B", "-m", "compileall", "-q", "agent"], "源码编译")
    if any((ROOT / "tests").glob("test_*.py")):
        run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
            "公开基线测试",
        )
    else:
        # 候选包不预置公开测试文件（隐藏回归不进入候选包）；无测试时
        # 只跳过本地发现，端到端基线由 scripts/run_mock_conversation.py 展示。
        print("[通过] 公开基线测试（初始无预置测试文件，请自行补充）")


def verify_task() -> None:
    good = json.dumps({
        "intent": "query",
        "set": {"district": ["海淀"]},
        "clear": [],
        "reset": False,
        "sort": {},
        "action": {},
        "chat_reply": "",
    }, ensure_ascii=False)

    result, calls = parse_with([
        (json.dumps({"intent": "query", "set": []}), {"total_tokens": 20}),
        (good, {"total_tokens": 30}),
    ])
    if calls != 2 or result.get("intent") != "query" or result.get("_fallback"):
        raise VerificationError("schema 非法后应只重试一次，并接受第二次合法结果")
    print("[通过] schema 非法后重试")

    bad_intent = json.dumps({"intent": "delete_everything"})
    result, calls = parse_with([
        (bad_intent, {"total_tokens": 10}),
        (bad_intent, {"total_tokens": 10}),
    ])
    if not result.get("_fallback") or result.get("_fallback_reason") != "invalid_schema":
        raise VerificationError("连续 schema 非法后应规则降级并标记 invalid_schema")
    if result.get("_attempts") != 2 or calls != 2:
        raise VerificationError("连续 schema 非法时 _attempts 应为 2")
    print("[通过] schema 非法降级元数据")

    result, calls = parse_with([(None, None)])
    if not result.get("_fallback") or result.get("_fallback_reason") != "model_unavailable":
        raise VerificationError("模型不可达时应规则降级并标记 model_unavailable")
    if result.get("_attempts") != 1 or calls != 1:
        raise VerificationError("模型不可达时不得发起第二次调用")
    print("[通过] 模型不可达快速降级")


def main() -> int:
    parser = VerificationArgumentParser(description=__doc__)
    parser.add_argument("--level", choices=("baseline", "task"), default="baseline")
    args = parser.parse_args()
    try:
        verify_baseline()
        if args.level == "task":
            verify_task()
    except Exception as error:
        print(f"[失败] {error}", file=sys.stderr)
        return 1
    print(f"[完成] {args.level} 公开验证通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
