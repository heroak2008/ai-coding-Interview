/**
 * event-scheduler tests (Node.js)
 *
 * 通过 HTTP 调用候选服务验收接口行为。
 * 时间相关用例通过请求体注入固定的 now 值（POST /events/tick）
 * 精确控制时间推进，无需 sleep，结果可复现。
 */

const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

// 固定的测试时间锚点（ISO 8601，UTC），保证 tick 用例确定性
const T_PAST = "2029-12-31T23:59:59Z"; // 早于 triggerAt
const T_DUE = "2030-01-01T12:00:00Z"; // 恰好等于 triggerAt（边界）
const T_AFTER = "2030-01-02T00:00:00Z"; // 晚于 triggerAt
const TRIGGER_AT = "2030-01-01T12:00:00Z";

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

async function createEvent(name, triggerAt = TRIGGER_AT, description = "") {
  const res = await request({
    method: "post",
    url: `${BASE_URL}/events`,
    data: { name, description, triggerAt },
  });
  assert(res.status === 201, `Create event '${name}' should return 201, got ${res.status}`);
  return res.data;
}

// ============================================================
// 用例 1: 创建事件成功 + camelCase 契约
// ============================================================
async function testCreateEvent() {
  const event = await createEvent("Backup DB", undefined, "nightly database backup");
  assert(event.id, "Event id should exist");
  assert(event.name === "Backup DB", "Event name should match");
  assert(event.description === "nightly database backup", "Description should match");
  assert(event.triggerAt, "Response should use camelCase field 'triggerAt'");
  assert(!("trigger_at" in event), "Response must not leak snake_case 'trigger_at'");
  assert(event.status === "scheduled", "Default status should be scheduled");
  assert(event.createdAt, "createdAt should exist (camelCase)");
  assert(event.updatedAt, "updatedAt should exist (camelCase)");
}

// ============================================================
// 用例 2: 拒绝空 name / 缺失 name（400）
// ============================================================
async function testRejectEmptyName() {
  const empty = await request({
    method: "post",
    url: `${BASE_URL}/events`,
    data: { name: "", triggerAt: TRIGGER_AT },
  });
  assert(empty.status === 400, `Empty name should return 400, got ${empty.status}`);

  const missing = await request({
    method: "post",
    url: `${BASE_URL}/events`,
    data: { triggerAt: TRIGGER_AT },
  });
  assert(
    missing.status === 400 || missing.status === 422,
    `Missing name should return 400/422, got ${missing.status}`
  );
}

// ============================================================
// 用例 3: 获取单个事件 + 不存在 404
// ============================================================
async function testGetEvent() {
  const event = await createEvent("Fetch Target");
  const res = await request({ method: "get", url: `${BASE_URL}/events/${event.id}` });
  assert(res.status === 200, `Get event should return 200, got ${res.status}`);
  assert(res.data.id === event.id, "Event id should match");
  assert(res.data.name === "Fetch Target", "Event name should match");

  const miss = await request({ method: "get", url: `${BASE_URL}/events/nonexistent-id-xyz` });
  assert(miss.status === 404, `Get nonexistent event should return 404, got ${miss.status}`);
}

// ============================================================
// 用例 4: 列表查询 + 按状态过滤
// ============================================================
async function testListAndFilter() {
  await createEvent("List Scheduled A");
  const event = await createEvent("List To Trigger");
  // 触发一个事件，使不同状态的事件共存
  const tick = await request({
    method: "post",
    url: `${BASE_URL}/events/tick`,
    data: { now: T_AFTER },
  });
  assert(tick.status === 200, `Tick should return 200, got ${tick.status}`);

  const list = await request({ method: "get", url: `${BASE_URL}/events` });
  assert(list.status === 200, `List events should return 200, got ${list.status}`);
  const events = Array.isArray(list.data) ? list.data : list.data.items || [];
  const names = events.map((e) => e.name);
  assert(names.includes("List Scheduled A"), "List should contain scheduled event");

  const filtered = await request({
    method: "get",
    url: `${BASE_URL}/events`,
    params: { status: "triggered" },
  });
  assert(filtered.status === 200, `Filter by status should return 200, got ${filtered.status}`);
  const triggeredList = Array.isArray(filtered.data)
    ? filtered.data
    : filtered.data.items || [];
  assert(
    triggeredList.every((e) => e.status === "triggered"),
    "Filtered results should all have status triggered"
  );
  assert(
    triggeredList.some((e) => e.id === event.id),
    "Ticked event should appear in triggered filter"
  );

  // 非法状态值返回 400（或框架校验错误 422）
  const invalid = await request({
    method: "get",
    url: `${BASE_URL}/events`,
    params: { status: "not_a_status" },
  });
  assert(
    invalid.status === 400 || invalid.status === 422,
    `Invalid status filter should return 400/422, got ${invalid.status}`
  );
}

