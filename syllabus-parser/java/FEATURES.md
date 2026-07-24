# 待实现功能清单

> 请阅读现有代码后，按以下需求补全命令处理函数。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: parse — 解析大纲 — `mvn exec:java -Dexec.args="parse --file syllabus.txt"`
读取文件内容，调用存储层解析，输出提取到的截止日期列表。

### F2: parse 指定课程 — `mvn exec:java -Dexec.args="parse --file syllabus.txt --course 数据结构"`
将课程名传入存储层解析方法。

### F3: calendar — 生成日历视图 — `mvn exec:java -Dexec.args="calendar"`
调用存储层获取截止日期，按日期排序输出日历视图。

### F4: conflict — 检测截止日期冲突 — `mvn exec:java -Dexec.args="conflict"`
调用存储层检测同一天有多个截止日期的情况。

### F5: export JSON — `mvn exec:java -Dexec.args="export --format json"`
调用存储层导出为 JSON 格式。

### F6: export CSV — `mvn exec:java -Dexec.args="export --format csv"`
调用存储层导出为 CSV 格式。

---

## 测试扩展

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景。