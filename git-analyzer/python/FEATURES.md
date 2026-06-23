# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: summary — 仓库概览 — `python main.py summary`

- [ ] 调用 `store.get_summary()` 获取概览数据
- [ ] 格式化输出：总提交数、作者数、文件数、首次/最后提交日期
- [ ] `total_commits` 为 0 时输出 `"No commits found in repository."`

**存储层接口**：`store.get_summary() -> Summary`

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

### F2: authors — 作者排行（按提交数） — `python main.py authors`

- [ ] 调用 `store.get_authors(sort_by="commits")` 获取作者列表
- [ ] 格式化输出每行: `"{rank}. {name} <{email}> — {commit_count} commits"`
- [ ] 无作者时输出 `"No authors found."`

**存储层接口**：`store.get_authors(sort_by="commits") -> list[AuthorStats]`

**输出示例**：
```
1. Alice <alice@example.com> — 15 commits
2. Bob <bob@example.com> — 10 commits
3. Charlie <charlie@example.com> — 5 commits
```

---

### F3: authors --sort name — 按名称排序 — `python main.py authors --sort name`

- [ ] 调用 `store.get_authors(sort_by="name")`
- [ ] 输出格式同 F2，按名称字母序排列

---

### F4: files — 文件变更排行 — `python main.py files [--sort changes|name] [--limit N]`

- [ ] 调用 `store.get_files(sort_by=args.sort, limit=args.limit)`
- [ ] 格式化输出每行: `"{rank}. {path} — {change_count} changes"`
- [ ] 无结果时输出 `"No files found."`

**存储层接口**：`store.get_files(sort_by="changes", limit=None) -> list[FileStats]`

**输出示例**：
```
1. src/main.py — 12 changes
2. README.md — 8 changes
3. src/utils.py — 5 changes
```

---

### F5: commits — 最近提交 — `python main.py commits [--limit N]`

- [ ] 调用 `store.get_commits(limit=args.limit)`
- [ ] 格式化输出每行: `"{hash}  {date}  {author}  {message}"`
- [ ] 无结果时输出 `"No commits match the given filters."`

**存储层接口**：`store.get_commits(limit=20) -> list[Commit]`

**输出示例**：
```
a1b2c3d  2025-06-10T14:22:00+08:00  Alice  Fix login bug
e4f5g6h  2025-06-09T09:15:00+08:00  Bob    Add README
```

---

### F6: commits 组合过滤 — `python main.py commits --author X --since Y --until Z`

- [ ] 校验 `--since` / `--until` 日期格式（YYYY-MM-DD）
- [ ] 非法日期格式输出错误消息并 `sys.exit(2)`
- [ ] 调用 `store.get_commits(author=..., since=..., until=..., limit=...)`
- [ ] 输出格式同 F5

**存储层接口**：`store.get_commits(author="Alice", since="2025-01-01", until="2025-12-31", limit=20) -> list[Commit]`

---

## 退出码约定

| 退出码 | 含义 |
|--------|------|
| 0 | 正常完成 |
| 1 | 运行时错误（如不是 git 仓库） |
| 2 | 参数错误（非法参数值、日期格式错误） |

---

## 测试扩展

`tests/conftest.py` 提供了 `TempRepo` 上下文管理器（创建包含 5 个提交的临时仓库）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。
