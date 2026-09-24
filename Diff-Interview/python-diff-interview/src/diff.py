"""基础题1: 行级差异比对

使用LCS算法比对新旧代码行的差异，生成差异结果列表。
"""

from enum import Enum
from dataclasses import dataclass
from .lcs import lcs_table


class DiffType(Enum):
    EQUAL = "equal"
    INSERT = "insert"
    DELETE = "delete"


@dataclass
class DiffEntry:
    type: DiffType
    content: str
    old_line: int = 0
    new_line: int = 0


def diff_lines(old_lines, new_lines):
    """行级差异比对

    使用LCS算法找出新旧代码行的差异。

    Args:
        old_lines: 旧代码行列表（字符串列表）
        new_lines: 新代码行列表（字符串列表）

    Returns:
        DiffEntry列表，按顺序记录每行的差异类型

    算法步骤:
        1. 调用 lcs_table(old_lines, new_lines) 计算LCS DP表
        2. 从 dp[m][n] 开始回溯（m=len(old_lines), n=len(new_lines)）:
           a. 如果 old_lines[i-1] == new_lines[j-1]:
              -> EQUAL, i -= 1, j -= 1
           b. 否则如果 dp[i-1][j] >= dp[i][j-1]:
              -> DELETE old_lines[i-1], i -= 1
           c. 否则:
              -> INSERT new_lines[j-1], j -= 1
        3. 回溯结果是逆序的，需要反转
        4. 为每个entry设置正确的 old_line 和 new_line 编号（从1开始）
    """
    # TODO: 实现此函数
    pass