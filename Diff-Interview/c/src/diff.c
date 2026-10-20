#include "diff.h"

/* ============================================================
 * 基础题1: 行级差异比对
 * ============================================================
 *
 * 要求:
 *   使用LCS算法比对新旧代码行的差异，生成DiffResult
 *
 * 算法步骤:
 *   1. 调用 lcs_compute(old_lines, old_count, new_lines, new_count) 计算LCS表
 *   2. 从 dp[old_count][new_count] 开始回溯:
 *      a. 如果 old_lines[i-1] == new_lines[j-1] 且 dp[i][j] == dp[i-1][j-1] + 1:
 *         -> 添加 EQUAL entry, i--, j--
 *      b. 否则如果 dp[i-1][j] >= dp[i][j-1]:
 *         -> 添加 DELETE entry (内容为 old_lines[i-1]), i--
 *      c. 否则:
 *         -> 添加 INSERT entry (内容为 new_lines[j-1]), j--
 *   3. 回溯得到的entries是逆序的，需要反转
 *   4. 为每个entry设置正确的 old_line 和 new_line 编号（从1开始）
 *   5. 调用 lcs_free 释放LCS表
 *
 * 注意:
 *   - content 需要用 strdup 复制（因为输入可能被释放）
 *   - 需要处理 old_count=0 或 new_count=0 的边界情况
 *   - 需要处理内存分配失败的情况
 */

DiffResult* diff_lines(const char **old_lines, int old_count,
                       const char **new_lines, int new_count) {
    /* TODO: 实现此函数 */
    (void)old_lines; (void)old_count;
    (void)new_lines; (void)new_count;
    return NULL;
}

void diff_free(DiffResult *result) {
    /* TODO: 实现此函数 */
    /* 释放每个entry的content，然后释放entries数组，最后释放result */
    (void)result;
}