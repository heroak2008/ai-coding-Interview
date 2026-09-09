"""task-manager-api tests (Python)

通过 HTTP 调用候选服务验收接口行为。
"""

import os
import sys

import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def create_task(title, description=""):
    """创建任务辅助函数，返回任务对象。"""
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={"title": title, "description": description},
        timeout=5,
    )
    assert_status(response, 201, f"Create task '{title}' should return 201")
    return response.json()


# ============================================================
# 用例 1: 创建任务成功
# ============================================================
def test_create_task():
    task = create_task("Task A", "Description A")
    assert task.get("id"), "Task id should exist"
    assert task["title"] == "Task A", "Task title should be Task A"
    assert task["description"] == "Description A", "Description should match"
    assert task["status"] == "todo", "Default status should be todo"
    assert task.get("createdAt"), "createdAt should exist"
    assert task.get("updatedAt"), "updatedAt should exist"


# ============================================================
# 用例 2: 拒绝空 title（400 + error）
# ============================================================
def test_reject_empty_title():
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={"title": "", "description": "Description A"},
        timeout=5,
    )
    assert_status(response, 400, "Empty title should return 400")
    assert response.json().get("error"), "Error response should contain 'error'"

    # title 缺失同样返回 400
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={"description": "no title"},
        timeout=5,
    )
    assert_status(response, 400, "Missing title should return 400")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 3: 更新任务内容（PATCH /tasks/{id}）
# ============================================================
def test_update_task_content():
    task = create_task("Before Update", "old description")

    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}",
        json={"title": "After Update", "description": "new description"},
        timeout=5,
    )
    assert_status(response, 200, "Update task content should return 200")
    updated = response.json()
    assert updated["id"] == task["id"], "Updated task id should match"
    assert updated["title"] == "After Update", "Title should be updated"
    assert updated["description"] == "new description", "Description should be updated"

    # title 传空字符串返回 400 + error
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}",
        json={"title": ""},
        timeout=5,
    )
    assert_status(response, 400, "Empty title on update should return 400")
    assert response.json().get("error"), "Error response should contain 'error'"

    # 不存在的任务返回 404 + error
    response = requests.patch(
        f"{BASE_URL}/tasks/nonexistent-id-xyz",
        json={"title": "x"},
        timeout=5,
    )
    assert_status(response, 404, "Update nonexistent task should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 4: 更新任务状态成功（合法跃迁）
# ============================================================
def test_update_status():
    task = create_task("Status Task")
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}/status",
        json={"status": "in_progress"},
        timeout=5,
    )
    assert_status(response, 200, "Update status should return 200")
    updated = response.json()
    assert updated["status"] == "in_progress", "Status should be in_progress"
    assert updated.get("updatedAt"), "updatedAt should exist"

    # 非法枚举值返回 400 + error
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}/status",
        json={"status": "not_a_status"},
        timeout=5,
    )
    assert_status(response, 400, "Invalid status value should return 400")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 5: 状态机约束 — done 为终态，非法跃迁应拒绝（存储层 BUG 暴露用例）
# ============================================================
def test_status_transition_guard():
    task = create_task("Transition Task")

    # todo -> done 为合法跃迁
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}/status",
        json={"status": "done"},
        timeout=5,
    )
    assert_status(response, 200, "todo -> done should be allowed")
    assert response.json()["status"] == "done", "Status should be done"

    # done -> in_progress 为非法跃迁，应返回 409（done 为终态）
    response = requests.patch(
        f"{BASE_URL}/tasks/{task['id']}/status",
        json={"status": "in_progress"},
        timeout=5,
    )
    assert response.status_code == 409, (
        "done 为终态，done -> in_progress 应拒绝并返回 409，"
        f"实际返回 {response.status_code}。"
        "提示：状态机约束（VALID_TRANSITIONS）在存储层 update_status 中，"
        "请阅读存储层源码检查跃迁校验的执行时序，"
        "确认校验失败时任务状态是否已被写入。"
        "预置代码标注『已实现』不代表没有缺陷。"
    )
    assert response.json().get("error"), "409 response should contain 'error'"

    # 非法跃迁被拒绝后，任务状态必须保持 done（未被污染）
    response = requests.get(f"{BASE_URL}/tasks/{task['id']}", timeout=5)
    assert_status(response, 200, "Get task after rejected transition should return 200")
    assert response.json()["status"] == "done", (
        "非法跃迁被拒绝后任务状态应保持 done。"
        "提示：与 409 同根因，检查存储层 update_status 的校验时序。"
    )


# ============================================================
# 用例 6: 关键词搜索（大小写不敏感，title + description）
# ============================================================
def test_keyword_search():
    create_task("Interview Prep", "review STAR method")
    create_task("Deploy Service", "deploy the Interview pipeline to prod")
    create_task("Grocery Shopping", "buy milk")

    response = requests.get(
        f"{BASE_URL}/tasks", params={"keyword": "interview"}, timeout=5
    )
    assert_status(response, 200, "Keyword search should return 200")
    tasks = response.json() if isinstance(response.json(), list) else \
        response.json().get("items", [])
    titles = [t["title"] for t in tasks]
    assert "Interview Prep" in titles, (
        "keyword 应命中 title（大小写不敏感）"
    )
    assert "Deploy Service" in titles, (
        "keyword 应同时命中 description（大小写不敏感）"
    )
    assert "Grocery Shopping" not in titles, "不匹配的任务不应出现在结果中"

    # 与 status 过滤组合
    response = requests.get(
        f"{BASE_URL}/tasks",
        params={"keyword": "interview", "status": "done"},
        timeout=5,
    )
    assert_status(response, 200, "Keyword + status filter should return 200")
    tasks = response.json() if isinstance(response.json(), list) else \
        response.json().get("items", [])
    for t in tasks:
        if t["title"] in ("Interview Prep", "Deploy Service"):
            assert t["status"] == "done", "组合过滤结果的状态应为 done"


# ============================================================
# 用例 7: 删除任务成功
# ============================================================
def test_delete_task():
    task = create_task("Delete Task")
    response = requests.delete(f"{BASE_URL}/tasks/{task['id']}", timeout=5)
    assert_status(response, 204, "Delete should return 204")

    response = requests.get(f"{BASE_URL}/tasks/{task['id']}", timeout=5)
    assert_status(response, 404, "Deleted task should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 0
    cases = [
        ("创建任务成功", test_create_task),
        ("拒绝空 title", test_reject_empty_title),
        ("更新任务内容", test_update_task_content),
        ("更新任务状态成功", test_update_status),
        ("状态机约束：done 终态非法跃迁应 409", test_status_transition_guard),
        ("关键词搜索", test_keyword_search),
        ("删除任务成功", test_delete_task),
    ]
    for name, fn in cases:
        total += 1
        try:
            fn()
            passed += 1
            print(f"PASS: 用例 {total} — {name}")
        except AssertionError as e:
            print(f"FAIL: 用例 {total} — {name}\n{e}")
        except Exception as e:
            print(f"FAIL: 用例 {total} — {name}\nunexpected error: {e}")

    print(f"\n通过: {passed}/{total}")
    if passed < total:
        print("注意：以上仅为基础用例，请修复失败项并继续补充扩展测试。")
        sys.exit(1)
    print("所有基础tests通过。")


if __name__ == "__main__":
    try:
        run()
    except requests.RequestException as e:
        print(f"\ntests失败。\n请求异常: {e}")
        sys.exit(1)
