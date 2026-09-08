"""Run the hidden scorer against a returned candidate package."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-root", required=True, type=Path)
    args = parser.parse_args()
    command = [
        sys.executable,
        str(ROOT / "auto-judgement" / "auto_score.py"),
        str(args.candidate_root.resolve()),
        "--level",
        "task",
    ]
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
