"""
自动化评审脚本 — csv-query

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 动态验收需要 Python 在 PATH 中（用于 Python 项目）。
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
# 静态分析基类 — csv-query 专属
# ============================================================

class CsvQueryBaseChecker(BaseChecker):
    """csv-query 语言无关的检查逻辑"""

    COMMANDS = [
        ("select", "select 命令已实现"),
        ("filter", "filter 命令已实现"),
        ("sort",   "sort 命令已实现"),
        ("stats",  "stats 命令已实现"),
        ("group",  "group 命令已实现"),
        ("aggregate", "aggregate 命令已实现"),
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

    def _check_invalid_column_test(self):
        raise NotImplementedError

    def _check_filter_test(self):
        raise NotImplementedError

    def _check_stats_test(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError

    def _check_error_messages(self):
        raise NotImplementedError

    def _check_aggregate_impl(self):
        raise NotImplementedError

    def _check_numeric_sort(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(CsvQueryBaseChecker):
    # 禁用的数据处理库（禁库政策）——本题考核手写 CSV 解析与查询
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
        r'\bimport\s+modin\b',
        r'\bfrom\s+modin\b',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "query.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_query.py"
        if not self.test_path.exists():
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
            "select": r"def cmd_select\(",
            "filter": r"def cmd_filter\(",
            "sort":   r"def cmd_sort\(",
            "stats":  r"def cmd_stats\(",
            "group":  r"def cmd_group\(",
            "aggregate": r"def cmd_aggregate\(",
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
        has_import = "from storage.csvstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(load|get_columns|get_rows)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_column_check = "column" in self.commands_code.lower() and \
                           ("not found" in self.commands_code.lower() or
                            "not in" in self.commands_code.lower())
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_column_check and has_exit2:
            return True, "包含列名验证 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但列名校验不明确"
        return False, "缺少参数验证或 sys.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        return "2" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'print\(.*:.*\d',  # formatted print with numbers
            r'\.02f',           # 2 decimal formatting
            r'ljust|rjust|center',  # alignment
            r'format\(',        # string formatting
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)  # \s* 兼容类方法缩进
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_invalid_column_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return "invalid" in self.test_code.lower() or \
               "nonexistent" in self.test_code.lower() or \
               "not found" in self.test_code.lower(), \
               "检测到无效列名测试模式"

    def _check_filter_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_and = "," in self.test_code and "where" in self.test_code.lower()
        return has_and, "检测到多条件 AND 过滤测试" if has_and else "未检测到多条件过滤测试"

    def _check_stats_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_stats = "min" in self.test_code.lower() and \
                    "max" in self.test_code.lower() and \
                    "mean" in self.test_code.lower()
        return has_stats, "检测到数值统计测试" if has_stats else "未检测到 min/max/mean 测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 检查列名验证是否重复出现
        column_validations = re.findall(
            r'(?:column|col).*(?:not\s+in|not\s+found)',
            self.commands_code,
            re.IGNORECASE,
        )
        if len(column_validations) >= 3:
            return False, f"列名校验重复 {len(column_validations)} 次，建议提取"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 open()/csv.reader 读文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用数据处理库导入（{pat}）"
        # 命令处理函数中不应直接调用 open() 或 csv 模块
        if "open(" in self.commands_code or "csv.reader" in self.commands_code:
            return False, "命令文件中发现直接文件读取，应通过 store 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误消息"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 命令覆盖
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

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("参数验证存在", self._check_param_validation, 3)
        evaluate("退出码正确", self._check_exit_codes, 3)
        evaluate("格式化输出", self._check_formatted_output, 2)

        # 测试数量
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

        evaluate("测试: 无效列名", self._check_invalid_column_test, 2)
        evaluate("测试: 过滤条件", self._check_filter_test, 2)
        evaluate("测试: 数值统计", self._check_stats_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离+禁库", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # F5: group 分组聚合 (3pts)
        evaluate("F5 分组聚合", self._check_group_agg, 3)

        # F6: filter != 操作符 (2pts)
        evaluate("F6 != 操作符", self._check_neq_operator, 2)

        return results, score

    def _check_neq_operator(self):
        """F6: filter 支持 != 操作符（需注意解析顺序防截获）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "!=" not in self.commands_code:
            return False, "未发现 != 操作符支持"
        if not re.search(r'(?:def cmd_filter|function cmdFilter)\s*\(', self.commands_code):
            return False, "filter 命令未实现"
        if "!=" in self.commands_code:
            return True, "filter 已支持 != 操作符"
        return False, "!= 支持不在 filter 命令中"

    def _check_group_agg(self):
        """F5: group --by 分组 + 可选 --agg 聚合（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'(?:def cmd_group|function cmdGroup).*?(?=\n(?:def |function )|\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "group 命令未实现"
        has_grouping = bool(re.search(
            r'(?:defaultdict|setdefault|\.get\(.*\[\]|group.*append|for .* in .*rows|Map\(\))', body
        ))
        has_agg = bool(re.search(r'(?:mean|sum|len|min|max)', body))
        if has_grouping and has_agg:
            return True, "分组与聚合逻辑均已实现"
        if has_grouping:
            return True, "分组逻辑已实现"
        return False, "未发现分组聚合逻辑"


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(CsvQueryBaseChecker):
    # 禁用的 CSV 解析库（禁库政策）—— require / import 两种形式
    LIB_PATTERNS = [
        r'require\s*\(\s*["\']csv-parse["\']',
        r'require\s*\(\s*["\']papaparse["\']',
        r'from\s+["\']csv-parse["\']',
        r'from\s+["\']papaparse["\']',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "query.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "query.test.js"
        self.test_code = read_file(self.test_path)

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "select": r"function cmdSelect\(",
            "filter": r"function cmdFilter\(",
            "sort":   r"function cmdSort\(",
            "stats":  r"function cmdStats\(",
            "group":  r"function cmdGroup\(",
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
        has_import = 'require("' in self.commands_code and "csvstore" in self.commands_code
        store_calls = re.findall(
            r'store\.(load|getColumns|getRows)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_column_check = "column" in self.commands_code.lower() and \
                           ("not found" in self.commands_code.lower() or
                            "includes" in self.commands_code.lower())
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_column_check and has_exit2:
            return True, "包含列名验证 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但列名校验不明确"
        return False, "缺少参数验证或 process.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit 调用"
        return "2" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'\.toFixed\(',          # number formatting
            r'padEnd|padStart',      # alignment
            r'console\.log\(.*\d',   # formatted print with numbers
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\btest\s*\(', self.test_code)
        describe_cases = re.findall(r'\bit\s*\(', self.test_code)
        total = len(it_cases) + len(describe_cases)
        return total, f"发现 {total} 个测试用例"

    def _check_invalid_column_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return "invalid" in self.test_code.lower() or \
               "nonexistent" in self.test_code.lower() or \
               "not found" in self.test_code.lower(), \
               "检测到无效列名测试模式"

    def _check_filter_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_and = "," in self.test_code and "where" in self.test_code.lower()
        return has_and, "检测到多条件 AND 过滤测试" if has_and else "未检测到多条件过滤测试"

    def _check_stats_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_stats = "min" in self.test_code.lower() and \
                    "max" in self.test_code.lower() and \
                    "mean" in self.test_code.lower()
        return has_stats, "检测到数值统计测试" if has_stats else "未检测到 min/max/mean 测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        column_validations = re.findall(
            r'(?:column|col).*(?:includes|indexOf)',
            self.commands_code,
            re.IGNORECASE,
        )
        if len(column_validations) >= 3:
            return False, f"列名校验重复 {len(column_validations)} 次"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 readFileSync 读文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用 CSV 解析库导入（{pat}）"
        if "readFileSync" in self.commands_code or "fs." in self.commands_code:
            return False, "命令文件中发现直接文件读取，应通过 store 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误消息"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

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

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("参数验证存在", self._check_param_validation, 3)
        evaluate("退出码正确", self._check_exit_codes, 3)
        evaluate("格式化输出", self._check_formatted_output, 2)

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

        evaluate("测试: 无效列名", self._check_invalid_column_test, 2)
        evaluate("测试: 过滤条件", self._check_filter_test, 2)
        evaluate("测试: 数值统计", self._check_stats_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离+禁库", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # F5: group 分组聚合 (3pts)
        evaluate("F5 分组聚合", self._check_group_agg, 3)

        # F6: filter != 操作符 (2pts)
        evaluate("F6 != 操作符", self._check_neq_operator, 2)

        return results, score

    def _check_neq_operator(self):
        """F6: filter 支持 != 操作符（需注意解析顺序防截获）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "!=" not in self.commands_code:
            return False, "未发现 != 操作符支持"
        if not re.search(r'(?:def cmd_filter|function cmdFilter)\s*\(', self.commands_code):
            return False, "filter 命令未实现"
        if "!=" in self.commands_code:
            return True, "filter 已支持 != 操作符"
        return False, "!= 支持不在 filter 命令中"

    def _check_group_agg(self):
        """F5: group --by 分组 + 可选 --agg 聚合（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'(?:def cmd_group|function cmdGroup).*?(?=\n(?:def |function )|\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "group 命令未实现"
        has_grouping = bool(re.search(
            r'(?:defaultdict|setdefault|\.get\(.*\[\]|group.*append|for .* in .*rows|Map\(\))', body
        ))
        has_agg = bool(re.search(r'(?:mean|sum|len|min|max)', body))
        if has_grouping and has_agg:
            return True, "分组与聚合逻辑均已实现"
        if has_grouping:
            return True, "分组逻辑已实现"
        return False, "未发现分组聚合逻辑"


# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例。返回 (passed, total, details)"""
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
        for line in output.split("\n"):
            if line.startswith("PASS:"):
                passed += 1
                details.append(f"✓ {line[6:].strip()}")
        for line in output.split("\n"):
            if line.startswith("FAIL:"):
                details.append(f"✗ {line[6:].strip()}")
    except Exception as e:
        details.append(f"✗ tests异常: {e}")

    passed = min(passed, total)
    return passed, total, details


# ============================================================
# 语言检测
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "commands" / "query.py").exists():
        return "python"
    if (p / "commands" / "query.js").exists():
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
        print("确保 commands/query.py 或 commands/query.js 存在")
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

    STATIC_MAX_SCORE = 42  # 37 基础项 + F5(3) + F6(2)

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
