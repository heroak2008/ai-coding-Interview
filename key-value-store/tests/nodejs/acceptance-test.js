/**
 * key-value-store tests (Node.js)
 *
 * 通过 HTTP 调用候选服务验收接口行为。
 * 时间相关用例通过预置的 KV_CLOCK 时钟注入机制（PUT /__test__/clock）
 * 精确控制时间推进，无需 sleep，结果可复现。
 */

const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";
const CLOCK_URL = `${BASE_URL}/__test__/clock`;

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function setClock(value) {
  // 注入确定性时钟（Unix 秒）；传 null 恢复真实时钟
  const res = await axios.put(CLOCK_URL, { time: value });
  assert(
    res.status === 200,
    "时钟注入端点 PUT /__test__/clock 不可用。该端点是预置测试基础设施，请勿删除。"
  );
}

// 期望非 2xx 的请求：返回 response 而不是抛异常
async function request(config) {
  try {
    return await axios({ validateStatus: () => true, timeout: 5000, ...config });
  } catch (err) {
    if (err.request && !err.response) {
      throw new Error("无法连接到服务器，请确保服务已启动");
    }
    throw err;
  }
}

// ============================================================
// 用例 1: 设置键值 + 获取
// ============================================================
async function testSetAndGet() {
  const setRes = await request({
    method: "post",
    url: `${BASE_URL}/kv`,
    data: { key: "test-key", value: "test-value" },
  });
  assert(setRes.status === 201, `Set key should return 201, got ${setRes.status}`);
  assert(setRes.data.key === "test-key", "Key should match");
  assert(setRes.data.value === "test-value", "Value should match");
  assert(setRes.data.created_at, "created_at should exist");

  const getRes = await request({ method: "get", url: `${BASE_URL}/kv/test-key` });
  assert(getRes.status === 200, `Get key should return 200, got ${getRes.status}`);
  assert(getRes.data.value === "test-value", "Get value should match");
  assert(getRes.data.key === "test-key", "Get key should match");
}

