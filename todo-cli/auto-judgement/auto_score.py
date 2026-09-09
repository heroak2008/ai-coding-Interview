"""
自动化评审脚本 — todo-cli

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 本脚本不需要任何外部依赖（仅标准库）。
"""

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

# ---- 导入共享评分框架 ----
_ROOT = Path(__file__).resolve().parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "base_checker", _ROOT / "auto-judgement" / "base_checker.py"
)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
read_file = _base.read_file
BaseChecker = _base.BaseChecker
print_static_results = _base.print_static_results
print_summary = _base.print_summary


# ============================================================
# 静态分析基类 — todo-cli 专属
# ============================================================

class TodoCliBaseChecker(BaseChecker):
    """todo-cli 语言无关的检查逻辑"""

    COMMANDS = [
        ("add",    "add 命令已实现"),
        ("list",   "list 命令已实现"),
        ("done",   "done 命令已实现"),
        ("remove", "remove 命令已实现"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None

    def _check_commands(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_param_validation(self):
        raise NotImplementedError

    def _check_exit_codes(self):
        raise NotImplementedError

    def _check_formatted_output(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError

    def _check_error_messages(self):
        raise NotImplementedError

    def _check_file_load_error_handling(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(TodoCliBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "todo.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_todo.py"
        if not self.test_path.exists():
            # 候选人可能用其他文件名，或直接扩展项目外 tests/python/acceptance_test.py
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            parent_acceptance = self.dir.parent / "tests" / "python" / "acceptance_test.py"
            if candidates:
                self.test_path = candidates[0]
            elif parent_acceptance.exists():
                self.test_path = parent_acceptance
        self.test_code = read_file(self.test_path)

    def _check_commands(self):
        """检测每个函数体是否仍为 TODO 桩代码。"""
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "add":    r"def cmd_add\(",
            "list":   r"def cmd_list\(",
            "done":   r"def cmd_done\(",
            "remove": r"def cmd_remove\(",
        }
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 800]
                next_def = re.search(r'^def ', chunk, re.MULTILINE)
                body = chunk[:next_def.start()] if next_def else chunk
                if 'TODO: implement' not in body:
                    implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_import = "from storage.todostore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        # 加难度后存储层只提供 load/save：CRUD 全部在命令层组合实现，
        # 正确实现必然同时调用 load()（读）和 save()（写回）。
        # 注意实例变量名不限定为 store（run-45 候选人用 s = TodoStore(...)），
        # 命令层中 .save( 只会来自存储层；.load( 需排除 json.load/loads 的干扰
        load_calls = len(re.findall(r'\.load\(', self.commands_code)) - \
                     len(re.findall(r'json\.loads?\(', self.commands_code))
        save_calls = len(re.findall(r'\.save\(', self.commands_code))
        if has_import and load_calls > 0 and save_calls > 0:
            return True, f"已导入 TodoStore，load 调用 {load_calls} 次、save 调用 {save_calls} 次"
        if not has_import:
            return False, "未导入 TodoStore"
        if load_calls > 0 and save_calls == 0:
            return False, "只调用了 load()，未发现 save() —— 写操作无法持久化"
        return False, "导入 TodoStore 但未调用 load/save"

    def _check_persistence_writeback(self):
        """加难度专项：add/done/remove 三个写命令都需 save() 写回，save 应 >= 3 次。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        save_calls = len(re.findall(r'\.save\(', self.commands_code))
        if save_calls >= 3:
            return True, f"store.save 调用 {save_calls} 次（覆盖 add/done/remove 写回）"
        if save_calls > 0:
            return False, f"store.save 仅调用 {save_calls} 次，可能遗漏了部分写命令的持久化"
        return False, "未发现 store.save 调用 —— 写操作均未持久化"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_id_check = "exists" in self.commands_code or "ValueError" in self.commands_code
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_id_check or has_exit2:
            return True, "包含参数验证或 exit(2)"
        # 预置架构将错误处理集中在 main.py（try/except FileNotFoundError/ValueError），
        # 命令函数通过 store 异常向上传递即视为利用了集中式校验
        main_code = read_file(self.dir / "main.py") or ""
        if "ValueError" in main_code and "store." in self.commands_code:
            return True, "利用 main.py 集中式错误处理（store 异常上抛）"
        return False, "缺少参数验证或 sys.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        # Also check main.py for exit codes
        main_code = read_file(self.dir / "main.py")
        if main_code:
            for m in re.finditer(r'sys\.exit\((\d)\)', main_code):
                codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        return "1" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'Added #|Done #|Removed #',  # 命令确认信息
            r'\[x\]|\[ \]',               # list checkbox 格式
            r'No todos',                  # 空列表/无匹配提示
            r'total=|done=|pending=',     # 统计输出
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 2, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)  # \s* 兼容类方法缩进
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 5 个命令各实例化一次 TodoStore 属正常用法，超过才算重复
        store_inits = self.commands_code.count("TodoStore(")
        if store_inits > 6:
            return False, f"TodoStore 实例化 {store_inits} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 命令处理函数中不应直接读写 JSON 文件
        # （注意："json.dump(" 不匹配 "json.dumps("，后者是 F6 要求的序列化输出，属正常用法）
        if "json.load(" in self.commands_code or "json.dump(" in self.commands_code \
                or "open(" in self.commands_code:
            return False, "命令文件中发现直接文件操作，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'print\([^)]*错误', self.commands_code)
        # FEATURES 推荐 id 不存在时抛 ValueError 由 main.py 集中处理，
        # 该模式与 print 错误消息等价认可（run-45 候选人即此模式）
        raises = re.findall(r'raise ValueError', self.commands_code)
        total = len(errors) + len(raises)
        return total >= 1, f"发现 {len(errors)} 处错误消息 + {len(raises)} 处 ValueError 抛出"

    def _check_file_load_error_handling(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        # Check for try/except handling of file/store errors
        has_try = "try:" in self.commands_code
        has_except = "except" in self.commands_code
        main_code = read_file(self.dir / "main.py") or ""
        has_main_try = "try:" in main_code
        has_main_except = "FileNotFoundError" in main_code or "ValueError" in main_code
        if (has_try and has_except) or (has_main_try and has_main_except):
            return True, "检测到文件加载错误处理"
        return False, "未检测到文件加载错误处理（try/except）"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 命令覆盖
        implemented, missing = self._check_commands()
        cmd_ok = len(missing) == 0
        results["命令覆盖"] = {
            "pass": cmd_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 4 if cmd_ok else (2 if len(implemented) >= 2 else 0),
        }
        if cmd_ok:
            score += 4
        elif len(implemented) >= 2:
            score += 2

        # 2. 存储层对接
        evaluate("存储层对接", self._check_store_usage, 4)

        # 2b. 持久化写回（加难度专项）
        evaluate("持久化写回", self._check_persistence_writeback, 3)

        # 3. 参数验证
        evaluate("参数验证", self._check_param_validation, 3)

        # 4. 退出码正确
        evaluate("退出码正确", self._check_exit_codes, 3)

        # 5. 格式化输出
        evaluate("格式化输出", self._check_formatted_output, 2)

        # 6. 测试用例数量
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"),
            "score": 3 if test_ok else (1 if count >= 4 else 0),
        }
        if test_ok:
            score += 3
        elif count >= 4:
            score += 1

        # 7-9. 测试模式检查
        test_patterns = {
            "持久化验证": r'(?:todos\.json|--file|persistence|持久化|重新加载)',
            "状态过滤": r'(?:--done|--pending|\[x\]|过滤)',
            "优先级": r'(?:priority|优先级|--sort)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        # 10. 无重复逻辑
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        # 11. 模块职责分离
        evaluate("模块职责分离", self._check_module_separation, 2)

        # 12. 清晰错误消息
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # 13. 文件加载错误处理
        evaluate("文件加载错误处理", self._check_file_load_error_handling, 2)

        # 14. F5: 状态过滤 (3pts)
        evaluate("F5 状态过滤", self._check_status_filter, 3)

        # 15. F6: list --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: search 关键词搜索 (3pts)
        evaluate("F7 关键词搜索", self._check_search, 3)

        # 17. F8: 优先级与排序 (2pts)
        evaluate("F8 优先级排序", self._check_priority_sort, 2)

        # 18. F9/F10: edit/clear 扩展命令 (2pts)
        evaluate("F9/F10 扩展命令", self._check_edit_clear, 2)

        return results, score

    def _check_status_filter(self):
        """F5: list --done/--pending 状态过滤。需要参数注册 + 命令层过滤逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = '"--done"' in main_code or '"--pending"' in main_code or \
                   "pending" in self.commands_code
        has_filter_logic = bool(re.search(
            r'(?:if\s+.*\.done|filter\s*\(|\[[^\]]*for[^\]]*if[^\]]*done)',
            self.commands_code
        ))
        if has_flag and has_filter_logic:
            return True, "--done/--pending 参数 + 状态过滤逻辑均已实现"
        if has_flag:
            return False, "有 --done/--pending 参数但未发现状态过滤逻辑"
        return False, "未实现 list 状态过滤"

    def _check_format_json(self):
        """F6: list --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--format" in main_code or "format" in self.commands_code
        has_json_output = "json.dumps" in self.commands_code or "json.dumps" in main_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 list --format json 结构化输出"

    def _check_search(self):
        """F7: search 关键词搜索。需要 cmd_search 实现 + 大小写不敏感匹配逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        match = re.search(r"def cmd_search\(", self.commands_code)
        if not match:
            return False, "未实现 search 命令"
        chunk = self.commands_code[match.end():match.end() + 800]
        if 'TODO: implement' in chunk:
            return False, "search 命令仍为 TODO 桩"
        has_match_logic = bool(re.search(
            r'(?:lower\(\)|casefold|\.title|keyword)',
            chunk
        ))
        if has_match_logic:
            return True, "search 命令 + 关键词匹配逻辑均已实现"
        return False, "search 已实现但未发现关键词匹配逻辑"

    def _check_priority_sort(self):
        """F8: add --priority + list --sort priority。需要参数注册 + 排序逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--priority" in main_code or "--sort" in main_code or \
                   "priority" in self.commands_code
        has_sort_logic = bool(re.search(
            r'(?:sorted\s*\(|\.sort\s*\(|key\s*=)',
            self.commands_code
        ))
        if has_flag and has_sort_logic:
            return True, "--priority/--sort 参数 + 优先级排序逻辑均已实现"
        if has_flag:
            return False, "有 --priority/--sort 参数但未发现排序逻辑"
        return False, "未实现优先级与排序"

    def _check_edit_clear(self):
        """F9/F10: edit/clear 扩展命令。需要 cmd_edit/cmd_clear 实现且非 TODO 桩。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        implemented = []
        for name, pattern in (("edit", r"def cmd_edit\("),
                              ("clear", r"def cmd_clear\(")):
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 800]
                next_def = re.search(r'^def ', chunk, re.MULTILINE)
                body = chunk[:next_def.start()] if next_def else chunk
                if 'TODO: implement' not in body:
                    implemented.append(name)
        if len(implemented) == 2:
            return True, "edit/clear 命令均已实现"
        if implemented:
            return False, f"已实现: {implemented}，缺失另一个"
        return False, "未实现 edit/clear 命令"


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(TodoCliBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "todo.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "todo.test.js"
        self.test_code = read_file(self.test_path)

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "add":    r"function cmdAdd\(",
            "list":   r"function cmdList\(",
            "done":   r"function cmdDone\(",
            "remove": r"function cmdRemove\(",
        }
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 800]
                next_func = re.search(r'^function ', chunk, re.MULTILINE)
                body = chunk[:next_func.start()] if next_func else chunk
                if 'TODO: implement' not in body:
                    implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_import = 'require("' in self.commands_code and "todostore" in self.commands_code
        # 加难度后存储层只提供 load/save：CRUD 全部在命令层组合实现，
        # 正确实现必然同时调用 load()（读）和 save()（写回）。
        # 注意实例变量名不限定为 store（run-45 候选人用 s = TodoStore(...)），
        # 命令层中 .save( 只会来自存储层；.load( 需排除 json.load/loads 的干扰
        load_calls = len(re.findall(r'\.load\(', self.commands_code)) - \
                     len(re.findall(r'json\.loads?\(', self.commands_code))
        save_calls = len(re.findall(r'\.save\(', self.commands_code))
        if has_import and load_calls > 0 and save_calls > 0:
            return True, f"已导入 TodoStore，load 调用 {load_calls} 次、save 调用 {save_calls} 次"
        if not has_import:
            return False, "未导入 TodoStore"
        if load_calls > 0 and save_calls == 0:
            return False, "只调用了 load()，未发现 save() —— 写操作无法持久化"
        return False, "导入 TodoStore 但未调用 load/save"

    def _check_persistence_writeback(self):
        """加难度专项：add/done/remove 三个写命令都需 save() 写回，save 应 >= 3 次。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        save_calls = len(re.findall(r'\.save\(', self.commands_code))
        if save_calls >= 3:
            return True, f"store.save 调用 {save_calls} 次（覆盖 add/done/remove 写回）"
        if save_calls > 0:
            return False, f"store.save 仅调用 {save_calls} 次，可能遗漏了部分写命令的持久化"
        return False, "未发现 store.save 调用 —— 写操作均未持久化"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_id_check = "exists" in self.commands_code
        has_exit2 = "process.exit(2)" in self.commands_code
        # Also check index.js
        index_code = read_file(self.dir / "index.js") or ""
        has_index_exit2 = "process.exit(2)" in index_code
        if has_id_check or has_exit2 or has_index_exit2:
            return True, "包含参数验证或 exit(2)"
        return False, "缺少参数验证或 process.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        # Also check index.js
        index_code = read_file(self.dir / "index.js") or ""
        for m in re.finditer(r'process\.exit\((\d)\)', index_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit 调用"
        return "1" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'Added #|Done #|Removed #',  # 命令确认信息
            r'\[x\]|\[ \]',               # list checkbox 格式
            r'No todos',                  # 空列表/无匹配提示
            r'total=|done=|pending=',     # 统计输出
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 2, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\btest\s*\(', self.test_code)
        describe_cases = re.findall(r'\bit\s*\(', self.test_code)
        total = len(it_cases) + len(describe_cases)
        return total, f"发现 {total} 个测试用例"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        store_inits = self.commands_code.count("new TodoStore(")
        if store_inits >= 7:
            return False, f"TodoStore 实例化 {store_inits} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "readFileSync" in self.commands_code or "writeFileSync" in self.commands_code \
                or "JSON.parse" in self.commands_code:
            return False, "命令文件中发现直接文件操作，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 1, f"发现 {len(errors)} 处错误消息"

    def _check_file_load_error_handling(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_try = "try {" in self.commands_code
        has_catch = "catch" in self.commands_code
        index_code = read_file(self.dir / "index.js") or ""
        has_index_try = "try {" in index_code
        has_index_catch = "catch" in index_code
        if (has_try and has_catch) or (has_index_try and has_index_catch):
            return True, "检测到文件加载错误处理"
        return False, "未检测到文件加载错误处理（try/catch）"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 命令覆盖
        implemented, missing = self._check_commands()
        cmd_ok = len(missing) == 0
        results["命令覆盖"] = {
            "pass": cmd_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 4 if cmd_ok else (2 if len(implemented) >= 2 else 0),
        }
        if cmd_ok:
            score += 4
        elif len(implemented) >= 2:
            score += 2

        # 2. 存储层对接
        evaluate("存储层对接", self._check_store_usage, 4)

        # 2b. 持久化写回（加难度专项）
        evaluate("持久化写回", self._check_persistence_writeback, 3)

        # 3. 参数验证
        evaluate("参数验证", self._check_param_validation, 3)

        # 4. 退出码正确
        evaluate("退出码正确", self._check_exit_codes, 3)

        # 5. 格式化输出
        evaluate("格式化输出", self._check_formatted_output, 2)

        # 6. 测试用例数量
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"),
            "score": 3 if test_ok else (1 if count >= 4 else 0),
        }
        if test_ok:
            score += 3
        elif count >= 4:
            score += 1

        # 7-9. 测试模式检查
        test_patterns = {
            "持久化验证": r'(?:todos\.json|--file|persistence|持久化|重新加载)',
            "状态过滤": r'(?:--done|--pending|\[x\]|过滤)',
            "优先级": r'(?:priority|优先级|--sort)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        # 10. 无重复逻辑
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        # 11. 模块职责分离
        evaluate("模块职责分离", self._check_module_separation, 2)

        # 12. 清晰错误消息
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # 13. 文件加载错误处理
        evaluate("文件加载错误处理", self._check_file_load_error_handling, 2)

        # 14. F5: 状态过滤 (3pts)
        evaluate("F5 状态过滤", self._check_status_filter, 3)

        # 15. F6: list --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: search 关键词搜索 (3pts)
        evaluate("F7 关键词搜索", self._check_search, 3)

        # 17. F8: 优先级与排序 (2pts)
        evaluate("F8 优先级排序", self._check_priority_sort, 2)

        # 18. F9/F10: edit/clear 扩展命令 (2pts)
        evaluate("F9/F10 扩展命令", self._check_edit_clear, 2)

        return results, score

    def _check_status_filter(self):
        """F5: list --done/--pending 状态过滤。需要参数注册 + 命令层过滤逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--done" in index_code or "--pending" in index_code or \
                   "pending" in self.commands_code
        has_filter_logic = bool(re.search(
            r'(?:\.filter\s*\(|if\s*\(.*\.done)',
            self.commands_code
        ))
        if has_flag and has_filter_logic:
            return True, "--done/--pending 参数 + 状态过滤逻辑均已实现"
        if has_flag:
            return False, "有 --done/--pending 参数但未发现状态过滤逻辑"
        return False, "未实现 list 状态过滤"

    def _check_format_json(self):
        """F6: list --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--format" in index_code or "format" in self.commands_code
        has_json_output = "JSON.stringify" in self.commands_code or "JSON.stringify" in index_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 list --format json 结构化输出"

    def _check_search(self):
        """F7: search 关键词搜索。需要 cmdSearch 实现 + 大小写不敏感匹配逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        match = re.search(r"function cmdSearch\(", self.commands_code)
        if not match:
            return False, "未实现 search 命令"
        chunk = self.commands_code[match.end():match.end() + 800]
        if 'TODO: implement' in chunk:
            return False, "search 命令仍为 TODO 桩"
        has_match_logic = bool(re.search(
            r'(?:toLowerCase|includes|\.title|keyword)',
            chunk
        ))
        if has_match_logic:
            return True, "search 命令 + 关键词匹配逻辑均已实现"
        return False, "search 已实现但未发现关键词匹配逻辑"

    def _check_priority_sort(self):
        """F8: add --priority + list --sort priority。需要参数注册 + 排序逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--priority" in index_code or "--sort" in index_code or \
                   "priority" in self.commands_code
        has_sort_logic = bool(re.search(
            r'(?:\.sort\s*\(|sortBy|order\s*=)',
            self.commands_code
        ))
        if has_flag and has_sort_logic:
            return True, "--priority/--sort 参数 + 优先级排序逻辑均已实现"
        if has_flag:
            return False, "有 --priority/--sort 参数但未发现排序逻辑"
        return False, "未实现优先级与排序"

    def _check_edit_clear(self):
        """F9/F10: edit/clear 扩展命令。需要 cmdEdit/cmdClear 实现且非 TODO 桩。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        implemented = []
        for name, pattern in (("edit", r"function cmdEdit\("),
                              ("clear", r"function cmdClear\(")):
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 800]
                next_func = re.search(r'^function ', chunk, re.MULTILINE)
                body = chunk[:next_func.start()] if next_func else chunk
                if 'TODO: implement' not in body:
                    implemented.append(name)
        if len(implemented) == 2:
            return True, "edit/clear 命令均已实现"
        if implemented:
            return False, f"已实现: {implemented}，缺失另一个"
        return False, "未实现 edit/clear 命令"


# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例（含 F9 edit、F10 clear、id 复用 BUG 暴露用例）。
    返回 (passed, total, details)"""
    total = 7
    passed = 0
    details = []

    # 功能分只能来自题库侧验收脚本，不能执行候选人可修改的测试文件。
    acceptance_dir = Path(__file__).resolve().parent.parent / "tests"
    if lang == "python":
        test_script = acceptance_dir / "python" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
    else:
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js"
        cmd = ["node", str(test_script)]

    try:
        env = os.environ.copy()
        env["CANDIDATE_PROJECT_DIR"] = str(Path(project_dir).resolve())
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(acceptance_dir),
            env=env,
        )
        output = result.stdout + result.stderr
        # 统计 PASS 数量
        for line in output.split("\n"):
            if line.startswith("PASS:"):
                passed += 1
                details.append(f"✓ {line[6:].strip()}")
        # 统计 FAIL 数量
        for line in output.split("\n"):
            if line.startswith("FAIL:"):
                details.append(f"✗ {line[6:].strip()}")
    except Exception as e:
        details.append(f"✗ tests异常: {e}")

    # 候选人可能把自定义 runner 替换为 pytest 入口（run-40 实际发生）：
    # 此时没有任何 PASS:/FAIL: 行，回退用 pytest 跑同一脚本并解析 "N passed"。
    if lang == "python" and passed == 0 and not any(d.startswith("✗") for d in details):
        venv_py = Path(project_dir).resolve() / "venv" / "bin" / "python"
        pytest_py = str(venv_py) if venv_py.exists() else sys.executable
        try:
            r2 = subprocess.run(
                [pytest_py, "-m", "pytest", str(test_script), "-q", "--tb=no"],
                capture_output=True, text=True, timeout=60, cwd=str(acceptance_dir),
            )
            out2 = r2.stdout + r2.stderr
            m_pass = re.search(r"(\d+) passed", out2)
            m_fail = re.search(r"(\d+) failed", out2)
            n_pass = int(m_pass.group(1)) if m_pass else 0
            n_fail = int(m_fail.group(1)) if m_fail else 0
            details.append(f"（pytest 回退：{n_pass} passed, {n_fail} failed）")
            passed = min(n_pass, total)
        except Exception as e:
            details.append(f"✗ pytest 回退异常: {e}")

    # 确保 passed 不超过 total
    passed = min(passed, total)
    return passed, total, details


# ============================================================
# 语言检测
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "commands" / "todo.py").exists():
        return "python"
    if (p / "commands" / "todo.js").exists():
        return "nodejs"
    return None


# ============================================================
# 主入口
# ============================================================

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    project_dir = sys.argv[1]
    lang = detect_language(project_dir)

    if not lang:
        print(f"错误: 无法识别项目语言 ({project_dir})")
        print("确保 commands/todo.py 或 commands/todo.js 存在")
        sys.exit(1)

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    # ---- 静态分析 ----
    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    checker = PythonChecker(project_dir) if lang == "python" else NodeChecker(project_dir)
    results, static_score = checker.check_all()

    STATIC_MAX_SCORE = 52  # 50 基础项（含持久化写回与 F5-F8） + F9/F10(2)

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    # ---- 动态验收 ----
    print()
    print("=" * 60)
    print("动态验收")
    print("=" * 60)

    passed, total, details = run_acceptance_tests(project_dir, lang)

    for d in details:
        print(f"  {d}")

    dynamic_score = round(passed / total * 5, 1) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    # auto_max=43 对应面试官专用.md 的 auto_score 映射合计（自动43 + 人工57 = 100）
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE, auto_max=43)


if __name__ == "__main__":
    main()
