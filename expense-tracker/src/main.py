"""
记账追踪器 (Expense Tracker) - CLI
==================================

本文件为初始框架，已实现基础结构，考生需在此基础上完成考点2-10的功能开发。

已实现的功能：
  - CLI框架（argparse子命令路由）
  - 数据模型（ExpenseEntry）
  - 核心引擎（ExpenseTracker）
  - 命令分发（handle_command）
  - add / list 基础命令

考生需要实现的功能见各考点注释中的 TODO 标记。
"""

import argparse
import sys
import os
import json
from datetime import datetime


PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_DIR, "data")
DATA_FILE = os.path.join(DATA_DIR, "expenses.json")


class ExpenseEntry:
    """支出条目模型 - 已完整实现"""

    def __init__(self, amount, category, description="", tags=None, date=None, entry_id=None):
        self.id = entry_id or self._generate_id()
        self.amount = float(amount)
        self.category = category
        self.description = description
        self.tags = tags or []
        self.date = date or datetime.now().strftime("%Y-%m-%d")
        self.created_at = datetime.now().isoformat()
        self.history = []

    @staticmethod
    def _generate_id():
        import uuid
        return str(uuid.uuid4())[:8]

    def to_dict(self):
        return {
            "id": self.id,
            "amount": self.amount,
            "category": self.category,
            "description": self.description,
            "tags": self.tags,
            "date": self.date,
            "created_at": self.created_at,
            "history": self.history,
        }

    @classmethod
    def from_dict(cls, data):
        entry = cls(
            amount=data.get("amount", 0),
            category=data.get("category", "未分类"),
            description=data.get("description", ""),
            tags=data.get("tags", []),
            date=data.get("date"),
            entry_id=data.get("id"),
        )
        entry.created_at = data.get("created_at", entry.created_at)
        entry.history = data.get("history", [])
        return entry


