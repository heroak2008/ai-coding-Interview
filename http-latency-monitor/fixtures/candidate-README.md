# 候选人数据说明

- `baseline.jsonl`：用于运行原始基线和回归检查；共 30 条消息，覆盖 12 个完整事务、多组 API/目标、2xx–5xx 状态、未匹配消息和非法记录。
- `grouped-statistics.jsonl`：L1 分组统计样例。
- `slow-response.jsonl`：L2 分位数与慢请求样例。
- `disorder-timeout.jsonl`：L3 乱序、去重和超时样例。

这些数据都是固定场景生成的脱敏 HTTP 消息元数据，不是真实线上流量或原始 pcap。它们用于公开验证，但不是完整验收集。运行顺序统一见候选包根目录的 `题目说明.md`。
