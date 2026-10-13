#include "diff.h"

/* ============================================================
 * 基础题2: 统计差异信息
 * ============================================================
 *
 * 要求:
 *   遍历DiffResult，统计新增、删除、不变行数
 *
 * 示例:
 *   DiffResult 包含: EQUAL, DELETE, INSERT, EQUAL
 *   返回: { added=1, deleted=1, unchanged=2 }
 */

DiffStats get_diff_stats(const DiffResult *result) {
    /* TODO: 实现此函数 */
    DiffStats stats = {0, 0, 0};
    (void)result;
    return stats;
}