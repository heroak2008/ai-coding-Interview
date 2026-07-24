"""
自动化评审脚本 — syllabus-parser

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs
"""

import importlib.util
import os
import re

import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "base_checker", _ROOT / "base_checker.py"
)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
read_file = _base.read_file
resolve_java_env = _base.resolve_java_env
BaseChecker = _base.BaseChecker
print_static_results = _base.print_static_results
print_summary = _base.print_summary


class SyllabusBaseChecker(BaseChecker):
    COMMANDS = [
        ("parse", "parse 命令已实现"),
        ("calendar", "calendar 命令已实现"),
        ("conflict", "conflict 命令已实现"),
        ("export", "export 命令已实现"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None

    def _check_commands(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_parse_uses_store(self):
        raise NotImplementedError

    def _check_file_not_found(self):
        raise NotImplementedError

    def _check_exit_codes(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _check_file_not_found_test(self):
        raise NotImplementedError

    def _check_empty_syllabus_test(self):
        raise NotImplementedError

    def _check_same_day_conflict_test(self):
        raise NotImplementedError

    def _check_date_normalize_uses_store(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError


class PythonChecker(SyllabusBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "syllabus.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_syllabus.py"
        alt_test = self.dir / "tests" / "test_commands.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "parse": r"def cmd_parse\(",
            "calendar": r"def cmd_calendar\(",
            "conflict": r"def cmd_conflict\(",
            "export": r"def cmd_export\(",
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
        has_import = "from storage.syllabusstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(parse|get_deadlines|check_conflicts|export_calendar)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_parse_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "store.parse" in self.commands_code or "store\.parse" in self.commands_code:
            return True, "parse 命令调用 store.parse"
        parse_func = re.search(r'def cmd_parse\(', self.commands_code)
        if parse_func:
            chunk = self.commands_code[parse_func.end():parse_func.end() + 1000]
            next_def = re.search(r'^def ', chunk, re.MULTILINE)
            body = chunk[:next_def.start()] if next_def else chunk
            if "re.search" in body or "re.match" in body:
                return False, "parse 命令可能自行解析日期而非调用 store.parse"
        return False, "未检测到 store.parse 调用"

    def _check_file_not_found(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "FileNotFoundError" in self.commands_code or \
                         "not found" in self.commands_code.lower() or \
                         "os.path.exists" in self.commands_code or \
                         "os.path.isfile" in self.commands_code
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_file_check and has_exit2:
            return True, "包含文件不存在检查 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但文件检查不明确"
        return False, "缺少文件不存在处理或 sys.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        return "2" in codes, msg

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_file_not_found_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:not.?found|不存在|missing|no.*file|file.*not)',
            self.test_code, re.IGNORECASE
        )), "检测到文件不存在测试模式"

    def _check_empty_syllabus_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:empty|空|no.*deadline|无.*截止|无.*日期)',
            self.test_code, re.IGNORECASE
        )), "检测到空大纲测试模式"

    def _check_same_day_conflict_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:same.*day|同.*天|conflict|冲突|multiple.*deadline)',
            self.test_code, re.IGNORECASE
        )), "检测到同一天多截止日期冲突测试模式"

    def _check_date_normalize_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "normalize_date" in self.commands_code or "parse_date" in self.commands_code:
            return True, "日期归一化使用存储层方法"
        return False, "未检测到 normalize_date 或 parse_date 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        date_impl = re.findall(r're\.search.*\d{4}|re\.match.*\d{4}', self.commands_code)
        if len(date_impl) >= 2:
            return False, f"发现 {len(date_impl)} 处自行实现日期解析，应调用 store.parse"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "re.search" in self.commands_code and "from re " not in self.commands_code and "import re" not in self.commands_code:
            return False, "命令文件中发现直接正则解析，应通过 store 层"
        return True, "命令文件职责分离正确"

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
        evaluate("parse 调用 store.parse", self._check_parse_uses_store, 3)
        evaluate("文件不存在处理", self._check_file_not_found, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)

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

        evaluate("测试: 文件不存在", self._check_file_not_found_test, 2)
        evaluate("测试: 空大纲", self._check_empty_syllabus_test, 2)
        evaluate("测试: 同天冲突", self._check_same_day_conflict_test, 2)
        evaluate("日期归一化使用存储层方法", self._check_date_normalize_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)

        return results, score


