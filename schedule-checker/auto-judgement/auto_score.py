"""
自动化评审脚本 — schedule-checker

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


class ScheduleBaseChecker(BaseChecker):
    COMMANDS = [
        ("check", "check 命令已实现"),
        ("add", "add 命令已实现"),
        ("free", "free 命令已实现"),
        ("week", "week 命令已实现"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None

    def _check_commands(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_check_uses_store(self):
        raise NotImplementedError

    def _check_time_validation(self):
        raise NotImplementedError

    def _check_exit_codes(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _check_invalid_date_test(self):
        raise NotImplementedError

    def _check_adjacent_time_test(self):
        raise NotImplementedError

    def _check_start_ge_end_test(self):
        raise NotImplementedError

    def _check_date_uses_store(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError


class PythonChecker(ScheduleBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "schedule.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_schedule.py"
        alt_test = self.dir / "tests" / "test_commands.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "check": r"def cmd_check\(",
            "add": r"def cmd_add\(",
            "free": r"def cmd_free\(",
            "week": r"def cmd_week\(",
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
        has_import = "from storage.schedulestore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(add_schedule|check_conflict|find_free_slots|get_schedules|delete_schedule)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_check_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "check_conflict" in self.commands_code:
            return True, "check 命令调用 check_conflict"
        check_func = re.search(r'def cmd_check\(', self.commands_code)
        if check_func:
            chunk = self.commands_code[check_func.end():check_func.end() + 1000]
            next_def = re.search(r'^def ', chunk, re.MULTILINE)
            body = chunk[:next_def.start()] if next_def else chunk
            if "conflict" in body.lower() and "for " in body:
                return False, "check 命令可能自行实现而非调用 check_conflict"
        return False, "未检测到 check_conflict 调用"

    def _check_time_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_format_check = re.search(r'\d{2}:\d{2}', self.commands_code) or \
                           ("time" in self.commands_code.lower() and
                            ("format" in self.commands_code.lower() or "invalid" in self.commands_code.lower()))
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_exit2:
            return True, "包含 exit(2) 错误处理"
        return False, "缺少 sys.exit(2) 错误处理"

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

    def _check_invalid_date_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:invalid|非法|bad).*date|date.*(?:invalid|非法|format)',
            self.test_code, re.IGNORECASE
        )), "检测到非法日期格式测试模式"

    def _check_adjacent_time_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:adjacent|相邻|9:00|not.*conflict|不算.*冲突)',
            self.test_code, re.IGNORECASE
        )), "检测到相邻时段不算冲突测试模式"

    def _check_start_ge_end_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:start.*end|end.*start|开始.*结束|结束.*开始|>=|before)',
            self.test_code, re.IGNORECASE
        )), "检测到开始时间>=结束时间测试模式"

    def _check_date_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "validate_date" in self.commands_code or "parse_date" in self.commands_code:
            return True, "日期校验使用存储层方法"
        return False, "未检测到 validate_date 或 parse_date 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        conflict_impl = re.findall(r'while.*conflict|for.*conflict|start.*<.*end', self.commands_code, re.IGNORECASE)
        if len(conflict_impl) >= 2:
            return False, f"发现 {len(conflict_impl)} 处自行实现冲突检测逻辑，应调用 check_conflict"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "open(" in self.commands_code or "datetime" in self.commands_code:
            if "from datetime" not in self.commands_code and "import datetime" not in self.commands_code:
                return False, "命令文件中发现直接日期操作，应通过 store 层"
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
        evaluate("check 调用 check_conflict", self._check_check_uses_store, 3)
        evaluate("时间格式校验", self._check_time_validation, 3)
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

        evaluate("测试: 非法日期格式", self._check_invalid_date_test, 2)
        evaluate("测试: 相邻时段不算冲突", self._check_adjacent_time_test, 2)
        evaluate("测试: 开始>=结束时间", self._check_start_ge_end_test, 2)
        evaluate("日期校验使用存储层方法", self._check_date_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)

        return results, score


class NodeChecker(ScheduleBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "schedule.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "schedule.test.js"
        alt_test = self.dir / "tests" / "commands.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "check": r"function cmdCheck\(",
            "add": r"function cmdAdd\(",
            "free": r"function cmdFree\(",
            "week": r"function cmdWeek\(",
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
        has_import = 'require("' in self.commands_code and "schedulestore" in self.commands_code
        store_calls = re.findall(
            r'store\.(addSchedule|checkConflict|findFreeSlots|getSchedules|deleteSchedule)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_check_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "checkConflict" in self.commands_code:
            return True, "check 命令调用 checkConflict"
        return False, "未检测到 checkConflict 调用"

    def _check_time_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_exit2:
            return True, "包含 process.exit(2) 错误处理"
        return False, "缺少 process.exit(2) 错误处理"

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

    def _check_invalid_date_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:invalid|bad).*date|date.*(?:invalid|format)',
            self.test_code, re.IGNORECASE
        )), "检测到非法日期格式测试模式"

    def _check_adjacent_time_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:adjacent|9:00|not.*conflict)',
            self.test_code, re.IGNORECASE
        )), "检测到相邻时段不算冲突测试模式"

    def _check_start_ge_end_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:start.*end|end.*start|before|>=)',
            self.test_code, re.IGNORECASE
        )), "检测到开始时间>=结束时间测试模式"

    def _check_date_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "validateDate" in self.commands_code or "parseDate" in self.commands_code:
            return True, "日期校验使用存储层方法"
        return False, "未检测到 validateDate 或 parseDate 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        conflict_impl = re.findall(r'while.*conflict|for.*conflict', self.commands_code, re.IGNORECASE)
        if len(conflict_impl) >= 2:
            return False, f"发现 {len(conflict_impl)} 处自行实现冲突检测逻辑"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "new Date" in self.commands_code and "require" not in self.commands_code:
            return False, "命令文件中发现直接日期操作，应通过 store 层"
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
        evaluate("check 调用 checkConflict", self._check_check_uses_store, 3)
        evaluate("时间格式校验", self._check_time_validation, 3)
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

        evaluate("测试: 非法日期格式", self._check_invalid_date_test, 2)
        evaluate("测试: 相邻时段不算冲突", self._check_adjacent_time_test, 2)
        evaluate("测试: 开始>=结束时间", self._check_start_ge_end_test, 2)
        evaluate("日期校验使用存储层方法", self._check_date_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)

        return results, score


class JavaChecker(ScheduleBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "schedule" / "commands" / "ScheduleCommands.java"
        self.commands_code = read_file(self.commands_path)
        self.test_path = None
        for candidate in [
            self.dir / "src" / "test" / "java" / "com" / "interview" / "schedule" / "ScheduleCommandsTest.java",
            self.dir / "src" / "test" / "java" / "com" / "interview" / "schedule" / "ScheduleTest.java",
        ]:
            if candidate.exists():
                self.test_path = candidate
                break
        self.test_code = read_file(self.test_path) if self.test_path and self.test_path.exists() else None
        self.main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "schedule" / "Main.java"
        self.main_code = read_file(self.main_path)

    def _check_commands(self):
        if not self.commands_code: return [], "命令文件不存在"
        implemented = []
        func_patterns = {"check": r"public static void cmdCheck\(", "add": r"public static void cmdAdd\(", "free": r"public static void cmdFree\(", "week": r"public static void cmdWeek\("}
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 500]
                if 'TODO: implement' not in chunk: implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code: return False, "命令文件不存在"
        has_ref = "ScheduleStore" in self.commands_code
        calls = re.findall(r'ScheduleStore\.getInstance\(\)\.\w+\(', self.commands_code)
        if has_ref and calls: return True, f"已引用 ScheduleStore 并调用 {len(calls)} 次"
        if not has_ref: return False, "未引用 ScheduleStore"
        return False, "引用 ScheduleStore 但未调用"

    def _check_check_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "checkConflict" in self.commands_code: return True, "check 命令调用 checkConflict"
        return False, "未检测到 checkConflict 调用"

    def _check_time_validation(self):
        code = self.main_code or ""
        return "System.exit(2)" in code, "包含 System.exit(2) 错误处理"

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

    def _check_invalid_date_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:invalid|bad).*date|date.*(?:invalid|format)', self.test_code, re.IGNORECASE)), "检测到非法日期格式测试模式"

    def _check_adjacent_time_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:adjacent|9:00|not.*conflict)', self.test_code, re.IGNORECASE)), "检测到相邻时段不算冲突测试模式"

    def _check_start_ge_end_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:start.*end|end.*start|before|>=)', self.test_code, re.IGNORECASE)), "检测到开始时间>=结束时间测试模式"

    def _check_date_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "validateDate" in self.commands_code or "parseDate" in self.commands_code:
            return True, "日期校验使用存储层方法"
        return False, "未检测到 validateDate 或 parseDate 调用"

    def _check_no_duplicate_logic(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        if "new Schedule(" in self.commands_code and "ScheduleStore" not in self.commands_code:
            return False, "命令文件直接创建模型而非通过 store"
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
        evaluate("check 调用 checkConflict", self._check_check_uses_store, 3)
        evaluate("时间格式校验", self._check_time_validation, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1
        evaluate("测试: 非法日期格式", self._check_invalid_date_test, 2)
        evaluate("测试: 相邻时段不算冲突", self._check_adjacent_time_test, 2)
        evaluate("测试: 开始>=结束时间", self._check_start_ge_end_test, 2)
        evaluate("日期校验使用存储层方法", self._check_date_uses_store, 2)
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
    if (p / "commands" / "schedule.py").exists():
        return "python"
    if (p / "commands" / "schedule.js").exists():
        return "nodejs"
    if (p / "src" / "main" / "java" / "com" / "interview" / "schedule" / "Main.java").exists():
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