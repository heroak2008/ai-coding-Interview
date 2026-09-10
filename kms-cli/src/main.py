"""
知识管理系统 (Knowledge Management System) - CLI
==============================================

本文件为初始框架，已实现基础结构，考生需在此基础上完成考点1-10的功能开发。

已实现的功能：
  - CLI框架（argparse子命令路由）
  - 数据模型（KnowledgeEntry）
  - 核心引擎（KnowledgeManager）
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
DATA_FILE = os.path.join(DATA_DIR, "knowledge_base.json")


class KnowledgeEntry:
    """知识条目模型 - 已完整实现"""

    def __init__(self, title, content, tags=None, category=None, entry_id=None):
        self.id = entry_id or self._generate_id()
        self.title = title
        self.content = content
        self.tags = tags or []
        self.category = category or "未分类"
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.related_ids = []
        self.history = []

    @staticmethod
    def _generate_id():
        import uuid
        return str(uuid.uuid4())[:8]

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "tags": self.tags,
            "category": self.category,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "related_ids": self.related_ids,
            "history": self.history,
        }

    @classmethod
    def from_dict(cls, data):
        entry = cls(
            title=data.get("title", ""),
            content=data.get("content", ""),
            tags=data.get("tags", []),
            category=data.get("category", "未分类"),
            entry_id=data.get("id"),
        )
        entry.created_at = data.get("created_at", entry.created_at)
        entry.updated_at = data.get("updated_at", entry.updated_at)
        entry.related_ids = data.get("related_ids", [])
        entry.history = data.get("history", [])
        return entry


class KnowledgeManager:
    """知识管理核心引擎"""

    def __init__(self):
        self.entries = {}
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
                    entry = KnowledgeEntry.from_dict(item)
                    self.entries[entry.id] = entry

    def _save(self):
        """保存数据到文件 - 已实现基础版本"""
        os.makedirs(DATA_DIR, exist_ok=True)
        data = {
            "entries": [e.to_dict() for e in self.entries.values()],
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # TODO: 考点3 - 增强数据持久化的健壮性
    # 要求：在 _save / _load 中增加 try-except，处理 JSONDecodeError 和 IOError
    def _save(self):
        pass


    # ========== 考点2: 增删改查 ==========
    def add(self, title, content, tags=None, category=None):
        """添加知识条目 - 已实现"""
        entry = KnowledgeEntry(title, content, tags, category)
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
    #   - 更新 updated_at 时间戳
    def update(self, entry_id, title=None, content=None, tags=None, category=None):
        pass

    def get(self, entry_id):
        """获取单个知识条目 - 已实现"""
        return self.entries.get(entry_id)

    def list_all(self, category=None):
        """列出所有条目 - 已实现，考点4需扩展 --category 过滤"""
        results = list(self.entries.values())
        # TODO: 考点4 - 如果 category 参数不为 None，按分类过滤结果
        # if category:
        #     results = ...
        return results

    # ========== 考点4: 标签系统 ==========
    # TODO: 实现 search_by_tag 方法
    # 要求：返回 tags 列表中包含指定 tag 的所有条目
    def search_by_tag(self, tag):
        pass

    # TODO: 实现 get_all_tags 方法
    # 要求：返回字典 {标签: 使用次数}，如 {"编程": 3, "数学": 2}
    def get_all_tags(self):
        pass

    # ========== 考点5: 全文搜索 ==========
    # TODO: 实现 search 方法
    # 要求：
    #   - 基础：单关键词搜索，不区分大小写，在标题和内容中搜索
    #   - 进阶：多关键词（空格分隔），AND 逻辑（所有关键词都匹配）
    #   - 进阶：搜索结果按相关度排序（标题匹配权重 > 内容匹配权重）
    #   - 进阶：终端中高亮显示匹配的关键词
    def search(self, keyword):
        pass

    # ========== 考点6: 知识关联 ==========
    # TODO: 实现 relate 方法
    # 要求：
    #   - 双向关联：A 关联 B 则 B 也关联 A
    #   - 不能重复关联
    #   - 不能自关联（id1 == id2）
    #   - ID 不存在时返回 False
    def relate(self, entry_id1, entry_id2):
        pass

    def get_related(self, entry_id):
        """获取关联条目 - 已实现"""
        entry = self.entries.get(entry_id)
        if not entry:
            return []
        return [self.entries[rid] for rid in entry.related_ids if rid in self.entries]

    # ========== 考点7: Markdown导出 ==========
    # TODO: 实现 export_markdown 方法
    # 要求：
    #   - 基础：生成 Markdown 格式字符串（标题H1、元信息、正文、关联链接）
    #   - 进阶：--output 参数时写入文件
    #   - 进阶：--all 批量导出（此功能在 handle_command 中处理）
    def export_markdown(self, entry_id, output_path=None):
        pass

    # ========== 考点8: 版本历史 ==========
    # TODO: 实现 record_history 方法
    # 要求：在 entry.history 列表中追加一条记录
    #   格式：{"action": action, "timestamp": ..., "snapshot": snapshot}
    #   snapshot 为本次操作完成后的字段快照，用于 revert 恢复到该状态
    #   注意：snapshot 不要直接用 entry.to_dict()（其含 history 字段会导致循环引用），
    #         应排除 history 字段，如：
    #         snapshot = {k: v for k, v in entry.to_dict().items() if k != "history"}
    def record_history(self, entry_id, action, old_data=None):
        pass

    # TODO: 实现 get_history 方法
    # 要求：返回 entry.history 列表，entry 不存在时返回空列表
    def get_history(self, entry_id):
        pass

    # ========== 考点9: 统计报表 ==========
    # TODO: 实现 statistics 方法
    # 要求：返回字典，包含：
    #   - total_entries: 总条目数
    #   - categories: {分类: 数量}
    #   - tags: {标签: 数量}（可复用 get_all_tags）
    def statistics(self):
        pass

    # ========== 考点10: 自然语言查询 ==========
    # TODO: 实现 parse_natural_query 方法
    # 要求：
    #   - 基础：解析简单查询，如 "查找关于Python的条目" → 搜索关键词 "Python"
    #   - 进阶：解析带条件的查询，如 "编程分类下的Python条目" → category="编程", keyword="Python"
    #   - 进阶：解析带标签的查询，如 "标签为算法的数学条目" → tag="算法", category="数学"
    #   - 进阶：解析复合查询，如 "最近更新的编程条目" → category="编程", sort="updated_at"
    #   - 进阶：--explain 显示解析过程
    # 返回格式：{"keyword": ..., "category": ..., "tag": ..., "sort": ...}
    def parse_natural_query(self, query_text):
        pass


def build_cli():
    """构建CLI命令行框架 - 已完整实现"""
    parser = argparse.ArgumentParser(
        prog="kms",
        description="知识管理系统 CLI - Knowledge Management System",
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # add - 已实现
    p_add = subparsers.add_parser("add", help="添加知识条目")
    p_add.add_argument("title", help="标题")
    p_add.add_argument("content", help="内容")
    p_add.add_argument("--tags", nargs="+", default=[], help="标签")
    p_add.add_argument("--category", default="未分类", help="分类")

    # TODO: 考点2 - 取消 delete 子命令的注释
    # p_del = subparsers.add_parser("delete", help="删除知识条目")
    # p_del.add_argument("id", help="条目ID")

    # TODO: 考点2 - 取消 update 子命令的注释
    # p_upd = subparsers.add_parser("update", help="更新知识条目")
    # p_upd.add_argument("id", help="条目ID")
    # p_upd.add_argument("--title", help="新标题")
    # p_upd.add_argument("--content", help="新内容")
    # p_upd.add_argument("--tags", nargs="+", help="新标签")
    # p_upd.add_argument("--category", help="新分类")

    # list - 已实现
    p_list = subparsers.add_parser("list", help="列出知识条目")
    p_list.add_argument("--category", help="按分类过滤")

    # TODO: 考点2 - 取消 show 子命令的注释
    # p_show = subparsers.add_parser("show", help="查看知识条目详情")
    # p_show.add_argument("id", help="条目ID")

    # TODO: 考点4 - 取消 tags 子命令的注释
    # subparsers.add_parser("tags", help="查看所有标签")

    # TODO: 考点4 - 取消 search 子命令的注释（--tag 过滤在考点4实现，全文搜索在考点5实现）
    # p_search = subparsers.add_parser("search", help="搜索知识条目")
    # p_search.add_argument("keyword", help="搜索关键词")
    # p_search.add_argument("--tag", help="按标签搜索")

    # TODO: 考点6 - 取消 relate 子命令的注释
    # p_relate = subparsers.add_parser("relate", help="关联知识条目")
    # p_relate.add_argument("id1", help="条目ID 1")
    # p_relate.add_argument("id2", help="条目ID 2")

    # TODO: 考点7 - 取消 export 子命令的注释
    # p_export = subparsers.add_parser("export", help="导出知识条目")
    # p_export.add_argument("id", nargs="?", help="条目ID（与 --all 互斥，--all 时不传）")
    # p_export.add_argument("--output", "-o", help="输出文件路径")
    # p_export.add_argument("--all", action="store_true", help="批量导出所有条目")

    # TODO: 考点8 - 取消 history 子命令的注释
    # p_history = subparsers.add_parser("history", help="查看变更历史")
    # p_history.add_argument("id", help="条目ID")
    # p_history.add_argument("--diff", type=int, help="查看第N次变更的差异")

    # TODO: 考点8 - 取消 revert 子命令的注释
    # p_revert = subparsers.add_parser("revert", help="回滚到历史版本")
    # p_revert.add_argument("id", help="条目ID")
    # p_revert.add_argument("--to", type=int, required=True, help="回滚到第N个版本")

    # TODO: 考点9 - 取消 stats 子命令的注释
    # p_stats = subparsers.add_parser("stats", help="查看统计信息")
    # p_stats.add_argument("--chart", choices=["tag", "category"], help="生成文本柱状图")
    # p_stats.add_argument("--timeline", action="store_true", help="显示创建时间线")
    # p_stats.add_argument("--export", metavar="FILE", help="导出统计报告")

    # TODO: 考点10 - 取消 ask 子命令的注释
    # p_ask = subparsers.add_parser("ask", help="自然语言查询")
    # p_ask.add_argument("query", help="自然语言查询语句")
    # p_ask.add_argument("--explain", action="store_true", help="显示解析过程")

    return parser


def handle_command(args, manager):
    """命令分发处理 - 部分已实现，考生需补充各考点对应的分支"""

    if args.command == "add":
        entry = manager.add(args.title, args.content, args.tags, args.category)
        # TODO: 考点8 - 取消下面这行注释，记录创建历史
        # manager.record_history(entry.id, "create")
        print(f"[+] 已添加知识条目: {entry.id} - {entry.title}")

    elif args.command == "delete":
        # TODO: 考点2 - 实现 delete 命令处理
        # 提示：调用 manager.delete()，成功打印 "[-] 已删除"，失败打印 "[!] 未找到条目"
        pass

    elif args.command == "update":
        # TODO: 考点2 - 实现 update 命令处理
        # 提示：调用 manager.update()，成功打印 "[*] 已更新"，失败打印 "[!] 未找到条目"
        # 提示：考点8 - 更新成功后记录历史 manager.record_history(entry_id, "update")
        #       （snapshot 为更新后的状态，在 update 之后调用）
        pass

    elif args.command == "list":
        entries = manager.list_all(args.category)
        if not entries:
            print("[ ] 暂无知识条目")
        for e in entries:
            tags_str = ", ".join(e.tags) if e.tags else "无"
            print(f"  {e.id} | {e.title} | [{e.category}] | 标签: {tags_str}")

    elif args.command == "show":
        # TODO: 考点2 - 实现 show 命令处理
        # 提示：调用 manager.get()，显示 ID、标题、分类、标签、创建/更新时间、内容
        # 提示：考点6 - 显示关联条目列表
        pass

    elif args.command == "search":
        # TODO: 考点4 - 实现 --tag 搜索分支（调用 manager.search_by_tag()）
        # TODO: 考点5 - 实现全文搜索分支（调用 manager.search()）
        pass

    elif args.command == "relate":
        # TODO: 考点6 - 实现 relate 命令处理
        # 提示：调用 manager.relate()，成功打印 "[~] 已关联"，失败打印 "[!] 关联失败"
        pass

    elif args.command == "export":
        # TODO: 考点7 - 实现 export 命令处理
        # 提示：调用 manager.export_markdown()
        # 提示：如果有 --all 参数，遍历所有条目逐个导出
        pass

    elif args.command == "history":
        # TODO: 考点8 - 实现 history 命令处理
        # 提示：调用 manager.get_history()，显示操作时间线
        # 提示：如果有 --diff 参数，显示第N次变更的字段差异
        pass

    elif args.command == "revert":
        # TODO: 考点8 - 实现 revert 命令处理
        # 提示：revert --to N 将条目恢复到第 N 条历史记录的 snapshot 状态
        #       （N=0 为创建后的初始状态，可回滚后续的 update）
        pass

    elif args.command == "stats":
        # TODO: 考点9 - 实现 stats 命令处理
        # 提示：调用 manager.statistics()，显示统计信息
        # 提示：如果有 --chart 参数，生成文本柱状图
        # 提示：如果有 --timeline 参数，显示创建时间线
        # 提示：如果有 --export 参数，导出报告到文件
        pass

    elif args.command == "ask":
        # TODO: 考点10 - 实现 ask 命令处理
        # 提示：调用 manager.parse_natural_query() 解析自然语言
        # 提示：根据解析结果调用对应的搜索/过滤方法
        # 提示：如果有 --explain 参数，显示解析过程
        pass

    elif args.command == "tags":
        # TODO: 考点4 - 实现 tags 命令处理
        # 提示：调用 manager.get_all_tags()，按使用次数降序显示
        pass

    else:
        print("[!] 未知命令，请使用 -h 查看帮助")


def main():
    parser = build_cli()
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    manager = KnowledgeManager()
    handle_command(args, manager)


if __name__ == "__main__":
    main()