class ExpenseTracker:
    """记账追踪核心引擎"""

    def __init__(self):
        self.entries = {}
        self.budgets = {}
        self._load()

    # ========== 考点3: 数据持久化 ==========
    def _load(self):
        """从文件加载数据 - 已实现基础版本
        TODO: 考点3 - 增加异常处理：
          - JSON 格式错误时程序不崩溃，self.entries 保持为空字典
          - 文件读取失败时程序不崩溃
        """
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("entries", []):
                    entry = ExpenseEntry.from_dict(item)
                    self.entries[entry.id] = entry
                self.budgets = data.get("budgets", {})

    def _save(self):
        """保存数据到文件 - 已实现基础版本"""
        os.makedirs(DATA_DIR, exist_ok=True)
        data = {
            "entries": [e.to_dict() for e in self.entries.values()],
            "budgets": self.budgets,
        }

    # TODO: 考点3 - 实现 _save 方法，将数据保存到 DATA_FILE
    # 要求：
    #   - 自动创建 DATA_DIR 目录（如不存在）
    #   - 使用 json.dump 写入，ensure_ascii=False, indent=2
    #   - 包含 entries 和 budgets 两个顶层字段
    def _save(self):
        pass

    # ========== 考点2: 增删改查 ==========
    def add(self, amount, category, description="", tags=None, date=None):
        """添加支出条目 - 已实现"""
        entry = ExpenseEntry(amount, category, description, tags, date)
        self.entries[entry.id] = entry
        self._save()
        return entry

    # TODO: 考点2 - 实现 delete 方法
    # 要求：
    #   - 如果 entry_id 存在，删除条目并返回 True
    #   - 如果 entry_id 不存在，返回 False
    def delete(self, entry_id):
        pass

    # TODO: 考点2 - 实现 update 方法
    # 要求：
    #   - 如果 entry_id 不存在，返回 None
    #   - 仅更新传入的非 None 字段，未传入的保持不变
    #   - 更新 date 字段格式为 YYYY-MM-DD
    def update(self, entry_id, amount=None, category=None, description=None, tags=None, date=None):
        pass

    def get(self, entry_id):
        """获取单条支出 - 已实现"""
        return self.entries.get(entry_id)

    def list_all(self, category=None, start_date=None, end_date=None):
        """列出所有支出 - 已实现，考点4/5需扩展过滤"""
        results = list(self.entries.values())
        # TODO: 考点4 - 如果 category 参数不为 None，按分类过滤
        # TODO: 考点5 - 如果 start_date/end_date 不为 None，按日期范围过滤
        return results

    # ========== 考点4: 分类与标签 ==========
    # TODO: 实现 get_all_categories 方法
    # 要求：返回字典 {分类: 总金额}，如 {"餐饮": 350.0, "交通": 120.0}
    def get_all_categories(self):
        pass

    # TODO: 实现 search_by_tag 方法
    # 要求：返回 tags 列表中包含指定 tag 的所有条目
    def search_by_tag(self, tag):
        pass

    # TODO: 实现 get_all_tags 方法
    # 要求：返回字典 {标签: 使用次数}
    def get_all_tags(self):
        pass

    # ========== 考点5: 日期范围查询 ==========
    # TODO: 实现 filter_by_date 方法
    # 要求：
    #   - start_date 和 end_date 格式为 "YYYY-MM-DD"
    #   - 返回日期在 [start_date, end_date] 范围内的条目
    #   - 支持只传 start_date 或只传 end_date
    def filter_by_date(self, start_date=None, end_date=None):
        pass

    # ========== 考点6: 预算管理 ==========
    # TODO: 实现 set_budget 方法
    # 要求：
    #   - 为指定分类设置月度预算金额
    #   - 存储到 self.budgets 字典 {分类: 金额}
    def set_budget(self, category, amount):
        pass

    # TODO: 实现 check_budget 方法
    # 要求：
    #   - 计算指定分类当月已支出金额
    #   - 与预算比较，返回 {"spent": 已支出, "budget": 预算, "remaining": 剩余, "over": 是否超支}
    def check_budget(self, category, year=None, month=None):
        pass

    # ========== 考点7: 导出报表 ==========
    # TODO: 实现 export_csv 方法
    # 要求：
    #   - 导出为 CSV 格式，包含列：日期,分类,金额,描述,标签
    #   - output_path 不为 None 时写入文件，否则返回 CSV 字符串
    def export_csv(self, output_path=None, category=None, start_date=None, end_date=None):
        pass

    # TODO: 实现 export_markdown 方法
    # 要求：
    #   - 导出为 Markdown 格式，包含汇总表和明细列表
    #   - output_path 不为 None 时写入文件
    def export_markdown(self, output_path=None, category=None, start_date=None, end_date=None):
        pass

    # ========== 考点8: 交易历史与撤销 ==========
    # TODO: 实现 record_history 方法
    # 要求：在 entry.history 列表中追加一条记录
    #   格式：{"action": action, "timestamp": ..., "old_data": old_data}
    def record_history(self, entry_id, action, old_data=None):
        pass

    # TODO: 实现 get_history 方法
    # 要求：返回 entry.history 列表
    def get_history(self, entry_id):
        pass

    # TODO: 实现 undo 方法
    # 要求：撤销最近一次操作（恢复到 history 中上一条记录的状态）
    def undo(self, entry_id):
        pass

    # ========== 考点9: 统计分析 ==========
    # TODO: 实现 statistics 方法
    # 要求：返回字典，包含：
    #   - total: 总支出
    #   - count: 条目数
    #   - average: 平均每笔
    #   - by_category: {分类: 金额}
    #   - by_month: {月份: 金额}
    #   - top_expenses: 支出最高的5笔
    def statistics(self, start_date=None, end_date=None):
        pass

    # ========== 考点10: 自然语言查询 ==========
    # TODO: 实现 parse_natural_query 方法
    # 要求：
    #   - 基础：解析简单查询，如 "这个月花了多少" → 当月统计
    #   - 进阶：解析带分类的查询，如 "餐饮花了多少" → category="餐饮"
    #   - 进阶：解析带日期的查询，如 "上周交通花了多少" → category="交通", date_range=上周
    #   - 进阶：--explain 显示解析过程
    # 返回格式：{"action": "stats/list", "category": ..., "start_date": ..., "end_date": ...}
    def parse_natural_query(self, query_text):
        pass


