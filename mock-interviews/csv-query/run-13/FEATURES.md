# FEATURES.md — 功能完成状态

## F1: select — 选择列

- [x] 基本选择：按逗号分隔列名，输出对齐表格
- [x] 列名校验：未知列名输出错误并 exit(2)

## F2: filter — 条件过滤

- [x] 支持操作符: =, !=, >, <, >=, <=
- [x] 多条件 AND 逻辑
- [x] 数值列按数值比较，非数值列按字符串比较
- [x] 列名校验：未知列名 exit(2)
- [x] 操作符校验：非法操作符 exit(2)

## F3: sort — 按列排序

- [x] 支持 asc/desc 排序
- [x] 数值列按数值大小排序，字符串列按字典序排序
- [x] 列名校验：未知列名 exit(2)

## F4: stats — 列统计

- [x] 全列统计（不传 --column）
- [x] 单列统计（传 --column）
- [x] 数值列：输出 count/min/max/mean + value_counts
- [x] 文本列：输出 count + value_counts
- [x] 列名校验：未知列名 exit(2)

## 边界处理

- [x] 文件不存在: 捕获 FileNotFoundError，输出错误并 exit(1)
- [x] 非法操作符: exit(2)
- [x] 非法列名: exit(2)
- [x] 非法 order: argparse 自动处理

## 测试覆盖

共 13 个测试用例，覆盖所有功能正常路径及边界情况。
