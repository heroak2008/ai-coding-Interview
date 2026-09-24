"""
自动化评审脚本 — log-analyzer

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
# 静态分析基类 — log-analyzer 专属
# ============================================================

class LogAnalyzerBaseChecker(BaseChecker):
    """log-analyzer 语言无关的检查逻辑"""

    COMMANDS = [
        ("summary", "summary 命令已实现"),
        ("top",     "top 命令已实现"),
        ("errors",  "errors 命令已实现"),
        ("stats",   "stats 命令已实现"),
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

class PythonChecker(LogAnalyzerBaseChecker):
    # 禁用的数据处理/日志解析库（禁库政策）——本题考核手写日志解析与聚合
    LIB_PATTERNS = [
        r'\bimport\s+pandas\b',
        r'\bfrom\s+pandas\b',
        r'\bimport\s+polars\b',
        r'\bfrom\s+polars\b',
        r'\bimport\s+duckdb\b',
        r'\bfrom\s+duckdb\b',
        r'\bimport\s+pyspark\b',
        r'\bfrom\s+pyspark\b',
        r'\bimport\s+dask\b',
        r'\bfrom\s+dask\b',
        r'\bimport\s+apache_log_parser\b',
        r'\bfrom\s+apache_log_parser\b',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "analyze.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_analyze.py"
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
            "summary": r"def cmd_summary\(",
            "top":     r"def cmd_top\(",
            "errors":  r"def cmd_errors\(",
            "stats":   r"def cmd_stats\(",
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
        has_import = "from storage.logparser import" in self.commands_code or \
                     "from storage import" in self.commands_code
        load_calls = re.findall(
            r'parser\.(load|parse_line)\(',
            self.commands_code,
        )
        if has_import and load_calls:
            unique = set(load_calls)
            return True, f"已导入 parser 并调用 {len(load_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 parser"
        return False, "导入 parser 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "exists" in self.commands_code or "FileNotFoundError" in self.commands_code
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_file_check or has_exit2:
            return True, "包含参数验证或 exit(2)"
        # 预置架构将错误处理集中在 main.py（try/except FileNotFoundError/ValueError），
        # 命令函数通过 parser 异常向上传递即视为利用了集中式校验
        main_code = read_file(self.dir / "main.py") or ""
        if "FileNotFoundError" in main_code and "parser.load(" in self.commands_code:
            return True, "利用 main.py 集中式错误处理（parser 异常上抛）"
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
            r'total=|unique_ips=|errors=',  # summary format
            r'%\)',                        # stats percentage
            r'Top |Rank|排名',             # top ranking header
            r'No error requests|No requests found',  # empty result message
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
        # 4 个命令各加载 1 个文件属正常用法（4 次），超过才算重复
        load_calls = self.commands_code.count("parser.load(")
        if load_calls > 4:
            return False, f"parser.load 调用 {load_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 open/re.compile 解析日志。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用数据处理/日志解析库导入（{pat}）"
        # 命令处理函数中不应直接调用 open/re.compile 解析日志
        if "open(" in self.commands_code or "re.compile" in self.commands_code:
            return False, "命令文件中发现直接文件操作或日志解析，应通过 parser 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'print\([^)]*错误', self.commands_code)
        return len(errors) >= 1, f"发现 {len(errors)} 处错误消息"

    def _check_file_load_error_handling(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        # Check for try/except handling of FileNotFoundError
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
            "错误请求分析": r'(?:errors|4xx|5xx|is_error)',
            "Top 排行": r'(?:top|--by|--limit|排行)',
            "状态码分布": r'(?:stats|distribution|状态码)',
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

        # 14. F5: summary --by-hour 按小时分布 (3pts)
        evaluate("F5 按小时分布统计", self._check_by_hour, 3)

        # 15. F6: stats --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: errors --status 指定状态码过滤 (3pts)
        evaluate("F7 指定状态码过滤", self._check_status_filter, 3)

        # 17. F8: top --exclude-status (2pts)
        evaluate("F8 排除指定状态码", self._check_exclude_status, 2)

        # 18. F9: JSON Lines 格式支持 (3pts)
        evaluate("F9 JSON Lines 支持", self._check_jsonl_support, 3)

        # 19. F10: 多格式容错 — stderr 警告计数 (2pts)
        evaluate("F10 多格式容错", self._check_malformed_warning, 2)

        # 20. F11: 状态码分组统计 (2pts)
        evaluate("F11 状态码分组统计", self._check_status_groups, 2)

        return results, score

    def _check_malformed_warning(self):
        """F10: 畸形行容错 — 跳过不崩溃且在 stderr 输出累计警告计数。"""
        storage_code = read_file(self.dir / "storage" / "logparser.py") or ""
        has_stderr_warning = "sys.stderr" in storage_code or "sys.stderr" in self.commands_code
        has_skipped_count = "skipped" in storage_code or "跳过" in storage_code or \
            "skipped" in self.commands_code or "警告" in self.commands_code
        if has_stderr_warning and has_skipped_count:
            return True, "畸形行跳过 + stderr 警告计数均已实现"
        if has_stderr_warning or has_skipped_count:
            return False, "stderr 警告或跳过计数只实现了一半"
        return False, "未实现畸形行 stderr 警告计数（F10）"

    def _check_status_groups(self):
        """F11: 状态码分组统计（2xx/3xx/4xx/5xx 占比）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        has_group_labels = all(
            label in self.commands_code for label in ("2xx", "3xx", "4xx", "5xx")
        )
        has_group_logic = bool(re.search(
            r'(?:status\s*//\s*100|status_class|statusClass|分组|group)',
            self.commands_code,
        ))
        if has_group_labels and has_group_logic:
            return True, "2xx/3xx/4xx/5xx 分组标签与占比逻辑均已实现"
        if has_group_labels:
            return False, "有分组标签但未发现分组统计逻辑（如 status // 100）"
        return False, "未实现状态码分组统计（2xx/3xx/4xx/5xx）"

    def _check_by_hour(self):
        """F5: summary --by-hour 按小时分布。需要参数注册 + 命令层小时聚合逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--by-hour" in main_code or "by_hour" in self.commands_code
        has_hour_logic = bool(re.search(
            r'(?:hour_bucket|\.hour\b|strftime\(["\']%H|hour.*count|by_hour)',
            self.commands_code
        ))
        if has_flag and has_hour_logic:
            return True, "--by-hour 参数 + 小时聚合逻辑均已实现"
        if has_flag:
            return False, "有 --by-hour 参数但未发现小时聚合逻辑"
        return False, "未实现 summary --by-hour 按小时分布统计"

    def _check_format_json(self):
        """F6: stats --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--format" in main_code or "format" in self.commands_code
        has_json_output = "json.dumps" in self.commands_code or "json.dumps" in main_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 stats --format json 结构化输出"

    def _check_status_filter(self):
        """F7: errors --status 指定状态码过滤。需要参数注册 + 逗号分隔解析逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--status" in main_code or "status" in self.commands_code
        has_parse_logic = ".split(" in self.commands_code and "status" in self.commands_code
        if has_flag and has_parse_logic:
            return True, "--status 参数 + 状态码列表解析逻辑均已实现"
        if has_flag:
            return False, "有 --status 参数但未发现状态码列表解析逻辑"
        return False, "未实现 errors --status 指定状态码过滤"

    def _check_exclude_status(self):
        """F8: top --exclude-status 排除指定状态码。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "exclude" not in self.commands_code.lower():
            return False, "未实现 --exclude-status"
        if re.search(r'exclude.*(?:split|status)|\.split\(', self.commands_code):
            return True, "已实现 --exclude-status 排除逻辑"
        return True, "检测到 exclude 相关实现"

    def _check_jsonl_support(self):
        """F9: JSON Lines 格式支持。要求存储层扩展（json 解析 + 内容探测分发），
        而非命令层另起解析。"""
        storage_code = read_file(self.dir / "storage" / "logparser.py")
        if not storage_code:
            return False, "存储层文件不存在"
        has_json_parse = "json.loads" in storage_code
        has_detection = bool(re.search(
            r'(?:startswith\(\s*[\'"]\{|\[0\]\s*==\s*[\'"]\{|detect|jsonl|json_line|parse_json)',
            storage_code, re.IGNORECASE,
        ))
        if has_json_parse and has_detection:
            return True, "存储层已实现 JSON 解析 + 格式探测分发"
        if has_json_parse:
            return False, "存储层有 JSON 解析但未发现格式自动探测逻辑"
        # 候选人可能在命令层另起解析（违反要求）
        if self.commands_code and "json.loads" in self.commands_code:
            return False, "JSON 解析写在了命令层 —— 应扩展存储层 LogParser"
        return False, "未实现 JSON Lines 格式支持"


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(LogAnalyzerBaseChecker):
    # 禁用的日志解析库（禁库政策）—— require / import 两种形式
    LIB_PATTERNS = [
        r'require\s*\(\s*["\']clf-parser["\']',
        r'require\s*\(\s*["\']apache-log-parser["\']',
        r'require\s*\(\s*["\']winston["\']',
        r'require\s*\(\s*["\']csv-parse["\']',
        r'from\s+["\']clf-parser["\']',
        r'from\s+["\']apache-log-parser["\']',
        r'from\s+["\']winston["\']',
        r'from\s+["\']csv-parse["\']',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "analyze.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "analyze.test.js"
        self.test_code = read_file(self.test_path)

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "summary": r"function cmdSummary\(",
            "top":     r"function cmdTop\(",
            "errors":  r"function cmdErrors\(",
            "stats":   r"function cmdStats\(",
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
        has_import = 'require("' in self.commands_code and "logparser" in self.commands_code
        load_calls = re.findall(
            r'parser\.(load|parseLine)\(',
            self.commands_code,
        )
        if has_import and load_calls:
            unique = set(load_calls)
            return True, f"已导入 parser 并调用 {len(load_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 parser"
        return False, "导入 parser 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "exists" in self.commands_code
        has_exit2 = "process.exit(2)" in self.commands_code
        # Also check index.js
        index_code = read_file(self.dir / "index.js") or ""
        has_index_exit2 = "process.exit(2)" in index_code
        if has_file_check or has_exit2 or has_index_exit2:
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
            r'total=|uniqueIps=|errors=',    # summary format
            r'%',                            # stats percentage
            r'Top |Rank|排名',               # top ranking header
            r'No error requests|No requests found',  # empty result message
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
        # 4 个命令各加载 1 个文件属正常用法（4 次），超过才算重复
        load_calls = self.commands_code.count("parser.load(")
        if load_calls > 4:
            return False, f"parser.load 调用 {load_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 readFileSync/正则解析日志。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用日志解析库导入（{pat}）"
        # 命令处理函数中不应直接调用 readFileSync/正则解析日志
        if "readFileSync" in self.commands_code or "new RegExp" in self.commands_code:
            return False, "命令文件中发现直接文件操作或日志解析，应通过 parser 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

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
            "错误请求分析": r'(?:errors|4xx|5xx|isError)',
            "Top 排行": r'(?:top|--by|--limit|排行)',
            "状态码分布": r'(?:stats|distribution|状态码)',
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

        # 14. F5: summary --by-hour 按小时分布 (3pts)
        evaluate("F5 按小时分布统计", self._check_by_hour, 3)

        # 15. F6: stats --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: errors --status 指定状态码过滤 (3pts)
        evaluate("F7 指定状态码过滤", self._check_status_filter, 3)

        # 17. F8: top --exclude-status (2pts)
        evaluate("F8 排除指定状态码", self._check_exclude_status, 2)

        # 18. F9: JSON Lines 格式支持 (3pts)
        evaluate("F9 JSON Lines 支持", self._check_jsonl_support, 3)

        # 19. F10: 多格式容错 — stderr 警告计数 (2pts)
        evaluate("F10 多格式容错", self._check_malformed_warning, 2)

        # 20. F11: 状态码分组统计 (2pts)
        evaluate("F11 状态码分组统计", self._check_status_groups, 2)

        return results, score

    def _check_malformed_warning(self):
        """F10: 畸形行容错 — 跳过不崩溃且在 stderr 输出累计警告计数。"""
        storage_code = read_file(self.dir / "storage" / "logparser.js") or ""
        has_stderr_warning = "console.error" in storage_code or "console.error" in self.commands_code or \
            "process.stderr" in storage_code or "process.stderr" in self.commands_code
        has_skipped_count = "skipped" in storage_code or "跳过" in storage_code or \
            "skipped" in self.commands_code or "警告" in self.commands_code
        if has_stderr_warning and has_skipped_count:
            return True, "畸形行跳过 + stderr 警告计数均已实现"
        if has_stderr_warning or has_skipped_count:
            return False, "stderr 警告或跳过计数只实现了一半"
        return False, "未实现畸形行 stderr 警告计数（F10）"

    def _check_status_groups(self):
        """F11: 状态码分组统计（2xx/3xx/4xx/5xx 占比）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        has_group_labels = all(
            label in self.commands_code for label in ("2xx", "3xx", "4xx", "5xx")
        )
        has_group_logic = bool(re.search(
            r'(?:status\s*/\s*100|statusClass|status_class|分组|group)',
            self.commands_code,
        ))
        if has_group_labels and has_group_logic:
            return True, "2xx/3xx/4xx/5xx 分组标签与占比逻辑均已实现"
        if has_group_labels:
            return False, "有分组标签但未发现分组统计逻辑（如 Math.floor(status / 100)）"
        return False, "未实现状态码分组统计（2xx/3xx/4xx/5xx）"

    def _check_by_hour(self):
        """F5: summary --by-hour 按小时分布。需要参数注册 + 命令层小时聚合逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--by-hour" in index_code or "byHour" in self.commands_code
        has_hour_logic = bool(re.search(
            r'(?:hourBucket|getHours\(\)|byHour|hour.*count)',
            self.commands_code
        ))
        if has_flag and has_hour_logic:
            return True, "--by-hour 参数 + 小时聚合逻辑均已实现"
        if has_flag:
            return False, "有 --by-hour 参数但未发现小时聚合逻辑"
        return False, "未实现 summary --by-hour 按小时分布统计"

    def _check_format_json(self):
        """F6: stats --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--format" in index_code or "format" in self.commands_code
        has_json_output = "JSON.stringify" in self.commands_code or "JSON.stringify" in index_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 stats --format json 结构化输出"

    def _check_status_filter(self):
        """F7: errors --status 指定状态码过滤。需要参数注册 + 逗号分隔解析逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        index_code = read_file(self.dir / "index.js") or ""
        has_flag = "--status" in index_code or "status" in self.commands_code
        has_parse_logic = ".split(" in self.commands_code and "status" in self.commands_code
        if has_flag and has_parse_logic:
            return True, "--status 参数 + 状态码列表解析逻辑均已实现"
        if has_flag:
            return False, "有 --status 参数但未发现状态码列表解析逻辑"
        return False, "未实现 errors --status 指定状态码过滤"

    def _check_exclude_status(self):
        """F8: top --exclude-status 排除指定状态码。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "exclude" not in self.commands_code.lower():
            return False, "未实现 --exclude-status"
        if re.search(r'exclude.*(?:split|status)|\.split\(', self.commands_code, re.IGNORECASE):
            return True, "已实现 --exclude-status 排除逻辑"
        return True, "检测到 exclude 相关实现"

    def _check_jsonl_support(self):
        """F9: JSON Lines 格式支持。要求存储层扩展（JSON.parse + 内容探测分发），
        而非命令层另起解析。"""
        storage_code = read_file(self.dir / "storage" / "logparser.js")
        if not storage_code:
            return False, "存储层文件不存在"
        has_json_parse = "JSON.parse" in storage_code
        has_detection = bool(re.search(
            r'(?:startsWith\(\s*[\'"]\{|detect|jsonl|jsonLine|parseJson)',
            storage_code, re.IGNORECASE,
        ))
        if has_json_parse and has_detection:
            return True, "存储层已实现 JSON 解析 + 格式探测分发"
        if has_json_parse:
            return False, "存储层有 JSON 解析但未发现格式自动探测逻辑"
        # 候选人可能在命令层另起解析（违反要求）
        if self.commands_code and "JSON.parse" in self.commands_code:
            return False, "JSON 解析写在了命令层 —— 应扩展存储层 LogParser"
        return False, "未实现 JSON Lines 格式支持"


# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例（含 F9 JSONL / F10 Common / 分桶边界用例）。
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

    # 候选人可能把自定义 runner 替换为 pytest 入口（todo-cli run-40 实际发生）：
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
    if (p / "commands" / "analyze.py").exists():
        return "python"
    if (p / "commands" / "analyze.js").exists():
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
        print("确保 commands/analyze.py 或 commands/analyze.js 存在")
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

    STATIC_MAX_SCORE = 54  # 50 基础项 + F5(3) + F6(2) + F7(3) + F8(2) + F9(3) + F10(2) + F11(2)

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
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)


if __name__ == "__main__":
    main()
