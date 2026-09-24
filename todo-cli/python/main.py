"""todo-cli — 待办事项命令行工具（JSON 文件持久化）"""

import argparse
import sys

from commands.todo import cmd_add, cmd_list, cmd_done, cmd_remove, cmd_search, cmd_edit, cmd_clear


parser = argparse.ArgumentParser(
    prog="todo-cli",
    description="Todo list CLI with JSON file persistence",
)

subparsers = parser.add_subparsers(dest="command")


def add_file_arg(p):
    p.add_argument("--file", type=str, default="todos.json", help="JSON data file (default: todos.json)")


# add
p = subparsers.add_parser("add", help="Add a new todo item")
p.add_argument("title", type=str, help="Todo title")
p.add_argument("--priority", type=str, default="medium", choices=["high", "medium", "low"], help="Priority (F8)")
add_file_arg(p)

# list
p = subparsers.add_parser("list", help="List todo items")
p.add_argument("--done", action="store_true", help="Show only completed items (F5)")
p.add_argument("--pending", action="store_true", help="Show only pending items (F5)")
p.add_argument("--format", type=str, default="text", choices=["text", "json"], help="Output format (F6)")
p.add_argument("--sort", type=str, default=None, choices=["priority"], help="Sort order (F8)")
add_file_arg(p)

# done
p = subparsers.add_parser("done", help="Mark a todo item as completed")
p.add_argument("id", type=int, help="Todo item id")
add_file_arg(p)

# remove
p = subparsers.add_parser("remove", help="Remove a todo item")
p.add_argument("id", type=int, help="Todo item id")
add_file_arg(p)

# search
p = subparsers.add_parser("search", help="Search todos by title keyword")
p.add_argument("keyword", type=str, help="Keyword to search in titles (F7)")
add_file_arg(p)

# edit (F9)
p = subparsers.add_parser("edit", help="Edit the title of a todo item")
p.add_argument("id", type=int, help="Todo item id")
p.add_argument("title", type=str, help="New todo title")
add_file_arg(p)

# clear (F10)
p = subparsers.add_parser("clear", help="Remove all completed todos")
p.add_argument("--force", action="store_true", help="Skip the confirmation prompt")
add_file_arg(p)

args = parser.parse_args()

try:
    if args.command == "add":
        cmd_add(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "done":
        cmd_done(args)
    elif args.command == "remove":
        cmd_remove(args)
    elif args.command == "search":
        cmd_search(args)
    elif args.command == "edit":
        cmd_edit(args)
    elif args.command == "clear":
        cmd_clear(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
