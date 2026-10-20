"""LCS（最长公共子序列）算法 - 已提供实现，候选人无需修改"""


def lcs_table(a, b):
    """计算两个序列的LCS动态规划表

    Args:
        a: 第一个序列（列表）
        b: 第二个序列（列表）

    Returns:
        二维列表 dp，其中 dp[i][j] 表示 a[:i] 和 b[:j] 的LCS长度
    """
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    return dp


def lcs_length(a, b):
    """计算两个序列的LCS长度

    Args:
        a: 第一个序列（列表）
        b: 第二个序列（列表）

    Returns:
        LCS的长度
    """
    dp = lcs_table(a, b)
    return dp[len(a)][len(b)]