# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 总体统计摘要 — `python main.py summary access.log`
加载日志文件，输出总体统计：请求总数、唯一 IP 数、错误请求数（4xx+5xx）、总流量（字节）。

### F2: top — Top N 排行 — `python main.py top access.log --by ip --limit 5`
加载日志文件，按 IP（默认）或路径（`--by path`）统计请求次数，按次数降序输出 Top N（`--limit`，默认 10）。

### F3: errors — 错误请求列表 — `python main.py errors access.log`
加载日志文件，列出所有错误请求（status >= 400），逐行输出时间、IP、方法、路径、状态码；无错误时输出提示。

### F4: stats — 状态码分布统计 — `python main.py stats access.log`
加载日志文件，按状态码统计请求数和占比（百分比），按状态码升序输出。

### F5: summary --by-hour — 按小时分布统计 — `python main.py summary access.log --by-hour`
`--by-hour` 模式下，summary 额外输出按小时（0–23）分组的请求数分布。小时聚合逻辑需要你在命令层自行实现（存储层只提供解析后的 `timestamp`）。

### F6: stats --format json — 结构化输出 — `python main.py stats access.log --format json`
`--format json` 时，stats 以 JSON 格式输出统计结果，字段包含 file、total、counts（状态码 → 次数）；默认（text）保持原有逐行输出。

### F7: errors --status — 指定状态码过滤 — `python main.py errors access.log --status 404,500`
`--status` 接受逗号分隔的状态码列表，errors 只输出匹配的请求；不传时默认输出所有 4xx/5xx。非法状态码（非三位数字）输出错误并 exit(2)。过滤逻辑需在命令层自行实现。

### F8: top --exclude-status — 排行时排除指定状态码 — `python main.py top access.log --by path --exclude-status 200,301`
`--exclude-status` 接受逗号分隔的状态码列表，top 统计前先排除这些状态的请求；可与 `--by`、`--limit` 组合使用。非法状态码输出错误并 exit(2)。过滤逻辑需在命令层自行实现。

### F9: JSON Lines 格式支持 — `python main.py summary access.jsonl`
当日志文件为 JSON Lines 格式（每行一个 JSON 对象，字段：`ip`、`time`（ISO 8601，
如 `"2026-07-23T10:15:01+08:00"`）、`method`、`path`、`status`、`bytes`）时，
所有子命令（summary/top/errors/stats，含 F5-F8 各选项）应同样正常工作。
要求：
- 格式按**文件内容**自动探测（不允许依赖文件扩展名）
- 需要**扩展存储层** `LogParser`（建议新增 `parse_json_line()` 并在 `load()` 中分发），
  而不是在命令层另起一套解析
- JSON 行的 `time` 需解析为 `datetime`，与 `LogEntry.timestamp` 类型保持一致
- JSON 格式下的畸形行处理语义与 Combined 一致（跳过）；无任何有效条目仍抛 ValueError
- 不得破坏 Combined 格式的现有行为（回归是重点扣分项）

---

## 测试扩展

`tests/conftest.py` 提供了 `TempLogFile` 上下文管理器（创建包含指定日志行的临时文件）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
