"""对 HTTP Latency Monitor 候选代码执行面试官侧黑盒评分。"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parent
DEFAULT_CANDIDATE_ROOT = ROOT.parent / "candidate-http-latency"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate-root",
        type=Path,
        default=DEFAULT_CANDIDATE_ROOT,
        help=f"候选包根目录；默认值：{DEFAULT_CANDIDATE_ROOT}",
    )
    parser.add_argument(
        "--level",
        choices=("baseline", "L1", "L2", "L3", "auto"),
        default="auto",
        help="评分目标；正式面试使用 auto",
    )
    args = parser.parse_args()

    candidate_root = args.candidate_root.resolve()
    candidate_python = candidate_root / "python"
    if not candidate_python.is_dir():
        print(
            f"[失败] 候选包中不存在 python 目录：{candidate_python}",
            file=sys.stderr,
        )
        return 2

    print(f"[评分] 候选包：{candidate_root}", flush=True)
    print(f"[评分] 模式：{args.level}", flush=True)
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "auto-judgement" / "auto_score.py"),
            str(candidate_python),
            "--level",
            args.level,
        ],
        cwd=ROOT,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
