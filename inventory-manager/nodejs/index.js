/** Inventory Manager API — 应用入口 */

const express = require("express");
const itemsRouter = require("./routes/items");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());

// 健康检查端点 — 确认服务正常运行
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

// 商品路由
app.use("/items", itemsRouter);

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Inventory Manager API running on http://localhost:${PORT}`);
  });
}

module.exports = app;
