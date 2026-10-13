#include "diff.h"

/* ============================================================
 * 扩展题1: HTML格式输出
 * ============================================================
 *
 * 要求:
 *   将差异结果以HTML格式输出，用颜色标注不同类型
 *
 * 输出格式:
 *   <html><body><pre>
 *   <span>line1</span>
 *   <span style="color:red">-line2</span>
 *   <span style="color:green">+modified</span>
 *   <span>line3</span>
 *   </pre></body></html>
 *
 * 规则:
 *   1. 以 "<html><body><pre>\n" 开头
 *   2. 每个entry生成一行:
 *      - EQUAL:  <span>content</span>\n
 *      - DELETE: <span style="color:red">-content</span>\n
 *      - INSERT: <span style="color:green">+content</span>\n
 *   3. 以 "</pre></body></html>" 结尾（注意: 末尾无\n）
 *
 * 注意:
 *   - 需要对content中的特殊字符进行HTML转义:
 *     & -> &amp;
 *     < -> &lt;
 *     > -> &gt;
 *   - 返回的字符串需动态分配
 *   - 如果result为NULL或count为0，返回 "<html><body><pre></pre></body></html>"
 */

char* format_html(const DiffResult *result) {
    /* TODO: 实现此函数 */
    (void)result;
    return NULL;
}