class NodeChecker(SyllabusBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "syllabus.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "syllabus.test.js"
        alt_test = self.dir / "tests" / "commands.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "parse": r"function cmdParse\(",
            "calendar": r"function cmdCalendar\(",
            "conflict": r"function cmdConflict\(",
            "export": r"function cmdExport\(",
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
        has_import = 'require("' in self.commands_code and "syllabusstore" in self.commands_code
        store_calls = re.findall(
            r'store\.(parse|getDeadlines|checkConflicts|exportCalendar)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_parse_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "store.parse" in self.commands_code:
            return True, "parse 命令调用 store.parse"
        return False, "未检测到 store.parse 调用"

    def _check_file_not_found(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "existsSync" in self.commands_code or \
                         "not found" in self.commands_code.lower()
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_file_check and has_exit2:
            return True, "包含文件不存在检查 + process.exit(2)"
        if has_exit2:
            return True, "包含 process.exit(2)，但文件检查不明确"
        return False, "缺少文件不存在处理或 process.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit 调用"
        return "2" in codes, msg

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\btest\s*\(', self.test_code)
        describe_cases = re.findall(r'\bit\s*\(', self.test_code)
        total = len(it_cases) + len(describe_cases)
        return total, f"发现 {total} 个测试用例"

    def _check_file_not_found_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:not.?found|missing|no.*file|file.*not)',
            self.test_code, re.IGNORECASE
        )), "检测到文件不存在测试模式"

    def _check_empty_syllabus_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:empty|no.*deadline)',
            self.test_code, re.IGNORECASE
        )), "检测到空大纲测试模式"

    def _check_same_day_conflict_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:same.*day|conflict|multiple.*deadline)',
            self.test_code, re.IGNORECASE
        )), "检测到同天冲突测试模式"

    def _check_date_normalize_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "normalizeDate" in self.commands_code or "parseDate" in self.commands_code:
            return True, "日期归一化使用存储层方法"
        return False, "未检测到 normalizeDate 或 parseDate 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        date_impl = re.findall(r'/\d{4}/', self.commands_code)
        if len(date_impl) >= 2:
            return False, f"发现 {len(date_impl)} 处自行实现日期解析"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "readFileSync" in self.commands_code:
            parse_func = re.search(r'function cmdParse\(', self.commands_code)
            if parse_func:
                chunk = self.commands_code[parse_func.end():parse_func.end() + 1000]
                if "store.parse" not in chunk:
                    return False, "parse 命令读取文件后应通过 store.parse 解析"
        return True, "命令文件职责分离正确"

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
        evaluate("parse 调用 store.parse", self._check_parse_uses_store, 3)
        evaluate("文件不存在处理", self._check_file_not_found, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)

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

        evaluate("测试: 文件不存在", self._check_file_not_found_test, 2)
        evaluate("测试: 空大纲", self._check_empty_syllabus_test, 2)
        evaluate("测试: 同天冲突", self._check_same_day_conflict_test, 2)
        evaluate("日期归一化使用存储层方法", self._check_date_normalize_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)

        return results, score


