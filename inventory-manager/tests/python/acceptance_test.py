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

    # 用例 1: 创建商品成功
    response = requests.post(
        f"{BASE_URL}/items",
        json={"name": "Laptop", "quantity": 100, "reorderThreshold": 20},
    )
    assert_status(response, 201, "Create item should return 201")
    item = response.json()
    assert item.get("id"), "Item id should exist"
    assert item["name"] == "Laptop"
    assert item["quantity"] == 100
    assert item["status"] == "in_stock", "100 > 20 should be in_stock"
    print("PASS: 用例 1 — 创建商品成功")

    # 用例 2: 创建商品 — quantity=0 应为 out_of_stock
    response = requests.post(
        f"{BASE_URL}/items",
        json={"name": "OutOfStockItem", "quantity": 0, "reorderThreshold": 10},
    )
    assert_status(response, 201, "Create item with 0 quantity should return 201")
    assert response.json()["status"] == "out_of_stock"
    print("PASS: 用例 2 — quantity=0 自动判定 out_of_stock")

    # 用例 3: 预留库存成功
    response = requests.post(
        f"{BASE_URL}/items/{item['id']}/reserve",
        json={"quantity": 30},
    )
    assert_status(response, 200, "Reserve should return 200")
    assert response.json()["quantity"] == 70, "100 - 30 = 70"
    print("PASS: 用例 3 — 预留库存成功")

    # 用例 4: 删除商品成功
    response = requests.delete(f"{BASE_URL}/items/{item['id']}")
    assert_status(response, 204, "Delete should return 204")
    print("PASS: 用例 4 — 删除商品成功")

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