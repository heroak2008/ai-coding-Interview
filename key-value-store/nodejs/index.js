/** Key-Value Store API — 应用入口 */

const express = require("express");
const kvRouter = require("./routes/kv");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());

// 健康检查端点 — 确认服务正常运行
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

// 键值路由
app.use("/kv", kvRouter);

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Key-Value Store API running on http://localhost:${PORT}`);
  });
}

module.exports = app;
