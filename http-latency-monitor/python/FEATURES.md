# Python 基线功能契约

## 输入格式

输入为 UTF-8 JSONL，每个非空行是一条已经解析好的 HTTP 消息。未知字段可以忽略。

所有消息必须包含：

- `messageId`：非空字符串
- `requestId`：非空字符串，用于关联请求与响应
- `type`：`request` 或 `response`
- `timestampMs`：大于等于 0 的整数，单位毫秒

请求还必须包含非空字符串 `method`、`apiName`、`source`、`target`。响应还必须包含 `statusCode`，取值为 100 到 599 的整数。

JSON 无法解析、顶层不是对象、缺少字段或字段类型/范围错误时，该行计入 `invalid` 并跳过。空行直接忽略。

## 基线关联规则

基线只支持正常消息顺序：请求先出现，响应后出现，并且响应时间戳不早于请求时间戳。

- 每个 `requestId` 对应一条先进先出（FIFO）的待处理请求队列。
- 后续响应与相同 `requestId` 的队首请求匹配，成功后生成一条事务，`latencyMs = response.timestampMs - request.timestampMs`。
- HTTP 4xx/5xx 响应也属于完整事务并参与时延统计。
- 没有配对的有效请求或响应按消息条数计入 `unmatched`。
- 同一 `requestId` 可以依次形成多条事务；把一个 `requestId` 收敛为最多一条事务不属于基线能力。
- 若响应时间戳早于队首请求，该响应计入 `unmatched`，队首请求继续等待后续响应。
- 乱序响应、按 `messageId` 去重和超时判定不属于基线能力。

## 输出规则

- `completed`：成功关联的事务数量。
- `unmatched`：分析结束后未配对的有效消息数量。
- `invalid`：加载及直接分析阶段发现的无效记录数量。
- `minMs`、`maxMs`：所有完整事务的最小/最大时延。
- `avgMs`：平均时延，按十进制四舍五入保留两位；JSON 中允许省略无意义的尾随零。
- 没有完整事务时，三个时延值均为 `null`。
- `transactions` 按响应完成事务的输入顺序输出。

后续分级需求必须保持这套默认输入、输出与统计语义兼容。
