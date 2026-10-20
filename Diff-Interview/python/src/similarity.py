"""扩展题2: 相似度计算

基于LCS计算两段代码的相似度。
"""

from .lcs import lcs_length


def calculate_similarity(old_lines, new_lines):
    """相似度计算

    基于LCS计算两段代码的相似度。

    Args:
        old_lines: 旧代码行列表
        new_lines: 新代码行列表

    Returns:
        相似度值 0.0 ~ 1.0

    公式:
        similarity = lcs_length / max(len(old_lines), len(new_lines))

    特殊情况:
        - 如果两者都为空（长度都为0），返回 1.0
        - 如果其中一个为空，返回 0.0

    示例:
        old = ["a", "b", "c"], new = ["a", "x", "c"]
        LCS长度 = 2 (a, c)
        similarity = 2 / max(3, 3) = 2/3 ≈ 0.667

        old = ["a", "b"], new = ["a", "b"]
        similarity = 2 / 2 = 1.0
    """
    # TODO: 实现此函数
    pass