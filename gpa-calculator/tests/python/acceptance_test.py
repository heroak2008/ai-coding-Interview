"""gpa-calculator tests (Python)

在临时存储上直接调用命令函数并验证输出。
候选人需要将测试从 3 个扩展到 8+ 个。
"""

import io
import re
import os
import sys
import tempfile
from argparse import Namespace
from pathlib import Path

# 计算候选项目目录（可通过 CANDIDATE_PROJECT_DIR 覆盖）
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
CANDIDATE_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()

# 验收脚本直接 import 候选代码（storage/commands 包）
sys.path.insert(0, str(CANDIDATE_DIR))

from fixtures import TempGPAStore
import storage.gpastore as gs
import commands.gpa as cg
from commands.gpa import cmd_calc, cmd_detail, cmd_rank


def _setup_store(s):
    gs.store = s
    cg.store = s


def _run_cmd(fn, **kwargs):
    with TempGPAStore() as tmp:
        _setup_store(tmp.store)
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            fn(Namespace(**kwargs))
        except SystemExit as exc:
            assert exc.code in (None, 0), f"命令失败: {exc.code}"
        finally:
            sys.stdout = old
        return buf.getvalue()


# ============================================================
# 用例 1: calc GPA
# ============================================================
def test_calc_gpa():
    out = _run_cmd(cmd_calc, semester=None)
    assert re.search(r'(?<![\d.])3\.50?(?!\d)', out), f"应输出加权 GPA 3.50，实际: {out!r}"
    print("PASS: 用例 1 — calc 计算 GPA 正常工作")


# ============================================================
# 用例 2: detail
# ============================================================
def test_detail():
    out = _run_cmd(cmd_detail, semester=None)
    for course in ("高数", "英语", "数据结构", "线代"):
        assert course in out, f"detail 缺少课程 {course}: {out!r}"
    print("PASS: 用例 2 — detail 逐门课展示")


# ============================================================
# 用例 3: 重修取最高成绩应按绩点而非grade字母序
# ============================================================
def test_retake_best_grade():
    from storage.gpastore import GPAStore
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        db_path = f.name
    try:
        store = GPAStore(db_path=db_path)
        store.add_course("高数", 4, "B", semester="2024-Fall")
        store.add_course("高数", 4, "A", semester="2025-Spring")
        report = store.calc_gpa()
        assert report.gpa == 4.0, (
            f"重修应取最高绩点A(4.0)，GPA应为4.0，实际 {report.gpa}"
        )
        print("PASS: 用例 3 — 重修取最高绩点而非grade字母序")
    finally:
        os.unlink(db_path)


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print("Running acceptance tests for gpa-calculator (Python)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("calc gpa", test_calc_gpa),
        ("detail", test_detail),
        ("retake best grade", test_retake_best_grade),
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
        sys.exit(1)


if __name__ == "__main__":
    run()
