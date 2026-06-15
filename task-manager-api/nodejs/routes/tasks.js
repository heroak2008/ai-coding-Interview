/**
 * 任务路由处理器
 *
 * TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下路由。
 */

const express = require("express");
const router = express.Router();
const { store, VALID_STATUSES } = require("../storage/store");

// ============================================================
// F1: POST /tasks — 创建任务
// ============================================================
router.post("/", (req, res) => {
  // TODO: 从 req.body 取出 title 和 description
  // TODO: 检查 title 不为空
  // TODO: 调用 store.createTask()
  // TODO: 返回 201 + task JSON
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /tasks — 查询任务列表
// F3: GET /tasks?status=xxx — 按状态过滤
// ============================================================
router.get("/", (req, res) => {
  // TODO: 从 req.query.status 读取过滤参数
  // TODO: 如果提供了 status，校验是否为合法值；非法返回 400
  // TODO: 调用 store.listTasks()
  // TODO: 返回 200 + 任务数组
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: GET /tasks/{id} — 获取单个任务
// ============================================================
router.get("/:id", (req, res) => {
  // TODO: 调用 store.getTask(req.params.id)
  // TODO: 不存在返回 404
  // TODO: 存在返回 200 + task JSON
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: PATCH /tasks/{id}/status — 更新任务状态
// ============================================================
router.patch("/:id/status", (req, res) => {
  // TODO: 从 req.body 读取 status
  // TODO: 校验 status 是否为合法值，非法返回 400
  // TODO: 调用 store.updateStatus()
  // TODO: 不存在返回 404
  // TODO: 成功返回 200 + 更新后的 task JSON
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: DELETE /tasks/{id} — 删除任务
// ============================================================
router.delete("/:id", (req, res) => {
  // TODO: 调用 store.deleteTask(req.params.id)
  // TODO: 不存在返回 404
  // TODO: 成功返回 204 No Content
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
