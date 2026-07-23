/**
 * 任务路由处理器
 */

const express = require("express");
const router = express.Router();
const { store, VALID_STATUSES } = require("../storage/store");

// ============================================================
// F1: POST /tasks — 创建任务
// ============================================================
router.post("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /tasks — 查询任务列表
// F3: GET /tasks?status=xxx — 按状态过滤
// ============================================================
router.get("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: GET /tasks/{id} — 获取单个任务
// ============================================================
router.get("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: PATCH /tasks/{id}/status — 更新任务状态
// ============================================================
router.patch("/:id/status", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: PATCH /tasks/:id — 更新任务内容（title/description）
// ============================================================
router.patch("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: DELETE /tasks/{id} — 删除任务
// ============================================================
router.delete("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
