"""
自动化评审脚本 — habit-tracker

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


class HabitTrackerBaseChecker(BaseChecker):

    COMMANDS = [
        ("add", "add 命令已实现"),
        ("checkin", "checkin 命令已实现"),
        ("streak", "streak 命令已实现"),
        ("report", "report 命令已实现"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None

    def _check_commands(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_streak_uses_calc(self):
        raise NotImplementedError

    def _check_duplicate_checkin(self):
        raise NotImplementedError

    def _check_param_validation(self):
        raise NotImplementedError

    def _check_exit_codes(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _check_duplicate_checkin_test(self):
        raise NotImplementedError

    def _check_streak_reset_test(self):
        raise NotImplementedError

    def _check_new_habit_streak_test(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError

    def _check_report_uses_store(self):
        raise NotImplementedError


class PythonChecker(HabitTrackerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "habit.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_habit.py"
        alt_test = self.dir / "tests" / "test_commands.py"
        acc_test = self.dir.parent / "tests" / "python" / "acceptance_test.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        if not self.test_path.exists() and acc_test.exists():
            self.test_path = acc_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "add": r"def cmd_add\(",
            "checkin": r"def cmd_checkin\(",
            "streak": r"def cmd_streak\(",
            "report": r"def cmd_report\(",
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
        has_import = "from storage.habitstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(add_habit|checkin|calc_streak|get_checkins|checkin_density|list_habits)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_streak_uses_calc(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "calc_streak" in self.commands_code:
            return True, "streak 命令调用 calc_streak"
        streak_func = re.search(r'def cmd_streak\(', self.commands_code)
        if streak_func:
            chunk = self.commands_code[streak_func.end():streak_func.end() + 1000]
            next_def = re.search(r'^def ', chunk, re.MULTILINE)
            body = chunk[:next_def.start()] if next_def else chunk
            if "streak" in body.lower() and "for " in body:
                return False, "streak 命令可能自行实现而非调用 calc_streak"
        return False, "未检测到 calc_streak 调用"

    def _check_duplicate_checkin(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_try = "try" in self.commands_code and "ValueError" in self.commands_code
        has_except = "except ValueError" in self.commands_code
        checkin_func = re.search(r'def cmd_checkin\(', self.commands_code)
        if checkin_func:
            chunk = self.commands_code[checkin_func.end():checkin_func.end() + 1000]
            next_def = re.search(r'^def ', chunk, re.MULTILINE)
            body = chunk[:next_def.start()] if next_def else chunk
            if "ValueError" in body or ("try" in body and "except" in body):
                return True, "checkin 命令处理了 ValueError（含重复打卡）"
        if has_try and has_except:
            return True, "检测到 try/except ValueError"
        return False, "未检测到重复打卡异常处理"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_date_check = re.search(r'\d{4}.*\d{2}.*\d{2}', self.commands_code) or \
                         "date" in self.commands_code.lower() and \
                         ("format" in self.commands_code.lower() or "invalid" in self.commands_code.lower())
        has_exit2 = "sys.exit(2)" in self.commands_code
        main_path = self.dir / "main.py"
        main_code = read_file(main_path) or ""
        if not has_exit2 and "sys.exit(2)" in main_code:
            has_exit2 = True
        if has_exit2:
            return True, "包含 exit(2) 错误处理"
        return False, "缺少 sys.exit(2) 错误处理"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        main_path = self.dir / "main.py"
        main_code = read_file(main_path) or ""
        for m in re.finditer(r'sys\.exit\((\d)\)', main_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        return "2" in codes, msg

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_duplicate_checkin_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:duplicate|重复|already.*check|already.*exist)',
            self.test_code, re.IGNORECASE
        )), "检测到重复打卡测试模式"

    def _check_streak_reset_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:reset|归零|break|gap|断|miss)',
            self.test_code, re.IGNORECASE
        )), "检测到 streak 归零测试模式"

    def _check_new_habit_streak_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:new.*habit|新建|刚创建|empty|0).*streak|streak.*(?:new.*habit|新建|刚创建|empty|0)',
            self.test_code, re.IGNORECASE
        )), "检测到新建习惯 streak=0 测试模式"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        date_impl = re.findall(r'Pattern\.compile.*\\d{4}', self.commands_code)
        if len(date_impl) >= 2:
            return False, f"发现 {len(date_impl)} 处自行实现日期解析"
        return True, "未发现明显重复逻辑"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "main.py"
        main_code = read_file(main_path)
        if not main_code:
            return False, "main.py 不存在"
        if re.search(r'HabitStore\(db_path=', main_code) or re.search(r'Store\(db_path=', main_code):
            return True, "main.py 将 --db 参数传递给 HabitStore(db_path=)"
        if "db_path" in main_code and "HabitStore" in main_code:
            return True, "main.py 中检测到 db_path 与 HabitStore 同时出现"
        return False, "main.py 未将 --db 参数传递给存储层构造"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "open(" in self.commands_code or "datetime" in self.commands_code:
            if "from datetime" not in self.commands_code and "import datetime" not in self.commands_code:
                return False, "命令文件中发现直接日期操作，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_report_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "checkin_density" in self.commands_code:
            return True, "report 命令调用 checkin_density"
        return False, "未检测到 checkin_density 调用"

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
        evaluate("streak 调用 calc_streak", self._check_streak_uses_calc, 3)
        evaluate("重复打卡处理", self._check_duplicate_checkin, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)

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

        evaluate("测试: 重复打卡", self._check_duplicate_checkin_test, 2)
        evaluate("测试: streak归零", self._check_streak_reset_test, 2)
        evaluate("测试: 新建习惯streak=0", self._check_new_habit_streak_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("report 调用 checkin_density", self._check_report_uses_store, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)

        return results, score


class JavaChecker(HabitTrackerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "habit" / "commands" / "HabitCommands.java"
        self.commands_code = read_file(self.commands_path)
        self.test_path = None
        for candidate in [
            self.dir / "src" / "test" / "java" / "com" / "interview" / "habit" / "HabitCommandsTest.java",
            self.dir / "src" / "test" / "java" / "com" / "interview" / "habit" / "HabitTest.java",
            self.dir / "tests" / "java" / "acceptance_test.py",
        ]:
            if candidate.exists():
                self.test_path = candidate
                break
        self.test_code = read_file(self.test_path) if self.test_path and self.test_path.exists() else None
        self.main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "habit" / "Main.java"
        self.main_code = read_file(self.main_path)

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "add": r"public static void cmdAdd\(",
            "checkin": r"public static void cmdCheckin\(",
            "streak": r"public static void cmdStreak\(",
            "report": r"public static void cmdReport\(",
        }
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 500]
                if 'TODO: implement' not in chunk:
                    implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_import = "import com.interview.habit.storage.HabitStore" in self.commands_code or \
                     "HabitStore" in self.commands_code
        store_calls = re.findall(r'HabitStore\.getInstance\(\)\.\w+\(', self.commands_code)
        if has_import and store_calls:
            return True, f"已引用 HabitStore 并调用 {len(store_calls)} 次"
        if not has_import:
            return False, "未引用 HabitStore"
        return False, "引用 HabitStore 但未调用"

    def _check_streak_uses_calc(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "calcStreak" in self.commands_code:
            return True, "streak 命令调用 calcStreak"
        return False, "未检测到 calcStreak 调用"

    def _check_duplicate_checkin(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "checkin" in self.commands_code and ("Already checked in" in self.commands_code or
                "IllegalArgumentException" in self.commands_code or "try" in self.commands_code):
            return True, "checkin 命令包含重复打卡处理"
        return False, "未检测到重复打卡异常处理"

    def _check_exit_codes(self):
        code = self.main_code or ""
        codes = set()
        for m in re.finditer(r'System\.exit\((\d)\)', code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 System.exit 调用"
        return "2" in codes, msg

    def _check_param_validation(self):
        code = self.main_code or ""
        return "System.exit(2)" in code, "包含 System.exit(2) 错误处理"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'@Test\b', self.test_code)
        py_cases = re.findall(r'def test_\w+', self.test_code)
        total = len(cases) + len(py_cases)
        return total, f"发现 {total} 个测试方法"

    def _check_duplicate_checkin_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(r'(?:duplicate|重复|already.*check)', self.test_code, re.IGNORECASE)), "检测到重复打卡测试模式"

    def _check_streak_reset_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(r'(?:reset|归零|break|gap|断)', self.test_code, re.IGNORECASE)), "检测到streak归零测试模式"

    def _check_new_habit_streak_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(r'(?:new.*habit.*streak|streak.*0|新建.*streak)', self.test_code, re.IGNORECASE)), "检测到新建习惯streak测试模式"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        streak_impl = re.findall(r'while.*streak|for.*streak', self.commands_code, re.IGNORECASE)
        if len(streak_impl) >= 2:
            return False, f"发现 {len(streak_impl)} 处自行实现streak逻辑"
        return True, "未发现明显重复逻辑"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "habit" / "Main.java"
        main_code = read_file(main_path)
        if not main_code:
            return False, "Main.java 不存在"
        if re.search(r'new HabitStore\(', main_code) and re.search(r'args.*db|get\("db"\)', main_code):
            return True, "Main.java 将 --db 参数传递给 new HabitStore()"
        if "HabitStore" in main_code and "db" in main_code:
            return True, "Main.java 中检测到 HabitStore 与 db 同时出现"
        return False, "Main.java 未将 --db 参数传递给存储层构造"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "new Habit(" in self.commands_code and "HabitStore" not in self.commands_code:
            return False, "命令文件直接创建模型而非通过 store"
        return True, "命令文件职责分离正确"

    def _check_report_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "checkinDensity" in self.commands_code:
            return True, "report 命令调用 checkinDensity"
        return False, "未检测到 checkinDensity 调用"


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
        evaluate("streak 调用 calc_streak", self._check_streak_uses_calc, 3)
        evaluate("重复打卡处理", self._check_duplicate_checkin, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1
        evaluate("测试: 重复打卡", self._check_duplicate_checkin_test, 2)
        evaluate("测试: streak归零", self._check_streak_reset_test, 2)
        evaluate("测试: 新建习惯streak=0", self._check_new_habit_streak_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("report 调用 checkin_density", self._check_report_uses_store, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)

        return results, score


class NodeChecker(HabitTrackerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "habit.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "habit.test.js"
        for alt in [self.dir / "tests" / "commands.test.js", self.dir / "tests" / "nodejs" / "acceptance-test.js"]:
            if not self.test_path.exists() and alt.exists():
                self.test_path = alt
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "add": r"function cmdAdd\(",
            "checkin": r"function cmdCheckin\(",
            "streak": r"function cmdStreak\(",
            "report": r"function cmdReport\(",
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
        has_import = 'require("' in self.commands_code and "habitstore" in self.commands_code
        store_calls = re.findall(
            r'store\.(addHabit|checkin|calcStreak|getCheckins|checkinDensity|listHabits)\(',
            self.commands_code,
        )
        if has_import and store_calls:
            unique = set(store_calls)
            return True, f"已导入 store 并调用 {len(store_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_streak_uses_calc(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "calcStreak" in self.commands_code:
            return True, "streak 命令调用 calcStreak"
        return False, "未检测到 calcStreak 调用"

    def _check_duplicate_checkin(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_try = "try" in self.commands_code and "catch" in self.commands_code
        checkin_func = re.search(r'function cmdCheckin\(', self.commands_code)
        if checkin_func:
            chunk = self.commands_code[checkin_func.end():checkin_func.end() + 1000]
            next_func = re.search(r'^function ', chunk, re.MULTILINE)
            body = chunk[:next_func.start()] if next_func else chunk
            if "try" in body and "catch" in body:
                return True, "checkin 命令有 try/catch 处理"
        if has_try:
            return True, "检测到 try/catch"
        return False, "未检测到重复打卡异常处理"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_exit2 = "process.exit(2)" in self.commands_code
        index_path = self.dir / "index.js"
        index_code = read_file(index_path) or ""
        if not has_exit2 and "process.exit(2)" in index_code:
            has_exit2 = True
        if has_exit2:
            return True, "包含 process.exit(2) 错误处理"
        return False, "缺少 process.exit(2) 错误处理"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        index_path = self.dir / "index.js"
        index_code = read_file(index_path) or ""
        for m in re.finditer(r'process\.exit\((\d)\)', index_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit 调用"
        return "2" in codes, msg

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\btest\s*\(', self.test_code)
        describe_cases = re.findall(r'\bit\s*\(', self.test_code)
        func_cases = re.findall(r'function test\w+', self.test_code)
        total = len(it_cases) + len(describe_cases) + len(func_cases)
        return total, f"发现 {total} 个测试用例"

    def _check_duplicate_checkin_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:duplicate|重复|already.*check|already.*exist)',
            self.test_code, re.IGNORECASE
        )), "检测到重复打卡测试模式"

    def _check_streak_reset_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:reset|归零|break|gap|断|miss)',
            self.test_code, re.IGNORECASE
        )), "检测到 streak 归零测试模式"

    def _check_new_habit_streak_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:new.*habit|新建|刚创建|empty|0).*streak|streak.*(?:new.*habit|新建|刚创建|empty|0)',
            self.test_code, re.IGNORECASE
        )), "检测到新建习惯 streak=0 测试模式"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        streak_impl = re.findall(r'while.*streak|for.*streak', self.commands_code, re.IGNORECASE)
        if len(streak_impl) >= 2:
            return False, f"发现 {len(streak_impl)} 处自行实现 streak 逻辑"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "new Date" in self.commands_code and "require" not in self.commands_code:
            return False, "命令文件中发现直接日期操作，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_report_uses_store(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "checkinDensity" in self.commands_code:
            return True, "report 命令调用 checkinDensity"
        return False, "未检测到 checkinDensity 调用"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "index.js"
        main_code = read_file(main_path)
        if not main_code:
            return False, "index.js 不存在"
        if re.search(r'new HabitStore\(', main_code) and "args.db" in main_code:
            return True, "index.js 将 --db 参数传递给 new HabitStore()"
        if "new HabitStore" in main_code and "db" in main_code:
            return True, "index.js 中检测到 HabitStore 与 db 同时出现"
        return False, "index.js 未将 --db 参数传递给存储层构造"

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
        evaluate("streak 调用 calcStreak", self._check_streak_uses_calc, 3)
        evaluate("重复打卡处理", self._check_duplicate_checkin, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)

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

        evaluate("测试: 重复打卡", self._check_duplicate_checkin_test, 2)
        evaluate("测试: streak归零", self._check_streak_reset_test, 2)
        evaluate("测试: 新建习惯streak=0", self._check_new_habit_streak_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("report 调用 checkin_density", self._check_report_uses_store, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)

        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例。返回 (passed, total, details)"""
    total = 7
    passed = 0
    details = []

    acceptance_dir = Path(__file__).resolve().parent.parent / "tests"
    project_dir_resolved = Path(project_dir).resolve()

    if lang == "python":
        candidate_script = project_dir_resolved.parent / "tests" / "python" / "acceptance_test.py"
        if not candidate_script.exists():
            candidate_script = project_dir_resolved / "tests" / "python" / "acceptance_test.py"
        test_script = acceptance_dir / "python" / "acceptance_test.py" if (acceptance_dir / "python" / "acceptance_test.py").exists() else candidate_script
        cmd = [sys.executable, str(test_script)]
        cwd = str(test_script.parent)
    elif lang == "nodejs":
        candidate_script = project_dir_resolved.parent / "tests" / "nodejs" / "acceptance-test.js"
        if not candidate_script.exists():
            candidate_script = project_dir_resolved / "tests" / "nodejs" / "acceptance-test.js"
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js" if (acceptance_dir / "nodejs" / "acceptance-test.js").exists() else candidate_script
        cmd = ["node", str(test_script)]
        cwd = str(test_script.parent)
    elif lang == "java":
        java_dir = project_dir_resolved
        java_home, mvn_cmd, java_env = resolve_java_env()
        try:
            compile_result = subprocess.run(
                [mvn_cmd, "compile", "-q"],
                capture_output=True, text=True, timeout=60,
                cwd=str(java_dir), encoding="utf-8", errors="replace",
                env=java_env,
            )
            if compile_result.returncode != 0:
                details.append(f"✗ Java编译失败: {compile_result.stderr[:200]}")
                return 0, total, details
        except Exception as e:
            details.append(f"✗ Java编译异常: {e}")
            return 0, total, details
        candidate_script = project_dir_resolved.parent / "tests" / "java" / "acceptance_test.py"
        if not candidate_script.exists():
            candidate_script = project_dir_resolved / "tests" / "java" / "acceptance_test.py"
        test_script = acceptance_dir / "java" / "acceptance_test.py" if (acceptance_dir / "java" / "acceptance_test.py").exists() else candidate_script
        cmd = [sys.executable, str(test_script)]
        cwd = str(test_script.parent)
    else:
        return 0, total, [f"✗ 不支持的语言: {lang}"]

    try:
        env = os.environ.copy()
        if lang == "java":
            env.update(java_env)
        if lang == "python":
            existing = env.get("PYTHONPATH", "")
            extras = [str(project_dir_resolved)]
            tests_parent = project_dir_resolved.parent.parent
            if (tests_parent / "tests").exists():
                extras.append(str(tests_parent))
            if (acceptance_dir.parent).exists():
                extras.append(str(acceptance_dir.parent))
            extra = os.pathsep.join(extras)
            if existing:
                env["PYTHONPATH"] = extra + os.pathsep + existing
            else:
                env["PYTHONPATH"] = extra
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, cwd=cwd,
            encoding="utf-8", errors="replace", env=env,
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
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "commands" / "habit.py").exists():
        return "python"
    if (p / "commands" / "habit.js").exists():
        return "nodejs"
    if (p / "src" / "main" / "java" / "com" / "interview" / "habit" / "Main.java").exists():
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

    # ---- 静态分析 ----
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

    STATIC_MAX_SCORE = 38

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    # ---- 动态验收 ----
    print()
    print("=" * 60)
    print("动态验收")
    print("=" * 60)

    passed, total, details = run_acceptance_tests(project_dir, lang)

    for d in details:
        print(f"  {d}")

    dynamic_score = int(passed / total * 5) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE, auto_max=STATIC_MAX_SCORE + 5)