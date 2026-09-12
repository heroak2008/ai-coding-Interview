"""
记账追踪器 (Expense Tracker) - CLI
==================================

本文件为初始框架，已实现基础结构，考生需在此基础上完成考点1-10的功能开发。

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
        return entry


class ExpenseTracker:
    """记账追踪核心引擎"""

    def __init__(self):
        self.entries = {}
        self.budgets = {}
        self.aliases = {}
        self.recurring = []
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
                self.aliases = data.get("aliases", {})
                self.recurring = data.get("recurring", [])

    def _save(self):
        """保存数据到文件 - 已实现基础版本"""
        os.makedirs(DATA_DIR, exist_ok=True)
        data = {
            "entries": [e.to_dict() for e in self.entries.values()],
            "budgets": self.budgets,
            "aliases": self.aliases,
            "recurring": self.recurring,
        }
        # TODO: 考点1 - 修复Bug：data 已构建但未写入文件
        # 提示：检查 _save 方法是否完整执行了数据持久化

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
    def update(self, entry_id, amount=None, category=None, description=None, tags=None, date=None):
        pass

    def get(self, entry_id):
        """获取单条支出 - 已实现"""
        return self.entries.get(entry_id)

    def list_all(self, category=None, start_date=None, end_date=None):
        """列出所有支出 - 已实现，考点4/5需扩展过滤"""
        results = list(self.entries.values())
        # TODO: 考点4 - 如果 category 参数不为 None，按分类过滤（支持别名解析）
        # TODO: 考点5 - 如果 start_date/end_date 不为 None，按日期范围过滤
        return results

    # ========== 考点4: 分类汇总与快捷别名 ==========
    # TODO: 实现 get_all_categories 方法
    # 要求：返回字典 {分类: 总金额}，按金额降序排列
    def get_all_categories(self):
        pass

    # TODO: 实现 set_alias 方法
    # 要求：设置分类别名，如 "吃" → "餐饮"，存储到 self.aliases
    def set_alias(self, alias, category):
        pass

    # TODO: 实现 resolve_category 方法
    # 要求：如果输入是别名则返回对应分类，否则原样返回
    def resolve_category(self, name):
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
    # 要求：为指定分类设置月度预算金额，存储到 self.budgets
    def set_budget(self, category, amount):
        pass

    # TODO: 实现 check_budget 方法
    # 要求：计算指定分类当月已支出，与预算比较
    #   返回 {"spent": 已支出, "budget": 预算, "remaining": 剩余, "over": 是否超支}
    def check_budget(self, category, year=None, month=None):
        pass

    # ========== 考点7: 数据导入导出 ==========
    # TODO: 实现 export_csv 方法
    # 要求：导出为 CSV 格式，列：日期,分类,金额,描述,标签
    def export_csv(self, output_path=None, category=None, start_date=None, end_date=None):
        pass

    # TODO: 实现 import_csv 方法
    # 要求：
    #   - 从 CSV 文件导入支出记录
    #   - 跳过格式错误的行，统计成功/失败数量
    #   - 返回 {"success": N, "failed": N, "errors": [错误信息]}
    def import_csv(self, file_path):
        pass

    # ========== 考点8: 周期性支出管理 ==========
    # TODO: 实现 add_recurring 方法
    # 要求：
    #   - 添加周期性支出定义，如月租、订阅费
    #   - 参数：分类、金额、频率(monthly/weekly)、描述、起始日期
    #   - 存储到 self.recurring 列表
    def add_recurring(self, category, amount, frequency="monthly", description="", start_date=None):
        pass

    # TODO: 实现 generate_recurring 方法
    # 要求：
    #   - 检查所有周期性支出，为到期的生成实际支出记录
    #   - 到期定义：对 monthly 频率，当前自然月未生成过即到期
    #   - 同一自然月内多次调用不重复生成
    #   - 返回本次生成的条目列表
    def generate_recurring(self, up_to_date=None):
        pass

    # TODO: 实现 list_recurring 方法
    # 要求：列出所有周期性支出定义
    def list_recurring(self):
        pass

    # ========== 考点9: 消费趋势分析 ==========
    # TODO: 实现 trend_analysis 方法
    # 要求：返回字典，包含：
    #   - month_over_month: {月份: {"total": 金额, "prev": 上月金额, "change": 环比变化率}}
    #   - category_trend: {分类: {月份: 金额}} 各分类月度趋势
    #   - top_categories: 支出最高的3个分类及占比
    def trend_analysis(self, months=6):
        pass

    # ========== 考点10: 智能记账 ==========
    # TODO: 实现 smart_add 方法
    # 要求：
    #   - 基础：解析 "35 午餐" → amount=35, desc="午餐"
    #   - 进阶：解析 "昨天午饭花了35" → date=昨天, amount=35, desc="午饭"
    #   - 进阶：解析 "打车120" → amount=120, category="交通", desc="打车"
    #   - 进阶：--explain 显示解析过程
    #   - 解析后自动调用 add 方法添加记录
    # 返回格式：{"amount": ..., "category": ..., "description": ..., "date": ...}
    def smart_add(self, text):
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

    # TODO: 考点4 - 取消 categories 子命令的注释
    # subparsers.add_parser("categories", help="查看分类汇总")

    # TODO: 考点4 - 取消 alias 子命令的注释
    # p_alias = subparsers.add_parser("alias", help="分类别名管理")
    # p_alias.add_argument("alias", help="别名")
    # p_alias.add_argument("category", help="对应分类")

    # TODO: 考点5 - 取消 search 子命令的注释
    # p_search = subparsers.add_parser("search", help="搜索支出")
    # p_search.add_argument("--category", help="按分类过滤")
    # p_search.add_argument("--start", help="起始日期")
    # p_search.add_argument("--end", help="结束日期")

    # TODO: 考点6 - 取消 budget 子命令的注释
    # p_budget = subparsers.add_parser("budget", help="预算管理")
    # p_budget.add_argument("category", help="分类")
    # p_budget.add_argument("--set", type=float, metavar="AMOUNT", help="设置预算金额")
    # p_budget.add_argument("--check", action="store_true", help="查看预算使用情况")

    # TODO: 考点7 - 取消 export 子命令的注释
    # p_export = subparsers.add_parser("export", help="导出数据")
    # p_export.add_argument("--format", choices=["csv"], default="csv", help="导出格式")
    # p_export.add_argument("--output", "-o", help="输出文件路径")
    # p_export.add_argument("--category", help="按分类过滤")
    # p_export.add_argument("--start", help="起始日期")
    # p_export.add_argument("--end", help="结束日期")

    # TODO: 考点7 - 取消 import 子命令的注释
    # p_import = subparsers.add_parser("import", help="导入CSV数据")
    # p_import.add_argument("file", help="CSV文件路径")

    # TODO: 考点8 - 取消 recurring 子命令的注释
    # p_rec = subparsers.add_parser("recurring", help="周期性支出管理")
    # p_rec.add_argument("--add", action="store_true", help="添加周期性支出")
    # p_rec.add_argument("--category", help="分类")
    # p_rec.add_argument("--amount", type=float, help="金额")
    # p_rec.add_argument("--freq", choices=["monthly", "weekly"], default="monthly", help="频率")
    # p_rec.add_argument("--desc", default="", help="描述")
    # p_rec.add_argument("--generate", action="store_true", help="生成到期支出")
    # p_rec.add_argument("--list", action="store_true", help="列出所有周期性支出")

    # TODO: 考点9 - 取消 trend 子命令的注释
    # p_trend = subparsers.add_parser("trend", help="消费趋势分析")
    # p_trend.add_argument("--months", type=int, default=6, help="分析最近N个月")
    # p_trend.add_argument("--export", metavar="FILE", help="导出趋势报告")

    # TODO: 考点10 - 取消 smart 子命令的注释
    # p_smart = subparsers.add_parser("smart", help="智能记账（自然语言）")
    # p_smart.add_argument("text", help="自然语言描述，如 '昨天午饭花了35'")
    # p_smart.add_argument("--explain", action="store_true", help="显示解析过程")

    return parser


def handle_command(args, tracker):
    """命令分发处理 - 部分已实现，考生需补充各考点对应的分支"""

    if args.command == "add":
        entry = tracker.add(args.amount, args.category, args.desc, args.tags, args.date)
        print(f"[+] 已添加支出: {entry.id} - {entry.category} ¥{entry.amount:.2f}")

    elif args.command == "delete":
        # TODO: 考点2 - 实现 delete 命令处理
        pass

    elif args.command == "update":
        # TODO: 考点2 - 实现 update 命令处理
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

    elif args.command == "categories":
        # TODO: 考点4 - 实现 categories 命令处理
        pass

    elif args.command == "alias":
        # TODO: 考点4 - 实现 alias 命令处理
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

    elif args.command == "import":
        # TODO: 考点7 - 实现 import 命令处理
        pass

    elif args.command == "recurring":
        # TODO: 考点8 - 实现 recurring 命令处理
        pass

    elif args.command == "trend":
        # TODO: 考点9 - 实现 trend 命令处理
        pass

    elif args.command == "smart":
        # TODO: 考点10 - 实现 smart 命令处理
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
