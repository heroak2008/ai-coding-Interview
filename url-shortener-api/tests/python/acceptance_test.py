"""url-shortener-api tests (Python)

通过 HTTP 调用候选服务验收接口行为。
短码序列相关用例通过预置的 SHORTENER_SEED 注入机制（PUT /__test__/seed）
重置计数器起点，结果可复现，无需依赖随机碰撞。
"""

import os
import sys

import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:3000")
SEED_URL = f"{BASE_URL}/__test__/seed"


def assert_status(response, expected_status, message):
    if response.status_code != expected_status:
        raise AssertionError(
            f"{message}: expected {expected_status}, got {response.status_code}"
        )


def set_seed(value):
    """重置短码计数器起点；传 None 恢复默认起点。

    依赖预置的 PUT /__test__/seed 测试端点（见 FEATURES.md 通用约定）。
    """
    response = requests.put(SEED_URL, json={"seed": value}, timeout=5)
    if response.status_code != 200:
        raise AssertionError(
            "短码起点注入端点 PUT /__test__/seed 不可用 "
            f"(status={response.status_code})。该端点是预置测试基础设施，请勿删除。"
        )


def seeded_create(url):
    """注入 seed=1000 后创建短链，返回 (code, status)。"""
    set_seed(1000)
    response = requests.post(f"{BASE_URL}/shorten", json={"url": url}, timeout=5)
    code = response.json().get("code") if response.status_code == 201 else None
    return code, response.status_code


# ============================================================
# 用例 1: 创建短链 + 重定向
# ============================================================
def test_create_and_redirect():
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/some/page"},
        timeout=5,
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
    response = requests.get(f"{BASE_URL}/{code}", allow_redirects=False, timeout=5)
    assert_status(response, 302, "Redirect should return 302")
    assert (
        response.headers.get("Location") == "https://example.com/some/page"
    ), "Location header should point to the original URL"


# ============================================================
# 用例 2: 访问不存在的短码
# ============================================================
def test_nonexistent_code():
    response = requests.get(
        f"{BASE_URL}/nonexistent-code-xyz", allow_redirects=False, timeout=5
    )
    assert_status(response, 404, "Redirect nonexistent code should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 3: 自定义短码（创建成功 + 冲突 409）
# ============================================================
def test_custom_code_conflict():
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/first", "custom_code": "my-custom"},
        timeout=5,
    )
    assert_status(response, 201, "Create with custom code should return 201")
    assert response.json().get("code") == "my-custom", "Custom code should be used"

    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/second", "custom_code": "my-custom"},
        timeout=5,
    )
    assert_status(response, 409, "Duplicate custom code should return 409")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 4: 删除短链
# ============================================================
def test_delete_link():
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/to-delete"},
        timeout=5,
    )
    assert_status(response, 201, "Create delete link should return 201")
    delete_code = response.json()["code"]

    response = requests.delete(f"{BASE_URL}/links/{delete_code}", timeout=5)
    assert_status(response, 204, "Delete link should return 204")

    # 验证已删除
    response = requests.get(f"{BASE_URL}/links/{delete_code}", timeout=5)
    assert_status(response, 404, "Deleted link should return 404")


