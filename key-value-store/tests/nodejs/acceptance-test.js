const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

async function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  const total = 4;

  // ============================================================
  // 用例 1: 设置键值 + 获取
  // ============================================================
  const setRes = await axios.post(`${BASE_URL}/kv`, {
    key: "test-key",
    value: "test-value",
  });
  assert(setRes.status === 201, "Set key should return 201");
  assert(setRes.data.key === "test-key", "Key should match");
  assert(setRes.data.value === "test-value", "Value should match");
  assert(setRes.data.created_at, "created_at should exist");

  // GET 验证
  const getRes = await axios.get(`${BASE_URL}/kv/test-key`);
  assert(getRes.status === 200, "Get key should return 200");
  assert(getRes.data.value === "test-value", "Get value should match");
  assert(getRes.data.key === "test-key", "Get key should match");

  passed++;
  console.log("PASS: 用例 1 — 设置并获取键值");

  // ============================================================
  // 用例 2: 获取不存在的键
  // ============================================================
  try {
    await axios.get(`${BASE_URL}/kv/nonexistent-key-xyz`);
    throw new Error("Expected 404 but request succeeded");
  } catch (err) {
    assert(err.response.status === 404, "Nonexistent key should return 404");
    assert(err.response.data.error, "Error response should contain 'error'");
  }

  passed++;
  console.log("PASS: 用例 2 — 获取不存在的键返回 404");

  // ============================================================
  // 用例 3: TTL 过期
  // ============================================================
  await axios.post(`${BASE_URL}/kv`, {
    key: "ttl-key",
    value: "expire-value",
    ttl_seconds: 2,
  });

  // 等待过期
  await sleep(3000);

  try {
    await axios.get(`${BASE_URL}/kv/ttl-key`);
    throw new Error("Expected 404 for expired key but request succeeded");
  } catch (err) {
    assert(err.response.status === 404, "Expired key should return 404");
    assert(err.response.data.error, "Error response should contain 'error'");
  }

  passed++;
  console.log("PASS: 用例 3 — TTL 过期后返回 404");

  // ============================================================
  // 用例 4: 删除键
  // ============================================================
  await axios.post(`${BASE_URL}/kv`, {
    key: "delete-key",
    value: "delete-value",
  });

  const delRes = await axios.delete(`${BASE_URL}/kv/delete-key`);
  assert(delRes.status === 204, "Delete key should return 204");

  // 验证已删除
  try {
    await axios.get(`${BASE_URL}/kv/delete-key`);
    throw new Error("Expected 404 for deleted key but request succeeded");
  } catch (err) {
    assert(err.response.status === 404, "Deleted key should return 404");
  }

  passed++;
  console.log("PASS: 用例 4 — 删除键成功");

  // ============================================================
  // 汇总
  // ============================================================
  console.log(`\n通过: ${passed}/${total}`);
  if (passed === total) {
    console.log("所有基础tests通过。");
  } else {
    console.log("注意：以上仅为基础用例，请继续补充扩展测试。");
    process.exit(1);
  }
}

run().catch((err) => {
  console.error("\ntests失败。");
  console.error(err.message);

  if (err.response) {
    console.error("Status:", err.response.status);
    console.error("Body:", JSON.stringify(err.response.data));
  } else if (err.request) {
    console.error("无法连接到服务器，请确保服务已启动");
  }

  process.exit(1);
});
