"""git-analyzer — Git 仓库分析命令行工具"""

import argparse
import sys

from commands.analyze import cmd_authors, cmd_commits, cmd_files, cmd_summary


parser = argparse.ArgumentParser(
    prog="git-analyzer",
    description="Git repository analyzer",
)

subparsers = parser.add_subparsers(dest="command")

# summary
p = subparsers.add_parser("summary", help="Show repository overview")
p.add_argument("--format", choices=["text", "json"], default="text")

# authors
p = subparsers.add_parser("authors", help="List authors by commit count")
p.add_argument("--sort", choices=["commits", "name"], default="commits")
p.add_argument("--since", type=str, default=None)
p.add_argument("--until", type=str, default=None)
p.add_argument("--format", choices=["text", "json"], default="text")

# files
p = subparsers.add_parser("files", help="List most-changed files")
p.add_argument("--sort", choices=["changes", "name"], default="changes")
p.add_argument("--limit", type=int, default=None)
p.add_argument("--format", choices=["text", "json"], default="text")

# commits
p = subparsers.add_parser("commits", help="List recent commits")
p.add_argument("--author", type=str, default=None)
p.add_argument("--since", type=str, default=None)
p.add_argument("--until", type=str, default=None)
p.add_argument("--limit", type=int, default=20)
p.add_argument("--grep", type=str, default=None)
p.add_argument("--format", choices=["text", "json"], default="text")

args = parser.parse_args()


try:
    if args.command == "summary":
        cmd_summary(args)
    elif args.command == "authors":
        cmd_authors(args)
    elif args.command == "files":
        cmd_files(args)
    elif args.command == "commits":
        cmd_commits(args)
    else:
        parser.print_help()
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
