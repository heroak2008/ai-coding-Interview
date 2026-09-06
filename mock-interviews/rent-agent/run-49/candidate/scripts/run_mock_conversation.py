"""Run and print the complete offline rent-agent conversation."""

from __future__ import annotations

import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def find_root():
    for candidate in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent):
        if (candidate / "agent" / "main.py").is_file():
            return candidate
    return SCRIPT_DIR.parent


ROOT = find_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from tests.e2e_scenario import run_complete_conversation


def main() -> int:
    result = run_complete_conversation()
    for index, turn in enumerate(result["turns"], 1):
        print("\n--- 第 %d 轮 ---" % index)
        print("用户：" + turn["user"])
        print("Agent：" + turn["response"]["message"])
        print("房源：" + ", ".join(turn["response"]["houses"]))
    print("\n[完成] 三轮端到端对话成功")
    print("LLM 调用：%d 次（全部由本地 mock HTTP 服务响应）" % result["model_calls"])
    print("房源调用：" + ", ".join(result["house_calls"]))
    action = result["actions"][0]
    print("最终动作：%s %s" % (action["action"], action["house_id"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
