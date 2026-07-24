# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: calc — 计算 GPA — `mvn exec:java -Dexec.args="calc"`
调用存储层计算加权平均 GPA 并输出。

### F2: calc 按学期 — `mvn exec:java -Dexec.args="calc --semester 2024-Fall"`
按指定学期过滤后计算 GPA。

### F3: detail — 逐门课展示 — `mvn exec:java -Dexec.args="detail [--semester X]"`
调用存储层获取课程列表，逐门输出课程名、学分、成绩和绩点。

### F4: predict — 预测 GPA — `mvn exec:java -Dexec.args="predict --plan \"OS:4:A,Net:3:B\""`
解析 --plan 参数，调用存储层预测加入计划课程后的 GPA。

### F5: rank — 多学期排序 — `mvn exec:java -Dexec.args="rank"`
调用存储层列出所有学期，逐一计算 GPA 并按 GPA 降序输出。

### F6: rank 输出格式
每个学期输出学期名和 GPA，按 GPA 从高到低排列。

---

## 测试扩展

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。