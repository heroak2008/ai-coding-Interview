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

// 测试支持端点 — 注入/清除 KV_CLOCK 确定性时钟
// 供验收测试在运行时推进存储层时钟（TTL 测试无需 sleep）。
// 属于预置测试基础设施，请勿删除。
app.put("/__test__/clock", (req, res) => {
  const time = req.body ? req.body.time : undefined;
  if (time === null || time === undefined) {
    delete process.env.KV_CLOCK;
  } else if (typeof time !== "number" || !Number.isFinite(time)) {
    return res
      .status(400)
      .json({ error: "time must be a finite number (unix seconds) or null" });
  } else {
    process.env.KV_CLOCK = String(time);
  }
  res.json({ kv_clock: process.env.KV_CLOCK ?? null });
});

// 键值路由
app.use("/kv", kvRouter);

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Key-Value Store API running on http://localhost:${PORT}`);
  });
}

module.exports = app;
