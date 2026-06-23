# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 仓库概览 — `node index.js summary`

- [ ] 调用 `store.getSummary()` 获取概览数据
- [ ] 格式化输出：总提交数、作者数、文件数、首次/最后提交日期
- [ ] `totalCommits` 为 0 时输出 `"No commits found in repository."`

**存储层接口**：`store.getSummary() -> Summary`

**输出示例**：
```
Repository: C:\projects\my-repo
Total commits:    42
Total authors:     5
Total files:      30
First commit:      2025-01-15T09:30:00+08:00
Last commit:       2025-06-10T14:22:00+08:00
```

---

### F2: authors — 作者排行（按提交数） — `node index.js authors`

- [ ] 调用 `store.getAuthors("commits")` 获取作者列表
- [ ] 格式化输出每行: `"{rank}. {name} <{email}> — {commitCount} commits"`
- [ ] 无作者时输出 `"No authors found."`

**存储层接口**：`store.getAuthors("commits") -> AuthorStats[]`

---

### F3: authors --sort name — 按名称排序 — `node index.js authors --sort name`

- [ ] 调用 `store.getAuthors("name")`
- [ ] 输出格式同 F2，按名称字母序排列

---

### F4: files — 文件变更排行 — `node index.js files [--sort changes|name] [--limit N]`

- [ ] 调用 `store.getFiles(sortBy, limit)`
- [ ] 格式化输出每行: `"{rank}. {path} — {changeCount} changes"`
- [ ] 无结果时输出 `"No files found."`

**存储层接口**：`store.getFiles("changes", null) -> FileStats[]`

---

### F5: commits — 最近提交 — `node index.js commits [--limit N]`

- [ ] 调用 `store.getCommits({ limit })`
- [ ] 格式化输出每行: `"{hash}  {date}  {author}  {message}"`
- [ ] 无结果时输出 `"No commits match the given filters."`

**存储层接口**：`store.getCommits({ limit: 20 }) -> Commit[]`

---

### F6: commits 组合过滤 — `node index.js commits --author X --since Y --until Z`

- [ ] 校验 `--since` / `--until` 日期格式（YYYY-MM-DD）
- [ ] 非法日期格式输出错误消息并 `process.exit(2)`
- [ ] 调用 `store.getCommits({ author, since, until, limit })`
- [ ] 输出格式同 F5

**存储层接口**：`store.getCommits({ author: "Alice", since: "2025-01-01", until: "2025-12-31", limit: 20 }) -> Commit[]`

---

## 退出码约定

| 退出码 | 含义 |
|--------|------|
| 0 | 正常完成 |
| 1 | 运行时错误（如不是 git 仓库） |
| 2 | 参数错误（非法参数值、日期格式错误） |

---

## 测试扩展

`tests/conftest.js` 提供了 `TempRepo` 类（创建包含 5 个提交的临时仓库）。

`tests/nodejs/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
