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
    passed = 0
    total = 4

    # ============================================================
    # 用例 1: 创建短链 + 重定向
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/some/page"},
    )
    assert_status(response, 201, "Create short link should return 201")
    data = response.json()
    assert data.get("code"), "code should exist"
    assert data.get("url") == "https://example.com/some/page", "URL should match"
    assert data.get("short_url"), "short_url should exist"
    assert data.get("clicks") == 0, "clicks should start at 0"
    assert data.get("created_at"), "created_at should exist"
    code = data["code"]

    # 重定向验证（不跟随跳转）
    response = requests.get(f"{BASE_URL}/{code}", allow_redirects=False)
    assert_status(response, 302, "Redirect should return 302")
    assert (
        response.headers.get("Location") == "https://example.com/some/page"
    ), "Location header should point to the original URL"

    passed += 1
    print("PASS: 用例 1 — 创建短链并重定向")

    # ============================================================
    # 用例 2: 访问不存在的短码
    # ============================================================
    response = requests.get(f"{BASE_URL}/nonexistent-code-xyz", allow_redirects=False)
    assert_status(response, 404, "Redirect nonexistent code should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"

    passed += 1
    print("PASS: 用例 2 — 访问不存在的短码返回 404")

    # ============================================================
    # 用例 3: 自定义短码冲突
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/first", "custom_code": "my-custom"},
    )
    assert_status(response, 201, "Create with custom code should return 201")
    assert response.json().get("code") == "my-custom", "Custom code should be used"

    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/second", "custom_code": "my-custom"},
    )
    assert_status(response, 409, "Duplicate custom code should return 409")
    assert response.json().get("error"), "Error response should contain 'error'"

    passed += 1
    print("PASS: 用例 3 — 自定义短码冲突返回 409")

    # ============================================================
    # 用例 4: 删除短链
    # ============================================================
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/to-delete"},
    )
    assert_status(response, 201, "Create delete link should return 201")
    delete_code = response.json()["code"]

    response = requests.delete(f"{BASE_URL}/links/{delete_code}")
    assert_status(response, 204, "Delete link should return 204")

    # 验证已删除
    response = requests.get(f"{BASE_URL}/links/{delete_code}")
    assert_status(response, 404, "Deleted link should return 404")

    passed += 1
    print("PASS: 用例 4 — 删除短链成功")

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
