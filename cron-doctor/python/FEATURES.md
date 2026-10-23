# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 重要规则

### 日 / 周 OR 语义（Vixie cron 行为）

当 `day-of-month` 和 `day-of-week` 都不是 `*` 时，满足任一即触发，**不是**两者同时满足。例：`0 9 13 * 1` 表示每月 13 号 9 点 **或** 每周一 9 点，而非"13 号且是周一"。

### 禁用定时库

**不得使用 croniter、cron-parser、APScheduler 等定时表达式库**；触发时间计算（`next`/`stats`/`overlaps`）需自行实现。校验类（`lint`）同理。

### 时区

基本功能全程使用 **UTC**。`--from` 参数为 UTC ISO8601（如 `2026-01-01T00:00:00Z`），所有计算以 UTC 进行。命名时区与夏令时为进阶项（F9）。

---


### 时间边界与结构化输出契约

- `next` 仅返回严格晚于 `--from` 的触发时刻，不含基准时刻本身。
- `stats` 的窗口是 `[from, from + window小时)`，包含起点、不包含终点。
- `overlaps` 的任务运行区间为 `[trigger, trigger + duration分钟)`；恰好首尾相接不算重叠。
- `next --format json` 每个触发时刻对应一条记录，字段为 `trigger`（UTC ISO8601）、`index`（1基整数）、`command`（原命令）。可输出记录数组，或在 JSON 对象中包装该数组；记录按触发时刻升序排列。UTC 的 `Z` 和 `+00:00` 均可。

## 功能列表

### F1: lint — 校验表达式合法性 — `python main.py lint crontab`
加载文件，对每条目校验：5 字段范围合法（分 0-59、时 0-23、日 1-31、月 1-12、周 0-6）、宏合法、识别"永不触发"条目（如 `0 0 30 2 *`，2 月无 30 号）。发现非法字段或永不触发时输出告警/错误并 `sys.exit(2)`；全部合法时 exit 0。

### F2: list — 解析展示所有条目 — `python main.py list crontab`
加载文件，按对齐表格输出每条目：序号、5 字段、命令、special 宏（如有）。

### F3: next — 未来 N 次触发时间 — `python main.py next crontab 2 --from 2026-01-01T00:00:00Z --count 5`
计算第 N 条目（1 基）在 `--from` 之后的 `--count` 次触发时间（UTC ISO8601）。`@reboot` 条目无定时计划，应跳过（输出空或提示）。永不触发的条目（如 Feb 30）应输出不足 `--count` 个结果并提示。entry 索引越界 exit 2。

### F4: stats — 频率分布 — `python main.py stats crontab --from 2026-01-01T00:00:00Z --window 168`
对每条目计算 `--from` 起 `--window` 小时窗口内的触发次数，输出 count（**输出标签固定使用英文 `count`**）。`@reboot` 计 0。

### F5: overlaps — 重叠检测 — `python main.py overlaps crontab --from 2026-01-01T00:00:00Z --duration 30 --window 168`
假设每条任务执行 `--duration` 分钟，在 `--window` 小时窗口内计算各条目触发时间，检测任意两个任务的时间区间是否重叠。输出重叠的任务对。

### F6: 结构化输出 — `python main.py next crontab 2 --from ... --count 5 --format json`
为 `next`/`list`/`stats` 增加 `--format json` 选项，输出结构化 JSON（`next` 的字段命名与 text 模式口径一致：`trigger`/`index`/`command`）。`--format` 默认 `text`。

### F7: describe — 人类可读描述（进阶） — `python main.py describe crontab 2`
把 cron 表达式转成"每工作日上午 9 点"这类人类可读描述。

### F8: heatmap — 日历热力图（进阶） — `python main.py heatmap crontab --days 30`
输出未来 N 天每日触发次数的 ASCII 热力图。

### F9: 命名时区与 DST（进阶） — `python main.py next crontab 2 --from ... --tz Asia/Shanghai`
支持 `--tz` 命名时区，按该时区计算触发时间，处理夏令时切换。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempCrontab` 上下文管理器（7 条目覆盖所有陷阱）和基准时间 `BASE_FROM = "2026-01-01T00:00:00Z"`。

`tests/python/` 目录中已提供 4 个基础验收用例。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。

---

## 解析层说明

- `storage/cronstore.py` 只负责"分字段 + 名字归一化"，不校验范围、不展开 `*/5`/范围/列表、不算触发时间
- 命令层统一 `from storage.cronstore import store` 调用 `store.load(path)` 拿 `list[CronEntry]`
- 触发时间匹配器需在命令层自行实现；F3/F4/F5 共用匹配器，应抽取而非复制
