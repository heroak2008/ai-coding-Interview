"""Build and baseline-check an isolated rent-agent candidate package."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parent
DEFAULT_OUTPUT = ROOT.parent / "candidate-rent-agent"
# 动态验收（run_candidate_tests.py --trusted）使用的面试官端回归源文件。
# 它们绝不进入候选包：候选人不应提前看到动态分的全部验收用例。
HIDDEN_TEST_SOURCES = ("test_baseline.py", "test_end_to_end.py")


def copy_tree(source: Path, target: Path, *, ignore: tuple = ()) -> None:
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".venv", "logs", *ignore),
    )


def copy_public_tests(source: Path, target: Path) -> None:
    """Copy candidate-visible tests, excluding the hidden regression sources.

    The excluded files are exactly the modules loaded by
    ``auto-judgement/run_candidate_tests.py --trusted`` for the dynamic score.
    Their fixtures (``fakes.py``, ``mock_services.py``, ``e2e_scenario.py``)
    stay in the package: ``run_mock_conversation.py`` needs ``e2e_scenario``,
    and candidates may reuse them for their own added tests. ``e2e_scenario``
    itself contains no assertions, so shipping it leaks no acceptance cases.
    """
    copy_tree(source, target, ignore=HIDDEN_TEST_SOURCES)


def build_package(output: Path) -> None:
    output.mkdir(parents=True)
    for name in ("题目说明.md", "技术约定.md", "进阶扩展.md", "项目结构.md"):
        shutil.copy2(ROOT / name, output / name)
    copy_tree(ROOT / "agent", output / "agent")
    config_output = output / "config"
    config_output.mkdir()
    shutil.copy2(ROOT / "config" / "slots.json", config_output / "slots.json")
    shutil.copy2(ROOT / "config" / "system_prompt.txt", config_output / "system_prompt.txt")
    shutil.copy2(ROOT / "config" / "interview_config.json", config_output / "config.json")
    copy_public_tests(ROOT / "tests", output / "tests")
    scripts = output / "scripts"
    scripts.mkdir()
    shutil.copy2(SCRIPT_ROOT / "internal" / "candidate_verify_level.py",
                 scripts / "verify_level.py")
    shutil.copy2(SCRIPT_ROOT / "internal" / "candidate_run_mock_conversation.py",
                 scripts / "run_mock_conversation.py")


def run_checked(command, cwd: Path, label: str) -> None:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=30,
        check=False,
    )
    if result.returncode:
        detail = "\n".join(x.strip() for x in (result.stdout, result.stderr) if x.strip())
        raise RuntimeError("%s失败\n%s" % (label, detail))
    print("[通过] " + label)


def validate_package(package: Path) -> None:
    run_checked(
        [sys.executable, str(package / "scripts" / "verify_level.py"),
         "--level", "baseline"],
        package,
        "候选包公开基线",
    )
    run_checked(
        [sys.executable, str(ROOT / "auto-judgement" / "auto_score.py"),
         str(package), "--level", "baseline"],
        ROOT,
        "隐藏评分基线",
    )


def clean(package: Path) -> None:
    for directory in package.rglob("__pycache__"):
        shutil.rmtree(directory)
    for path in package.rglob("*.pyc"):
        path.unlink()


def prepare(output: Path) -> None:
    output = output.resolve()
    if output.exists():
        raise FileExistsError("输出目录已存在，请指定新目录：%s" % output)
    if output == ROOT or ROOT in output.parents:
        raise ValueError("候选包必须生成在题库 rent-agent 目录之外：%s" % output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="candidate-rent-agent-", dir=output.parent) as temp:
        staging = Path(temp) / "package"
        build_package(staging)
        validate_package(staging)
        clean(staging)
        # Create the final directory under its real parent. Moving out of a
        # Windows tempfile would preserve the private, owner-only staging ACL.
        # mkdir is exclusive: never clean up an existing/racing user directory.
        output.mkdir()
        try:
            shutil.copytree(staging, output, dirs_exist_ok=True)
        except Exception:
            shutil.rmtree(output)  # Only the new directory created above.
            raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="新候选包目录；必须尚不存在")
    args = parser.parse_args()
    print("[开始] 生成租房 Agent 候选包...", flush=True)
    try:
        prepare(args.output)
    except (OSError, RuntimeError, ValueError) as error:
        print("[失败] %s" % error, file=sys.stderr)
        return 1
    print("[成功] 候选包已生成：%s" % args.output.resolve())
    print("[提示] 只把该目录交给候选人；不要提供 auto-judgement。")
    print("[提示] 隐藏动态回归（%s）未包含在候选包内。" % ", ".join(HIDDEN_TEST_SOURCES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
