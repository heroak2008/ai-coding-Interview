"""生成一份包含 L1 至 L3 的 Python 候选包。"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parent
INTERNAL_SCRIPT_ROOT = SCRIPT_ROOT / "internal"
DEFAULT_OUTPUT = ROOT.parent / "candidate-http-latency"
FIXTURE_FILES = (
    "baseline.jsonl",
    "grouped-statistics.jsonl",
    "slow-response.jsonl",
    "disorder-timeout.jsonl",
)


def build_package(output: Path) -> None:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"输出目录已存在，请指定一个新目录：{output}")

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
        INTERNAL_SCRIPT_ROOT / "candidate_verify_level.py",
        script_output / "verify_level.py",
    )


def run_validation(command: list[str], cwd: Path, label: str) -> None:
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
        check=False,
    )
    if result.returncode == 0:
        print(f"[通过] {label}")
        return

    details = "\n".join(
        part.strip() for part in (result.stdout, result.stderr) if part.strip()
    )
    raise RuntimeError(f"{label}失败\n{details}")


def validate_package(package_root: Path) -> None:
    run_validation(
        [
            sys.executable,
            str(package_root / "scripts" / "verify_level.py"),
            "--level",
            "baseline",
        ],
        package_root,
        "候选包公开基线",
    )
    run_validation(
        [
            sys.executable,
            str(ROOT / "auto-judgement" / "auto_score.py"),
            str(package_root / "python"),
            "--level",
            "baseline",
        ],
        ROOT,
        "面试官隐藏评分基线",
    )


def clean_runtime_artifacts(package_root: Path) -> None:
    """移除生成阶段自检产生的缓存，保持候选包整洁。"""
    for cache_directory in package_root.rglob("__pycache__"):
        shutil.rmtree(cache_directory)
    for bytecode_file in package_root.rglob("*.pyc"):
        bytecode_file.unlink()


def prepare_package(output: Path) -> None:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"输出目录已存在，请指定一个新目录：{output}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="candidate-http-latency-",
        dir=output.parent,
    ) as temp_directory:
        staging = Path(temp_directory) / "package"
        build_package(staging)
        validate_package(staging)
        clean_runtime_artifacts(staging)
        shutil.move(str(staging), str(output))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=(
            "候选包输出目录，该目录必须尚不存在；"
            f"默认值：{DEFAULT_OUTPUT}"
        ),
    )
    args = parser.parse_args()

    print("[开始] 正在生成包含 L1-L3 的候选包...", flush=True)
    try:
        prepare_package(args.output)
    except (OSError, RuntimeError) as error:
        print(f"[失败] 候选包生成失败：{error}", file=sys.stderr)
        return 1

    print(f"[成功] 候选包已生成：{args.output.resolve()}")
    print(
        "[提示] 请只将上述目录作为候选人 Agent 工作区，"
        "不要使用题库母版目录。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