# ============================================================
# 用例 5: SHORTENER_SEED 碰撞静默覆盖（BUG 暴露用例）
# ============================================================
def test_seeded_collision_no_overwrite():
    # 每次创建前都把计数器重置回同一已占用区间（seed=1000）：
    # 第一次创建占用 base62(1000)，第二次生成逻辑若缺少占用检测，
    # 会再次返回 base62(1000) 并静默覆盖第一条记录。
    code_1, status_1 = seeded_create("https://example.com/seeded-one")
    if status_1 != 201:
        raise AssertionError(f"Seeded create #1 should return 201, got {status_1}")
    code_2, status_2 = seeded_create("https://example.com/seeded-two")
    if status_2 != 201:
        raise AssertionError(f"Seeded create #2 should return 201, got {status_2}")

    if code_1 == code_2:
        raise AssertionError(
            f"同一 seed 下两次创建返回了相同短码 {code_1}，"
            "第二次创建静默覆盖了第一次的记录。"
            "提示：短码计数器被重置后再次推进会生成已被占用的短码，"
            "正确的生成逻辑应检测占用并跳过（重试下一个候选），"
            "而不是直接写入覆盖已有键。预置代码标注『已实现』不代表没有缺陷，"
            "请阅读 storage/linkstore.py 的短码生成函数定位问题。"
        )

    # 两条记录应同时存在（第一次创建的原 URL 未被覆盖破坏）
    g1 = requests.get(f"{BASE_URL}/links/{code_1}", timeout=5)
    g2 = requests.get(f"{BASE_URL}/links/{code_2}", timeout=5)
    if not (g1.status_code == 200 and g2.status_code == 200):
        raise AssertionError(
            f"两次创建的短链应同时存在（{code_1} -> {g1.status_code}, "
            f"{code_2} -> {g2.status_code}），实际有记录丢失，"
            "说明第二次创建覆盖了第一次的键。"
            "提示：请检查存储层短码生成函数是否缺少占用检测与跳过重试。"
        )
    assert g1.json().get("url") == "https://example.com/seeded-one", (
        "第一次创建的原始 URL 应保持不变，实际被第二次创建覆盖。"
        "提示：请检查存储层短码生成函数是否缺少占用检测与跳过重试。"
    )


# ============================================================
# 用例 6: 点击统计（重定向累加 + GET /stats/{code}）
# ============================================================
def test_click_stats():
    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://example.com/stats-target"},
        timeout=5,
    )
    assert_status(response, 201, "Create stats link should return 201")
    stats_code = response.json()["code"]

    for _ in range(3):
        requests.get(f"{BASE_URL}/{stats_code}", allow_redirects=False, timeout=5)

    response = requests.get(f"{BASE_URL}/stats/{stats_code}", timeout=5)
    assert_status(response, 200, "Get stats should return 200")
    stats = response.json()
    assert stats.get("code") == stats_code, "Stats code should match"
    assert stats.get("clicks") == 3, f"clicks should be 3, got {stats.get('clicks')}"
    assert stats.get("url") == "https://example.com/stats-target", "Stats url should match"

    # 不存在短码的统计返回 404
    response = requests.get(f"{BASE_URL}/stats/nonexistent-stats-xyz", timeout=5)
    assert_status(response, 404, "Stats of nonexistent code should return 404")
    assert response.json().get("error"), "Error response should contain 'error'"


# ============================================================
# 用例 7: 按域名过滤（GET /urls?domain=）
# ============================================================
def test_domain_filter():
    response = requests.get(
        f"{BASE_URL}/urls", params={"domain": "seed-domain.example.org"}, timeout=5
    )
    assert_status(response, 200, "Domain filter should return 200")
    before = response.json()
    assert before.get("links") is not None and before.get("count") == 0, (
        "Domain filter should return links array and count=0 when no match"
    )

    response = requests.post(
        f"{BASE_URL}/shorten",
        json={"url": "https://seed-domain.example.org/a"},
        timeout=5,
    )
    assert_status(response, 201, "Create domain link should return 201")

    response = requests.get(
        f"{BASE_URL}/urls", params={"domain": "seed-domain.example.org"}, timeout=5
    )
    assert_status(response, 200, "Domain filter should return 200")
    data = response.json()
    assert data.get("count") == 1, f"count should be 1, got {data.get('count')}"
    urls = [link.get("url") for link in data.get("links", [])]
    assert "https://seed-domain.example.org/a" in urls, (
        f"filtered links should contain the domain link, got {urls}"
    )


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    print(f"Running acceptance tests against {BASE_URL}\n")
    passed = 0
    total = 0
    cases = [
        ("创建短链并重定向", test_create_and_redirect),
        ("访问不存在的短码返回 404", test_nonexistent_code),
        ("自定义短码冲突返回 409", test_custom_code_conflict),
        ("删除短链成功", test_delete_link),
        ("SHORTENER_SEED 碰撞不覆盖已有记录", test_seeded_collision_no_overwrite),
        ("点击统计累加与查询", test_click_stats),
        ("按域名过滤短链列表", test_domain_filter),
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
            # 每个用例结束后恢复默认起点，避免相互干扰
            try:
                set_seed(None)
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
