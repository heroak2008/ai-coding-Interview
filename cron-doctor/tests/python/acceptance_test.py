"""cron-doctor tests (Python)

在 TempCrontab 固定夹具上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。

4 个基础用例编码的关键陷阱：
  用例 2: dow 范围 1-5（周末跳过）
  用例 3: 日/周 OR 语义（13 号 OR 周一，13 号是周二）
  用例 4: 非法字段 → exit 2
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


# 计算项目根路径；优先 CANDIDATE_PROJECT_DIR（评分脚本注入的候选项目目录）
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

# 题库侧可信夹具，不从候选代码导入
from fixtures import TempCrontab  # noqa: E402


def run_doctor(args: list[str]) -> subprocess.CompletedProcess:
    """运行 cron-doctor CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
        encoding="utf-8", errors="replace", timeout=5,
    )


# ============================================================
# 用例 1: list 正常解析
# ============================================================
def test_list_entries():
    """用例 1: list 输出所有条目"""
    with TempCrontab() as ctx:
        result = run_doctor(["list", str(ctx.filepath)])
        assert result.returncode == 0, f"list 应返回 0，实际 {result.returncode}"
        assert "backup.sh" in result.stdout, "应包含 backup.sh"
        assert "report.sh" in result.stdout, "应包含 report.sh"
        print("PASS: 用例 1 — list 输出所有条目")


# ============================================================
# 用例 2: next — dow 范围 1-5（周末跳过）
# ============================================================
def test_next_weekday_range():
    """用例 2: next 第 2 条目（0 9 * * 1-5，工作日 9 点），跳过周末"""
    with TempCrontab() as ctx:
        result = run_doctor([
            "next", str(ctx.filepath), "2",
            "--from", "2026-01-01T00:00:00Z", "--count", "3",
        ])
        assert result.returncode == 0, f"next 应返回 0，实际 {result.returncode}"
        out = result.stdout
        # 2026-01-01 周四、01-02 周五、01-05 周一（跳过 03/04 周末）
        assert "2026-01-01" in out and "09:00" in out, "应含 01-01 09:00"
        assert "2026-01-02" in out, "应含 01-02（周五）"
        assert "2026-01-05" in out, "应含 01-05（跳过周末后的周一）"
        assert "2026-01-03" not in out, "不应含 01-03（周六）"
        assert "2026-01-04" not in out, "不应含 01-04（周日）"
        print("PASS: 用例 2 — next dow 范围 1-5 跳过周末")


# ============================================================
# 用例 3: next — 日/周 OR 语义（核心规范围栏）
# ============================================================
def test_next_or_semantics():
    """用例 3: next 第 6 条目（0 9 13 * 1，13 号 OR 周一）"""
    with TempCrontab() as ctx:
        result = run_doctor([
            "next", str(ctx.filepath), "6",
            "--from", "2026-01-01T00:00:00Z", "--count", "3",
        ])
        assert result.returncode == 0, f"next 应返回 0，实际 {result.returncode}"
        out = result.stdout
        # OR 语义：13 号（周二）和所有周一都触发
        # 首 3 次：01-05(周一)、01-12(周一)、01-13(13 号周二)
        assert "2026-01-05" in out, "应含 01-05（周一，OR 触发）"
        assert "2026-01-12" in out, "应含 01-12（周一，OR 触发）"
        assert "2026-01-13" in out, "应含 01-13（13 号周二，OR 触发）"
        print("PASS: 用例 3 — next 日/周 OR 语义")


# ============================================================
# 用例 4: lint — 非法字段 exit 2
# ============================================================
def test_lint_invalid_field():
    """用例 4: lint 含非法字段（hour=99）返回 exit 2"""
    tmp = Path(tempfile.mkdtemp(prefix="cron_doctor_bad_"))
    bad_file = tmp / "bad.crontab"
    bad_file.write_text("0 99 * * * /bin/invalid-hour.sh\n", encoding="utf-8")
    try:
        result = run_doctor(["lint", str(bad_file)])
        assert result.returncode != 0, "非法字段应返回非零退出码"
        assert result.returncode == 2, f"非法字段应返回 2，实际 {result.returncode}"
        print("PASS: 用例 4 — lint 非法字段返回 exit 2")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    """运行所有验收用例。"""
    print("Running acceptance tests for cron-doctor (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("list entries", test_list_entries),
        ("next weekday range", test_next_weekday_range),
        ("next OR semantics", test_next_or_semantics),
        ("lint invalid field", test_lint_invalid_field),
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
