"""命令处理函数

TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下命令处理函数。
"""

import sys

from storage.csvstore import store


# ================================================================
# F1: select — 选择列
# ================================================================
def cmd_select(args):
    # TODO: 调用 store.load(args.csv)
    # TODO: 解析 --columns 参数（逗号分隔）
    # TODO: 验证列名存在，不存在则输出错误并 sys.exit(2)
    # TODO: 输出表格（对齐的列）
    print("TODO: implement select command")


# ================================================================
# F2: filter — 条件过滤
# ================================================================
def cmd_filter(args):
    # TODO: 调用 store.load(args.csv)
    # TODO: 解析 --where 条件（格式: "col=val,col2>val2"）
    # TODO: 支持 =, >, <, >=, <= 操作符
    # TODO: 多个条件用 AND 连接
    # TODO: 尝试将 val 转为数字再比较；列名或操作符非法时输出错误并 sys.exit(2)
    # TODO: 输出过滤后的表格
    print("TODO: implement filter command")


# ================================================================
# F3: sort — 按列排序
# ================================================================
def cmd_sort(args):
    # TODO: 调用 store.load(args.csv)
    # TODO: 验证 --by 列名存在，不存在则输出错误并 sys.exit(2)
    # TODO: 按 --by 列排序（--order=asc|desc，默认 asc）
    # TODO: 如果列值可以转为数字，则按数值排序，否则按字符串排序
    # TODO: 输出排序后的表格
    print("TODO: implement sort command")


# ================================================================
# F4: stats — 列统计
# ================================================================
def cmd_stats(args):
    # TODO: 调用 store.load(args.csv)
    # TODO: 如果指定 --column，验证列存在；不指定则对所有列计算
    # TODO: 对数值列：输出 count, min, max, mean (保留2位小数)
    # TODO: 对文本列：输出各值的出现次数
    # TODO: 列名不存在时输出错误并 sys.exit(2)
    print("TODO: implement stats command")
