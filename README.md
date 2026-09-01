# AI Coding Interview 题库

本仓库是一套用于现场 AI Coding 面试的多语言题库，重点评估候选人的需求拆解、代码阅读、AI 协作、实现验证和工程判断能力，而不只考察最终代码是否运行。

## 题目索引

| 题目 | 类型 | 语言 | 评分方式 |
|---|---|---|---|
| Task Manager API | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| Key-Value Store | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| URL Shortener API | REST API | Python, Node.js | 静态检查 + 黑盒验收 |
| Git Analyzer | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| CSV Query | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| JSON Diff | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| Todo CLI | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| Log Analyzer | CLI | Python, Node.js | 静态检查 + 黑盒验收 |
| HTTP Latency Monitor | 增量需求变更 CLI | Python | 隔离候选包 + 分级黑盒评分 |
| Incremental Parser | CLI / 解析器 | Python, Go | 静态检查 + 隐藏验收 |
| Schema Validator | SDK | Python, Go | 静态检查 + 隐藏验收 |
| Communication Tool | 通信与协议 | C, Python | 编译测试 |
| Diff Tool | 算法与格式化 | C, Python | 编译测试 |

机器可读的完整索引位于 [`challenges.json`](challenges.json)，面试流程和观察维度见 [`面试官指南.md`](面试官指南.md)。

## 使用方式

1. 面试官根据技术栈和目标级别选择题目。
2. 只向候选人提供对应的候选项目，不要暴露 `auto-judgement`、`进阶扩展.md` 或模拟面试记录。
3. 候选人先运行基线、阅读已有模型和存储层，再实现 `FEATURES.md` 中的需求。
4. 面试结束后，由面试官在隔离环境运行题目自己的评分入口。
5. 自动评分只覆盖可机器验证部分，最终结论必须结合人工观察。

HTTP Latency Monitor 已提供完整的隔离交付流程：

```powershell
python .\http-latency-monitor\scripts\prepare_candidate.py
python .\http-latency-monitor\scripts\score_candidate.py --candidate-root <候选包目录>
```

其他题目应遵循同样的隔离原则：候选人工作区不得包含隐藏验收脚本，动态功能分不得来自候选人可修改的测试文件。

## 仓库维护

仓库完整性检查由 `.github\workflows\repository-integrity.yml` 执行，包括题目清单、Python/Node.js 语法、Go 编译和 C 编译。贡献规范见 [`CONTRIBUTING.md`](CONTRIBUTING.md)，安全问题报告方式见 [`SECURITY.md`](SECURITY.md)。

本仓库目前未声明开源许可证；在仓库所有者明确许可前，不应假定代码可在仓库之外复制、修改或重新发布。
