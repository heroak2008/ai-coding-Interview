# 模拟面试评估报告 — json-diff / Python / 候选人层级：weak（run-6）

- 日期：2026-07-22，工作目录：/root/workspace/interview-session/run-6
- 总时长：**仅 9 分钟**（17:13:48 – 17:22:39）

## 过程信号
- 计划模糊（"先跑通主流程再说"），未提读存储层/验收脚本
- CodeArts 排队+写文件被拒后，转为全部手写（AI 工具使用失败，未尝试调整 prompt 重试）
- 踩中枚举 __str__ 陷阱（输出 DiffType.CHANGED 而非 changed），通过测试失败定位并修复——调试路径正常
- 12 个测试全部写在 tests/python/acceptance_test.py 扩展（未新建文件）
- 发现 exit(1) vs exit(2) 口径问题但未深究；追问回答基本正确（强转比较、退出码、嵌套路径格式）

## 评分
- 自动评分（修复脚本后）：36/42（静态 31/37 扣"清晰错误消息"等；动态 5/5）
- 人工：约 36/58（AI 使用失败无补救、计划无代码阅读环节、但交付质量和追问尚可）
- **总分估算：72/100，初级偏上**

## 校准信号
- weak 档 9 分钟完成基本功能+12 测试，**远超 30 分钟目标的完成度预期**——json-diff 题量明显小于 REST API 类题目，对 weak 档偏简单

## 本场修复的评分脚本问题（已落地）
1. 动态验收原来固定跑题库原始验收脚本（外部项目永远 0/5）→ 改为优先被评项目同级 tests/
2. test_path 只认 tests/test_diff.py → 增加 test_*.py glob 和父目录 acceptance_test.py 回退
3. loader.load ≥3 次判重复误报（4 命令×2 文件=8 次属正常）→ 阈值改为 >8
4. 参数验证检查与预置架构矛盾（main.py 集中处理异常）→ 认可集中式错误处理
5. （连带修复）csv-query/git-analyzer/json-diff 的 _count_test_cases 缩进+转义错误
