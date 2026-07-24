# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: add — 添加习惯 — `python main.py add --name "背单词" --target 30`
解析参数，调用存储层添加习惯，输出添加结果；同名习惯已存在时输出错误。

### F2: checkin — 打卡 — `python main.py checkin --habit "背单词"`
解析参数，调用存储层记录打卡，输出打卡成功信息；`--date` 默认今天，`--note` 可选。

### F3: checkin 异常处理
处理打卡可能出现的异常情况并输出提示。

### F4: streak — 连续天数 — `python main.py streak --habit "背单词"`
调用存储层计算连续打卡天数并输出；不指定 `--habit` 时显示所有习惯的连续天数。

### F5: streak 全部 — `python main.py streak`
遍历所有习惯，逐一输出连续天数。

### F6: report — 统计报告 — `python main.py report --period week|month`
调用存储层查询打卡记录和完成率，输出指定周期内各习惯的打卡次数和完成率。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempHabitStore` 上下文管理器（创建包含 3 个习惯和若干打卡记录的临时存储）。

`tests/python/` 目录中已提供 4 个基础tests。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。