def build_cli():
    """构建CLI命令行框架 - 已完整实现"""
    parser = argparse.ArgumentParser(
        prog="expense",
        description="记账追踪器 CLI - Expense Tracker",
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # add - 已实现
    p_add = subparsers.add_parser("add", help="添加支出")
    p_add.add_argument("amount", type=float, help="金额")
    p_add.add_argument("category", help="分类")
    p_add.add_argument("--desc", default="", help="描述")
    p_add.add_argument("--tags", nargs="+", default=[], help="标签")
    p_add.add_argument("--date", help="日期 (YYYY-MM-DD)")

    # TODO: 考点2 - 取消 delete 子命令的注释
    # p_del = subparsers.add_parser("delete", help="删除支出")
    # p_del.add_argument("id", help="条目ID")

    # TODO: 考点2 - 取消 update 子命令的注释
    # p_upd = subparsers.add_parser("update", help="更新支出")
    # p_upd.add_argument("id", help="条目ID")
    # p_upd.add_argument("--amount", type=float, help="新金额")
    # p_upd.add_argument("--category", help="新分类")
    # p_upd.add_argument("--desc", help="新描述")
    # p_upd.add_argument("--tags", nargs="+", help="新标签")
    # p_upd.add_argument("--date", help="新日期")

    # list - 已实现
    p_list = subparsers.add_parser("list", help="列出支出")
    p_list.add_argument("--category", help="按分类过滤")
    p_list.add_argument("--start", help="起始日期 (YYYY-MM-DD)")
    p_list.add_argument("--end", help="结束日期 (YYYY-MM-DD)")

    # TODO: 考点2 - 取消 show 子命令的注释
    # p_show = subparsers.add_parser("show", help="查看支出详情")
    # p_show.add_argument("id", help="条目ID")

    # TODO: 考点4 - 取消 tags 子命令的注释
    # subparsers.add_parser("tags", help="查看所有标签")

    # TODO: 考点4 - 取消 categories 子命令的注释
    # subparsers.add_parser("categories", help="查看所有分类")

    # TODO: 考点5 - 取消 search 子命令的注释
    # p_search = subparsers.add_parser("search", help="搜索支出")
    # p_search.add_argument("--tag", help="按标签搜索")
    # p_search.add_argument("--start", help="起始日期")
    # p_search.add_argument("--end", help="结束日期")

    # TODO: 考点6 - 取消 budget 子命令的注释
    # p_budget = subparsers.add_parser("budget", help="预算管理")
    # p_budget.add_argument("category", help="分类")
    # p_budget.add_argument("--set", type=float, metavar="AMOUNT", help="设置预算金额")
    # p_budget.add_argument("--check", action="store_true", help="查看预算使用情况")

    # TODO: 考点7 - 取消 export 子命令的注释
    # p_export = subparsers.add_parser("export", help="导出报表")
    # p_export.add_argument("--format", choices=["csv", "markdown"], default="csv", help="导出格式")
    # p_export.add_argument("--output", "-o", help="输出文件路径")
    # p_export.add_argument("--category", help="按分类过滤")
    # p_export.add_argument("--start", help="起始日期")
    # p_export.add_argument("--end", help="结束日期")

    # TODO: 考点8 - 取消 history 子命令的注释
    # p_history = subparsers.add_parser("history", help="查看变更历史")
    # p_history.add_argument("id", help="条目ID")

    # TODO: 考点8 - 取消 undo 子命令的注释
    # p_undo = subparsers.add_parser("undo", help="撤销最近操作")
    # p_undo.add_argument("id", help="条目ID")

    # TODO: 考点9 - 取消 stats 子命令的注释
    # p_stats = subparsers.add_parser("stats", help="统计分析")
    # p_stats.add_argument("--chart", choices=["category", "month"], help="生成文本图表")
    # p_stats.add_argument("--start", help="起始日期")
    # p_stats.add_argument("--end", help="结束日期")
    # p_stats.add_argument("--export", metavar="FILE", help="导出统计报告")

    # TODO: 考点10 - 取消 ask 子命令的注释
    # p_ask = subparsers.add_parser("ask", help="自然语言查询")
    # p_ask.add_argument("query", help="自然语言查询语句")
    # p_ask.add_argument("--explain", action="store_true", help="显示解析过程")

    return parser


def handle_command(args, tracker):
    """命令分发处理 - 部分已实现，考生需补充各考点对应的分支"""

    if args.command == "add":
        entry = tracker.add(args.amount, args.category, args.desc, args.tags, args.date)
        # TODO: 考点8 - 取消下面这行注释，记录创建历史
        # tracker.record_history(entry.id, "create")
        print(f"[+] 已添加支出: {entry.id} - {entry.category} ¥{entry.amount:.2f}")

    elif args.command == "delete":
        # TODO: 考点2 - 实现 delete 命令处理
        pass

    elif args.command == "update":
        # TODO: 考点2 - 实现 update 命令处理
        # 提示：考点8 - 更新前记录历史
        pass

    elif args.command == "list":
        entries = tracker.list_all(args.category, args.start, args.end)
        if not entries:
            print("[ ] 暂无支出记录")
        total = 0
        for e in entries:
            tags_str = ", ".join(e.tags) if e.tags else ""
            print(f"  {e.id} | {e.date} | {e.category} | ¥{e.amount:.2f} | {e.description} {tags_str}")
            total += e.amount
        if entries:
            print(f"  合计: ¥{total:.2f} ({len(entries)}笔)")

    elif args.command == "show":
        # TODO: 考点2 - 实现 show 命令处理
        pass

    elif args.command == "tags":
        # TODO: 考点4 - 实现 tags 命令处理
        pass

    elif args.command == "categories":
        # TODO: 考点4 - 实现 categories 命令处理
        pass

    elif args.command == "search":
        # TODO: 考点5 - 实现 search 命令处理
        pass

    elif args.command == "budget":
        # TODO: 考点6 - 实现 budget 命令处理
        pass

    elif args.command == "export":
        # TODO: 考点7 - 实现 export 命令处理
        pass

    elif args.command == "history":
        # TODO: 考点8 - 实现 history 命令处理
        pass

    elif args.command == "undo":
        # TODO: 考点8 - 实现 undo 命令处理
        pass

    elif args.command == "stats":
        # TODO: 考点9 - 实现 stats 命令处理
        pass

    elif args.command == "ask":
        # TODO: 考点10 - 实现 ask 命令处理
        pass

    else:
        print("[!] 未知命令，请使用 -h 查看帮助")


def main():
    parser = build_cli()
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    tracker = ExpenseTracker()
    handle_command(args, tracker)


if __name__ == "__main__":
    main()