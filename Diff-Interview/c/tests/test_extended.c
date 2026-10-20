#include "diff.h"
#include <assert.h>
#include <math.h>

/* ============================================================
 * 扩展测试框架
 * ============================================================ */

static int test_count = 0;
static int test_passed = 0;

#define TEST_BEGIN(name) \
    do { \
        test_count++; \
        printf("  [测试 %d] %s ... ", test_count, name); \
    } while (0)

#define TEST_PASS() \
    do { \
        printf("通过\n"); \
        test_passed++; \
    } while (0)

#define TEST_FAIL(msg) \
    do { \
        printf("失败: %s\n", msg); \
    } while (0)

#define ASSERT_TRUE(cond, msg) \
    if (!(cond)) { TEST_FAIL(msg); return; } \

#define ASSERT_STR_EQ(a, b, msg) \
    if (strcmp((a), (b)) != 0) { TEST_FAIL(msg); return; } \

#define ASSERT_DOUBLE_EQ(a, b, msg) \
    if (fabs((a) - (b)) > 0.001) { TEST_FAIL(msg); return; } \

/* ============================================================
 * 扩展题1: format_html 测试
 * ============================================================ */

void test_format_html_basic(void) {
    TEST_BEGIN("format_html - 基本HTML格式");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "modified", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    char *html = format_html(r);

    ASSERT_TRUE(html != NULL, "输出为NULL");
    ASSERT_TRUE(strstr(html, "<html>") != NULL, "缺少<html>标签");
    ASSERT_TRUE(strstr(html, "<body>") != NULL, "缺少<body>标签");
    ASSERT_TRUE(strstr(html, "<pre>") != NULL, "缺少<pre>标签");
    ASSERT_TRUE(strstr(html, "</pre>") != NULL, "缺少</pre>标签");
    ASSERT_TRUE(strstr(html, "</body>") != NULL, "缺少</body>标签");
    ASSERT_TRUE(strstr(html, "</html>") != NULL, "缺少</html>标签");

    /* 检查颜色标注 */
    ASSERT_TRUE(strstr(html, "color:red") != NULL, "缺少红色标注(DELETE)");
    ASSERT_TRUE(strstr(html, "color:green") != NULL, "缺少绿色标注(INSERT)");

    /* 检查内容 */
    ASSERT_TRUE(strstr(html, "line2") != NULL, "缺少line2内容");
    ASSERT_TRUE(strstr(html, "modified") != NULL, "缺少modified内容");

    free(html);
    diff_free(r);
    TEST_PASS();
}

void test_format_html_all_equal(void) {
    TEST_BEGIN("format_html - 全部相同");
    const char *old[] = {"a", "b"};
    const char *new[] = {"a", "b"};

    DiffResult *r = diff_lines(old, 2, new, 2);
    char *html = format_html(r);

    ASSERT_TRUE(html != NULL, "输出为NULL");
    ASSERT_TRUE(strstr(html, "color:red") == NULL, "不应有红色标注");
    ASSERT_TRUE(strstr(html, "color:green") == NULL, "不应有绿色标注");

    free(html);
    diff_free(r);
    TEST_PASS();
}

void test_format_html_empty(void) {
    TEST_BEGIN("format_html - 空结果");

    char *html = format_html(NULL);
    ASSERT_TRUE(html != NULL, "输出为NULL");
    ASSERT_TRUE(strstr(html, "<html>") != NULL, "缺少<html>标签");
    ASSERT_TRUE(strstr(html, "</html>") != NULL, "缺少</html>标签");

    free(html);
    TEST_PASS();
}

void test_format_html_escaping(void) {
    TEST_BEGIN("format_html - HTML转义");
    const char *old[] = {"a < b & c > d"};
    const char *new[] = {"x < y & z > w"};

    DiffResult *r = diff_lines(old, 1, new, 1);
    char *html = format_html(r);

    ASSERT_TRUE(html != NULL, "输出为NULL");
    /* 检查转义 */
    ASSERT_TRUE(strstr(html, "&lt;") != NULL, "缺少 < 转义");
    ASSERT_TRUE(strstr(html, "&gt;") != NULL, "缺少 > 转义");
    ASSERT_TRUE(strstr(html, "&amp;") != NULL, "缺少 & 转义");

    free(html);
    diff_free(r);
    TEST_PASS();
}

