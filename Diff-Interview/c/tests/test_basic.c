#include "diff.h"
#include <assert.h>

/* ============================================================
 * 基础测试框架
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

/* ============================================================
 * 基础题1: diff_lines 测试
 * ============================================================ */

void test_diff_lines_identical(void) {
    TEST_BEGIN("diff_lines - 相同代码");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "line2", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 3, "应为3条记录");

    for (int i = 0; i < 3; i++) {
        ASSERT_TRUE(r->entries[i].type == DIFF_EQUAL, "类型应为EQUAL");
    }
    ASSERT_STR_EQ(r->entries[0].content, "line1", "内容不匹配");
    ASSERT_STR_EQ(r->entries[1].content, "line2", "内容不匹配");
    ASSERT_STR_EQ(r->entries[2].content, "line3", "内容不匹配");

    ASSERT_TRUE(r->entries[0].old_line == 1, "old_line应为1");
    ASSERT_TRUE(r->entries[0].new_line == 1, "new_line应为1");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_basic_change(void) {
    TEST_BEGIN("diff_lines - 基本修改");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "modified", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 4, "应为4条记录");

    ASSERT_TRUE(r->entries[0].type == DIFF_EQUAL, "第1条应为EQUAL");
    ASSERT_TRUE(r->entries[1].type == DIFF_DELETE, "第2条应为DELETE");
    ASSERT_TRUE(r->entries[2].type == DIFF_INSERT, "第3条应为INSERT");
    ASSERT_TRUE(r->entries[3].type == DIFF_EQUAL, "第4条应为EQUAL");

    ASSERT_STR_EQ(r->entries[1].content, "line2", "删除内容应为line2");
    ASSERT_STR_EQ(r->entries[2].content, "modified", "新增内容应为modified");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_pure_insert(void) {
    TEST_BEGIN("diff_lines - 纯新增");
    const char *old[] = {"line1", "line3"};
    const char *new[] = {"line1", "line2", "line3"};

    DiffResult *r = diff_lines(old, 2, new, 3);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 3, "应为3条记录");

    ASSERT_TRUE(r->entries[0].type == DIFF_EQUAL, "第1条应为EQUAL");
    ASSERT_TRUE(r->entries[1].type == DIFF_INSERT, "第2条应为INSERT");
    ASSERT_TRUE(r->entries[2].type == DIFF_EQUAL, "第3条应为EQUAL");
    ASSERT_STR_EQ(r->entries[1].content, "line2", "新增内容应为line2");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_pure_delete(void) {
    TEST_BEGIN("diff_lines - 纯删除");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 2);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 3, "应为3条记录");

    ASSERT_TRUE(r->entries[0].type == DIFF_EQUAL, "第1条应为EQUAL");
    ASSERT_TRUE(r->entries[1].type == DIFF_DELETE, "第2条应为DELETE");
    ASSERT_TRUE(r->entries[2].type == DIFF_EQUAL, "第3条应为EQUAL");
    ASSERT_STR_EQ(r->entries[1].content, "line2", "删除内容应为line2");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_empty_old(void) {
    TEST_BEGIN("diff_lines - 旧文件为空");
    const char *new[] = {"line1", "line2"};

    DiffResult *r = diff_lines(NULL, 0, new, 2);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 2, "应为2条记录");
    ASSERT_TRUE(r->entries[0].type == DIFF_INSERT, "应为INSERT");
    ASSERT_TRUE(r->entries[1].type == DIFF_INSERT, "应为INSERT");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_empty_new(void) {
    TEST_BEGIN("diff_lines - 新文件为空");
    const char *old[] = {"line1", "line2"};

    DiffResult *r = diff_lines(old, 2, NULL, 0);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 2, "应为2条记录");
    ASSERT_TRUE(r->entries[0].type == DIFF_DELETE, "应为DELETE");
    ASSERT_TRUE(r->entries[1].type == DIFF_DELETE, "应为DELETE");

    diff_free(r);
    TEST_PASS();
}

