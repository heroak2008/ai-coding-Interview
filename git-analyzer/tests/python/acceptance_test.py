"""git-analyzer tests (Python)

在临时 git 仓库中运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
MAIN_PY = PYTHON_DIR / "main.py"

# 将项目 python 目录加入 path 以便导入 TempRepo
sys.path.insert(0, str(PYTHON_DIR))
from tests.conftest import TempRepo


def run_analyzer(args: list[str], cwd: str) -> subprocess.CompletedProcess:
    """在指定工作目录运行 git-analyzer CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_summary():
    """用例 1: summary 命令正常工作"""
    with TempRepo() as repo:
        result = run_analyzer(["summary"], cwd=str(repo.tmpdir))
        assert result.returncode == 0, f"summary 应返回 0，实际 {result.returncode}"
        assert "No commits found" not in result.stdout, "有提交的仓库不应输出 no commits"
        print("PASS: 用例 1 — summary 命令正常工作")


def test_authors():
    """用例 2: authors 命令显示两位作者"""
    with TempRepo() as repo:
        result = run_analyzer(["authors"], cwd=str(repo.tmpdir))
        assert result.returncode == 0, f"authors 应返回 0，实际 {result.returncode}"
        assert "Alice" in result.stdout, "应包含 Alice"
        assert "Bob" in result.stdout, "应包含 Bob"
        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
        assert len(lines) >= 2, f"应至少有 2 行输出，实际 {len(lines)} 行"
        print("PASS: 用例 2 — authors 命令显示两位作者")


def test_commits_filter_author():
    """用例 3: commits --author Alice 只显示 Alice 的提交"""
    with TempRepo() as repo:
        result = run_analyzer(
            ["commits", "--author", "Alice"], cwd=str(repo.tmpdir)
        )
        assert result.returncode == 0, f"commits 应返回 0，实际 {result.returncode}"
        assert "Alice" in result.stdout, "应包含 Alice"
        assert "Bob" not in result.stdout, "不应包含 Bob"
        print("PASS: 用例 3 — commits --author Alice 只显示 Alice 的提交")


def test_invalid_sort_exit_code():
    """用例 4: 非法 --sort 值退出码为 2"""
    with TempRepo() as repo:
        result = run_analyzer(
            ["authors", "--sort", "invalid_sort_value"], cwd=str(repo.tmpdir)
        )
        # argparse 会在解析时直接报错，exit code 为 2
        assert result.returncode != 0, "非法 sort 应返回非零退出码"
        print("PASS: 用例 4 — 非法 --sort 值退出码非零")


# ================================================================
# TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
#
# 建议补充：
# - 非 git 仓库运行命令返回非零退出码
# - summary 输出包含正确的仓库路径
# - authors --sort name 按字母序排列
# - authors 无作者时的处理（空仓库）
# - files 命令输出文件列表
# - files --limit 限制输出数量
# - files --sort name 按名称排序
# - commits --since/--until 日期过滤
# - commits 非法日期格式返回退出码 2
# - commits 无匹配结果时输出提示
# ================================================================


def run():
    """运行所有tests。"""
    print("Running acceptance tests for git-analyzer (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("summary", test_summary),
        ("authors", test_authors),
        ("commits filter", test_commits_filter_author),
        ("invalid sort", test_invalid_sort_exit_code),
    ]:
        total += 1
        try:
            fn()
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {name} — {e}")
        except Exception as e:
            print(f"FAIL: {name} — unexpected error: {e}")

    print(f"\n通过: {passed}/{total}")
    if passed < total:
        print("注意：以上仅为基础用例，请继续补充扩展测试。")
        sys.exit(1)
    else:
        print("基础tests全部通过。")
        print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    run()
