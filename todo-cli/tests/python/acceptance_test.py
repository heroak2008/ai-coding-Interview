"""todo-cli tests (Python)

在临时数据文件上运行 CLI 命令并验证输出。
候选人需要将测试从 7 个扩展到 10+ 个。
"""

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

from fixtures import TempTodoFile


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 todo-cli。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )

# ================================================================
# 用例 1: add and persist — 添加待办并持久化
# ================================================================
def test_add_and_persist():
    with TempTodoFile() as tf:
        result = run_cli(["add", "买牛奶", "--file", str(tf.file)])
        assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
        assert "Added" in result.stdout, "应输出 Added 确认信息"
        assert "#1" in result.stdout, "应包含新待办的 id #1"
        # 再次运行 list，验证数据已持久化
        result = run_cli(["list", "--file", str(tf.file)])
        assert "买牛奶" in result.stdout, "list 应显示已添加的待办"
        print("PASS: 用例 1 — 添加待办并持久化")

# ================================================================
# 用例 2: list empty — 空列表提示
# ================================================================
def test_list_empty():
    with TempTodoFile() as tf:
        result = run_cli(["list", "--file", str(tf.file)])
        assert result.returncode == 0, f"list 应返回 0，实际 {result.returncode}"
        assert "No todos" in result.stdout, "空列表应输出 No todos 提示"
        print("PASS: 用例 2 — 空列表提示正确")

# ================================================================
# 用例 3: done marks item — 标记完成
# ================================================================
def test_done_marks_item():
    with TempTodoFile([
        {"id": 1, "title": "买牛奶", "done": False, "priority": "medium"},
    ]) as tf:
        result = run_cli(["done", "1", "--file", str(tf.file)])
        assert result.returncode == 0, f"done 应返回 0，实际 {result.returncode}"
        assert "Done" in result.stdout, "应输出 Done 确认信息"
        result = run_cli(["list", "--file", str(tf.file)])
        assert "[x]" in result.stdout, "list 中应显示已完成标记 [x]"
        print("PASS: 用例 3 — 标记完成正确")

# ================================================================
# 用例 4: remove missing id — 删除不存在的 id
# ================================================================
def test_remove_missing_id():
    with TempTodoFile() as tf:
        result = run_cli(["remove", "99", "--file", str(tf.file)])
        assert result.returncode == 1, f"remove 不存在的 id 应返回 1，实际 {result.returncode}"
        assert "错误" in result.stderr or "not found" in result.stderr.lower(), \
            "应输出错误消息"
        print("PASS: 用例 4 — 删除不存在的 id 正确报错")

# ================================================================
# 用例 5: edit — 编辑待办标题（F9，含边界：编辑不存在的 id）
# ================================================================
def test_edit_title():
    with TempTodoFile([
        {"id": 1, "title": "买牛奶", "done": False, "priority": "medium"},
    ]) as tf:
        result = run_cli(["edit", "1", "买酸奶", "--file", str(tf.file)])
        assert result.returncode == 0, f"edit 应返回 0，实际 {result.returncode}"
        assert "Updated #1" in result.stdout, "应输出 Updated #1 确认信息"
        assert "买牛奶" in result.stdout and "买酸奶" in result.stdout, \
            "确认信息应包含旧标题和新标题"
        result = run_cli(["list", "--file", str(tf.file)])
        assert "买酸奶" in result.stdout, "list 应显示修改后的标题"
        # 边界：编辑不存在的 id 应输出错误并以退出码 1 结束
        result = run_cli(["edit", "99", "不存在", "--file", str(tf.file)])
        assert result.returncode == 1, f"edit 不存在的 id 应返回 1，实际 {result.returncode}"
        assert "错误" in result.stderr or "not found" in result.stderr.lower(), \
            "应输出错误消息"
        print("PASS: 用例 5 — 编辑待办标题（含不存在 id 边界）")

# ================================================================
# 用例 6: clear --force — 清空已完成待办（F10）
# ================================================================
def test_clear_completed():
    with TempTodoFile([
        {"id": 1, "title": "买牛奶", "done": True, "priority": "medium"},
        {"id": 2, "title": "写周报", "done": False, "priority": "high"},
    ]) as tf:
        result = run_cli(["clear", "--force", "--file", str(tf.file)])
        assert result.returncode == 0, f"clear 应返回 0，实际 {result.returncode}"
        assert "Cleared 1 completed todo(s)." in result.stdout, \
            "应输出 Cleared 1 completed todo(s)."
        result = run_cli(["list", "--file", str(tf.file)])
        assert "写周报" in result.stdout, "未完成项应保留"
        assert "买牛奶" not in result.stdout, "已完成项应被清除"
        assert "#2" in result.stdout, "未完成项 id 应保持不变"
        print("PASS: 用例 6 — 清空已完成待办（--force）")

# ================================================================
# 用例 7: id 永不复用 — remove 最大 id 后再 add 不复用已分配 id
# ================================================================
def test_id_never_reused():
    with TempTodoFile() as tf:
        for title in ("任务A", "任务B", "任务C"):
            result = run_cli(["add", title, "--file", str(tf.file)])
            assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
        result = run_cli(["remove", "3", "--file", str(tf.file)])
        assert result.returncode == 0, f"remove 应返回 0，实际 {result.returncode}"
        result = run_cli(["add", "任务D", "--file", str(tf.file)])
        assert result.returncode == 0, f"add 应返回 0，实际 {result.returncode}"
        m = re.search(r"#(\d+)", result.stdout)
        actual = m.group(1) if m else "?"
        assert actual == "4", (
            f"id 一旦分配永不复用：预期 4 实际 {actual}"
            "（若为预置实现缺陷，候选人应定位修复）"
        )
        print("PASS: 用例 7 — id 永不复用（remove 后再 add 不复用已分配 id）")

# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 10 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for todo-cli (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("add and persist", test_add_and_persist),
        ("list empty", test_list_empty),
        ("done marks item", test_done_marks_item),
        ("remove missing id", test_remove_missing_id),
        ("edit title", test_edit_title),
        ("clear completed", test_clear_completed),
        ("id never reused", test_id_never_reused),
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
