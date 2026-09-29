"""inventory-manager tests (Python)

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


def create_item(name, quantity, reorder_threshold=5):
    """创建商品并返回 (item, status)。"""
    response = requests.post(
        f"{BASE_URL}/items",
        json={"name": name, "quantity": quantity, "reorderThreshold": reorder_threshold},
        timeout=5,
    )
    return (response.json() if response.status_code == 201 else None), response.status_code


# ============================================================
# 用例 1: 创建商品 + 查询详情（camelCase 契约）
# ============================================================
def test_create_and_get():
    item, status = create_item("test-laptop", 100, 10)
    assert status == 201, f"Create item should return 201, got {status}"
    assert item.get("id"), "id should exist"
    assert item.get("name") == "test-laptop", "name should match"
    assert item.get("quantity") == 100, "quantity should match"
    # camelCase 契约：字段名不得为 snake_case
    assert "reorderThreshold" in item, (
        "响应应包含 camelCase 字段 reorderThreshold"
        f"（实际字段: {sorted(item.keys())}）"
    )
    assert "createdAt" in item and "updatedAt" in item, (
        "响应应包含 camelCase 字段 createdAt / updatedAt"
    )
    assert item.get("status") == "in_stock", (
        f"quantity=100 > threshold=10 应判定 in_stock，实际 {item.get('status')}"
    )

    response = requests.get(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert_status(response, 200, "Get item should return 200")
    data = response.json()
    assert data.get("id") == item["id"], "Get id should match"
    assert data.get("quantity") == 100, "Get quantity should match"
    assert "reorderThreshold" in data, "Get 响应同样应包含 camelCase 字段 reorderThreshold"


# ============================================================
# 用例 2: 商品列表 + 按状态过滤
# ============================================================
def test_list_and_filter_by_status():
    # 阈值 2：quantity=5 → in_stock；quantity=1 → low_stock；quantity=0 → out_of_stock
    create_item("list-in-stock", 5, 2)
    create_item("list-low-stock", 1, 2)
    create_item("list-out-of-stock", 0, 2)

    response = requests.get(f"{BASE_URL}/items", timeout=5)
    assert_status(response, 200, "List items should return 200")
    data = response.json()
    items = data if isinstance(data, list) else data.get("items") or data.get("data")
    assert isinstance(items, list), f"列表响应应为数组或含 items 数组，实际: {type(data)}"
    assert len(items) >= 3, f"应至少包含 3 条记录，实际 {len(items)}"

    response = requests.get(
        f"{BASE_URL}/items", params={"status": "low_stock"}, timeout=5
    )
    assert_status(response, 200, "Filter by status should return 200")
    data = response.json()
    items = data if isinstance(data, list) else data.get("items") or data.get("data")
    assert isinstance(items, list) and len(items) >= 1, (
        "status=low_stock 过滤应至少返回 1 条（list-low-stock）"
    )
    assert all(i.get("status") == "low_stock" for i in items), (
        "过滤结果中不应混入其他状态的商品"
    )


# ============================================================
# 用例 3: 预留库存（扣减 + 状态自动重判）
# ============================================================
def test_reserve_decrements_and_recomputes_status():
    # 阈值 5：quantity=8 → reserve 2 后 quantity=6 仍 in_stock；
    # 再 reserve 2 后 quantity=4 ≤ 5 → low_stock
    item, status = create_item("reserve-item", 8, 5)
    assert status == 201, f"创建失败 status={status}"

    response = requests.post(
        f"{BASE_URL}/items/{item['id']}/reserve", json={"quantity": 2}, timeout=5
    )
    assert_status(response, 200, "Reserve should return 200")
    data = response.json()
    assert data.get("quantity") == 6, f"预留后 quantity 应为 6，实际 {data.get('quantity')}"
    assert data.get("status") == "in_stock", (
        f"quantity=6 > threshold=5 应为 in_stock，实际 {data.get('status')}"
    )

    response = requests.post(
        f"{BASE_URL}/items/{item['id']}/reserve", json={"quantity": 2}, timeout=5
    )
    assert_status(response, 200, "Second reserve should return 200")
    data = response.json()
    assert data.get("quantity") == 4, f"预留后 quantity 应为 4，实际 {data.get('quantity')}"
    assert data.get("status") == "low_stock", (
        f"quantity=4 ≤ threshold=5 应自动重判为 low_stock，实际 {data.get('status')}"
        "（状态判定应由存储层自动完成，路由层不要手动设置）"
    )


# ============================================================
# 用例 4: 预留恰好等于库存量应拒绝（存储层边界 BUG 暴露用例）
# ============================================================
def test_reserve_exact_quantity_should_be_rejected():
    # quantity=10，预留 10：预期仍应被拒绝（422），保持 quantity=10 不变。
    # 若返回 200 且 quantity 扣减为 0，说明存储层库存检查的边界比较符有缺陷。
    item, status = create_item("reserve-exact-boundary", 10, 3)
    assert status == 201, f"创建失败 status={status}"

    response = requests.post(
        f"{BASE_URL}/items/{item['id']}/reserve", json={"quantity": 10}, timeout=5
    )
    assert response.status_code == 422, (
        f"预留数量恰好等于库存量（quantity=10，reserve 10）应返回 422，"
        f"实际返回 {response.status_code}。"
        "提示：本题规格为『预留数量达到库存量即视为不足』（不允许清空到 0 的整量预留），"
        "请检查存储层库存检查的边界比较符（< 与 <= 的区别）。"
        "预置代码标注『已实现』不代表没有缺陷，请阅读存储层源码定位问题。"
    )

    # 库存应保持不变
    response = requests.get(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert_status(response, 200, "Get item after failed reserve should return 200")
    assert response.json().get("quantity") == 10, (
        f"被拒绝的预留不应扣减库存，quantity 应保持 10，"
        f"实际 {response.json().get('quantity')}"
    )


# ============================================================
# 用例 5: 库存不足返回 422（明显超出）
# ============================================================
def test_reserve_insufficient_stock():
    item, status = create_item("reserve-insufficient", 5, 2)
    assert status == 201, f"创建失败 status={status}"

    response = requests.post(
        f"{BASE_URL}/items/{item['id']}/reserve", json={"quantity": 6}, timeout=5
    )
    assert_status(response, 422, "Reserve more than stock should return 422")
    assert response.json().get("error") or response.json().get("detail"), (
        "错误响应应包含 error（或 detail）字段"
    )

    response = requests.get(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert response.json().get("quantity") == 5, "被拒绝的预留不应扣减库存"


# ============================================================
# 用例 6: 补货回补 + 状态自动重判 + 非法数量
# ============================================================
def test_restock_and_invalid_quantity():
    # 阈值 5：quantity=3 → low_stock；restock 10 后 quantity=13 → in_stock
    item, status = create_item("restock-item", 3, 5)
    assert status == 201, f"创建失败 status={status}"

    response = requests.patch(
        f"{BASE_URL}/items/{item['id']}/restock", json={"quantity": 10}, timeout=5
    )
    assert_status(response, 200, "Restock should return 200")
    data = response.json()
    assert data.get("quantity") == 13, f"补货后 quantity 应为 13，实际 {data.get('quantity')}"
    assert data.get("status") == "in_stock", (
        f"quantity=13 > threshold=5 应重判为 in_stock，实际 {data.get('status')}"
    )

    # 非法数量：0 / 负数
    for bad in (0, -5):
        response = requests.patch(
            f"{BASE_URL}/items/{item['id']}/restock", json={"quantity": bad}, timeout=5
        )
        assert response.status_code == 422, (
            f"补货数量 {bad} 应返回 422，实际 {response.status_code}"
        )
    # 补货后库存不应被非法请求改变
    response = requests.get(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert response.json().get("quantity") == 13, "非法补货不应改变库存"


# ============================================================
# 用例 7: 不存在的 ID → 404
# ============================================================
def test_not_found_errors():
    response = requests.get(f"{BASE_URL}/items/nonexistent-id-xyz", timeout=5)
    assert_status(response, 404, "Get nonexistent item should return 404")
    assert response.json().get("error") or response.json().get("detail"), (
        "404 响应应包含 error（或 detail）字段"
    )

    response = requests.post(
        f"{BASE_URL}/items/nonexistent-id-xyz/reserve", json={"quantity": 1}, timeout=5
    )
    assert_status(response, 404, "Reserve nonexistent item should return 404")

    response = requests.patch(
        f"{BASE_URL}/items/nonexistent-id-xyz/restock", json={"quantity": 1}, timeout=5
    )
    assert_status(response, 404, "Restock nonexistent item should return 404")

    response = requests.delete(
        f"{BASE_URL}/items/nonexistent-id-xyz", timeout=5
    )
    assert_status(response, 404, "Delete nonexistent item should return 404")


# ============================================================
# 用例 8: 删除商品
# ============================================================
def test_delete_item():
    item, status = create_item("delete-item", 20, 5)
    assert status == 201, f"创建失败 status={status}"

    response = requests.delete(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert_status(response, 204, "Delete item should return 204")

    response = requests.get(f"{BASE_URL}/items/{item['id']}", timeout=5)
    assert_status(response, 404, "Deleted item should return 404")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 0
    cases = [
        ("创建商品并查询详情（camelCase 契约）", test_create_and_get),
        ("商品列表与按状态过滤", test_list_and_filter_by_status),
        ("预留库存扣减并自动重判状态", test_reserve_decrements_and_recomputes_status),
        ("预留恰好等于库存量应被拒绝", test_reserve_exact_quantity_should_be_rejected),
        ("库存不足返回 422", test_reserve_insufficient_stock),
        ("补货回补与非法数量校验", test_restock_and_invalid_quantity),
        ("不存在的 ID 返回 404", test_not_found_errors),
        ("删除商品", test_delete_item),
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
