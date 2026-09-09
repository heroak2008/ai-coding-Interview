"""git-analyzer tests (Python)

在确定性夹具 git 仓库（fixtures.TempRepo）中运行 CLI 命令并逐字段验证输出。
候选人需要将测试从 7 个扩展到 12+ 个。
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()

MAIN_PY = PYTHON_DIR / "main.py"

from fixtures import TempRepo


def run_analyzer(args: list[str], cwd: str) -> subprocess.CompletedProcess:
    """在指定工作目录运行 git-analyzer CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_summary():
    """用例 1: summary 输出固定仓库的确定性统计值"""
    with TempRepo() as repo:
        result = run_analyzer(["summary"], cwd=str(repo.tmpdir))
        assert result.returncode == 0, f"summary 应返回 0，实际 {result.returncode}"
        assert "No commits found" not in result.stdout, "有提交的仓库不应输出 no commits"
        # 夹具仓库固定为 8 个提交（含 1 个 merge）、3 位作者、7 个文件
        assert "8" in result.stdout, (
            f"总提交数应为 8（夹具含 1 个 merge 提交），实际输出: {result.stdout.strip()}"
        )
        assert "3" in result.stdout, (
            f"作者数应为 3，实际输出: {result.stdout.strip()}"
        )
        print("PASS: 用例 1 — summary 输出固定仓库的确定性统计值")


def test_authors():
    """用例 2: authors 命令显示三位作者"""
    with TempRepo() as repo:
        result = run_analyzer(["authors"], cwd=str(repo.tmpdir))
        assert result.returncode == 0, f"authors 应返回 0，实际 {result.returncode}"
        assert "Alice" in result.stdout, "应包含 Alice"
        assert "Bob" in result.stdout, "应包含 Bob"
        assert "Carol" in result.stdout, "应包含 Carol"
        lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
        assert len(lines) >= 3, f"应至少有 3 行输出，实际 {len(lines)} 行"
        print("PASS: 用例 2 — authors 命令显示三位作者")


# ============================================================
# 用例 3: authors 作者提交数不得把 merge 提交计入（暴露用例）
# ============================================================
def test_authors_merge_not_double_counted():
    """用例 3: 作者提交数统计不含 merge 提交

    夹具仓库含 1 个由 Alice 创建的 --no-ff merge 提交，真实代码贡献
    计数应为 Alice 3 / Bob 3 / Carol 1（共 7 个非 merge 提交）。
    若统计把 merge 提交计入作者提交数，Alice 将显示 4 而本用例失败
    ——请检查存储层 get_authors 的 shortlog 调用是否缺少 --no-merges。
    """
    with TempRepo() as repo:
        result = run_analyzer(["authors"], cwd=str(repo.tmpdir))
        assert result.returncode == 0, f"authors 应返回 0，实际 {result.returncode}"
        alice_lines = [l for l in result.stdout.strip().split("\n")
                       if "Alice" in l]
        assert alice_lines, (
            f"authors 输出应包含 Alice 行，实际输出: {result.stdout.strip()!r}"
        )
        for line in alice_lines:
            # Alice 行提交数应为 3；merge 被误计时显示 4
            m = re.search(r"\d+", line)
            assert m is not None, f"Alice 行应包含提交数，实际: {line!r}"
            count = int(m.group())
            assert count == repo.expected["alice_commits"], (
                f"Alice 提交数应为 {repo.expected['alice_commits']}（夹具共 7 个非 merge "
                f"提交：Alice 3 / Bob 3 / Carol 1），实际显示 {count}"
                "（merge 提交被计入作者提交数时 Alice 会 +1 变为 4，"
                "请检查存储层 get_authors 的 shortlog 统计是否应加 --no-merges）"
            )
        print("PASS: 用例 3 — 作者提交数统计不含 merge 提交（Alice=3, Bob=3, Carol=1）")



def test_commits_filter_author():
    """用例 4: commits --author Alice 只显示 Alice 的提交"""
    with TempRepo() as repo:
        result = run_analyzer(
            ["commits", "--author", "Alice", "--limit", "50"],
            cwd=str(repo.tmpdir),
        )
        assert result.returncode == 0, f"commits 应返回 0，实际 {result.returncode}"
        assert "Alice" in result.stdout, "应包含 Alice"
        assert "Bob" not in result.stdout, "不应包含 Bob"
        assert "Carol" not in result.stdout, "不应包含 Carol"
        print("PASS: 用例 4 — commits --author Alice 只显示 Alice 的提交")


