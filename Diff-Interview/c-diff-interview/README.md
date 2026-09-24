# C 代码比对工具 - AI Coding 面试题

> 面试时间：30分钟  
> 语言：C语言（仅使用C标准库，不依赖特殊库函数）  
> 工具：候选人可使用AI编程助手进行多轮对话

---

## 项目简介

本项目实现一个代码比对工具，用于比对新旧代码的差异。工具基于LCS（最长公共子序列）算法，支持行级和词级差异比对，并支持多种输出格式。

## 目录结构

```
c-diff-interview/
├── README.md            # 本文件
├── 基础.md              # 4道基础题说明
├── 扩展.md              # 2道扩展题说明
├── 面试官文件/           # 评分标准所在目录（不随候选包分发）
├── Makefile             # 编译配置
├── include/
│   └── diff.h           # 所有数据结构和API声明
├── src/
│   ├── lcs.c            # LCS算法（已提供，无需修改）
│   ├── diff.c           # 基础题1: 行级差异比对 [TODO]
│   ├── stats.c          # 基础题2: 统计差异信息 [TODO]
│   ├── unified.c        # 基础题3: Unified格式输出 [TODO]
│   ├── words.c          # 基础题4: 词级差异比对 [TODO]
│   ├── html.c           # 扩展题1: HTML格式输出 [TODO]
│   └── similarity.c     # 扩展题2: 相似度计算 [TODO]
└── tests/
    ├── test_basic.c     # 基础测试（17项）
    └── test_extended.c  # 扩展测试（13项）
```

## 题目概览

### 基础题（100分，4题×25分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/diff.c | diff_lines | 行级差异比对（LCS回溯） |
| 2 | src/stats.c | get_diff_stats | 统计新增/删除/不变行数 |
| 3 | src/unified.c | format_unified | Unified diff格式输出 |
| 4 | src/words.c | diff_words | 词级差异比对 |

### 扩展题（100分，2题×50分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/html.c | format_html | HTML格式输出（含转义） |
| 2 | src/similarity.c | calculate_similarity | 代码相似度计算 |

## 已提供的内容

- **LCS算法实现** (`src/lcs.c`)：最长公共子序列的DP表计算，无需修改
- **API框架** (`include/diff.h`)：所有数据结构定义和函数声明
- **测试用例** (`tests/`)：17项基础测试 + 13项扩展测试
- **Makefile**：编译和测试的自动化配置

## 编译与测试

```bash
# 编译所有
make all

# 编译并运行基础测试
make test_basic
./test_basic

# 编译并运行扩展测试
make test_extended
./test_extended

# 运行全部测试
make test

# 清理
make clean
```

## 算法说明

### LCS（最长公共子序列）

LCS算法用于找出两个序列的最长公共子序列。本项目使用动态规划实现：

```
dp[i][j] = dp[i-1][j-1] + 1                  (如果 a[i-1] == b[j-1])
         = max(dp[i-1][j], dp[i][j-1])       (否则)
```

通过回溯DP表，可以生成差异比对结果：
- **EQUAL**：两个序列中相同的元素
- **DELETE**：旧序列中独有的元素
- **INSERT**：新序列中独有的元素

## 评分标准

评分标准由面试官持有，不在候选材料中。

| 等级 | 分数范围 | 说明 |
|------|----------|------|
| A | 180-200 | 全部或几乎全部通过 |
| B | 150-179 | 基础全通过，扩展大部分通过 |
| C | 120-149 | 基础大部分通过 |
| D | <120 | 基础未全部通过 |

## 注意事项

1. 仅使用C标准库（`stdio.h`, `stdlib.h`, `string.h`），不依赖第三方库
2. 注意内存管理：所有动态分配的内存都需要正确释放
3. 使用 `strdup` 复制字符串内容（POSIX标准，大多数编译器支持）
4. 题目逐层递进，建议按顺序完成
5. 扩展题依赖基础题的 `diff_lines` 实现