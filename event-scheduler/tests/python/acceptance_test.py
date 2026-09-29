"""event-scheduler tests (Python)

通过 HTTP 调用候选服务验收接口行为。
时间相关用例通过请求体注入固定的 now 值（POST /events/tick 的
TickRequest.now）精确控制时间推进，无需 sleep，结果可复现。
"""

import os
import sys

import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")

# 固定的测试时间锚点（ISO 8601，UTC），保证 tick 用例确定性
T0 = "2030-01-01T00:00:00Z"      # 创建时刻的参照原点
T_PAST = "2029-12-31T23:59:59Z"  # 早于 triggerAt
T_DUE = "2030-01-01T12:00:00Z"   # 恰好等于 triggerAt（边界）
T_AFTER = "2030-01-02T00:00:00Z" # 晚于 triggerAt
TRIGGER_AT = "2030-01-01T12:00:00Z"


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def create_event(name, trigger_at=TRIGGER_AT, description=""):
    """创建事件辅助函数，返回事件对象。"""
    response = requests.post(
        f"{BASE_URL}/events",
        json={"name": name, "description": description, "triggerAt": trigger_at},
        timeout=5,
    )
    assert_status(response, 201, f"Create event '{name}' should return 201")
    return response.json()


# ============================================================
# 用例 1: 创建事件成功 + camelCase 契约
# ============================================================
def test_create_event():
    event = create_event("Backup DB", description="nightly database backup")
    assert event.get("id"), "Event id should exist"
    assert event["name"] == "Backup DB", "Event name should match"
    assert event["description"] == "nightly database backup", "Description should match"
    assert event["triggerAt"], "Response should use camelCase field 'triggerAt'"
    assert "trigger_at" not in event, "Response must not leak snake_case 'trigger_at'"
    assert event["status"] == "scheduled", "Default status should be scheduled"
    assert event.get("createdAt"), "createdAt should exist (camelCase)"
    assert event.get("updatedAt"), "updatedAt should exist (camelCase)"


# ============================================================
# 用例 2: 拒绝空 name / 缺失 name（400）
# ============================================================
def test_reject_empty_name():
    response = requests.post(
        f"{BASE_URL}/events",
        json={"name": "", "triggerAt": TRIGGER_AT},
        timeout=5,
    )
    assert response.status_code == 400, (
        f"Empty name should return 400, got {response.status_code}"
    )

    response = requests.post(
        f"{BASE_URL}/events",
        json={"triggerAt": TRIGGER_AT},
        timeout=5,
    )
    assert response.status_code in (400, 422), (
        f"Missing name should return 400/422, got {response.status_code}"
    )


# ============================================================
# 用例 3: 获取单个事件 + 不存在 404
# ============================================================
def test_get_event():
    event = create_event("Fetch Target")
    response = requests.get(f"{BASE_URL}/events/{event['id']}", timeout=5)
    assert_status(response, 200, "Get event should return 200")
    data = response.json()
    assert data["id"] == event["id"], "Event id should match"
    assert data["name"] == "Fetch Target", "Event name should match"

    response = requests.get(f"{BASE_URL}/events/nonexistent-id-xyz", timeout=5)
    assert_status(response, 404, "Get nonexistent event should return 404")


# ============================================================
# 用例 4: 列表查询 + 按状态过滤
# ============================================================
def test_list_and_filter():
    create_event("List Scheduled A")
    event = create_event("List To Trigger")
    # 触发一个事件，使不同状态的事件共存
    response = requests.post(
        f"{BASE_URL}/events/tick", json={"now": T_AFTER}, timeout=5
    )
    assert_status(response, 200, "Tick should return 200")

    response = requests.get(f"{BASE_URL}/events", timeout=5)
    assert_status(response, 200, "List events should return 200")
    events = response.json() if isinstance(response.json(), list) else \
        response.json().get("items", [])
    names = [e["name"] for e in events]
    assert "List Scheduled A" in names, "List should contain scheduled event"

    response = requests.get(
        f"{BASE_URL}/events", params={"status": "triggered"}, timeout=5
    )
    assert_status(response, 200, "Filter by status should return 200")
    events = response.json() if isinstance(response.json(), list) else \
        response.json().get("items", [])
    assert all(e["status"] == "triggered" for e in events), \
        "Filtered results should all have status triggered"
    assert any(e["id"] == event["id"] for e in events), \
        "Ticked event should appear in triggered filter"

    # 非法状态值返回 400（或框架校验错误 422）
    response = requests.get(
        f"{BASE_URL}/events", params={"status": "not_a_status"}, timeout=5
    )
    assert response.status_code in (400, 422), (
        f"Invalid status filter should return 400/422, got {response.status_code}"
    )


