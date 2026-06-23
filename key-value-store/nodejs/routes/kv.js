/**
 * 键值路由处理器
 *
 * TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下路由。
 */

const express = require("express");
const router = express.Router();
const { store } = require("../storage/kvstore");

// ============================================================
// F1: POST /kv — 设置键值
// ============================================================
router.post("/", (req, res) => {
  // TODO: 从 req.body 取出 key、value、ttl_seconds
  // TODO: 校验 key 不为空
  // TODO: 调用 store.set(key, value, ttl_seconds)
  // TODO: 返回 201 + {key, value, ttl_seconds, created_at}
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F2: GET /kv/:key — 获取键值
// ============================================================
router.get("/:key", (req, res) => {
  // TODO: 调用 store.get(req.params.key)
  // TODO: 如果值为 null，返回 404 {"error": "key not found"}
  // TODO: 返回 200 + {key, value, ttl_seconds, created_at}
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F3: DELETE /kv/:key — 删除键
// ============================================================
router.delete("/:key", (req, res) => {
  // TODO: 调用 store.delete(req.params.key)
  // TODO: 如果 key 不存在，返回 404 {"error": "key not found"}
  // TODO: 删除成功返回 204 No Content
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F4: GET /kv — 列出所有键（支持 ?prefix=xxx）
// ============================================================
router.get("/", (req, res) => {
  // TODO: 从 req.query.prefix 读取过滤参数
  // TODO: 调用 store.keys(prefix)
  // TODO: 返回 200 + {"keys": [...], "count": N}
  res.status(501).json({ error: "not implemented" });
});

// ============================================================
// F5: DELETE /kv — 清空所有键
// ============================================================
router.delete("/", (req, res) => {
  // TODO: 调用 store.flush()
  // TODO: 返回 204 No Content
  res.status(501).json({ error: "not implemented" });
});

module.exports = router;
