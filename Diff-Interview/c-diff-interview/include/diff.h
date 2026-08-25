#ifndef DIFF_H
#define DIFF_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ============================================================
 * LCS 相关（已提供实现，候选人无需修改）
 * ============================================================ */

typedef struct {
    int **dp;
    int rows;
    int cols;
} LCSResult;

/* 计算两个字符串序列的最长公共子序列DP表 */
LCSResult* lcs_compute(const char **a, int len_a, const char **b, int len_b);

/* 释放LCS结果 */
void lcs_free(LCSResult *result);

/* 获取dp[i][j]的值 */
int lcs_length(const LCSResult *result, int i, int j);

/* ============================================================
 * 差异类型定义
 * ============================================================ */

typedef enum {
    DIFF_EQUAL,    /* 不变行 */
    DIFF_INSERT,   /* 新增行 */
    DIFF_DELETE    /* 删除行 */
} DiffType;

/* 单条差异记录 */
typedef struct {
    DiffType type;
    char *content;   /* 行内容（动态分配，需free） */
    int old_line;    /* 旧文件行号（从1开始，0表示不存在） */
    int new_line;    /* 新文件行号（从1开始，0表示不存在） */
} DiffEntry;

/* 差异结果 */
typedef struct {
    DiffEntry *entries;
    int count;
} DiffResult;

/* 差异统计 */
typedef struct {
    int added;      /* 新增行数 */
    int deleted;    /* 删除行数 */
    int unchanged;  /* 不变行数 */
} DiffStats;

/* 词级差异 */
typedef struct {
    DiffType type;
    char *word;     /* 词内容（动态分配，需free） */
} WordDiff;

/* ============================================================
 * 基础题 API
 * ============================================================ */

/*
 * 基础题1: 行级差异比对
 * 使用LCS算法找出新旧代码行的差异
 *
 * 参数:
 *   old_lines  - 旧代码行数组
 *   old_count  - 旧代码行数
 *   new_lines  - 新代码行数组
 *   new_count  - 新代码行数
 *
 * 返回: DiffResult指针（需调用diff_free释放），失败返回NULL
 */
DiffResult* diff_lines(const char **old_lines, int old_count,
                       const char **new_lines, int new_count);

/* 释放DiffResult */
void diff_free(DiffResult *result);

/*
 * 基础题2: 统计差异信息
 * 统计DiffResult中的新增、删除、不变行数
 *
 * 参数:
 *   result - diff_lines返回的差异结果
 *
 * 返回: DiffStats结构体
 */
DiffStats get_diff_stats(const DiffResult *result);

/*
 * 基础题3: Unified格式输出
 * 生成类似 GNU diff -u 的 unified 格式输出
 *
 * 参数:
 *   result     - diff_lines返回的差异结果
 *   old_header - 旧文件头标识（如 "a.txt"）
 *   new_header - 新文件头标识（如 "b.txt"）
 *
 * 返回: 动态分配的字符串（需调用free释放），失败返回NULL
 *
 * 输出格式示例:
 *   --- a.txt
 *   +++ b.txt
 *   @@ -1,3 +1,3 @@
 *    line1
 *   -line2
 *   +modified
 *    line3
 */
char* format_unified(const DiffResult *result,
                     const char *old_header, const char *new_header);

/*
 * 基础题4: 词级差异比对
 * 对两行文本进行词级别的差异比对
 * 以空格为分隔符，将每行拆分为词，使用LCS比较词序列
 *
 * 参数:
 *   old_line - 旧行文本
 *   new_line - 新行文本
 *   count    - 输出参数，返回WordDiff数组元素个数
 *
 * 返回: WordDiff数组指针（需调用words_diff_free释放），失败返回NULL
 */
WordDiff* diff_words(const char *old_line, const char *new_line, int *count);

/* 释放WordDiff数组 */
void words_diff_free(WordDiff *words, int count);

/* ============================================================
 * 扩展题 API
 * ============================================================ */

/*
 * 扩展题1: HTML格式输出
 * 将差异结果以HTML格式输出，用颜色标注不同类型
 *   - EQUAL:  黑色
 *   - INSERT: 绿色
 *   - DELETE: 红色
 *
 * 参数:
 *   result - diff_lines返回的差异结果
 *
 * 返回: 动态分配的字符串（需调用free释放），失败返回NULL
 *
 * 输出格式示例:
 *   <html><body><pre>
 *   <span>line1</span>
 *   <span style="color:red">-line2</span>
 *   <span style="color:green">+modified</span>
 *   <span>line3</span>
 *   </pre></body></html>
 */
char* format_html(const DiffResult *result);

/*
 * 扩展题2: 相似度计算
 * 基于LCS计算两段代码的相似度
 *
 * 参数:
 *   old_lines  - 旧代码行数组
 *   old_count  - 旧代码行数
 *   new_lines  - 新代码行数组
 *   new_count  - 新代码行数
 *
 * 返回: 相似度值 0.0 ~ 1.0
 *   公式: lcs_length / max(old_count, new_count)
 *   如果两者都为0，返回1.0
 */
double calculate_similarity(const char **old_lines, int old_count,
                            const char **new_lines, int new_count);

#endif /* DIFF_H */