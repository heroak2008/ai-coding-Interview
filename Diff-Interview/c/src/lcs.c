#include "diff.h"

/* ============================================================
 * LCS 算法实现（已提供，候选人无需修改）
 * ============================================================ */

LCSResult* lcs_compute(const char **a, int len_a, const char **b, int len_b) {
    LCSResult *result = (LCSResult*)malloc(sizeof(LCSResult));
    if (!result) return NULL;

    result->rows = len_a + 1;
    result->cols = len_b + 1;

    result->dp = (int**)malloc(sizeof(int*) * result->rows);
    if (!result->dp) {
        free(result);
        return NULL;
    }

    for (int i = 0; i < result->rows; i++) {
        result->dp[i] = (int*)calloc(result->cols, sizeof(int));
        if (!result->dp[i]) {
            for (int k = 0; k < i; k++) free(result->dp[k]);
            free(result->dp);
            free(result);
            return NULL;
        }
    }

    for (int i = 1; i <= len_a; i++) {
        for (int j = 1; j <= len_b; j++) {
            if (strcmp(a[i - 1], b[j - 1]) == 0) {
                result->dp[i][j] = result->dp[i - 1][j - 1] + 1;
            } else {
                int up = result->dp[i - 1][j];
                int left = result->dp[i][j - 1];
                result->dp[i][j] = (up > left) ? up : left;
            }
        }
    }

    return result;
}

void lcs_free(LCSResult *result) {
    if (!result) return;
    for (int i = 0; i < result->rows; i++) {
        free(result->dp[i]);
    }
    free(result->dp);
    free(result);
}

int lcs_length(const LCSResult *result, int i, int j) {
    if (!result || i < 0 || j < 0 ||
        i >= result->rows || j >= result->cols) {
        return 0;
    }
    return result->dp[i][j];
}