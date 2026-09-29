/**
 * inventory-manager tests (Node.js)
 *
 * 通过 HTTP 调用候选服务验收接口行为。
 */

const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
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

/** 创建商品并返回 { item, status }。 */
async function createItem(name, quantity, reorderThreshold = 5) {
  const res = await request({
    method: "post",
    url: `${BASE_URL}/items`,
    data: { name, quantity, reorderThreshold },
  });
  return { item: res.status === 201 ? res.data : null, status: res.status };
}

/** 从列表响应中提取数组（兼容裸数组与 { items: [] } 包装）。 */
function extractItems(data) {
  return Array.isArray(data) ? data : data.items || data.data;
}

// ============================================================
// 用例 1: 创建商品 + 查询详情（camelCase 契约）
// ============================================================
async function testCreateAndGet() {
  const { item, status } = await createItem("test-laptop", 100, 10);
  assert(status === 201, `Create item should return 201, got ${status}`);
  assert(item.id, "id should exist");
  assert(item.name === "test-laptop", "name should match");
  assert(item.quantity === 100, "quantity should match");
  // camelCase 契约：字段名不得为 snake_case
  assert(
    "reorderThreshold" in item,
    `响应应包含 camelCase 字段 reorderThreshold（实际字段: ${Object.keys(item).sort()}）`
  );
  assert(
    "createdAt" in item && "updatedAt" in item,
    "响应应包含 camelCase 字段 createdAt / updatedAt"
  );
  assert(
    item.status === "in_stock",
    `quantity=100 > threshold=10 应判定 in_stock，实际 ${item.status}`
  );

  const getRes = await request({ method: "get", url: `${BASE_URL}/items/${item.id}` });
  assert(getRes.status === 200, `Get item should return 200, got ${getRes.status}`);
  assert(getRes.data.id === item.id, "Get id should match");
  assert(getRes.data.quantity === 100, "Get quantity should match");
  assert(
    "reorderThreshold" in getRes.data,
    "Get 响应同样应包含 camelCase 字段 reorderThreshold"
  );
}

// ============================================================
// 用例 2: 商品列表 + 按状态过滤
// ============================================================
async function testListAndFilterByStatus() {
  // 阈值 2：quantity=5 → in_stock；quantity=1 → low_stock；quantity=0 → out_of_stock
  await createItem("list-in-stock", 5, 2);
  await createItem("list-low-stock", 1, 2);
  await createItem("list-out-of-stock", 0, 2);

  const listRes = await request({ method: "get", url: `${BASE_URL}/items` });
  assert(listRes.status === 200, `List items should return 200, got ${listRes.status}`);
  const items = extractItems(listRes.data);
  assert(Array.isArray(items), `列表响应应为数组或含 items 数组，实际: ${typeof listRes.data}`);
  assert(items.length >= 3, `应至少包含 3 条记录，实际 ${items.length}`);

  const filterRes = await request({
    method: "get",
    url: `${BASE_URL}/items`,
    params: { status: "low_stock" },
  });
  assert(filterRes.status === 200, `Filter by status should return 200, got ${filterRes.status}`);
  const filtered = extractItems(filterRes.data);
  assert(
    Array.isArray(filtered) && filtered.length >= 1,
    "status=low_stock 过滤应至少返回 1 条（list-low-stock）"
  );
  assert(
    filtered.every((it) => it.status === "low_stock"),
    "过滤结果中不应混入其他状态的商品"
  );
}

// ============================================================
// 用例 3: 预留库存（扣减 + 状态自动重判）
// ============================================================
async function testReserveDecrementsAndRecomputesStatus() {
  // 阈值 5：quantity=8 → reserve 2 后 quantity=6 仍 in_stock；
  // 再 reserve 2 后 quantity=4 ≤ 5 → low_stock
  const { item, status } = await createItem("reserve-item", 8, 5);
  assert(status === 201, `创建失败 status=${status}`);

  let res = await request({
    method: "post",
    url: `${BASE_URL}/items/${item.id}/reserve`,
    data: { quantity: 2 },
  });
  assert(res.status === 200, `Reserve should return 200, got ${res.status}`);
  assert(res.data.quantity === 6, `预留后 quantity 应为 6，实际 ${res.data.quantity}`);
  assert(
    res.data.status === "in_stock",
    `quantity=6 > threshold=5 应为 in_stock，实际 ${res.data.status}`
  );

  res = await request({
    method: "post",
    url: `${BASE_URL}/items/${item.id}/reserve`,
    data: { quantity: 2 },
  });
  assert(res.status === 200, `Second reserve should return 200, got ${res.status}`);
  assert(res.data.quantity === 4, `预留后 quantity 应为 4，实际 ${res.data.quantity}`);
  assert(
    res.data.status === "low_stock",
    `quantity=4 ≤ threshold=5 应自动重判为 low_stock，实际 ${res.data.status}` +
      "（状态判定应由存储层自动完成，路由层不要手动设置）"
  );
}

