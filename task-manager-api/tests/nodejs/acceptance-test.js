const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function expectError(fn, expectedStatus) {
  try {
    await fn();
    throw new Error(`Expected status ${expectedStatus}, but request succeeded`);
  } catch (err) {
    if (err.response) {
      assert(
        err.response.status === expectedStatus,
        `Expected status ${expectedStatus}, got ${err.response.status}`
      );
      assert(err.response.data, "Error response should have body");
      return;
    }
    throw err;
  }
}

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);

  // ============================================================
  // 用例 1: 创建任务成功
  // ============================================================
  const createRes = await axios.post(`${BASE_URL}/tasks`, {
    title: "Task A",
    description: "Description A",
  });

  assert(createRes.status === 201, "Create task should return 201");
  const task = createRes.data;

  assert(task.id, "Task id should exist");
  assert(task.title === "Task A", "Task title should be Task A");
  assert(task.description === "Description A", "Description should match");
  assert(task.status === "todo", "Default status should be todo");
  assert(task.createdAt, "createdAt should exist");
  assert(task.updatedAt, "updatedAt should exist");

  console.log("PASS: 用例 1 — 创建任务成功");

  // ============================================================
  // 用例 2: 创建任务失败 — title 为空
  // ============================================================
  await expectError(
    () =>
      axios.post(`${BASE_URL}/tasks`, {
        title: "",
        description: "Description A",
      }),
    400
  );

  console.log("PASS: 用例 2 — 拒绝空 title");

  // ============================================================
  // 用例 3: 更新任务状态成功
  // ============================================================
  const updateRes = await axios.patch(`${BASE_URL}/tasks/${task.id}/status`, {
    status: "done",
  });

  assert(updateRes.status === 200, "Update status should return 200");
  assert(updateRes.data.id === task.id, "Updated task id should match");
  assert(updateRes.data.status === "done", "Status should be done");
  assert(updateRes.data.updatedAt, "updatedAt should exist");

  console.log("PASS: 用例 3 — 更新任务状态成功");

  // ============================================================
  // 用例 4: 删除任务成功
  // ============================================================
  const deleteRes = await axios.delete(`${BASE_URL}/tasks/${task.id}`);

  assert(deleteRes.status === 204, "Delete should return 204");

  console.log("PASS: 用例 4 — 删除任务成功");

  // ============================================================
  // TODO: 候选人请在此扩展更多测试用例
  //
  // 建议补充：
  // - 查询任务列表 (GET /tasks)
  // - 按状态过滤 (GET /tasks?status=done)
  // - 非法状态过滤返回 400 (GET /tasks?status=invalid)
  // - 更新非法状态返回 400
  // - 更新不存在的任务返回 404
  // - 删除不存在的任务返回 404
  // - 删除后查询不到该任务
  // ============================================================

  console.log("\n基础tests全部通过。");
  console.log("注意：以上仅为基础用例，请继续补充扩展测试。");
}

run().catch((err) => {
  console.error("\ntests失败。");
  console.error(err.message);

  if (err.response) {
    console.error("Status:", err.response.status);
    console.error("Body:", JSON.stringify(err.response.data));
  }

  process.exit(1);
});