void test_format_html_structure(void) {
    TEST_BEGIN("format_html - HTML结构完整");
    const char *old[] = {"line1", "line2"};
    const char *new[] = {"line1", "line2"};

    DiffResult *r = diff_lines(old, 2, new, 2);
    char *html = format_html(r);

    ASSERT_TRUE(html != NULL, "输出为NULL");

    /* 检查标签顺序 */
    char *p1 = strstr(html, "<html>");
    char *p2 = strstr(html, "<body>");
    char *p3 = strstr(html, "<pre>");
    char *p4 = strstr(html, "</pre>");
    char *p5 = strstr(html, "</body>");
    char *p6 = strstr(html, "</html>");

    ASSERT_TRUE(p1 != NULL && p2 != NULL && p3 != NULL, "缺少开始标签");
    ASSERT_TRUE(p4 != NULL && p5 != NULL && p6 != NULL, "缺少结束标签");
    ASSERT_TRUE(p1 < p2 && p2 < p3, "开始标签顺序错误");
    ASSERT_TRUE(p3 < p4 && p4 < p5 && p5 < p6, "结束标签顺序错误");

    free(html);
    diff_free(r);
    TEST_PASS();
}

/* ============================================================
 * 扩展题2: calculate_similarity 测试
 * ============================================================ */

void test_similarity_identical(void) {
    TEST_BEGIN("calculate_similarity - 完全相同");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "line2", "line3"};

    double sim = calculate_similarity(old, 3, new, 3);
    ASSERT_DOUBLE_EQ(sim, 1.0, "相似度应为1.0");

    TEST_PASS();
}

void test_similarity_completely_different(void) {
    TEST_BEGIN("calculate_similarity - 完全不同");
    const char *old[] = {"a", "b", "c"};
    const char *new[] = {"x", "y", "z"};

    double sim = calculate_similarity(old, 3, new, 3);
    ASSERT_DOUBLE_EQ(sim, 0.0, "相似度应为0.0");

    TEST_PASS();
}

void test_similarity_partial(void) {
    TEST_BEGIN("calculate_similarity - 部分相似");
    const char *old[] = {"a", "b", "c"};
    const char *new[] = {"a", "x", "c"};

    double sim = calculate_similarity(old, 3, new, 3);
    /* LCS = 2 (a, c), max = 3, similarity = 2/3 */
    ASSERT_DOUBLE_EQ(sim, 2.0 / 3.0, "相似度应为2/3");

    TEST_PASS();
}

void test_similarity_both_empty(void) {
    TEST_BEGIN("calculate_similarity - 都为空");

    double sim = calculate_similarity(NULL, 0, NULL, 0);
    ASSERT_DOUBLE_EQ(sim, 1.0, "都为空时相似度应为1.0");

    TEST_PASS();
}

void test_similarity_one_empty(void) {
    TEST_BEGIN("calculate_similarity - 一方为空");
    const char *old[] = {"a", "b", "c"};

    double sim1 = calculate_similarity(old, 3, NULL, 0);
    ASSERT_DOUBLE_EQ(sim1, 0.0, "一方为空时相似度应为0.0");

    double sim2 = calculate_similarity(NULL, 0, old, 3);
    ASSERT_DOUBLE_EQ(sim2, 0.0, "一方为空时相似度应为0.0");

    TEST_PASS();
}

void test_similarity_different_lengths(void) {
    TEST_BEGIN("calculate_similarity - 不同长度");
    const char *old[] = {"a", "b", "c", "d", "e"};
    const char *new[] = {"a", "b", "c"};

    double sim = calculate_similarity(old, 5, new, 3);
    /* LCS = 3, max = 5, similarity = 3/5 = 0.6 */
    ASSERT_DOUBLE_EQ(sim, 0.6, "相似度应为0.6");

    TEST_PASS();
}

void test_similarity_single_match(void) {
    TEST_BEGIN("calculate_similarity - 单行匹配");
    const char *old[] = {"same"};
    const char *new[] = {"same"};

    double sim = calculate_similarity(old, 1, new, 1);
    ASSERT_DOUBLE_EQ(sim, 1.0, "相似度应为1.0");

    TEST_PASS();
}

void test_similarity_no_match(void) {
    TEST_BEGIN("calculate_similarity - 单行不匹配");
    const char *old[] = {"old"};
    const char *new[] = {"new"};

    double sim = calculate_similarity(old, 1, new, 1);
    ASSERT_DOUBLE_EQ(sim, 0.0, "相似度应为0.0");

    TEST_PASS();
}

/* ============================================================
 * 主函数
 * ============================================================ */

int main(void) {
    printf("========================================\n");
    printf("       扩展测试 (共13项)\n");
    printf("========================================\n\n");

    printf("【扩展题1: format_html】\n");
    test_format_html_basic();
    test_format_html_all_equal();
    test_format_html_empty();
    test_format_html_escaping();
    test_format_html_structure();

    printf("\n【扩展题2: calculate_similarity】\n");
    test_similarity_identical();
    test_similarity_completely_different();
    test_similarity_partial();
    test_similarity_both_empty();
    test_similarity_one_empty();
    test_similarity_different_lengths();
    test_similarity_single_match();
    test_similarity_no_match();

    printf("\n========================================\n");
    printf("  结果: %d/%d 通过\n", test_passed, test_count);
    printf("========================================\n");

    return test_passed == test_count ? 0 : 1;
}