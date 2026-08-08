# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 仓库概览 — `python main.py summary`
调用存储层获取概览数据，格式化输出提交数、作者数、文件数及日期范围；空仓库时输出提示。

### F2: authors — 作者排行（按提交数） — `python main.py authors`
调用存储层按提交数排序获取作者列表，格式化输出排名、姓名、邮箱及提交数。

### F3: authors --sort name — 按名称排序 — `python main.py authors --sort name`
同 F2，按作者名称字母序排列输出。

### F4: files — 文件变更排行 — `python main.py files [--sort changes|name] [--limit N]`
调用存储层获取文件变更统计，支持排序方式和数量限制，格式化输出排名与变更数。

### F5: commits — 最近提交 — `python main.py commits [--limit N]`
调用存储层获取最近提交记录，格式化输出 hash、日期、作者和消息。

### F6: commits 组合过滤 — `python main.py commits --author X --since Y --until Z`
校验 `--since`/`--until` 日期格式（YYYY-MM-DD），调用存储层按作者和日期范围过滤提交，非法格式输出错误并 `sys.exit(2)`。

### F7: commits --grep — 消息过滤 — `python main.py commits --grep W`
`--grep W` 时仅输出提交消息中包含关键字 W 的提交（大小写不敏感子串匹配），可与 --author/--since/--until 组合使用；存储层不支持消息过滤，需在命令层自行实现。

### F8: authors --since/--until — 时间窗作者统计 — `python main.py authors --since Y --until Z`
仅统计时间窗内的提交：日期格式校验同 F6（非法 exit(2)）；注意 `store.get_authors()` 不支持时间过滤，需要改用 `store.get_commits(since, until)` 自行按作者聚合计数，再按 --sort 规则排序输出。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempRepo` 上下文管理器（创建包含 5 个提交的临时仓库）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
