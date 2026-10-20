"""基础题2: 统计差异信息

统计DiffResult中的新增、删除、不变行数。
"""

from dataclasses import dataclass
from .diff import DiffType


@dataclass
class DiffStats:
    added: int = 0
    deleted: int = 0
    unchanged: int = 0


def get_diff_stats(diff_result):
    """统计差异信息

    遍历diff_result，统计新增、删除、不变行数。

    Args:
        diff_result: diff_lines返回的DiffEntry列表

    Returns:
        DiffStats对象，包含added/deleted/unchanged三个字段

    示例:
        diff_result = [EQUAL, DELETE, INSERT, EQUAL]
        返回: DiffStats(added=1, deleted=1, unchanged=2)
    """
    # TODO: 实现此函数
    pass