# Python 代码比对工具 - AI Coding 面试题

> 环境要求: Python 3.10+，仅标准库（推荐双击 setup.cmd 自动校验环境）

> 面试时间：30分钟  
> 语言：Python（仅使用标准库，不依赖第三方库）  
> 工具：候选人可使用AI编程助手进行多轮对话

---

## 项目简介

本项目实现一个代码比对工具，用于比对新旧代码的差异。工具基于LCS（最长公共子序列）算法，支持行级和词级差异比对，并支持多种输出格式。

## 目录结构

```
python-diff-interview/
├── README.md            # 本文件
├── 基础.md              # 4道基础题说明
├── 扩展.md              # 2道扩展题说明
├── 面试官文件/           # 评分标准所在目录（不随候选包分发）
├── src/
│   ├── __init__.py      # 包初始化
│   ├── lcs.py           # LCS算法（已提供，无需修改）
│   ├── diff.py          # 基础题1: 行级差异比对 [TODO]
│   ├── stats.py         # 基础题2: 统计差异信息 [TODO]
│   ├── unified.py       # 基础题3: Unified格式输出 [TODO]
│   ├── words.py         # 基础题4: 词级差异比对 [TODO]
│   ├── html.py          # 扩展题1: HTML格式输出 [TODO]
│   └── similarity.py    # 扩展题2: 相似度计算 [TODO]
└── tests/
    ├── __init__.py      # 包初始化
    ├── test_basic.py    # 基础测试（21项）
    └── test_extended.py # 扩展测试（15项）
```

## 题目概览

### 基础题（100分，4题×25分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/diff.py | diff_lines | 行级差异比对（LCS回溯） |
| 2 | src/stats.py | get_diff_stats | 统计新增/删除/不变行数 |
| 3 | src/unified.py | format_unified | Unified diff格式输出 |
| 4 | src/words.py | diff_words | 词级差异比对 |

### 扩展题（100分，2题×50分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/html.py | format_html | HTML格式输出（含转义） |
| 2 | src/similarity.py | calculate_similarity | 代码相似度计算 |

## 已提供的内容

- **LCS算法实现** (`src/lcs.py`)：最长公共子序列的DP表计算，无需修改
- **数据结构定义** (`src/diff.py`)：DiffType枚举、DiffEntry和DiffStats dataclass
- **测试用例** (`tests/`)：21项基础测试 + 15项扩展测试

## 运行测试

```bash
# 运行基础测试
python -m unittest tests.test_basic -v

# 运行扩展测试
python -m unittest tests.test_extended -v

# 运行全部测试
python -m unittest discover -s tests -v

# 如果安装了 pytest，也可以使用：
python -m pytest tests/ -v
```

## 算法说明

### LCS（最长公共子序列）

LCS算法用于找出两个序列的最长公共子序列。本项目使用动态规划实现：

```python
dp[i][j] = dp[i-1][j-1] + 1                  # 如果 a[i-1] == b[j-1]
         = max(dp[i-1][j], dp[i][j-1])       # 否则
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

1. 仅使用Python标准库（`enum`, `dataclasses`, `html`, `re`, `unittest`），不依赖第三方库
2. 使用 `dataclass` 和 `Enum` 等Python特性简化代码
3. 使用 `html.escape()` 进行HTML转义（标准库）
4. 使用 `str.split()` 进行词法拆分（自动处理连续空格）
5. 题目逐层递进，建议按顺序完成
6. 扩展题依赖基础题的 `diff_lines` 实现