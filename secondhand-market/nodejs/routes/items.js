/**
 * 商品路由处理器
 */

const { store } = require("../storage/store");


// ================================================================
// F1: POST /items — 发布商品
// ================================================================
function createItem(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


// ================================================================
// F2: GET /items — 查看商品列表
// ================================================================
function listItems(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


// ================================================================
// F3: GET /items/{id} — 获取商品详情
// ================================================================
function getItem(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


// ================================================================
// F4: PATCH /items/{id}/reserve — 预留商品
// ================================================================
function reserveItem(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


// ================================================================
// F5: PATCH /items/{id}/complete — 完成交易
// ================================================================
function completeItem(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


// ================================================================
// F6: DELETE /items/{id} — 下架商品
// ================================================================
function deleteItem(req, res) {
  // TODO: implement
  res.status(501).json({ error: "not implemented" });
}


module.exports = { createItem, listItems, getItem, reserveItem, completeItem, deleteItem };
