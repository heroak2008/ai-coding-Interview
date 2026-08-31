"""命令处理函数

实现 parse 和 stats 命令。
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

from models.parsed_event import ParsedEvent

def _load_lines(logfile: str) -> list[str]:
    """读取日志文件的所有行。"""
    path = Path(logfile)
    if not path.exists():
        raise FileNotFoundError(f"Log file not found: {logfile}")
    with open(path, "r", encoding="utf-8") as f:
        return f.readlines()

def cmd_parse(args):
    # TODO: implement parse command
    print("Not Implemented")


def cmd_stats(args):
    # TODO: implement stats command
    print("Not Implemented")
