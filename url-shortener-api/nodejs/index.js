/** URL Shortener API — 应用入口 */

const express = require("express");
const linksRouter = require("./routes/links");
const { store } = require("./storage/linkstore");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());

// 健康检查端点 — 确认服务正常运行
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

// 测试支持端点（预置，非候选人任务）：重置短码计数器起点。
// body {"seed": 1000} 注入起点，{"seed": null} 恢复 SHORTENER_SEED
// 环境变量/默认起点。供 HTTP 验收测试使短码序列可预期，请勿删除。
app.put("/__test__/seed", (req, res) => {
  const seed = req.body ? req.body.seed : undefined;
  if (seed !== null && seed !== undefined &&
      (!Number.isInteger(seed) || seed < 0)) {
    return res.status(400).json({ error: "seed must be a non-negative integer" });
  }
  res.json({ seed: store.reseed(seed === undefined ? null : seed) });
});

// 短链路由（重定向接口 /:code 挂载在根路径）
app.use("/", linksRouter);

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`URL Shortener API running on http://localhost:${PORT}`);
  });
}

module.exports = app;
