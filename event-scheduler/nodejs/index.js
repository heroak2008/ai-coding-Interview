/** Event Scheduler API — 应用入口 */

const express = require("express");
const eventsRouter = require("./routes/events");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());

// 健康检查端点 — 确认服务正常运行
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

// 事件路由
app.use("/events", eventsRouter);

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Event Scheduler API running on http://localhost:${PORT}`);
  });
}

module.exports = app;
