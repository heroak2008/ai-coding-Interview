# L2 需求变更单：分位数与慢请求

> 第二关，仅在 L1 完整通过且仍有时间时开始。以已完成 L1 的代码为起点，并保持基线和 L1 行为继续通过。

## 背景

平均时延会掩盖少量长尾请求。使用者需要 p50/p95/p99，并希望按阈值看到最慢事务。

## CLI 变更

为 `analyze` 增加两个可以独立使用的可选参数：

```bash
python main.py analyze --input traffic.jsonl --percentiles
python main.py analyze --input traffic.jsonl --slow-threshold-ms 100
python main.py analyze --input traffic.jsonl --percentiles --slow-threshold-ms 100
```

候选包中运行 `.\scripts\run-change.ps1 -Level L2`；脚本会先回跑 L1，再检查本级样例。

- `--percentiles`：布尔开关，在 `summary.latency` 中增加三个分位数字段。
- `--slow-threshold-ms N`：`N` 必须是大于等于 0 的整数；非法值非零退出。
- 两个参数都省略时，输出和基线保持兼容，不出现新增字段。

## 分位数规则

只使用 `completed` 事务的 `latencyMs`，采用 **nearest-rank（最近秩）**，不做插值：

1. 将 N 个时延按升序排列为 `values`。
2. 对分位数 `p`，使用零基下标 `ceil(p * N) - 1`。
3. p50、p95、p99 分别使用 `p = 0.50、0.95、0.99`。

例如 7 个值 `[10,20,30,40,50,100,100]`：p50=40、p95=100、p99=100。

如果没有完成事务，三个分位数都是 `null`。只有 1 个事务时，三个值都等于该事务时延。

开启后，原 `summary.latency` 增加字段：

```json
{
  "minMs": 10,
  "maxMs": 100,
  "avgMs": 50.0,
  "p50Ms": 40,
  "p95Ms": 100,
  "p99Ms": 100
}
```

## 慢请求规则

- `latencyMs >= N` 的事务算慢请求，等于阈值时也算。
- `count` 是所有达到阈值的事务数，不受 Top 5 限制。
- `items` 最多返回 5 项：先按 `latencyMs` 降序；相同时按 `requestId` 字符串升序。
- 每项只输出 `requestId` 和 `latencyMs`。

```json
{
  "slowRequests": {
    "thresholdMs": 100,
    "count": 2,
    "items": [
      {"requestId": "req-006", "latencyMs": 300},
      {"requestId": "req-002", "latencyMs": 100}
    ]
  }
}
```

没有达到阈值的事务时，`count` 为 0，`items` 为空数组。

## 验收清单

- [ ] p50/p95/p99 严格使用最近秩公式
- [ ] 正确处理 N=0、N=1 和小样本
- [ ] 阈值比较包含等号
- [ ] 慢请求总数不受 Top 5 截断影响
- [ ] Top 5 排序及相同时延的次级排序稳定
- [ ] 两个新选项可单独或一起使用
- [ ] 非法阈值非零退出
- [ ] 不带新参数时所有基线测试通过
- [ ] 为新增逻辑补充测试

## 难度与时间

- 难度：L2 / 进阶
- 闯关目标：优秀候选人争取在面试第 25 分钟前完整通过
- 定位：可选拔高；未完成不影响已经通过的 L1
- 重点观察：把精确算法规格转成代码、边界意识、确定性输出与测试设计