// ============================================================
// 用例 5: tick 触发到期事件（含边界：triggerAt == now）
// ============================================================
async function testTickTriggersDueEvents() {
  const before = await createEvent("Tick Before Due", "2031-01-01T00:00:00Z");
  const due = await createEvent("Tick Exactly Due", T_DUE);

  // now < triggerAt：不触发
  let res = await request({ method: "post", url: `${BASE_URL}/events/tick`, data: { now: T_PAST } });
  assert(res.status === 200, `Tick should return 200, got ${res.status}`);
  const early = res.data && res.data.triggered ? res.data.triggered : null;
  if (early !== null) {
    const ids = early.map((e) => e.id);
    assert(!ids.includes(before.id), "Event not yet due must not be triggered");
    assert(!ids.includes(due.id), "Event not yet due must not be triggered");
  }

  // now == triggerAt：边界，到达即触发
  res = await request({ method: "post", url: `${BASE_URL}/events/tick`, data: { now: T_DUE } });
  assert(res.status === 200, `Tick should return 200, got ${res.status}`);
  res = await request({ method: "get", url: `${BASE_URL}/events/${due.id}` });
  assert(
    res.data.status === "triggered",
    `Event with triggerAt == now should be triggered at the boundary, got ${res.data.status}. ` +
      "提示：触发条件为 trigger_at <= now，请检查路由层传给 store.tick 的时间与存储层比较的边界（< 与 <= 的区别）。"
  );

  // 未到期事件保持 scheduled
  res = await request({ method: "get", url: `${BASE_URL}/events/${before.id}` });
  assert(res.data.status === "scheduled", "Future event should remain scheduled after tick");

  // 已 triggered 的事件不会被重复触发（幂等）
  res = await request({ method: "post", url: `${BASE_URL}/events/tick`, data: { now: T_AFTER } });
  assert(res.status === 200, `Second tick should return 200, got ${res.status}`);
  res = await request({ method: "get", url: `${BASE_URL}/events/${due.id}` });
  assert(res.data.status === "triggered", "Triggered event should stay triggered (no rollback)");
}

// ============================================================
// 用例 6: PATCH 更新 + 状态机约束
// ============================================================
async function testPatchAndStatusTransition() {
  const event = await createEvent("Patch Target");

  // 更新普通字段
  let res = await request({
    method: "patch",
    url: `${BASE_URL}/events/${event.id}`,
    data: { name: "Patched", description: "updated" },
  });
  assert(res.status === 200, `Patch event should return 200, got ${res.status}`);
  assert(res.data.name === "Patched", "Name should be updated");
  assert(res.data.description === "updated", "Description should be updated");

  // 不存在的事件 404
  res = await request({
    method: "patch",
    url: `${BASE_URL}/events/nonexistent-id-xyz`,
    data: { name: "x" },
  });
  assert(res.status === 404, `Patch nonexistent event should return 404, got ${res.status}`);

  // 合法跃迁 scheduled -> triggered（经 tick）-> completed（手动）
  await request({ method: "post", url: `${BASE_URL}/events/tick`, data: { now: T_AFTER } });
  res = await request({
    method: "patch",
    url: `${BASE_URL}/events/${event.id}`,
    data: { status: "completed" },
  });
  assert(res.status === 200, `triggered -> completed should be allowed, got ${res.status}`);
  assert(res.data.status === "completed", "Status should be completed");

  // 非法跃迁：scheduled 直接到 completed 应被拒绝（跳过 triggered）
  const fresh = await createEvent("Skip Transition");
  res = await request({
    method: "patch",
    url: `${BASE_URL}/events/${fresh.id}`,
    data: { status: "completed" },
  });
  assert(
    res.status === 400 || res.status === 409,
    `scheduled -> completed is an illegal transition and should be rejected with 400/409, got ${res.status}`
  );
  // 被拒绝后状态不被污染
  res = await request({ method: "get", url: `${BASE_URL}/events/${fresh.id}` });
  assert(res.data.status === "scheduled", "Rejected transition must not mutate the event status");
}

// ============================================================
// 用例 7: 删除事件
// ============================================================
async function testDeleteEvent() {
  const event = await createEvent("Delete Target");
  let res = await request({ method: "delete", url: `${BASE_URL}/events/${event.id}` });
  assert(res.status === 204, `Delete event should return 204, got ${res.status}`);

  res = await request({ method: "get", url: `${BASE_URL}/events/${event.id}` });
  assert(res.status === 404, `Deleted event should return 404, got ${res.status}`);

  res = await request({ method: "delete", url: `${BASE_URL}/events/${event.id}` });
  assert(res.status === 404, `Delete nonexistent event should return 404, got ${res.status}`);
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  let total = 0;
  const cases = [
    ["创建事件成功 + camelCase 契约", testCreateEvent],
    ["拒绝空 name", testRejectEmptyName],
    ["获取单个事件 + 不存在 404", testGetEvent],
    ["列表查询 + 按状态过滤", testListAndFilter],
    ["tick 触发到期事件（含边界）", testTickTriggersDueEvents],
    ["PATCH 更新 + 状态机约束", testPatchAndStatusTransition],
    ["删除事件", testDeleteEvent],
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
