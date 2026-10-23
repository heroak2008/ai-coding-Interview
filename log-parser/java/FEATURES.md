# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: parse — 结构化解析 — `java -cp target/classes com.interview.logparser.Main parse app.log`
加载日志文件并输出结构化条目（JSON 或对齐表格均可，需含时间戳、级别、来源、消息）。**格式不匹配的行不崩溃、不静默丢弃，需带 invalid 标记出现在输出中**（存储层 `parseLine()` 返回 `valid=false` 的条目）。

### F2: stats — 级别统计 — `java -cp target/classes com.interview.logparser.Main stats app.log [--level LEVEL]`
用存储层 `getStats(level)` 输出 DEBUG/INFO/WARN/ERROR 各级别的数量与占比（含 0 条的级别）。**invalid 行不计入统计**。`--level` 大小写不敏感，但值必须是四个合法级别之一，非法值（如 `fatal`）存储层抛 `IllegalArgumentException`，命令层应转为非零退出码而非 traceback。

### F3: errors — 错误模式聚合 — `java -cp target/classes com.interview.logparser.Main errors app.log [--pattern REGEX] [--limit N]`
用存储层 `getErrors(pattern, limit)` 取匹配的原始条目（**`--pattern` 默认为 `ERROR|Exception|Failed`，不是空串**，见 `DEFAULT_ERROR_PATTERN`），再在命令层调用 `LogStore.normalizeMessage()` 把消息中的数字/UUID 替换为 `<N>`/`<UUID>` 后按模式聚合计数，输出各模式及其出现次数与计数。`--limit N` 限制返回的模式条数（按计数降序取前 N）。聚合后的模式不得保留被替换的原始数字或 UUID；普通文本不要求额外匿名化。

### F4: timeline — 时间分桶 — `java -cp target/classes com.interview.logparser.Main timeline app.log [--interval 1m|1h|1d]`
用存储层 `getTimeline(interval)` 取有效条目，在命令层把 `entry.timestamp()` 解析为 `LocalDateTime` 后调用 `LogStore.floorDt()` 向下取整到桶边界，按桶聚合输出每个桶的时间区间与条数。**边界语义**：`09:59:59` 落入 `09:59` 桶（1m 间隔），`10:00:01` 落入 `10:00` 桶——相邻两秒分属不同桶。invalid 行不计入。

### 通用约定

- 文件不存在 / 非法级别 / 非法正则：输出错误信息到 stderr 并以非零退出码结束（`Main.java` 已捕获文件与参数异常）。
- 命令层必须经 `LogStore` 取数，不得直接 `open()` 读文件、不得自行重写行解析正则。

---

## 测试扩展

`src/test/java/com/interview/logparser/EnvironmentTest.java` 仅检查已有层。请新增同包 `ParseTest.java`，至少实现 8 个业务测试（如 `testParseInvalid` 方法），用显式抛 AssertionError 的 `check(...)` 验证，并提供 main 方法执行它们。无需 JUnit，也不依赖 -ea。

`build.cmd -Test`（Windows）或 `sh build.sh --test`（Linux/macOS）编译全部测试并运行已有环境测试。新增业务测试编译后运行 `java -cp "target/classes;target/test-classes" com.interview.logparser.ParseTest`（Linux/macOS 分隔符用冒号）。

## 接口类型

模型使用 Java 17 record，通过 `entry.timestamp()` 等访问字段。`LogStore.parseTimestamp(text)` 返回 LocalDateTime；`LogStore.floorDt(date, Duration.ofMinutes(1))` 接受 Duration，不依赖机器时区。
