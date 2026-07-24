# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: calc — 计算 GPA — `python main.py calc`
调用存储层计算加权平均 GPA 并输出。

### F2: calc 按学期 — `python main.py calc --semester 2024-Fall`
按指定学期过滤后计算 GPA。

### F3: detail — 逐门课展示 — `python main.py detail [--semester X]`
调用存储层获取课程列表，逐门输出课程名、学分、成绩和绩点。

### F4: predict — 预测 GPA — `python main.py predict --plan "OS:4:A,Net:3:B"`
解析 --plan 参数，调用存储层预测加入计划课程后的 GPA。

### F5: rank — 多学期排序 — `python main.py rank`
调用存储层列出所有学期，逐一计算 GPA 并按 GPA 降序输出。

### F6: rank 输出格式
每个学期输出学期名和 GPA，按 GPA 从高到低排列。

---

## 测试扩展

`tests/conftest.py` 提供了 `TempGPAStore` 上下文管理器（创建包含 6 门课程的临时存储）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。