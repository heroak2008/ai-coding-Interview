"""基础题4: 词级差异比对

对两行文本进行词级别的差异比对。
"""

from .diff import DiffType
from .lcs import lcs_table


def diff_words(old_line, new_line):
    """词级差异比对

    以空格为分隔符，将每行拆分为词，使用LCS比较词序列。

    Args:
        old_line: 旧行文本（字符串）
        new_line: 新行文本（字符串）

    Returns:
        (type, word) 元组列表，type为DiffType，word为词内容

    算法步骤:
        1. 使用 split() 将 old_line 和 new_line 拆分为词列表
        2. 对词列表调用 lcs_table 计算LCS
        3. 回溯LCS表生成差异列表（与diff_lines类似）
        4. 反转列表（回溯是逆序的）

    示例:
        old_line = "hello world foo"
        new_line = "hello bar foo"
        结果: [
            (EQUAL, "hello"),
            (DELETE, "word"),
            (INSERT, "bar"),
            (EQUAL, "foo"),
        ]

    注意:
        - 使用 str.split() 拆分（自动处理连续空格）
        - 空字符串 split() 返回空列表
    """
    # TODO: 实现此函数
    pass