// ============================================================
// 用例 4: 预留恰好等于库存量应拒绝（存储层边界 BUG 暴露用例）
// ============================================================
async function testReserveExactQuantityShouldBeRejected() {
  // quantity=10，预留 10：预期仍应被拒绝（422），保持 quantity=10 不变。
  // 若返回 200 且 quantity 扣减为 0，说明存储层库存检查的边界比较符有缺陷。
  const { item, status } = await createItem("reserve-exact-boundary", 10, 3);
  assert(status === 201, `创建失败 status=${status}`);

  const res = await request({
    method: "post",
    url: `${BASE_URL}/items/${item.id}/reserve`,
    data: { quantity: 10 },
  });
  assert(
    res.status === 422,
    `预留数量恰好等于库存量（quantity=10，reserve 10）应返回 422，` +
      `实际返回 ${res.status}。` +
      "提示：本题规格为『预留数量达到库存量即视为不足』（不允许清空到 0 的整量预留），" +
      "请检查存储层库存检查的边界比较符（< 与 <= 的区别）。" +
      "预置代码标注『已实现』不代表没有缺陷，请阅读存储层源码定位问题。"
  );

  // 库存应保持不变
  const getRes = await request({ method: "get", url: `${BASE_URL}/items/${item.id}` });
  assert(getRes.status === 200, `Get item after failed reserve should return 200, got ${getRes.status}`);
  assert(
    getRes.data.quantity === 10,
    `被拒绝的预留不应扣减库存，quantity 应保持 10，实际 ${getRes.data.quantity}`
  );
}

// ============================================================
// 用例 5: 库存不足返回 422（明显超出）
// ============================================================
async function testReserveInsufficientStock() {
  const { item, status } = await createItem("reserve-insufficient", 5, 2);
  assert(status === 201, `创建失败 status=${status}`);

  const res = await request({
    method: "post",
    url: `${BASE_URL}/items/${item.id}/reserve`,
    data: { quantity: 6 },
  });
  assert(res.status === 422, `Reserve more than stock should return 422, got ${res.status}`);
  assert(
    res.data.error || res.data.detail,
    "错误响应应包含 error（或 detail）字段"
  );

  const getRes = await request({ method: "get", url: `${BASE_URL}/items/${item.id}` });
  assert(getRes.data.quantity === 5, "被拒绝的预留不应扣减库存");
}

// ============================================================
// 用例 6: 补货回补 + 状态自动重判 + 非法数量
// ============================================================
async function testRestockAndInvalidQuantity() {
  // 阈值 5：quantity=3 → low_stock；restock 10 后 quantity=13 → in_stock
  const { item, status } = await createItem("restock-item", 3, 5);
  assert(status === 201, `创建失败 status=${status}`);

  const res = await request({
    method: "patch",
    url: `${BASE_URL}/items/${item.id}/restock`,
    data: { quantity: 10 },
  });
  assert(res.status === 200, `Restock should return 200, got ${res.status}`);
  assert(res.data.quantity === 13, `补货后 quantity 应为 13，实际 ${res.data.quantity}`);
  assert(
    res.data.status === "in_stock",
    `quantity=13 > threshold=5 应重判为 in_stock，实际 ${res.data.status}`
  );

  // 非法数量：0 / 负数
  for (const bad of [0, -5]) {
    const badRes = await request({
      method: "patch",
      url: `${BASE_URL}/items/${item.id}/restock`,
      data: { quantity: bad },
    });
    assert(badRes.status === 422, `补货数量 ${bad} 应返回 422，实际 ${badRes.status}`);
  }
  // 补货后库存不应被非法请求改变
  const getRes = await request({ method: "get", url: `${BASE_URL}/items/${item.id}` });
  assert(getRes.data.quantity === 13, "非法补货不应改变库存");
}

// ============================================================
// 用例 7: 不存在的 ID → 404
// ============================================================
async function testNotFoundErrors() {
  let res = await request({ method: "get", url: `${BASE_URL}/items/nonexistent-id-xyz` });
  assert(res.status === 404, `Get nonexistent item should return 404, got ${res.status}`);
  assert(res.data.error || res.data.detail, "404 响应应包含 error（或 detail）字段");

  res = await request({
    method: "post",
    url: `${BASE_URL}/items/nonexistent-id-xyz/reserve`,
    data: { quantity: 1 },
  });
  assert(res.status === 404, `Reserve nonexistent item should return 404, got ${res.status}`);

  res = await request({
    method: "patch",
    url: `${BASE_URL}/items/nonexistent-id-xyz/restock`,
    data: { quantity: 1 },
  });
  assert(res.status === 404, `Restock nonexistent item should return 404, got ${res.status}`);

  res = await request({ method: "delete", url: `${BASE_URL}/items/nonexistent-id-xyz` });
  assert(res.status === 404, `Delete nonexistent item should return 404, got ${res.status}`);
}

// ============================================================
// 用例 8: 删除商品
// ============================================================
async function testDeleteItem() {
  const { item, status } = await createItem("delete-item", 20, 5);
  assert(status === 201, `创建失败 status=${status}`);

  const delRes = await request({ method: "delete", url: `${BASE_URL}/items/${item.id}` });
  assert(delRes.status === 204, `Delete item should return 204, got ${delRes.status}`);

  const getRes = await request({ method: "get", url: `${BASE_URL}/items/${item.id}` });
  assert(getRes.status === 404, `Deleted item should return 404, got ${getRes.status}`);
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  let total = 0;
  const cases = [
    ["创建商品并查询详情（camelCase 契约）", testCreateAndGet],
    ["商品列表与按状态过滤", testListAndFilterByStatus],
    ["预留库存扣减并自动重判状态", testReserveDecrementsAndRecomputesStatus],
    ["预留恰好等于库存量应被拒绝", testReserveExactQuantityShouldBeRejected],
    ["库存不足返回 422", testReserveInsufficientStock],
    ["补货回补与非法数量校验", testRestockAndInvalidQuantity],
    ["不存在的 ID 返回 404", testNotFoundErrors],
    ["删除商品", testDeleteItem],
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
