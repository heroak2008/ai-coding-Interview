# Hidden scorer

本目录只供面试官使用，不进入候选包。

```powershell
python ..\scripts\score_candidate.py --candidate-root <候选包目录>
```

协议检查通过脚本化 Mock 替代 `Parser._call_model()`；端到端回归使用本地 Mock HTTP 服务，不访问外部模型、房源 API 或互联网。候选包内测试和面试官端固定回归分别运行、分别报告，再执行未公开的协议变体。

与题库通用评分一致：专项检查 37 分（含测试数量 3 分）+ 动态验收 5 分 = 自动评分 42 分；另由面试官评定 58 分。复用根目录 `auto-judgement/base_checker.py` 的汇总输出，不输出独立的百分制总分或面试通过结论。

- 行为组独立计分，某组失败不影响其他组；正式评分不因基线失败而全题清零。
- 测试总数至少 8 个得 3 分，4–7 个得 1 分，不足 4 个得 0 分；语法无法解析的测试文件不计入。候选包 `tests/` 仅含 Mock 夹具，不预置公开测试文件，全部计入的测试均来自候选人。
- 动态分为 `int(通过测试数 / 总测试数 × 5)`，由 `run_candidate_tests.py --trusted` 运行面试官端固定的 5 项回归并导入候选代码；这两个回归源文件（`tests/test_baseline.py`、`tests/test_end_to_end.py`）不进入候选包。无有效结果得 0 分。
- 专项 case 与候选模块导入各有 20 秒超时；超时按该 case 失败处理，不挂死评分器。
- `baseline` 仅供候选包生成时检查环境，仍要求编译和测试全部通过。

详细分值及人工汇总方式见 [面试官指南](../面试官指南.md#四隐藏评分)。评分器自身回归测试（不进入候选包）：

```powershell
python -B -m unittest discover -s auto-judgement/tests -v
```
