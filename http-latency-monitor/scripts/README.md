# 一键运行脚本

所有脚本内部都通过 `$PSScriptRoot` 定位文件，不依赖执行时的当前工作目录。以下示例在本题根目录执行。

## 面试官侧

| 场景 | 命令 |
|---|---|
| 面试前检查基线、单测和评分 | `.\scripts\check-baseline.ps1` |
| 生成统一的 L1–L3 候选包 | `.\scripts\prepare-candidate.ps1` |
| 面试后自动闯关评分 | `.\scripts\score-candidate.ps1` |

打包和验收默认使用题目目录同级的 `candidate-http-latency/`。如需改变位置：

```powershell
.\scripts\prepare-candidate.ps1 -Output D:\interview\candidate-http-latency
.\scripts\score-candidate.ps1 -CandidateRoot D:\interview\candidate-http-latency
```

输出目录已经存在时，打包脚本会停止，不会删除或覆盖已有内容。

`score-candidate.ps1` 默认使用 `auto` 模式，从 baseline 开始逐级评分并输出最高完整通过级别。需要单独复核目标时，可增加 `-Level L1`、`-Level L2` 或 `-Level L3`。

### 正确模拟候选人

题目源目录是面试官使用的题库母版，其中包含黑盒评分器和打包工具，不能直接作为候选人工作区。需要模拟候选人时，应把候选包生成到独立目录，并让 Agent **只打开这个目录**：

```powershell
.\scripts\prepare-candidate.ps1 -Output D:\interview\candidate-http-latency
cd D:\interview\candidate-http-latency
```

候选包中不包含 `auto-judgement/`、`tools/` 或面试官资料。仅仅把当前目录切换到候选包还不够；如果 Agent 的工作区仍覆盖题库母版，它仍可能搜索到隐藏评分器。

## 候选人侧

候选包只带下面两个脚本：

```powershell
.\scripts\check-baseline.ps1
.\scripts\run-change.ps1              # 默认检查 L1
.\scripts\run-change.ps1 -Level L2    # 回跑 L1 后检查 L2
.\scripts\run-change.ps1 -Level L3    # 依次检查 L1、L2、L3
```

`check-baseline.ps1` 一次完成基线运行和单元测试。所有候选人先完成 L1；只有前一关完整通过且有余力时才进入下一关。`run-change.ps1` 已封装对应样例参数，变更实现前运行失败是正常现象。

macOS/Linux 环境继续使用题面中的等价 `python` 命令，不额外维护重复的 Shell 实现。

完整流程分别见：

- 面试官：[面试官指南](../面试官指南.md#面试官运行流程)
- 候选人：[题目说明](../题目说明.md#2-候选人运行流程)
