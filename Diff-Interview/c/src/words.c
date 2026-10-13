#include "diff.h"

/* ============================================================
 * 基础题4: 词级差异比对
 * ============================================================
 *
 * 要求:
 *   对两行文本进行词级别的差异比对
 *
 * 算法步骤:
 *   1. 以空格为分隔符，将 old_line 和 new_line 拆分为词数组
 *      - 使用 strtok 或手动遍历拆分
 *      - 连续空格视为一个分隔符
 *   2. 对词数组调用 lcs_compute 计算LCS
 *   3. 回溯LCS表生成 WordDiff 数组（与diff_lines类似）
 *   4. 反转数组（回溯是逆序的）
 *   5. 释放临时数组和LCS表
 *
 * 示例:
 *   old_line = "hello world foo"
 *   new_line = "hello bar foo"
 *   结果: EQUAL("hello"), DELETE("world"), INSERT("bar"), EQUAL("foo")
 *
 * 注意:
 *   - word 需要用 strdup 复制
 *   - 需要处理空字符串或NULL输入
 *   - 需要处理只有空格的行
 *   - count 通过输出参数返回
 */

WordDiff* diff_words(const char *old_line, const char *new_line, int *count) {
    /* TODO: 实现此函数 */
    (void)old_line; (void)new_line;
    if (count) *count = 0;
    return NULL;
}

void words_diff_free(WordDiff *words, int count) {
    /* TODO: 实现此函数 */
    /* 释放每个word，然后释放words数组 */
    (void)words; (void)count;
}