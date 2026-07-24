const { execSync } = require("child_process");
const path = require("path");

const BASE_URL = process.env.BASE_URL || "http://localhost:8000";

let passed = 0, total = 0;

async function fetchJSON(url, options = {}) {
  const res = await fetch(url, { ...options, headers: { "Content-Type": "application/json", ...options.headers } });
  return { status: res.status, data: await res.json().catch(() => null) };
}

async function testCreateItem() {
  const { status } = await fetchJSON(`${BASE_URL}/items`, { method: "POST", body: JSON.stringify({ title: "二手书", price: 15.0 }) });
  if (status !== 201) throw new Error(`create 应返回 201，实际 ${status}`);
  console.log("PASS: 用例 1 — 发布商品");
  return true;
}

async function testListItems() {
  const { status } = await fetchJSON(`${BASE_URL}/items`);
  if (status !== 200) throw new Error(`list 应返回 200，实际 ${status}`);
  console.log("PASS: 用例 2 — 查看商品列表");
  return true;
}

async function testReserveItem() {
  const { status, data } = await fetchJSON(`${BASE_URL}/items`, { method: "POST", body: JSON.stringify({ title: "闲置台灯", price: 30.0 }) });
  if (status !== 201) throw new Error(`create 应返回 201，实际 ${status}`);
  const r2 = await fetchJSON(`${BASE_URL}/items/${data.id}/reserve`, { method: "PATCH", body: JSON.stringify({ reserved_by: "张三" }) });
  if (r2.status !== 200) throw new Error(`reserve 应返回 200，实际 ${r2.status}`);
  console.log("PASS: 用例 3 — 预留商品");
  return true;
}

async function testItemNotFound() {
  const { status } = await fetchJSON(`${BASE_URL}/items/nonexistent-id`);
  if (status !== 404) throw new Error(`应返回 404，实际 ${status}`);
  console.log("PASS: 用例 4 — 不存在的商品返回 404");
  return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log("Running acceptance tests for secondhand-market (Node.js)\n");
  for (const { name, fn } of [
    { name: "create item", fn: testCreateItem },
    { name: "list items", fn: testListItems },
    { name: "reserve item", fn: testReserveItem },
    { name: "item not found", fn: testItemNotFound },
  ]) {
    total++;
    try { if (await fn()) passed++; } catch (e) { console.log(`FAIL: ${name} — ${e.message}`); }
  }
  console.log(`\n通过: ${passed}/${total}`);
  if (passed < total) process.exit(1);
}

run();
