"""habit-tracker tests (Python)

在临时存储上直接调用命令函数并验证输出。
候选人需要将测试从 3 个扩展到 8+ 个。
"""

import io
import os
import sys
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

from fixtures import TempHabitStore
import storage.habitstore as hs
import commands.habit as ch
from commands.habit import cmd_add, cmd_checkin, cmd_report


def _setup_store(s):
    hs.store = s
    ch.store = s


def _run_cmd(fn, **kwargs):
    with TempHabitStore() as tmp:
        _setup_store(tmp.store)
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            fn(Namespace(**kwargs))
        except SystemExit:
            pass
        finally:
            sys.stdout = old
        return buf.getvalue()


# ============================================================
# 用例 1: add habit
# ============================================================
def test_add_habit():
    out = _run_cmd(cmd_add, name="新习惯", target=30)
    assert "新习惯" in out, f"应包含习惯名称，实际: {out}"
    print("PASS: 用例 1 — add 添加习惯正常工作")


# ============================================================
# 用例 2: checkin
# ============================================================
def test_checkin():
    with TempHabitStore() as tmp:
        _setup_store(tmp.store)
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            cmd_checkin(Namespace(habit="早睡", date=None, note=""))
        finally:
            sys.stdout = old
        out = buf.getvalue()
        assert "早睡" in out, f"应包含习惯名称，实际: {out}"
    print("PASS: 用例 2 — checkin 打卡正常工作")


# ============================================================
# 用例 3: report 打卡密度
# ============================================================
def test_report_density():
    out = _run_cmd(cmd_report, period="week")
    assert "0.23" in out, f"背单词打卡密度应约为0.23，实际: {out}"
    print("PASS: 用例 3 — report 打卡密度计算")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print("Running acceptance tests for habit-tracker (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("add habit", test_add_habit),
        ("checkin", test_checkin),
        ("report density", test_report_density),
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
