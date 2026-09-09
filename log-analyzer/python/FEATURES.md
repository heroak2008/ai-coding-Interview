# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 总体统计摘要 — `python main.py summary access.log`
加载日志文件，输出总体统计：请求总数、唯一 IP 数、错误请求数（4xx+5xx）、总流量（字节）；
各状态码按 2xx/3xx/4xx/5xx 分组给出请求数与占比。

### F2: top — Top N 排行 — `python main.py top access.log --by ip --limit 5`
加载日志文件，按 IP（默认）或路径（`--by path`）统计请求次数，按次数降序输出 Top N（`--limit`，默认 10）。

### F3: errors — 错误请求列表 — `python main.py errors access.log`
加载日志文件，列出所有错误请求（status >= 400），逐行输出时间、IP、方法、路径、状态码；无错误时输出提示。

### F4: stats — 状态码分布统计 — `python main.py stats access.log`
加载日志文件，按状态码统计请求数和占比（百分比），按状态码升序输出。

### F5: summary --by-hour — 按小时分布统计 — `python main.py summary access.log --by-hour`
`--by-hour` 模式下，summary 额外输出按小时（0–23）分组的请求数分布：每小时一行，格式固定为 `hour=HH count=N`（`HH` 为两位零填充小时，如 `hour=09 count=1`；仅输出有请求的小时，按小时升序）。分桶必须调用存储层 `LogParser.hour_bucket(timestamp)`（见下方"存储层 API 提示"），不得在命令层另写小时取整逻辑。

### F6: stats --format json — 结构化输出 — `python main.py stats access.log --format json`
`--format json` 时，stats 以 JSON 格式输出统计结果，字段包含 file、total、counts（状态码 → 次数）；默认（text）保持原有逐行输出。

### F7: errors --status — 指定状态码过滤 — `python main.py errors access.log --status 404,500`
`--status` 接受逗号分隔的状态码列表，errors 只输出匹配的请求；不传时默认输出所有 4xx/5xx。非法状态码（非三位数字）输出错误并 exit(2)。过滤逻辑需在命令层自行实现。

### F8: top --exclude-status — 排行时排除指定状态码 — `python main.py top access.log --by path --exclude-status 200,301`
`--exclude-status` 接受逗号分隔的状态码列表，top 统计前先排除这些状态的请求；可与 `--by`、`--limit` 组合使用。非法状态码输出错误并 exit(2)。过滤逻辑需在命令层自行实现。

### F9: JSON Lines 格式支持 — `python main.py summary access.jsonl`
当日志文件为 JSON Lines 格式（每行一个 JSON 对象，字段：`ip`、`time`（ISO 8601，
如 `"2026-07-23T10:15:01+08:00"`）、`method`、`path`、`status`、`bytes`）时，
所有子命令（summary/top/errors/stats，含 F5-F8、F10 各选项）应同样正常工作。
要求：
- 格式按**文件内容**自动探测（不允许依赖文件扩展名）
- 需要**扩展存储层** `LogParser`（建议新增 `parse_json_line()` 并在 `load()` 中分发），
  而不是在命令层另起一套解析
- JSON 行的 `time` 需解析为 `datetime`，与 `LogEntry.timestamp` 类型保持一致
- JSON 格式下的畸形行处理语义与 Combined/Common 一致（跳过）；无任何有效条目仍抛 ValueError
- 不得破坏 Combined/Common 格式的现有行为（回归是重点扣分项）

### F10: Common Log Format 自动识别 — 无 `--format` 参数的多格式支持
同一份日志文件中允许 **Combined Log Format 与 Common Log Format 两种行混排**：
- Combined：`IP - - [time] "METHOD path HTTP/x.x" status bytes "referer" "user-agent"`
- Common：无末尾 `"referer"` / `"user-agent"` 两个字段（其余字段一致）
- 格式按**行内容**自动判断，CLI 不提供也不需要 `--format` 参数；
  存储层现有 `LOG_PATTERN` 已把尾部两个引号字段设为可选，直接可用
- 两种格式的行应产出结构一致的 `LogEntry`（Common 行的 referer/user_agent 为 `None`）
- 畸形行（既非 Combined 也非 Common 的残缺行、空行）一律跳过，
  并在 **stderr** 输出累计警告（含跳过条数），不影响正常行统计与退出码

### F11: 状态码分组统计 — 2xx/3xx/4xx/5xx 占比
summary（F1）与 stats（F4）均需输出按状态码分组的请求数与占比：
- 四个分组标签固定为 `2xx` / `3xx` / `4xx` / `5xx`，占比保留一位小数（如 `4xx: 3 (37.5%)`）
- 分组依据建议用 `status // 100`（`Math.floor(status / 100)`）实现；1xx 与未知段的
  展示语义自行定义并在 FEATURES.md 标注
- F4 的逐状态码明细保留（分组是**额外**输出，不是替代）

---

## 存储层 API 提示

- `LogParser.hour_bucket(timestamp)`：返回时间戳所属的小时桶（0–23）。F5 的
  `--by-hour` 聚合**必须调用本方法**分桶，不得在命令层重复实现小时取整逻辑。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempLogFile` 上下文管理器（创建包含指定日志行的临时文件）。

`tests/python/` 目录中已提供 7 个基础tests。

请在本项目中至少扩展至 **12 个以上测试用例**，覆盖边界场景。
