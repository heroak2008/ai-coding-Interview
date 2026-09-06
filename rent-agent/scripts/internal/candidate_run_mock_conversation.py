"""Optional fixed happy-path demo; not task verification or scoring."""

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
    print("[可选演示] 固定三轮正常流程：查房 → 比价 → 租房。", flush=True)
    print("[说明] 使用预设 Mock，不注入模型异常，也不支持自由聊天。", flush=True)
    print("[说明] 未完成本题也可能跑通；是否运行此脚本不影响评分。", flush=True)
    result = run_complete_conversation()
    for index, turn in enumerate(result["turns"], 1):
        print("\n--- 第 %d 轮 ---" % index)
        print("用户：" + turn["user"])
        print("Agent：" + turn["response"]["message"])
        print("房源：" + ", ".join(turn["response"]["houses"]))
    print("LLM 调用：%d 次（全部由本地 mock HTTP 服务响应）" % result["model_calls"])
    print("房源调用：" + ", ".join(result["house_calls"]))
    action = result["actions"][0]
    print("最终动作：%s %s" % (action["action"], action["house_id"]))
    print("\n[演示结束] 以上仅展示正常流程，不代表本题完成或验收通过。")
    print(r"公开验收请运行：python .\scripts\verify_level.py --level task")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