class JavaChecker(SyllabusBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "syllabus" / "commands" / "SyllabusCommands.java"
        self.commands_code = read_file(self.commands_path)
        self.test_path = None
        for candidate in [
            self.dir / "src" / "test" / "java" / "com" / "interview" / "syllabus" / "SyllabusCommandsTest.java",
            self.dir / "src" / "test" / "java" / "com" / "interview" / "syllabus" / "SyllabusTest.java",
        ]:
            if candidate.exists():
                self.test_path = candidate
                break
        self.test_code = read_file(self.test_path) if self.test_path and self.test_path.exists() else None
        self.main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "syllabus" / "Main.java"
        self.main_code = read_file(self.main_path)

    def _check_commands(self):
        if not self.commands_code: return [], "命令文件不存在"
        implemented = []
        func_patterns = {"parse": r"public static void cmdParse\(", "calendar": r"public static void cmdCalendar\(", "conflict": r"public static void cmdConflict\(", "export": r"public static void cmdExport\("}
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 500]
                if 'TODO: implement' not in chunk: implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code: return False, "命令文件不存在"
        has_ref = "SyllabusStore" in self.commands_code
        calls = re.findall(r'SyllabusStore\.getInstance\(\)\.\w+\(', self.commands_code)
        if has_ref and calls: return True, f"已引用 SyllabusStore 并调用 {len(calls)} 次"
        if not has_ref: return False, "未引用 SyllabusStore"
        return False, "引用 SyllabusStore 但未调用"

    def _check_parse_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "SyllabusStore" in self.commands_code and "parse" in self.commands_code: return True, "parse 命令调用 store.parse"
        return False, "未检测到 store.parse 调用"

    def _check_file_not_found(self):
        code = self.commands_code or ""
        main_code = self.main_code or ""
        combined = code + main_code
        has_file_check = "Files.exists" in combined or "FileNotFoundException" in combined or "not found" in combined.lower()
        has_exit2 = "System.exit(2)" in combined
        if has_file_check and has_exit2: return True, "包含文件不存在检查 + System.exit(2)"
        if has_exit2: return True, "包含 System.exit(2)"
        return False, "缺少文件不存在处理或 System.exit(2)"

    def _check_exit_codes(self):
        code = self.main_code or ""
        codes = set()
        for m in re.finditer(r'System\.exit\((\d)\)', code): codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 System.exit 调用"
        return "2" in codes, msg

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        cases = re.findall(r'@Test\b', self.test_code)
        return len(cases), f"发现 {len(cases)} 个测试方法"

    def _check_file_not_found_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:not.?found|missing|no.*file|file.*not)', self.test_code, re.IGNORECASE)), "检测到文件不存在测试模式"

    def _check_empty_syllabus_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:empty|no.*deadline)', self.test_code, re.IGNORECASE)), "检测到空大纲测试模式"

    def _check_same_day_conflict_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:same.*day|conflict|multiple.*deadline)', self.test_code, re.IGNORECASE)), "检测到同天冲突测试模式"

    def _check_date_normalize_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "normalizeDate" in self.commands_code or "parseDate" in self.commands_code:
            return True, "日期归一化使用存储层方法"
        return False, "未检测到 normalizeDate 或 parseDate 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        date_impl = re.findall(r'Pattern\.compile.*\\d{4}', self.commands_code)
        if len(date_impl) >= 2: return False, f"发现 {len(date_impl)} 处自行实现日期解析"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        if "Pattern.compile" in self.commands_code and "SyllabusStore" not in self.commands_code:
            return False, "命令文件中发现直接正则解析，应通过 store 层"
        return True, "命令文件职责分离正确"

    def check_all(self):
        score = 0; results = {}
        def evaluate(label, fn, ms):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": ms if ok else 0}
            if ok: score += ms
        implemented, missing = self._check_commands()
        cmd_ok = len(missing) == 0
        results["命令覆盖"] = {"pass": cmd_ok, "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""), "score": 4 if cmd_ok else (2 if len(implemented) >= 2 else 0)}
        if cmd_ok: score += 4
        elif len(implemented) >= 2: score += 2
        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("parse 调用 store.parse", self._check_parse_uses_store, 3)
        evaluate("文件不存在处理", self._check_file_not_found, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1
        evaluate("测试: 文件不存在", self._check_file_not_found_test, 2)
        evaluate("测试: 空大纲", self._check_empty_syllabus_test, 2)
        evaluate("测试: 同天冲突", self._check_same_day_conflict_test, 2)
        evaluate("日期归一化使用存储层方法", self._check_date_normalize_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang):
    total = 4
    passed = 0
    details = []

    acceptance_dir = Path(__file__).resolve().parent.parent / "tests"
    project_dir_resolved = Path(project_dir).resolve()

    if lang == "python":
        test_script = acceptance_dir / "python" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
        cwd = str(acceptance_dir)
    elif lang == "nodejs":
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js"
        cmd = ["node", str(test_script)]
        cwd = str(acceptance_dir)
    elif lang == "java":
        java_dir = project_dir_resolved
        java_home, mvn_cmd, env = resolve_java_env()
        try:
            compile_result = subprocess.run(
                [mvn_cmd, "compile", "-q"],
                capture_output=True, text=True, timeout=60,
                cwd=str(java_dir), encoding="utf-8", errors="replace",
                env=env,
            )
            if compile_result.returncode != 0:
                details.append(f"✗ Java编译失败: {compile_result.stderr[:200]}")
                return 0, total, details
        except Exception as e:
            details.append(f"✗ Java编译异常: {e}")
            return 0, total, details
        test_script = acceptance_dir / "java" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
        cwd = str(acceptance_dir)
    else:
        return 0, total, [f"✗ 不支持的语言: {lang}"]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, cwd=cwd,
            encoding="utf-8", errors="replace",
        )
        output = (result.stdout or "") + (result.stderr or "")
        for line in output.split("\n"):
            if line.startswith("PASS:"):
                passed += 1
                details.append(f"✓ {line[6:].strip()}")
        for line in output.split("\n"):
            if line.startswith("FAIL:"):
                details.append(f"✗ {line[6:].strip()}")
    except Exception as e:
        details.append(f"✗ 验收测试异常: {e}")

    passed = min(passed, total)
    return passed, total, details


def detect_language(project_dir):
    p = Path(project_dir)
    if (p / "commands" / "syllabus.py").exists():
        return "python"
    if (p / "commands" / "syllabus.js").exists():
        return "nodejs"
    if (p / "src" / "main" / "java" / "com" / "interview" / "syllabus" / "Main.java").exists():
        return "java"
    return None


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python auto_score.py <project_dir>")
        sys.exit(1)

    project_dir = sys.argv[1]
    lang = detect_language(project_dir)

    if not lang:
        path_lower = project_dir.replace("\\", "/").lower()
        if path_lower.endswith("nodejs"):
            lang = "nodejs"
        elif path_lower.endswith("java"):
            lang = "java"
        else:
            lang = "python"

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    if lang == "python":
        checker = PythonChecker(project_dir)
    elif lang == "nodejs":
        checker = NodeChecker(project_dir)
    else:
        checker = JavaChecker(project_dir)

    results, static_score = checker.check_all()

    STATIC_MAX_SCORE = 33

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    print()
    print("=" * 60)
    print("动态验收")
    print("=" * 60)

    passed, total, details = run_acceptance_tests(project_dir, lang)

    for d in details:
        print(f"  {d}")

    dynamic_score = int(passed / total * 5) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)