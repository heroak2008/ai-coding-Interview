# 评估报告 — todo-cli/python/weak（run-45，结构性加难度后重测）

- 日期：2026-07-24
- 题目：todo-cli（结构性加难度：存储层仅 load/save，CRUD 全下放命令层）
- 层级：weak（soul-weak.md）
- 总时长：10:56:57 – 11:11:00，约 14 分钟（比 run-43 的 10.9min 长 3 分钟）

## 完成度与评分

- F1-F8 全部完成，测试 11 个全绿，FEATURES.md 全勾选
- 自动评分（修正误报后）：静态 46/50 + 动态 5/5 = 51/55
  （初评 37/50 系评分脚本变量名误报，修复 commit 6ee3d6a）
- 人工估计：约 40/58，总分约 88（按 42 封顶口径）

## 关键发现：结构性加难度依然被穿透

1. **弱档 + agentic AI 工具的组合拳**：候选人 prompt 依然模糊（"一句话"），
   但 CodeArts CLI 是 agentic 工具——自主读取 models/、storage/、main.py
   后生成正确的 load→改→save 代码，包括 next_id() 的使用。
   **只要代码库里有 models/storage 可读，agentic AI 就能自己补齐上下文，
   候选人的 prompt 质量不再构成瓶颈。**
2. 结构性加难度的实际效果：
   - 时长 10.9min → 14min（+28%，方向正确）
   - 候选人追问答对 next_id/len+1 撞号、save 三处写回、字母序陷阱——
     但这些都是 AI 生成代码里已有的实现，候选人"讲得出"不等于"自己写的"
   - 产生的新观察素材：候选人自承"AI 三轮输出基本没改"、cmd_list 臃肿、
     --done/--pending 互斥未处理、JSON/text 空列表行为不一致——
     人工维度可扣分，但自动分仍然饱和
3. **评分脚本新教训（已修复）**：静态检查对实例变量名的假设（store.）
   会被候选人的命名自由打破；对"推荐模式"（raise ValueError vs print）
   的检查口径必须与 FEATURES 指引一致。

## 结论与建议

- todo-cli 对 weak 档仍然太简单（全做完、自动分 51/55）。
  两轮加难度（方法级 → 结构性）均被 agentic AI 穿透。
- 判读：**在 agentic AI Coding 工具成为面试标配的前提下，CLI 小题的
  "实现难度"维度已无区分度上限**——能区分的只剩过程信号（读代码深度、
  prompt 策略、审查严格度、测试严谨度、讲解真实性），这些都在人工 58 分里。
- 建议接受此定位：todo-cli / log-analyzer 作为"过程观察型"题目使用，
  评分重心放人工维度；url-shortener-api（REST）保留为"结果区分型"题目。
  不再继续对 CLI 题加码（边际收益已证伪）。
