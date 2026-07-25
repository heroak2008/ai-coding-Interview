# L3 需求变更单：健壮关联、去重与超时

> 第三关，仅在 L1、L2 都完整通过后开始。以当前累计代码为起点，并保持基线、L1 和 L2 行为继续通过。

## 背景

真实采集链路可能由多个探针异步汇聚，因此响应记录可能先写入文件；采集重试可能产生重复消息；长期没有响应的请求也不能永远保留。需要增强关联状态机，同时保持原有有序数据兼容。

## CLI 变更

为 `analyze` 增加一对参数：

```bash
python main.py analyze --input traffic.jsonl --timeout-ms 5000 --now-ms 10000
```

候选包中运行 `.\scripts\run-change.ps1 -Level L3`；脚本会依次回跑 L1、L2，再检查本级乱序样例和确定性时间参数。

- `--timeout-ms`：大于等于 0 的整数。
- `--now-ms`：大于等于 0 的整数，表示本次分析使用的确定性“当前时间”。
- 两个参数必须同时出现；缺少任意一个或值非法时非零退出。
- 禁止在实现或测试中真实 `sleep`；所有时间判断都使用消息时间戳和注入的 `now-ms`。
- 两个参数都省略时，仍执行原基线行为并保持输出兼容。

## 关联规则

启用本变更后使用以下规则：

1. **消息去重**：先做字段校验，再以 `messageId` 去重。非法记录始终计入 `invalid`，不占用 `messageId`；第一条合法记录生效，相同 ID 的后续合法记录忽略，不计 `invalid` 或 `unmatched`，并增加 `ignoredDuplicates`。
2. **允许乱序**：请求或响应都可先到。先完成整份文件的去重和分组，再按 `requestId` 关联，不能依赖文件中的先后顺序。
3. **时间合法**：响应时间早于请求时间不能完成事务。当该 `requestId` 没有窗口内响应时，这类响应每条计入 `unmatched`，不计 `invalid`。
4. **完成窗口**：`0 <= responseTimestampMs - requestTimestampMs <= timeoutMs` 时可完成，等于超时边界仍算完成。
5. **超时**：没有窗口内响应，且 `nowMs >= requestTimestampMs + timeoutMs` 时生成一条超时结果。
6. **迟到响应**：仅当该 `requestId` 没有窗口内响应时，每条超过截止点的响应增加一次 `lateResponses`，不计 `unmatched`。请求到期后仍只生成一条超时结果。
7. **未到期请求**：没有窗口内响应，且尚未到截止点时，每条请求计入 `unmatched`。
8. **孤立响应**：文件中始终没有对应请求的每条非重复合法响应计入 `unmatched`。
9. **唯一结果**：同一 `requestId` 在 `transactions` 和 `timeouts` 中合计最多出现一次；迟到响应不得让已超时请求再生成事务。

本卡片的测试数据保证：去除相同 `messageId` 的重复记录后，每个 `requestId` 至多有一条请求和一条响应。不需要设计多请求或多响应的选择策略。

## 输出变更

启用超时模式时，在原有 `summary` 中增加：

```json
{
  "timedOut": 1,
  "ignoredDuplicates": 2,
  "lateResponses": 1
}
```

- `completed` 和 `summary.latency` 只统计窗口内完成的事务，超时不参与时延 min/max/avg。
- `unmatched` 使用上面的增强规则。
- 原 `transactions` 字段和事务结构不变；增强模式下事务按 `requestTimestampMs` 升序、再按 `requestId` 升序，保证乱序输入仍有稳定输出。

同时增加顶层 `timeouts`，按 `requestTimestampMs` 升序、再按 `requestId` 升序：

```json
{
  "timeouts": [
    {
      "requestId": "req-002",
      "apiName": "create-session",
      "target": "smf",
      "requestTimestampMs": 2000,
      "deadlineMs": 7000
    }
  ]
}
```

没有超时时输出空数组。整数 `timeoutMs = 0` 时，请求时间就是截止时间；同时间戳响应仍可完成。

## 示例

输入顺序可以是：

```jsonl
{"messageId":"resp-1","requestId":"req-1","type":"response","timestampMs":1120,"statusCode":200}
{"messageId":"resp-1","requestId":"req-1","type":"response","timestampMs":1120,"statusCode":200}
{"messageId":"request-1","requestId":"req-1","type":"request","timestampMs":1000,"method":"GET","apiName":"query-session","source":"client","target":"smf"}
```

使用 `--timeout-ms 5000 --now-ms 10000` 时结果为 1 个 120ms 完成事务、1 条忽略的重复消息、0 条未匹配消息。

## 验收清单

- [ ] 响应先到仍可正确关联
- [ ] `messageId` 重复只处理第一条有效记录
- [ ] 窗口内和恰好在边界的响应完成事务
- [ ] 迟到响应不会在超时后生成第二个事务
- [ ] 已到期请求生成结构正确且顺序稳定的 `timeouts`
- [ ] 未到期请求和孤立响应的 `unmatched` 正确
- [ ] 同一 `requestId` 最多一个最终结果
- [ ] 使用注入时钟，测试无真实等待
- [ ] 不带新参数时所有基线测试通过
- [ ] 为新增逻辑补充测试

## 难度与时间

- 难度：L3 / 挑战
- 闯关目标：L2 提前完成后利用剩余时间挑战；标准 30 分钟内不要求普遍完成
- 定位：高潜筛选项；完整通过是很强的正向信号
- 重点观察：状态与时间语义建模、幂等性、边界条件、可测试性和回归控制
