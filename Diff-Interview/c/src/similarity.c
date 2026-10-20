#include "diff.h"

/* ============================================================
 * 扩展题2: 相似度计算
 * ============================================================
 *
 * 要求:
 *   基于LCS计算两段代码的相似度
 *
 * 公式:
 *   similarity = lcs_length / max(old_count, new_count)
 *
 * 特殊情况:
 *   - 如果 old_count 和 new_count 都为0，返回 1.0（完全相同）
 *   - 如果其中一个为0，返回 0.0（完全不同）
 *
 * 示例:
 *   old = ["a", "b", "c"], new = ["a", "x", "c"]
 *   LCS长度 = 2 (a, c)
 *   similarity = 2 / max(3, 3) = 2 / 3 ≈ 0.667
 *
 *   old = ["a", "b"], new = ["a", "b"]
 *   LCS长度 = 2
 *   similarity = 2 / 2 = 1.0
 */

double calculate_similarity(const char **old_lines, int old_count,
                            const char **new_lines, int new_count) {
    /* TODO: 实现此函数 */
    (void)old_lines; (void)old_count;
    (void)new_lines; (void)new_count;
    return 0.0;
}