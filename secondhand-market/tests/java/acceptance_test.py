"""secondhand-market tests (Java)

通过 HTTP 请求验证 Spring Boot API。
需要服务已启动（java -jar target/secondhand-market-1.0.jar）。
"""

import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
JAVA_DIR = PROJECT_DIR / "java"

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")

import requests


def test_create_item():
    r = requests.post(f"{BASE_URL}/items", json={"title": "二手书", "price": 15.0})
    assert r.status_code == 201
    print("PASS: 用例 1 — 发布商品")


def test_list_items():
    r = requests.get(f"{BASE_URL}/items")
    assert r.status_code == 200
    print("PASS: 用例 2 — 查看商品列表")


def test_reserve_item():
    r = requests.post(f"{BASE_URL}/items", json={"title": "闲置台灯", "price": 30.0})
    assert r.status_code == 201
    item_id = r.json()["id"]
    r2 = requests.patch(f"{BASE_URL}/items/{item_id}/reserve", json={"reserved_by": "张三"})
    assert r2.status_code == 200
    print("PASS: 用例 3 — 预留商品")


def test_item_not_found():
    r = requests.get(f"{BASE_URL}/items/nonexistent-id")
    assert r.status_code == 404
    print("PASS: 用例 4 — 不存在的商品返回 404")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for secondhand-market (Java)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("create item", test_create_item),
        ("list items", test_list_items),
        ("reserve item", test_reserve_item),
        ("item not found", test_item_not_found),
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
        sys.exit(1)


if __name__ == "__main__":
    run()