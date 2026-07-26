"""Build one progressive Python candidate package containing L1 through L3."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_SCRIPT_ROOT = ROOT / "tools" / "candidate-scripts"
SCRIPT_ROOT = ROOT / "scripts"
FIXTURE_FILES = (
    "baseline.jsonl",
    "grouped-statistics.jsonl",
    "slow-response.jsonl",
    "disorder-timeout.jsonl",
)


def build_package(output: Path) -> None:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")

    output.mkdir(parents=True)
    shutil.copy2(ROOT / "题目说明.md", output / "题目说明.md")
    shutil.copytree(ROOT / "change-requests", output / "change-requests")
    shutil.copytree(
        ROOT / "python",
        output / "python",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".venv"),
    )

    fixture_output = output / "fixtures"
    fixture_output.mkdir()
    for filename in FIXTURE_FILES:
        shutil.copy2(ROOT / "fixtures" / filename, fixture_output / filename)
    shutil.copy2(ROOT / "fixtures" / "candidate-README.md", fixture_output / "README.md")

    script_output = output / "scripts"
    script_output.mkdir()
    shutil.copy2(
        CANDIDATE_SCRIPT_ROOT / "check-baseline.ps1",
        script_output / "check-baseline.ps1",
    )
    shutil.copy2(
        SCRIPT_ROOT / "run-change.ps1",
        script_output / "run-change.ps1",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    try:
        build_package(args.output)
    except (OSError, FileExistsError) as error:
        parser.error(str(error))

    print(f"Created progressive candidate package: {args.output.resolve()}")
    print(
        "Open only this directory as the candidate Agent workspace; "
        "do not use the source question repository."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
