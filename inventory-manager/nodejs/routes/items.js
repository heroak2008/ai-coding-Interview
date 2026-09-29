/**
 * 商品路由处理器
 */

const express = require("express");
const router = express.Router();
const { store } = require("../storage/itemstore");

// ============================================================
// F1: POST /items — 创建商品
// ============================================================
router.post("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /items — 查询商品列表
// F3: GET /items?status=xxx — 按状态过滤
// ============================================================
router.get("/", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: GET /items/:id — 获取商品详情
// ============================================================
router.get("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: POST /items/:id/reserve — 预留库存
// ============================================================
router.post("/:id/reserve", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: PATCH /items/:id/restock — 补货
// ============================================================
router.patch("/:id/restock", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F7: DELETE /items/:id — 删除商品
// ============================================================
router.delete("/:id", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
