# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 仓库概览 — `python main.py summary`
调用存储层获取概览数据，格式化输出提交数、作者数、文件数及日期范围；空仓库时输出提示。统计需与夹具仓库的确定性数字逐字段一致（总提交 8、作者 3、文件 7）。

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

### F9: --format json — JSON 输出 — `python main.py <cmd> --format json`
所有命令支持 `--format text|json`（默认 text）：json 模式输出机器可读的 JSON（authors 为数组，元素含 name/email/commit_count 字段；summary 为含 total_commits/total_authors/total_files/first_commit/last_commit/repo_path 的对象），text 模式保持对齐表格；非法 format 值 exit(2)。作者提交数口径与 F2/F8 一致（不含 merge 提交）。

### F10: 时间/作者组合过滤验收口径 — `python main.py commits --author X --since Y --until Z [--grep W]`
F6 的组合验收口径：时间窗、作者、消息过滤可同时生效（AND 语义），且作者提交数/时间窗统计的数字必须与确定性夹具仓库（见 tests/conftest.py）的期望值逐字段一致。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempRepo` 上下文管理器——通过固定脚本生成**确定性 git 仓库**（8 个提交含 1 个 --no-ff merge、3 位作者 Alice 3 / Bob 3 / Carol 1、7 个文件、固定 GIT_AUTHOR_DATE/GIT_COMMITTER_DATE），统计输出可逐字段断言。

`tests/python/` 目录中已提供 7 个基础tests。

请在本项目中至少扩展至 **12 个以上测试用例**，覆盖边界场景。
