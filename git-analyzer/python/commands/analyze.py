"""命令处理函数

TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下命令处理函数。
"""

import sys
from datetime import datetime

from storage.gitlog import store


# ================================================================
# F1: summary — 仓库概览
# ================================================================
def cmd_summary(args):
    # TODO: 调用 store.get_summary()
    # TODO: 格式化输出：总提交数、作者数、文件数、首次/最后提交日期
    # TODO: 如果 Summary 中 total_commits 为 0，输出 "No commits found in repository."
    print("TODO: implement summary command")


# ================================================================
# F2: authors — 作者排行
# F3: authors --sort name — 按名称排序
# ================================================================
def cmd_authors(args):
    # TODO: 从 args.sort 读取排序方式
    # TODO: 校验 sort 参数值（已在 argparse choices 中约束，但此处作防御）
    # TODO: 如果非法值，输出 "错误: invalid sort value '{value}'" 并 sys.exit(2)
    # TODO: 调用 store.get_authors(sort_by=args.sort)
    # TODO: 格式化输出每行: "{rank}. {name} <{email}> — {commit_count} commits"
    # TODO: 无作者时输出 "No authors found."
    print("TODO: implement authors command")


# ================================================================
# F4: files — 文件变更排行
# ================================================================
def cmd_files(args):
    # TODO: 从 args.sort 和 args.limit 读取参数
    # TODO: 校验 sort 参数值，非法则 sys.exit(2)
    # TODO: 调用 store.get_files(sort_by=args.sort, limit=args.limit)
    # TODO: 格式化输出每行: "{rank}. {path} — {change_count} changes"
    # TODO: 无结果时输出 "No files found."
    print("TODO: implement files command")


# ================================================================
# F5: commits — 最近提交
# F6: commits --author --since --until --limit — 组合过滤
# ================================================================
def cmd_commits(args):
    # TODO: 从 args 读取 author, since, until, limit
    # TODO: 校验 since/until 日期格式（YYYY-MM-DD），非法则输出错误并 sys.exit(2)
    # TODO: 调用 store.get_commits(author=args.author, since=args.since, until=args.until, limit=args.limit)
    # TODO: 格式化输出每行: "{hash}  {date}  {author}  {message}"
    # TODO: 无结果时输出 "No commits match the given filters."
    print("TODO: implement commits command")
