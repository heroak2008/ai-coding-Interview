import os
import sys
import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")


def expect_error(fn, expected_status):
    """Execute fn and expect it to raise an HTTP error with expected_status."""
    try:
        fn()
        raise AssertionError(
            f"Expected status {expected_status}, but request succeeded"
        )
    except requests.HTTPError:
        # If fn raises via raise_for_status(), we catch it
        raise
    except requests.RequestException:
        raise


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")

    # ============================================================
    # 用例 1: 创建任务成功
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={"title": "Task A", "description": "Description A"},
    )
    assert_status(response, 201, "Create task should return 201")
    task = response.json()

    assert task.get("id"), "Task id should exist"
    assert task["title"] == "Task A", "Task title should be Task A"
    assert task["description"] == "Description A", "Description should match"
    assert task["status"] == "todo", "Default status should be todo"
    assert task.get("createdAt"), "createdAt should exist"
    assert task.get("updatedAt"), "updatedAt should exist"

    print("PASS: 用例 1 — 创建任务成功")

    # ============================================================
    # 用例 2: 创建任务失败 — title 为空
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={"title": "", "description": "Description A"},
    )
    assert_status(response, 400, "Empty title should return 400")
    assert response.json().get("error"), "Error response should contain 'error'"

    print("PASS: 用例 2 — 拒绝空 title")

    # ============================================================
    # 用例 3: 更新任务状态成功
    # ============================================================
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}/status",
        json={"status": "done"},
    )
    assert_status(response, 200, "Update status should return 200")
    updated = response.json()
    assert updated["id"] == task["id"], "Updated task id should match"
    assert updated["status"] == "done", "Status should be done"
    assert updated.get("updatedAt"), "updatedAt should exist"

    print("PASS: 用例 3 — 更新任务状态成功")

    # ============================================================
    # 用例 4: 删除任务成功
    # ============================================================
    response = requests.delete(f"{BASE_URL}/tasks/{task['id']}")
    assert_status(response, 204, "Delete should return 204")

    print("PASS: 用例 4 — 删除任务成功")

    # ============================================================
    # TODO: 候选人请在此扩展更多测试用例
    #
    # 建议补充：
    # - 查询任务列表 (GET /tasks)
    # - 按状态过滤 (GET /tasks?status=done)
    # - 非法状态过滤返回 400 (GET /tasks?status=invalid)
    # - 更新非法状态返回 400
    # - 更新不存在的任务返回 404
    # - 删除不存在的任务返回 404
    # - 删除后查询不到该任务
    # ============================================================

    print("\n基础tests全部通过。")
    print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)
    except requests.RequestException as e:
        print(f"\ntests失败。\n请求异常: {e}")
        sys.exit(1)
