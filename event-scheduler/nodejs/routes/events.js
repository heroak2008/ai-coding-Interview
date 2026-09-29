/**
 * 事件路由处理器
 */

const express = require("express");
const router = express.Router();
const { store } = require("../storage/store");

// ============================================================
// F1: POST /events — 创建事件
// ============================================================
router.post("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /events — 查询事件列表（支持 ?status=xxx 过滤）
// ============================================================
router.get("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F3: GET /events/:id — 获取单个事件详情
// ============================================================
router.get("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: PATCH /events/:id — 更新事件
// ============================================================
router.patch("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: DELETE /events/:id — 删除事件
// ============================================================
router.delete("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: POST /events/tick — 推进时间，触发到期事件
// ============================================================
// 注意：POST /events/tick 与其他 POST 路由不冲突，但若候选人调整
// 路由顺序，需保证静态段 /tick 优先于动态段 /:id 被匹配。
router.post("/tick", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
