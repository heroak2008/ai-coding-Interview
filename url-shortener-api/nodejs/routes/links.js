/**
 * 短链路由处理器
 */

const express = require("express");
const router = express.Router();
const { store } = require("../storage/linkstore");
const { isValidUrl, isValidCustomCode, createLinkItem } = require("../models/link");

// ============================================================
// F1: POST /shorten — 创建短链
// ============================================================
router.post("/shorten", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /links — 列出所有短链
// ============================================================
router.get("/links", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F3: GET /links/:code — 获取短链详情（含点击数）
// ============================================================
router.get("/links/:code", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: PATCH /links/:code — 更新原始 URL 或 TTL（部分更新）
// ============================================================
router.patch("/links/:code", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: DELETE /links/:code — 删除短链
// ============================================================
router.delete("/links/:code", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F7: GET /stats/:code — 短链点击统计
// ============================================================
router.get("/stats/:code", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F8: GET /urls — 按域名过滤短链列表
// ============================================================
router.get("/urls", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F6: GET /:code — 302 重定向到原始 URL（注意：必须注册在最后，
//     避免抢占 /links、/stats、/urls 等固定路径）
// ============================================================
router.get("/:code", (req, res) => {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
