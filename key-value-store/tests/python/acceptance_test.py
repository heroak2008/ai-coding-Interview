"""key-value-store tests (Python)

通过 HTTP 调用候选服务验收接口行为。
时间相关用例通过预置的 KV_CLOCK 时钟注入机制（PUT /__test__/clock）
精确控制时间推进，无需 sleep，结果可复现。
"""

import os
import sys

import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")
CLOCK_URL = f"{BASE_URL}/__test__/clock"


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def set_clock(value):
    """注入确定性时钟（Unix 秒）；传 None 恢复真实时钟。"""
    response = requests.put(CLOCK_URL, json={"time": value}, timeout=5)
    if response.status_code != 200:
        raise AssertionError(
            "时钟注入端点 PUT /__test__/clock 不可用 "
            f"(status={response.status_code})。该端点是预置测试基础设施，请勿删除。"
        )


# ============================================================
# 用例 1: 设置键值 + 获取
# ============================================================
def test_set_and_get():
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "test-key", "value": "test-value"},
        timeout=5,
    )
    assert_status(response, 201, "Set key should return 201")
    data = response.json()
    assert data.get("key") == "test-key", "Key should match"
    assert data.get("value") == "test-value", "Value should match"
    assert data.get("created_at"), "created_at should exist"

    response = requests.get(f"{BASE_URL}/kv/test-key", timeout=5)
    assert_status(response, 200, "Get key should return 200")
    data = response.json()
    assert data.get("value") == "test-value", "Get value should match"
    assert data.get("key") == "test-key", "Get key should match"


# ============================================================
# 用例 2: 获取不存在的键
# ============================================================
def test_get_nonexistent():
    response = requests.get(f"{BASE_URL}/kv/nonexistent-key-xyz", timeout=5)
    assert_status(response, 404, "Get nonexistent key should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 3: 删除键
# ============================================================
def test_delete_key():
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "delete-key", "value": "delete-value"},
        timeout=5,
    )
    assert_status(response, 201, "Set delete key should return 201")

    response = requests.delete(f"{BASE_URL}/kv/delete-key", timeout=5)
    assert_status(response, 204, "Delete key should return 204")

    response = requests.get(f"{BASE_URL}/kv/delete-key", timeout=5)
    assert_status(response, 404, "Deleted key should return 404")


# ============================================================
# 用例 4: TTL 过期（KV_CLOCK 注入时间推进，无 sleep）
# ============================================================
def test_ttl_expiry():
    set_clock(100)
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "ttl-key", "value": "expire-value", "ttl_seconds": 50},
        timeout=5,
    )
    assert_status(response, 201, "Set TTL key should return 201")

    # T=140：尚未到期（过期时刻为 T=150）
    set_clock(140)
    response = requests.get(f"{BASE_URL}/kv/ttl-key", timeout=5)
    assert_status(response, 200, "Key should still exist before expiry")

    # T=151：已过过期时刻
    set_clock(151)
    response = requests.get(f"{BASE_URL}/kv/ttl-key", timeout=5)
    assert_status(response, 404, "Expired key should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 5: TTL 边界 — 恰好到达过期时刻应立即过期
# ============================================================
def test_ttl_exact_expiry_boundary():
    set_clock(200)
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "ttl-boundary-key", "value": "v", "ttl_seconds": 50},
        timeout=5,
    )
    assert_status(response, 201, "Set TTL key should return 201")

    # T=250：恰好等于过期时刻（200 + 50）。规格：now >= expires_at 即过期
    set_clock(250)
    response = requests.get(f"{BASE_URL}/kv/ttl-boundary-key", timeout=5)
    assert response.status_code == 404, (
        "键在恰好到达过期时刻（now == expires_at）应立即过期返回 404，"
        f"实际返回 {response.status_code}。"
        "提示：TTL 规格为『到达过期时刻即过期』，请检查存储层过期判断的边界条件"
        "（< 与 <= 的区别）。预置代码标注『已实现』不代表没有缺陷，"
        "请阅读存储层源码定位问题。"
    )
    # 过期键也不应出现在键列表中
    response = requests.get(f"{BASE_URL}/kv", timeout=5)
    assert_status(response, 200, "List keys should return 200")
    keys = response.json().get("keys", [])
    assert "ttl-boundary-key" not in keys, (
        "恰好到期的键不应出现在键列表中，实际仍在列表里。"
        "提示：与 GET 404 同根因，请检查存储层过期判断的边界条件。"
    )


# ============================================================
# 用例 6: 批量设置（部分失败不影响其他项）
# ============================================================
def test_batch_partial_failure():
    response = requests.post(
        f"{BASE_URL}/kv/batch",
        json=[
            {"key": "batch-a", "value": "1"},
            {"key": "", "value": "bad"},
            {"key": "batch-b", "value": "2", "ttl_seconds": 60},
        ],
        timeout=5,
    )
    assert_status(response, 200, "Batch set should return 200")

    data = response.json()
    items = data if isinstance(data, list) else data.get("results") or data.get("items")
    assert isinstance(items, list) and len(items) == 3, (
        "Batch response should contain a per-item result array of length 3"
    )
    errors = [it for it in items if isinstance(it, dict) and it.get("error")]
    assert len(errors) == 1, "Exactly one item (empty key) should fail with error"

    # 失败项不影响其他项
    response = requests.get(f"{BASE_URL}/kv/batch-a", timeout=5)
    assert_status(response, 200, "batch-a should be written despite sibling failure")
    response = requests.get(f"{BASE_URL}/kv/batch-b", timeout=5)
    assert_status(response, 200, "batch-b should be written despite sibling failure")


# ============================================================
# 用例 7: 键元数据
# ============================================================
def test_key_meta():
    set_clock(1000)
    response = requests.post(
        f"{BASE_URL}/kv",
        json={"key": "meta-key", "value": "hello", "ttl_seconds": 100},
        timeout=5,
    )
    assert_status(response, 201, "Set meta key should return 201")

    set_clock(1030)
    response = requests.get(f"{BASE_URL}/kv/meta-key/meta", timeout=5)
    assert_status(response, 200, "Get key meta should return 200")
    data = response.json()
    assert data.get("key") == "meta-key", "Meta key should match"
    assert data.get("created_at"), "Meta should contain created_at"
    assert data.get("ttl_seconds") == 100, "Meta ttl_seconds should be 100"
    remaining = data.get("remaining_ttl_seconds")
    assert remaining is not None and 0 < remaining <= 70, (
        f"remaining_ttl_seconds should be in (0, 70], got {remaining}"
    )
    assert data.get("size_bytes") == 5, (
        f"size_bytes should be UTF-8 byte length of value (5), got {data.get('size_bytes')}"
    )

    response = requests.get(f"{BASE_URL}/kv/nonexistent-meta/meta", timeout=5)
    assert_status(response, 404, "Meta of nonexistent key should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 0
    cases = [
        ("设置并获取键值", test_set_and_get),
        ("获取不存在的键返回 404", test_get_nonexistent),
        ("删除键成功", test_delete_key),
        ("TTL 过期后返回 404", test_ttl_expiry),
        ("TTL 恰好到期边界", test_ttl_exact_expiry_boundary),
        ("批量设置部分失败不影响其他项", test_batch_partial_failure),
        ("键元数据", test_key_meta),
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
        finally:
            # 每个用例结束后恢复真实时钟，避免相互干扰
            try:
                set_clock(None)
            except Exception:
                pass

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