// ============================================================
// 用例 2: 获取不存在的键
// ============================================================
async function testGetNonexistent() {
  const res = await request({ method: "get", url: `${BASE_URL}/kv/nonexistent-key-xyz` });
  assert(res.status === 404, `Nonexistent key should return 404, got ${res.status}`);
  assert(res.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 3: 删除键
// ============================================================
async function testDeleteKey() {
  const setRes = await request({
    method: "post",
    url: `${BASE_URL}/kv`,
    data: { key: "delete-key", value: "delete-value" },
  });
  assert(setRes.status === 201, `Set delete key should return 201, got ${setRes.status}`);

  const delRes = await request({ method: "delete", url: `${BASE_URL}/kv/delete-key` });
  assert(delRes.status === 204, `Delete key should return 204, got ${delRes.status}`);

  const getRes = await request({ method: "get", url: `${BASE_URL}/kv/delete-key` });
  assert(getRes.status === 404, `Deleted key should return 404, got ${getRes.status}`);
}

// ============================================================
// 用例 4: TTL 过期（KV_CLOCK 注入时间推进，无 sleep）
// ============================================================
async function testTtlExpiry() {
  await setClock(100);
  const setRes = await request({
    method: "post",
    url: `${BASE_URL}/kv`,
    data: { key: "ttl-key", value: "expire-value", ttl_seconds: 50 },
  });
  assert(setRes.status === 201, `Set TTL key should return 201, got ${setRes.status}`);

  // T=140：尚未到期（过期时刻为 T=150）
  await setClock(140);
  let res = await request({ method: "get", url: `${BASE_URL}/kv/ttl-key` });
  assert(res.status === 200, `Key should still exist before expiry, got ${res.status}`);

  // T=151：已过过期时刻
  await setClock(151);
  res = await request({ method: "get", url: `${BASE_URL}/kv/ttl-key` });
  assert(res.status === 404, `Expired key should return 404, got ${res.status}`);
  assert(res.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 5: TTL 边界 — 恰好到达过期时刻应立即过期
// ============================================================
async function testTtlExactExpiryBoundary() {
  await setClock(200);
  const setRes = await request({
    method: "post",
    url: `${BASE_URL}/kv`,
    data: { key: "ttl-boundary-key", value: "v", ttl_seconds: 50 },
  });
  assert(setRes.status === 201, `Set TTL key should return 201, got ${setRes.status}`);

  // T=250：恰好等于过期时刻（200 + 50）。规格：now >= expires_at 即过期
  await setClock(250);
  const res = await request({ method: "get", url: `${BASE_URL}/kv/ttl-boundary-key` });
  assert(
    res.status === 404,
    `键在恰好到达过期时刻（now == expires_at）应立即过期返回 404，实际返回 ${res.status}。` +
      "提示：TTL 规格为『到达过期时刻即过期』，请检查存储层过期判断的边界条件" +
      "（< 与 <= 的区别）。预置代码标注『已实现』不代表没有缺陷，请阅读存储层源码定位问题。"
  );

  // 过期键也不应出现在键列表中
  const listRes = await request({ method: "get", url: `${BASE_URL}/kv` });
  assert(listRes.status === 200, `List keys should return 200, got ${listRes.status}`);
  const keys = listRes.data.keys || [];
  assert(
    !keys.includes("ttl-boundary-key"),
    "恰好到期的键不应出现在键列表中，实际仍在列表里。" +
      "提示：与 GET 404 同根因，请检查存储层过期判断的边界条件。"
  );
}

// ============================================================
// 用例 6: 批量设置（部分失败不影响其他项）
// ============================================================
async function testBatchPartialFailure() {
  const res = await request({
    method: "post",
    url: `${BASE_URL}/kv/batch`,
    data: [
      { key: "batch-a", value: "1" },
      { key: "", value: "bad" },
      { key: "batch-b", value: "2", ttl_seconds: 60 },
    ],
  });
  assert(res.status === 200, `Batch set should return 200, got ${res.status}`);

  const items = Array.isArray(res.data)
    ? res.data
    : res.data.results || res.data.items;
  assert(
    Array.isArray(items) && items.length === 3,
    "Batch response should contain a per-item result array of length 3"
  );
  const errors = items.filter((it) => it && it.error);
  assert(errors.length === 1, "Exactly one item (empty key) should fail with error");

  // 失败项不影响其他项
  const getA = await request({ method: "get", url: `${BASE_URL}/kv/batch-a` });
  assert(getA.status === 200, "batch-a should be written despite sibling failure");
  const getB = await request({ method: "get", url: `${BASE_URL}/kv/batch-b` });
  assert(getB.status === 200, "batch-b should be written despite sibling failure");
}

// ============================================================
// 用例 7: 键元数据
// ============================================================
async function testKeyMeta() {
  await setClock(1000);
  const setRes = await request({
    method: "post",
    url: `${BASE_URL}/kv`,
    data: { key: "meta-key", value: "hello", ttl_seconds: 100 },
  });
  assert(setRes.status === 201, `Set meta key should return 201, got ${setRes.status}`);

  await setClock(1030);
  const res = await request({ method: "get", url: `${BASE_URL}/kv/meta-key/meta` });
  assert(res.status === 200, `Get key meta should return 200, got ${res.status}`);
  assert(res.data.key === "meta-key", "Meta key should match");
  assert(res.data.created_at, "Meta should contain created_at");
  assert(res.data.ttl_seconds === 100, "Meta ttl_seconds should be 100");
  const remaining = res.data.remaining_ttl_seconds;
  assert(
    remaining !== null && remaining !== undefined && remaining > 0 && remaining <= 70,
    `remaining_ttl_seconds should be in (0, 70], got ${remaining}`
  );
  assert(
    res.data.size_bytes === 5,
    `size_bytes should be UTF-8 byte length of value (5), got ${res.data.size_bytes}`
  );

  const missRes = await request({
    method: "get",
    url: `${BASE_URL}/kv/nonexistent-meta/meta`,
  });
  assert(
    missRes.status === 404,
    `Meta of nonexistent key should return 404, got ${missRes.status}`
  );
  assert(missRes.data.error, "Error response should contain 'error'");
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  let total = 0;
  const cases = [
    ["设置并获取键值", testSetAndGet],
    ["获取不存在的键返回 404", testGetNonexistent],
    ["删除键成功", testDeleteKey],
    ["TTL 过期后返回 404", testTtlExpiry],
    ["TTL 恰好到期边界", testTtlExactExpiryBoundary],
    ["批量设置部分失败不影响其他项", testBatchPartialFailure],
    ["键元数据", testKeyMeta],
  ];
  for (const [name, fn] of cases) {
    total += 1;
    try {
      await fn();
      passed += 1;
      console.log(`PASS: 用例 ${total} — ${name}`);
    } catch (err) {
      console.log(`FAIL: 用例 ${total} — ${name}`);
      console.log(err.message);
    } finally {
      // 每个用例结束后恢复真实时钟，避免相互干扰
      try {
        await setClock(null);
      } catch (_) {
        // 忽略恢复失败
      }
    }
  }

  console.log(`\n通过: ${passed}/${total}`);
  if (passed < total) {
    console.log("注意：以上仅为基础用例，请修复失败项并继续补充扩展测试。");
    process.exit(1);
  }
  console.log("所有基础tests通过。");
}

run().catch((err) => {
  console.error("\ntests失败。");
  console.error(err.message);
  process.exit(1);
});
