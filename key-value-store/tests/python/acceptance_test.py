import os
import sys
import time
import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 4

    # ============================================================
    # 用例 1: 设置键值 + 获取
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "test-key", "value": "test-value"},
    )
    assert_status(response, 201, "Set key should return 201")
    data = response.json()
    assert data.get("key") == "test-key", "Key should match"
    assert data.get("value") == "test-value", "Value should match"
    assert data.get("created_at"), "created_at should exist"

    # GET 验证
    response = requests.get(f"{BASE_URL}/kv/test-key")
    assert_status(response, 200, "Get key should return 200")
    data = response.json()
    assert data.get("value") == "test-value", "Get value should match"
    assert data.get("key") == "test-key", "Get key should match"

    passed += 1
    print("PASS: 用例 1 — 设置并获取键值")

    # ============================================================
    # 用例 2: 获取不存在的键
    # ============================================================
    response = requests.get(f"{BASE_URL}/kv/nonexistent-key-xyz")
    assert_status(response, 404, "Get nonexistent key should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"

    passed += 1
    print("PASS: 用例 2 — 获取不存在的键返回 404")

    # ============================================================
    # 用例 3: TTL 过期
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "ttl-key", "value": "expire-value", "ttl_seconds": 2},
    )
    assert_status(response, 201, "Set TTL key should return 201")

    # 等待过期
    time.sleep(3)

    response = requests.get(f"{BASE_URL}/kv/ttl-key")
    assert_status(response, 404, "Expired key should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"

    passed += 1
    print("PASS: 用例 3 — TTL 过期后返回 404")

    # ============================================================
    # 用例 4: 删除键
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "delete-key", "value": "delete-value"},
    )
    assert_status(response, 201, "Set delete key should return 201")

    response = requests.delete(f"{BASE_URL}/kv/delete-key")
    assert_status(response, 204, "Delete key should return 204")

    # 验证已删除
    response = requests.get(f"{BASE_URL}/kv/delete-key")
    assert_status(response, 404, "Deleted key should return 404")

    passed += 1
    print("PASS: 用例 4 — 删除键成功")

    # ============================================================
    # 汇总
    # ============================================================
    print(f"\n通过: {passed}/{total}")
    if passed == total:
        print("所有基础tests通过。")
    else:
        print("注意：以上仅为基础用例，请继续补充扩展测试。")
        sys.exit(1)


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)
    except requests.RequestException as e:
        print(f"\ntests失败。\n请求异常: {e}")
        sys.exit(1)
