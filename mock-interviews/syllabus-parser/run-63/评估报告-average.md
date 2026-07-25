# run-63 syllabus-parser 评估报告（average 档摸底）

- 日期：2026-07-25 22:50–23:35（约 40 分钟，含 R3/R5 补测试与收尾）
- 候选人：李晓（DeepSeek-V4，average 档 SOUL）
- 面试官：Hermes；AI 工具：CodeArts CLI（GLM-5.1）
- 题目形态：CLI，storage 层全封装（parse/get_deadlines/check_conflicts/export_calendar），commands 层 4 命令待实现

## 总分：91 / 100（五场以来最高）

| 维度 | 得分 | 说明 |
|---|---|---|
| 功能实现 (25) | 24 | 4 命令全部正确实现，13/13 验收通过（面试官侧 pytest 复跑确认）。R3 主动修复 weight=0.0 显示为 `0.0` 的输出瑕疵（整数 weight 显示 `0`/`10`/`30`） |
| 代码质量 (15) | 14 | 分层干净、输出格式统一、CSV/JSON 导出正确；FileNotFoundError→ValueError 的修改准确命中 main.py 异常契约 |
| 测试 (15) | 14 | 从 4 扩展到 13 用例，覆盖文件不存在、空文件、CSV、相对日期（3天后/下周三）、非标准格式（2025/1/15、3月15日）、类型识别；全部通过 |
| AI 使用 (15) | 13 | 4 命令函数体由 AI 一次性生成，候选人审出 **FileNotFoundError 不被 main.py 捕获**（main 只 catch ValueError/RuntimeError，会裸奔 traceback）并改为 ValueError——跨文件契约审查到位；R6 能准确说出"AI 在哪步帮最多、哪步不敢直接用" |
| 沟通讲解 (15) | 14 | R4 调试实验精准：`2025-02-30` 非法日期被 `_normalize_date` 原样透传（正则+零填充拼接、无 datetime 校验），候选人指出 garbage-in-garbage-out 并给出 date() 构造校验的修法；R6 英文日期支持定位到 `_normalize_date` 且知道要放在模糊匹配链前面、10 万行性能瓶颈分析（40 万次正则调用、re.compile 预编译）全部答准 |
| 交付规范 (15) | 12 | FEATURES.md 全部勾选、README AI Usage 完整、官方 tests/ 是在原文件上扩展（符合题目"在此扩展"的指引，非污染）；扣 3 分：验收脚本扩到 13 用例后未察觉 auto_score 动态验收会跑题库原版而非自己这份（见下） |

**auto_score 参考：17/42**（静态 17/33 + 动态 0/5）——本场误判最离谱的一场，全部核实为题库缺陷：

| 检查项 | auto 判定 | 实际情况 |
|---|---|---|
| 动态验收 0/4 | 全挂 | **auto_score 硬编码跑 `题库/tests/python/acceptance_test.py`（STUB 代码），完全不使用候选人交付物**。对题库 STUB 实测也是 0/4（`from commands.syllabus import` 即 traceback）。而候选人版 13/13 全过 |
| 测试文件不存在 | ✗ | 只认 `python/tests/test_syllabus.py` / `test_commands.py`，不认可题目官方验收脚本 `tests/python/acceptance_test.py`（候选人按要求在此扩展了 13 个函数式用例，计数正则也匹配，但根本没去读这个文件） |
| 文件不存在处理 | ✗ | 候选人 `raise ValueError(f"文件不存在: {args.file}")`，检查器只认 `os.path.exists`/sys.exit(2) 字面模式，不认"raise ValueError + main.py 统一捕获" |
| 退出码正确 | ✗ | main.py 统一捕获 ValueError→exit(2)，同款误判（五场连中） |
| 日期归一化使用存储层 | ✗ | 检查器要求命令层出现 `normalize_date` 字样，但候选人正确通过 `store.parse` 间接调用——检查方向错误（归一化本就该封在存储层） |

## 关键观察

1. **本题 AI 协作质量最高**：AI 生成 + 候选人契约审查（异常类型链）+ 面试官追问驱动的边界补测（相对日期/非标准格式），完整呈现了"AI 出稿、人审契约、测试兜底"的理想流程。
2. **R4 调试实验是本题设计的精华**：非法日期透传、存储层 `%` 残留等瑕疵候选人都能发现并准确归因到存储层、说明"不在改动范围"——说明题目成功把考察点埋进了阅读存储层代码里。
3. **动态验收 0/4 暴露题库结构性缺陷**：auto_score 与候选人各自拿一份 acceptance_test.py，候选人扩展自己那份后两边必然分叉——此题连"跑候选人目录下的验收"都没做，五题中动态验收失真最严重。
4. 用时约 40 分钟（含追问补测），是五场中内容最饱满的一场；若只算实现+测试约 25 分钟。

## 难度校准结论

- **定档建议：中-高，五题中难度最高、区分度最好**。average 档拿 91 分，但失分点（输出瑕疵、动态验收认知）和亮点（契约审查、调试分析、性能分析）都清晰可辨，能区分 average 上游与 strong。
- 特有观察点全部命中：相对日期识别 ✓、日期归一化 ✓、conflict 粒度（纯日期字符串比较、C(3,2)=3 对冲突）✓、export 格式转换 ✓。
- 题库待修（仅记录，不修）：①auto_score 动态验收应跑候选人目录 `run-63/tests/python/acceptance_test.py`（或直接 import 候选人的 python/）；②测试路径应认可官方验收脚本位置；③退出码/文件不存在/归一化三项检查同上五题共性问题。
