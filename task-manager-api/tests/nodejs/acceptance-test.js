/**
 * task-manager-api tests (Node.js)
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

// 期望任意状态码的请求：返回 response 而不是抛异常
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

async function createTask(title, description = "") {
  const res = await request({
    method: "post",
    url: `${BASE_URL}/tasks`,
    data: { title, description },
  });
  assert(res.status === 201, `Create task '${title}' should return 201, got ${res.status}`);
  return res.data;
}

// ============================================================
// 用例 1: 创建任务成功
// ============================================================
async function testCreateTask() {
  const task = await createTask("Task A", "Description A");
  assert(task.id, "Task id should exist");
  assert(task.title === "Task A", "Task title should be Task A");
  assert(task.description === "Description A", "Description should match");
  assert(task.status === "todo", "Default status should be todo");
  assert(task.createdAt, "createdAt should exist");
  assert(task.updatedAt, "updatedAt should exist");
}

// ============================================================
// 用例 2: 拒绝空 title（400 + error）
// ============================================================
async function testRejectEmptyTitle() {
  // 空 title 返回 400 + error
  const res = await request({
    method: "post",
    url: `${BASE_URL}/tasks`,
    data: { title: "", description: "Description A" },
  });
  assert(res.status === 400, `Empty title should return 400, got ${res.status}`);
  assert(res.data.error, "Error response should contain 'error'");

  // title 缺失同样返回 400
  const missRes = await request({
    method: "post",
    url: `${BASE_URL}/tasks`,
    data: { description: "no title" },
  });
  assert(missRes.status === 400, `Missing title should return 400, got ${missRes.status}`);
  assert(missRes.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 3: 更新任务内容（PATCH /tasks/:id）
// ============================================================
async function testUpdateTaskContent() {
  const task = await createTask("Before Update", "old description");

  const res = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}`,
    data: { title: "After Update", description: "new description" },
  });
  assert(res.status === 200, `Update content should return 200, got ${res.status}`);
  assert(res.data.id === task.id, "Updated task id should match");
  assert(res.data.title === "After Update", "Title should be updated");
  assert(res.data.description === "new description", "Description should be updated");

  // title 传空字符串返回 400 + error
  const emptyRes = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}`,
    data: { title: "" },
  });
  assert(emptyRes.status === 400, `Empty title on update should return 400, got ${emptyRes.status}`);
  assert(emptyRes.data.error, "Error response should contain 'error'");

  // 不存在的任务返回 404 + error
  const missRes = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/nonexistent-id-xyz`,
    data: { title: "x" },
  });
  assert(missRes.status === 404, `Update nonexistent task should return 404, got ${missRes.status}`);
  assert(missRes.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 4: 更新任务状态成功（合法跃迁）
// ============================================================
async function testUpdateStatus() {
  const task = await createTask("Status Task");

  const res = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}/status`,
    data: { status: "in_progress" },
  });
  assert(res.status === 200, `Update status should return 200, got ${res.status}`);
  assert(res.data.status === "in_progress", "Status should be in_progress");
  assert(res.data.updatedAt, "updatedAt should exist");

  // 非法枚举值返回 400 + error
  const badRes = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}/status`,
    data: { status: "not_a_status" },
  });
  assert(badRes.status === 400, `Invalid status value should return 400, got ${badRes.status}`);
  assert(badRes.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 5: 状态机约束 — done 为终态，非法跃迁应拒绝（存储层 BUG 暴露用例）
// ============================================================
async function testStatusTransitionGuard() {
  const task = await createTask("Transition Task");

  // todo -> done 为合法跃迁
  const doneRes = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}/status`,
    data: { status: "done" },
  });
  assert(doneRes.status === 200, `todo -> done should be allowed, got ${doneRes.status}`);
  assert(doneRes.data.status === "done", "Status should be done");

  // done -> in_progress 为非法跃迁，应返回 409（done 为终态）
  const res = await request({
    method: "patch",
    url: `${BASE_URL}/tasks/${task.id}/status`,
    data: { status: "in_progress" },
  });
  assert(
    res.status === 409,
    `done 为终态，done -> in_progress 应拒绝并返回 409，实际返回 ${res.status}。` +
      "提示：状态机约束（VALID_TRANSITIONS）在存储层 updateStatus 中，" +
      "请阅读存储层源码检查跃迁校验的执行时序，" +
      "确认校验失败时任务状态是否已被写入。" +
      "预置代码标注『已实现』不代表没有缺陷。"
  );
  assert(res.data.error, "409 response should contain 'error'");

  // 非法跃迁被拒绝后，任务状态必须保持 done（未被污染）
  const getRes = await request({ method: "get", url: `${BASE_URL}/tasks/${task.id}` });
  assert(getRes.status === 200, `Get task should return 200, got ${getRes.status}`);
  assert(
    getRes.data.status === "done",
    "非法跃迁被拒绝后任务状态应保持 done。" +
      "提示：与 409 同根因，检查存储层 updateStatus 的校验时序。"
  );
}

// ============================================================
// 用例 6: 关键词搜索（大小写不敏感，title + description）
// ============================================================
async function testKeywordSearch() {
  await createTask("Interview Prep", "review STAR method");
  await createTask("Deploy Service", "deploy the Interview pipeline to prod");
  await createTask("Grocery Shopping", "buy milk");

  const res = await request({
    method: "get",
    url: `${BASE_URL}/tasks`,
    params: { keyword: "interview" },
  });
  assert(res.status === 200, `Keyword search should return 200, got ${res.status}`);
  const tasks = Array.isArray(res.data) ? res.data : res.data.items || [];
  const titles = tasks.map((t) => t.title);
  assert(titles.includes("Interview Prep"), "keyword 应命中 title（大小写不敏感）");
  assert(titles.includes("Deploy Service"), "keyword 应同时命中 description（大小写不敏感）");
  assert(!titles.includes("Grocery Shopping"), "不匹配的任务不应出现在结果中");

  // 与 status 过滤组合
  const comboRes = await request({
    method: "get",
    url: `${BASE_URL}/tasks`,
    params: { keyword: "interview", status: "done" },
  });
  assert(comboRes.status === 200, `Keyword + status filter should return 200, got ${comboRes.status}`);
  const comboTasks = Array.isArray(comboRes.data) ? comboRes.data : comboRes.data.items || [];
  for (const t of comboTasks) {
    if (t.title === "Interview Prep" || t.title === "Deploy Service") {
      assert(t.status === "done", "组合过滤结果的状态应为 done");
    }
  }
}

// ============================================================
// 用例 7: 删除任务成功
// ============================================================
async function testDeleteTask() {
  const task = await createTask("Delete Task");

  const delRes = await request({ method: "delete", url: `${BASE_URL}/tasks/${task.id}` });
  assert(delRes.status === 204, `Delete should return 204, got ${delRes.status}`);

  const getRes = await request({ method: "get", url: `${BASE_URL}/tasks/${task.id}` });
  assert(getRes.status === 404, `Deleted task should return 404, got ${getRes.status}`);
  assert(getRes.data.error, "Error response should contain 'error'");
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  let total = 0;
  const cases = [
    ["创建任务成功", testCreateTask],
    ["拒绝空 title", testRejectEmptyTitle],
    ["更新任务内容", testUpdateTaskContent],
    ["更新任务状态成功", testUpdateStatus],
    ["状态机约束：done 终态非法跃迁应 409", testStatusTransitionGuard],
    ["关键词搜索", testKeywordSearch],
    ["删除任务成功", testDeleteTask],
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
