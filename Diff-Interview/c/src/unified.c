#include "diff.h"

/* ============================================================
 * 基础题3: Unified格式输出
 * ============================================================
 *
 * 要求:
 *   生成类似 GNU diff -u 的 unified 格式输出
 *
 * 输出格式:
 *   --- old_header
 *   +++ new_header
 *   @@ -old_start,old_len +new_start,new_len @@
 *    line1          (EQUAL 行，前导空格)
 *   -line2          (DELETE 行，前导减号)
 *   +modified       (INSERT 行，前导加号)
 *    line3          (EQUAL 行，前导空格)
 *
 * 规则:
 *   1. 第一行: "--- " + old_header + "\n"
 *   2. 第二行: "+++ " + new_header + "\n"
 *   3. hunk头: "@@ -old_start,old_len +new_start,new_len @@\n"
 *      - old_start: 第一个非EQUAL行的old_line编号（如果全是EQUAL则为1）
 *      - old_len: 该hunk中 DELETE + EQUAL 的数量
 *      - new_start: 第一个非EQUAL行的new_line编号（如果全是EQUAL则为1）
 *      - new_len: 该hunk中 INSERT + EQUAL 的数量
 *   4. 内容行:
 *      - EQUAL: " " + content + "\n"
 *      - DELETE: "-" + content + "\n"
 *      - INSERT: "+" + content + "\n"
 *
 * 注意:
 *   - 本题简化处理，整个diff作为一个hunk输出
 *   - 如果result为NULL或count为0，返回空字符串""
 *   - 返回的字符串需动态分配，调用者负责free
 */

char* format_unified(const DiffResult *result,
                     const char *old_header, const char *new_header) {
    /* TODO: 实现此函数 */
    (void)result;
    (void)old_header;
    (void)new_header;
    return NULL;
}