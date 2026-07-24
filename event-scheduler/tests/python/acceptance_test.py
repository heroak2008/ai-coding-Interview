import os
import sys
import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")

    # 用例 1: 创建事件成功
    response = requests.post(
        f"{BASE_URL}/events",
        json={"name": "Deploy v2", "description": "Production deploy", "triggerAt": "2025-12-31T10:00:00Z"},
    )
    assert_status(response, 201, "Create event should return 201")
    event = response.json()
    assert event.get("id"), "Event id should exist"
    assert event["name"] == "Deploy v2"
    assert event["status"] == "scheduled", "Default status should be scheduled"
    print("PASS: 用例 1 — 创建事件成功")

    # 用例 2: 创建事件失败 — name 为空
    response = requests.post(
        f"{BASE_URL}/events",
        json={"name": "", "triggerAt": "2025-12-31T10:00:00Z"},
    )
    assert_status(response, 400, "Empty name should return 400")
    print("PASS: 用例 2 — 拒绝空 name")

    # 用例 3: 获取事件详情
    response = requests.get(f"{BASE_URL}/events/{event['id']}")
    assert_status(response, 200, "Get event should return 200")
    assert response.json()["id"] == event["id"]
    print("PASS: 用例 3 — 获取事件详情成功")

    # 用例 4: 删除事件成功
    response = requests.delete(f"{BASE_URL}/events/{event['id']}")
    assert_status(response, 204, "Delete should return 204")
    print("PASS: 用例 4 — 删除事件成功")

    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）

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