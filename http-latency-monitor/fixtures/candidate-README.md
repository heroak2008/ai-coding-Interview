# 候选人数据说明

候选人应只在独立候选包中开发，并把该目录单独作为 Agent 工作区。题库母版中的评分器、打包工具和面试官资料不属于候选包。

- `baseline.jsonl`：用于运行原始基线和回归检查；共 30 条消息，覆盖 12 个完整事务、多组 API/目标、2xx–5xx 状态、未匹配消息和非法记录。
- `grouped-statistics.jsonl`：L1 分组统计样例。
- `slow-response.jsonl`：L2 分位数与慢请求样例。
- `disorder-timeout.jsonl`：L3 乱序、去重和超时样例。

这些数据都是固定场景生成的脱敏 HTTP 消息元数据，不是真实线上流量或原始 pcap。它们只用于理解和手工检查，不是完整验收集。

在候选包根目录运行：

```powershell
.\scripts\check-baseline.ps1
.\scripts\run-change.ps1
.\scripts\run-change.ps1 -Level L2
.\scripts\run-change.ps1 -Level L3
```

必须从 L1 开始。L2 检查会先回跑 L1，L3 检查会先回跑 L1 和 L2；前一关未完整通过时不要继续下一关。
