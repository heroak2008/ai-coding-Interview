# 待实现功能清单

> 请阅读现有代码后，按以下需求补全解析器和命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### [] F1: JsonParser — JSON 结构化日志解析
实现 `JsonParser`（Python），解析 JSON 格式日志行。
- 必需字段缺失时抛出 `ValueError`（Python）

### [] F2: KvParser — 键值对日志解析
实现 `KvParser`（Python），解析 `key=value` 格式日志行。
- 必需键缺失时抛出 `ValueError`（Python）
- **注意**：双引号内的空格不应作为分隔符，需正确处理

### [] F3: AutoDetectParser — 自动探测解析器
实现 `AutoDetectParser`，维护一个解析器列表，按优先级依次尝试各解析器的 `can_parse()` + `parse()`。
- 内置解析器优先级：JsonParser > KvParser > PlainParser

### [] F4: stats 命令 — 格式和级别分布统计 — `python main.py stats events.log`
加载日志文件，输出：
1. 格式分布：各解析器解析的行数及占比
2. 级别分布：各级别的行数及占比
3. 总行数和成功解析行数

---

## 测试扩展
`tests/python/` 目录中已提供 4 个基础用例。

请在本项目中至少扩展至 **6 个以上测试用例**，覆盖边界场景。