void test_diff_lines_both_empty(void) {
    TEST_BEGIN("diff_lines - 两者都为空");

    DiffResult *r = diff_lines(NULL, 0, NULL, 0);
    ASSERT_TRUE(r != NULL, "结果为NULL");
    ASSERT_TRUE(r->count == 0, "应为0条记录");

    diff_free(r);
    TEST_PASS();
}

/* ============================================================
 * 基础题2: get_diff_stats 测试
 * ============================================================ */

void test_diff_stats_basic(void) {
    TEST_BEGIN("get_diff_stats - 基本统计");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "modified", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    DiffStats s = get_diff_stats(r);

    ASSERT_TRUE(s.added == 1, "added应为1");
    ASSERT_TRUE(s.deleted == 1, "deleted应为1");
    ASSERT_TRUE(s.unchanged == 2, "unchanged应为2");

    diff_free(r);
    TEST_PASS();
}

void test_diff_stats_all_equal(void) {
    TEST_BEGIN("get_diff_stats - 全部相同");
    const char *old[] = {"a", "b", "c"};
    const char *new[] = {"a", "b", "c"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    DiffStats s = get_diff_stats(r);

    ASSERT_TRUE(s.added == 0, "added应为0");
    ASSERT_TRUE(s.deleted == 0, "deleted应为0");
    ASSERT_TRUE(s.unchanged == 3, "unchanged应为3");

    diff_free(r);
    TEST_PASS();
}

void test_diff_stats_all_different(void) {
    TEST_BEGIN("get_diff_stats - 全部不同");
    const char *old[] = {"a", "b", "c"};
    const char *new[] = {"x", "y", "z"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    DiffStats s = get_diff_stats(r);

    ASSERT_TRUE(s.deleted == 3, "deleted应为3");
    ASSERT_TRUE(s.added == 3, "added应为3");
    ASSERT_TRUE(s.unchanged == 0, "unchanged应为0");

    diff_free(r);
    TEST_PASS();
}

/* ============================================================
 * 基础题3: format_unified 测试
 * ============================================================ */

void test_format_unified_basic(void) {
    TEST_BEGIN("format_unified - 基本格式");
    const char *old[] = {"line1", "line2", "line3"};
    const char *new[] = {"line1", "modified", "line3"};

    DiffResult *r = diff_lines(old, 3, new, 3);
    char *output = format_unified(r, "a.txt", "b.txt");

    ASSERT_TRUE(output != NULL, "输出为NULL");

    /* 检查头 */
    ASSERT_TRUE(strstr(output, "--- a.txt") != NULL, "缺少old头");
    ASSERT_TRUE(strstr(output, "+++ b.txt") != NULL, "缺少new头");

    /* 检查hunk头 */
    ASSERT_TRUE(strstr(output, "@@") != NULL, "缺少hunk头");

    /* 检查内容 */
    ASSERT_TRUE(strstr(output, " line1") != NULL, "缺少EQUAL行");
    ASSERT_TRUE(strstr(output, "-line2") != NULL, "缺少DELETE行");
    ASSERT_TRUE(strstr(output, "+modified") != NULL, "缺少INSERT行");
    ASSERT_TRUE(strstr(output, " line3") != NULL, "缺少EQUAL行");

    free(output);
    diff_free(r);
    TEST_PASS();
}

void test_format_unified_no_diff(void) {
    TEST_BEGIN("format_unified - 无差异");
    const char *old[] = {"line1", "line2"};
    const char *new[] = {"line1", "line2"};

    DiffResult *r = diff_lines(old, 2, new, 2);
    char *output = format_unified(r, "a.txt", "b.txt");

    ASSERT_TRUE(output != NULL, "输出为NULL");
    ASSERT_TRUE(strstr(output, "--- a.txt") != NULL, "缺少old头");
    ASSERT_TRUE(strstr(output, "+++ b.txt") != NULL, "缺少new头");

    free(output);
    diff_free(r);
    TEST_PASS();
}

void test_format_unified_empty(void) {
    TEST_BEGIN("format_unified - 空结果");

    char *output = format_unified(NULL, "a.txt", "b.txt");
    ASSERT_TRUE(output != NULL, "输出为NULL");

    free(output);
    TEST_PASS();
}

/* ============================================================
 * 基础题4: diff_words 测试
 * ============================================================ */

void test_diff_words_basic(void) {
    TEST_BEGIN("diff_words - 基本词差异");
    int count = 0;
    WordDiff *w = diff_words("hello world foo", "hello bar foo", &count);

    ASSERT_TRUE(w != NULL, "结果为NULL");
    ASSERT_TRUE(count == 4, "应为4个词");

    ASSERT_TRUE(w[0].type == DIFF_EQUAL, "第1个词应为EQUAL");
    ASSERT_STR_EQ(w[0].word, "hello", "第1个词应为hello");

    ASSERT_TRUE(w[1].type == DIFF_DELETE, "第2个词应为DELETE");
    ASSERT_STR_EQ(w[1].word, "world", "第2个词应为world");

    ASSERT_TRUE(w[2].type == DIFF_INSERT, "第3个词应为INSERT");
    ASSERT_STR_EQ(w[2].word, "bar", "第3个词应为bar");

    ASSERT_TRUE(w[3].type == DIFF_EQUAL, "第4个词应为EQUAL");
    ASSERT_STR_EQ(w[3].word, "foo", "第4个词应为foo");

    words_diff_free(w, count);
    TEST_PASS();
}

void test_diff_words_identical(void) {
    TEST_BEGIN("diff_words - 完全相同");
    int count = 0;
    WordDiff *w = diff_words("hello world", "hello world", &count);

    ASSERT_TRUE(w != NULL, "结果为NULL");
    ASSERT_TRUE(count == 2, "应为2个词");
    ASSERT_TRUE(w[0].type == DIFF_EQUAL, "应为EQUAL");
    ASSERT_TRUE(w[1].type == DIFF_EQUAL, "应为EQUAL");

    words_diff_free(w, count);
    TEST_PASS();
}

void test_diff_words_single_word_change(void) {
    TEST_BEGIN("diff_words - 单词修改");
    int count = 0;
    WordDiff *w = diff_words("foo bar", "foo baz", &count);

    ASSERT_TRUE(w != NULL, "结果为NULL");
    ASSERT_TRUE(count == 3, "应为3个词");
    ASSERT_TRUE(w[0].type == DIFF_EQUAL, "第1个应为EQUAL");
    ASSERT_TRUE(w[1].type == DIFF_DELETE, "第2个应为DELETE");
    ASSERT_TRUE(w[2].type == DIFF_INSERT, "第3个应为INSERT");

    words_diff_free(w, count);
    TEST_PASS();
}

void test_diff_words_empty_lines(void) {
    TEST_BEGIN("diff_words - 空行");
    int count = 0;
    WordDiff *w = diff_words("", "", &count);

    ASSERT_TRUE(w != NULL, "结果为NULL");
    ASSERT_TRUE(count == 0, "应为0个词");

    words_diff_free(w, count);
    TEST_PASS();
}

/* ============================================================
 * 主函数
 * ============================================================ */

int main(void) {
    printf("========================================\n");
    printf("       基础测试 (共22项)\n");
    printf("========================================\n\n");

    printf("【基础题1: diff_lines】\n");
    test_diff_lines_identical();
    test_diff_lines_basic_change();
    test_diff_lines_pure_insert();
    test_diff_lines_pure_delete();
    test_diff_lines_empty_old();
    test_diff_lines_empty_new();
    test_diff_lines_both_empty();

    printf("\n【基础题2: get_diff_stats】\n");
    test_diff_stats_basic();
    test_diff_stats_all_equal();
    test_diff_stats_all_different();

    printf("\n【基础题3: format_unified】\n");
    test_format_unified_basic();
    test_format_unified_no_diff();
    test_format_unified_empty();

    printf("\n【基础题4: diff_words】\n");
    test_diff_words_basic();
    test_diff_words_identical();
    test_diff_words_single_word_change();
    test_diff_words_empty_lines();

    printf("\n========================================\n");
    printf("  结果: %d/%d 通过\n", test_passed, test_count);
    printf("========================================\n");

    return test_passed == test_count ? 0 : 1;
}