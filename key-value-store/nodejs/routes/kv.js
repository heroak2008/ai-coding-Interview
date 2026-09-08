/**
 * 键值路由处理器
 */

const express = require("express");
const router = express.Router();
const { store } = require("../storage/kvstore");

// ============================================================
// F1: POST /kv — 设置键值
// ============================================================
router.post("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /kv/:key — 获取键值
// ============================================================
router.get("/:key", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F3: DELETE /kv/:key — 删除键
// ============================================================
router.delete("/:key", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: GET /kv — 列出所有键（支持 ?prefix=xxx）
// ============================================================
router.get("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: DELETE /kv — 清空所有键
// ============================================================
router.delete("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: PATCH /kv/:key — 更新值或 TTL（部分更新）
// ============================================================
router.patch("/:key", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F7: POST /kv/batch — 批量设置
// ============================================================
router.post("/batch", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F8: GET /kv/:key/meta — 键元数据
// ============================================================
router.get("/:key/meta", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