# ============================================================
# 用例 5: commits --since/--until 时间窗过滤
# ============================================================
def test_commits_time_window():
    """用例 5: commits --since/--until 按日期范围过滤提交

    夹具提交日期固定为 2025-03-01/03/05/07/09/11/13/15（本地 10:00）。
    窗口 --since 2025-03-06 --until 2025-03-12 应恰好命中
    Add doc_1.md（03-09）与 Add notes.md（03-11）两条提交，
    早于窗口的 module_* 与晚于窗口的 doc_2.md / Merge 均不得出现。
    """
    with TempRepo() as repo:
        result = run_analyzer(
            ["commits", "--since", "2025-03-06", "--until", "2025-03-12",
             "--limit", "50"],
            cwd=str(repo.tmpdir),
        )
        assert result.returncode == 0, f"commits 应返回 0，实际 {result.returncode}"
        assert "Add doc_1.md" in result.stdout, (
            f"时间窗内应包含 Add doc_1.md (2025-03-09)，实际输出: {result.stdout.strip()}"
        )
        assert "Add notes.md" in result.stdout, (
            f"时间窗内应包含 Add notes.md (2025-03-11)，实际输出: {result.stdout.strip()}"
        )
        assert "Add module_2.py" not in result.stdout, (
            "Add module_2.py (2025-03-05) 早于 --since 2025-03-06，不应出现"
        )
        assert "Add doc_2.md" not in result.stdout, (
            "Add doc_2.md (2025-03-13) 晚于 --until 2025-03-12，不应出现"
        )
        assert "Merge" not in result.stdout, (
            "merge 提交 (2025-03-15) 晚于 --until 2025-03-12，不应出现"
        )
        print("PASS: 用例 5 — commits --since/--until 按日期范围过滤提交")


# ============================================================
# 用例 6: --format json 机器可读输出
# ============================================================
def test_format_json():
    """用例 6: authors --format json 输出可解析的 JSON 数组

    JSON 输出需包含 name/email/commit_count 字段（summary 对应
    total_commits/total_authors/total_files），且作者提交数为不含
    merge 的真实计数（Alice 3 / Bob 3 / Carol 1）。
    """
    with TempRepo() as repo:
        result = run_analyzer(
            ["authors", "--format", "json"], cwd=str(repo.tmpdir)
        )
        assert result.returncode == 0, f"authors --format json 应返回 0，实际 {result.returncode}"
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as e:
            raise AssertionError(
                f"--format json 输出应为合法 JSON，解析失败: {e}；实际输出: {result.stdout[:400]!r}"
            )
        assert isinstance(data, list), f"authors JSON 应为数组，实际类型 {type(data).__name__}"
        assert len(data) == 3, f"应输出 3 位作者，实际 {len(data)} 位"
        by_name = {}
        for item in data:
            assert "name" in item, f"作者对象应含 name 字段，实际: {item!r}"
            by_name[item["name"]] = item
        for name, expected in [
            ("Alice", repo.expected["alice_commits"]),
            ("Bob", repo.expected["bob_commits"]),
            ("Carol", repo.expected["carol_commits"]),
        ]:
            assert name in by_name, f"应包含作者 {name}，实际: {sorted(by_name)}"
            key = [k for k in ("commit_count", "commits", "commitCount")
                   if k in by_name[name]]
            assert key, (
                f"{name} 的 JSON 应含 commit_count 字段，实际: {by_name[name]!r}"
            )
            actual = by_name[name][key[0]]
            assert actual == expected, (
                f"{name} 提交数应为 {expected}（不含 merge），实际 {actual}"
            )
        print("PASS: 用例 6 — authors --format json 输出结构化数据")


def test_invalid_sort_exit_code():
    """用例 7: 非法 --sort 值退出码为 2"""
    with TempRepo() as repo:
        result = run_analyzer(
            ["authors", "--sort", "invalid_sort_value"], cwd=str(repo.tmpdir)
        )
        # argparse 会在解析时直接报错，exit code 为 2
        assert result.returncode == 2, (
            f"非法 sort 应返回退出码 2，实际 {result.returncode}"
        )
        print("PASS: 用例 7 — 非法 --sort 值退出码为 2")



# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for git-analyzer (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("summary", test_summary),
        ("authors", test_authors),
        ("authors merge count", test_authors_merge_not_double_counted),
        ("commits filter", test_commits_filter_author),
        ("commits time window", test_commits_time_window),
        ("format json", test_format_json),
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
