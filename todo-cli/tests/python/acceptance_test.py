"""todo-cli tests (Python)

在临时数据文件上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。
"""

import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
MAIN_PY = PYTHON_DIR / "main.py"

# 将项目 python 目录加入 path 以便导入 TempTodoFile
sys.path.insert(0, str(PYTHON_DIR))
from tests.conftest import TempTodoFile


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

# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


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