# ============================================================
# 用例 5: tick 触发到期事件（含边界：triggerAt == now）
# ============================================================
def test_tick_triggers_due_events():
    before = create_event("Tick Before Due", trigger_at="2031-01-01T00:00:00Z")
    due = create_event("Tick Exactly Due", trigger_at=T_DUE)

    # now < triggerAt：不触发
    response = requests.post(f"{BASE_URL}/events/tick", json={"now": T_PAST}, timeout=5)
    assert_status(response, 200, "Tick should return 200")
    data = response.json()
    triggered = data.get("triggered") if isinstance(data, dict) else data
    if triggered is not None:
        ids = [e.get("id") for e in triggered]
        assert before["id"] not in ids, "Event not yet due must not be triggered"
        assert due["id"] not in ids, "Event not yet due must not be triggered"

    # now == triggerAt：边界，到达即触发
    response = requests.post(f"{BASE_URL}/events/tick", json={"now": T_DUE}, timeout=5)
    assert_status(response, 200, "Tick should return 200")
    response = requests.get(f"{BASE_URL}/events/{due['id']}", timeout=5)
    assert response.json()["status"] == "triggered", (
        "Event with triggerAt == now should be triggered at the boundary. "
        "提示：触发条件为 trigger_at <= now，请检查路由层传给 store.tick 的"
        "时间与存储层比较的边界（< 与 <= 的区别）。"
    )

    # 未到期事件保持 scheduled
    response = requests.get(f"{BASE_URL}/events/{before['id']}", timeout=5)
    assert response.json()["status"] == "scheduled", \
        "Future event should remain scheduled after tick"

    # 已 triggered 的事件不会被重复触发（幂等）
    response = requests.post(f"{BASE_URL}/events/tick", json={"now": T_AFTER}, timeout=5)
    assert_status(response, 200, "Second tick should return 200")
    response = requests.get(f"{BASE_URL}/events/{due['id']}", timeout=5)
    assert response.json()["status"] == "triggered", \
        "Triggered event should stay triggered (no rollback)"


# ============================================================
# 用例 6: PATCH 更新 + 状态机约束
# ============================================================
def test_patch_and_status_transition():
    event = create_event("Patch Target")

    # 更新普通字段
    response = requests.patch(
        f"{BASE_URL}/events/{event['id']}",
        json={"name": "Patched", "description": "updated"},
        timeout=5,
    )
    assert_status(response, 200, "Patch event should return 200")
    updated = response.json()
    assert updated["name"] == "Patched", "Name should be updated"
    assert updated["description"] == "updated", "Description should be updated"

    # 不存在的事件 404
    response = requests.patch(
        f"{BASE_URL}/events/nonexistent-id-xyz",
        json={"name": "x"},
        timeout=5,
    )
    assert_status(response, 404, "Patch nonexistent event should return 404")

    # 合法跃迁 scheduled -> triggered（经 tick）-> completed（手动）
    requests.post(f"{BASE_URL}/events/tick", json={"now": T_AFTER}, timeout=5)
    response = requests.patch(
        f"{BASE_URL}/events/{event['id']}",
        json={"status": "completed"},
        timeout=5,
    )
    assert_status(response, 200, "triggered -> completed should be allowed")
    assert response.json()["status"] == "completed", "Status should be completed"

    # 非法跃迁：scheduled 直接到 completed 应被拒绝（跳过 triggered）
    fresh = create_event("Skip Transition")
    response = requests.patch(
        f"{BASE_URL}/events/{fresh['id']}",
        json={"status": "completed"},
        timeout=5,
    )
    assert response.status_code in (400, 409), (
        f"scheduled -> completed is an illegal transition and should be "
        f"rejected with 400/409, got {response.status_code}"
    )
    # 被拒绝后状态不被污染
    response = requests.get(f"{BASE_URL}/events/{fresh['id']}", timeout=5)
    assert response.json()["status"] == "scheduled", \
        "Rejected transition must not mutate the event status"


# ============================================================
# 用例 7: 删除事件
# ============================================================
def test_delete_event():
    event = create_event("Delete Target")
    response = requests.delete(f"{BASE_URL}/events/{event['id']}", timeout=5)
    assert_status(response, 204, "Delete event should return 204")

    response = requests.get(f"{BASE_URL}/events/{event['id']}", timeout=5)
    assert_status(response, 404, "Deleted event should return 404")

    response = requests.delete(f"{BASE_URL}/events/{event['id']}", timeout=5)
    assert_status(response, 404, "Delete nonexistent event should return 404")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 0
    cases = [
        ("创建事件成功 + camelCase 契约", test_create_event),
        ("拒绝空 name", test_reject_empty_name),
        ("获取单个事件 + 不存在 404", test_get_event),
        ("列表查询 + 按状态过滤", test_list_and_filter),
        ("tick 触发到期事件（含边界）", test_tick_triggers_due_events),
        ("PATCH 更新 + 状态机约束", test_patch_and_status_transition),
        ("删除事件", test_delete_event),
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
