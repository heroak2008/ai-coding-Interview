"""
自动化评审脚本 — gpa-calculator
"""

import importlib.util
import os
import re

import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("base_checker", _ROOT / "base_checker.py")
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
read_file = _base.read_file
resolve_java_env = _base.resolve_java_env
BaseChecker = _base.BaseChecker
print_static_results = _base.print_static_results
print_summary = _base.print_summary


class GPABaseChecker(BaseChecker):
    COMMANDS = [("calc", "calc 命令"), ("detail", "detail 命令"), ("predict", "predict 命令"), ("rank", "rank 命令")]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None

    def _check_commands(self): raise NotImplementedError
    def _check_store_usage(self): raise NotImplementedError
    def _check_calc_uses_store(self): raise NotImplementedError
    def _check_plan_parsing(self): raise NotImplementedError
    def _check_exit_codes(self): raise NotImplementedError
    def _count_test_cases(self): raise NotImplementedError
    def _check_invalid_grade_test(self): raise NotImplementedError
    def _check_pass_fail_test(self): raise NotImplementedError
    def _check_empty_courses_test(self): raise NotImplementedError
    def _check_plan_uses_store(self): raise NotImplementedError
    def _check_no_duplicate_logic(self): raise NotImplementedError
    def _check_module_separation(self): raise NotImplementedError


class PythonChecker(GPABaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "gpa.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_gpa.py"
        alt = self.dir / "tests" / "test_commands.py"
        acc = self.dir.parent / "tests" / "python" / "acceptance_test.py"
        if not self.test_path.exists() and alt.exists():
            self.test_path = alt
        if not self.test_path.exists() and acc.exists():
            self.test_path = acc
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code: return [], "命令文件不存在"
        implemented = []
        for name, pattern in [("calc", r"def cmd_calc\("), ("detail", r"def cmd_detail\("), ("predict", r"def cmd_predict\("), ("rank", r"def cmd_rank\(")]:
            m = re.search(pattern, self.commands_code)
            if m:
                chunk = self.commands_code[m.end():m.end() + 800]
                nd = re.search(r'^def ', chunk, re.MULTILINE)
                body = chunk[:nd.start()] if nd else chunk
                if 'TODO: implement' not in body: implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code: return False, "命令文件不存在"
        has_import = "from storage.gpastore import" in self.commands_code or "from storage import" in self.commands_code
        calls = re.findall(r'store\.(calc_gpa|get_courses|predict_gpa|list_semesters|add_course)\(', self.commands_code)
        if has_import and calls: return True, f"已导入 store 并调用 {len(calls)} 次"
        if not has_import: return False, "未导入 store"
        return False, "导入 store 但未调用"

    def _check_calc_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calc_gpa" in self.commands_code: return True, "calc 命令调用 calc_gpa"
        return False, "未检测到 calc_gpa 调用"

    def _check_plan_parsing(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "plan" in self.commands_code and ("split" in self.commands_code or ":" in self.commands_code):
            return True, "检测到 --plan 参数解析逻辑"
        return False, "未检测到 --plan 解析"

    def _check_exit_codes(self):
        if not self.commands_code: return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code): codes.add(m.group(1))
        main_code = read_file(self.dir / "main.py")
        if main_code:
            for m in re.finditer(r'sys\.exit\((\d)\)', main_code): codes.add(m.group(1))
        return "2" in codes, f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit"

    def _check_param_validation(self):
        code = (self.commands_code or "") + (read_file(self.dir / "main.py") or "")
        return bool(re.search(r'sys\.exit\(2\)', code)), "包含 exit(2)"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_invalid_grade_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:invalid|非法|bad).*grade|grade.*(?:invalid|非法)', self.test_code, re.IGNORECASE)), "检测到非法成绩测试"

    def _check_pass_fail_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'pass_fail|passfail|通过.*不?计|不计.*通过', self.test_code, re.IGNORECASE)), "检测到 pass_fail 测试"

    def _check_empty_courses_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'empty|空.*课程|无.*课程|no.*course', self.test_code, re.IGNORECASE)), "检测到空课程测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        gpa_impl = re.findall(
            r'sum\s*\(.*?\*.*?\)'
            r'|[\w.()\[\]]+\s*\+=\s*[\w.()\[\]]+\s*\*\s*[\w.()\[\]]+'
            r'|\.?\breduce\s*\(.*?\*.*?\)',
            self.commands_code, re.IGNORECASE,
        )
        if len(gpa_impl) >= 2: return False, f"发现 {len(gpa_impl)} 处自行实现 GPA 逻辑"
        return True, "未发现明显重复逻辑"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "main.py"
        main_code = read_file(main_path)
        if not main_code:
            return False, "main.py 不存在"
        if re.search(r'GPAStore\(db_path=', main_code) or re.search(r'Store\(db_path=', main_code):
            return True, "main.py 将 --db 参数传递给 GPAStore(db_path=)"
        if "db_path" in main_code and "GPAStore" in main_code:
            return True, "main.py 中检测到 db_path 与 GPAStore 同时出现"
        return False, "main.py 未将 --db 参数传递给存储层构造"

    def _check_plan_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calc_gpa" in self.commands_code or "predict_gpa" in self.commands_code:
            return True, "predict 命令使用 store 方法"
        return False, "predict 命令未使用 store 方法"

    def _check_module_separation(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        if "open(" in self.commands_code: return False, "命令文件中发现直接文件读取"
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
        evaluate("calc 调用 calc_gpa", self._check_calc_uses_store, 3)
        evaluate("--plan 解析", self._check_plan_parsing, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1

        evaluate("测试: 非法成绩", self._check_invalid_grade_test, 2)
        evaluate("测试: pass_fail排除", self._check_pass_fail_test, 2)
        evaluate("测试: 空课程", self._check_empty_courses_test, 2)
        evaluate("--plan 使用存储层方法", self._check_plan_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)
        return results, score


class NodeChecker(GPABaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "gpa.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "gpa.test.js"
        for alt in [self.dir / "tests" / "commands.test.js", self.dir / "tests" / "nodejs" / "acceptance-test.js"]:
            if not self.test_path.exists() and alt.exists(): self.test_path = alt
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code: return [], "命令文件不存在"
        implemented = []
        for name, pattern in [("calc", r"function cmdCalc\("), ("detail", r"function cmdDetail\("), ("predict", r"function cmdPredict\("), ("rank", r"function cmdRank\(")]:
            m = re.search(pattern, self.commands_code)
            if m:
                chunk = self.commands_code[m.end():m.end() + 800]
                nf = re.search(r'^function ', chunk, re.MULTILINE)
                body = chunk[:nf.start()] if nf else chunk
                if 'TODO: implement' not in body: implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code: return False, "命令文件不存在"
        has_import = 'require("' in self.commands_code and "gpastore" in self.commands_code
        calls = re.findall(r'store\.(calcGPA|getCourses|predictGPA|listSemesters|addCourse)\(', self.commands_code)
        if has_import and calls: return True, f"已导入 store 并调用 {len(calls)} 次"
        if not has_import: return False, "未导入 store"
        return False, "导入 store 但未调用"

    def _check_calc_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calcGPA" in self.commands_code: return True, "calc 命令调用 calcGPA"
        return False, "未检测到 calcGPA 调用"

    def _check_plan_parsing(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "plan" in self.commands_code and ("split" in self.commands_code or ":" in self.commands_code):
            return True, "检测到 --plan 解析逻辑"
        return False, "未检测到 --plan 解析"

    def _check_exit_codes(self):
        if not self.commands_code: return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code): codes.add(m.group(1))
        index_code = read_file(self.dir / "index.js")
        if index_code:
            for m in re.finditer(r'process\.exit\((\d)\)', index_code): codes.add(m.group(1))
        return "2" in codes, f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit"

    def _check_param_validation(self):
        code = (self.commands_code or "") + (read_file(self.dir / "index.js") or "")
        return bool(re.search(r'process\.exit\(2\)', code)), "包含 process.exit(2)"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        jest_cases = len(re.findall(r'\btest\s*\(|\bit\s*\(', self.test_code))
        func_cases = len(re.findall(r'function test\w+', self.test_code))
        total = jest_cases + func_cases
        return total, f"发现 {total} 个测试用例"

    def _check_invalid_grade_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'invalid.*grade|grade.*invalid', self.test_code, re.IGNORECASE)), "检测到非法成绩测试"

    def _check_pass_fail_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'pass.?fail|passfail', self.test_code, re.IGNORECASE)), "检测到 pass_fail 测试"

    def _check_empty_courses_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'empty|no.*course', self.test_code, re.IGNORECASE)), "检测到空课程测试"

    def _check_plan_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calcGPA" in self.commands_code or "predictGPA" in self.commands_code:
            return True, "predict 命令使用 store 方法"
        return False, "predict 命令未使用 store 方法"

    def _check_no_duplicate_logic(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        gpa_impl = re.findall(
            r'sum\s*\(.*?\*.*?\)'
            r'|[\w.()\[\]]+\s*\+=\s*[\w.()\[\]]+\s*\*\s*[\w.()\[\]]+'
            r'|\.?\breduce\s*\(.*?\*.*?\)',
            self.commands_code, re.IGNORECASE,
        )
        if len(gpa_impl) >= 2: return False, f"发现 {len(gpa_impl)} 处自行实现 GPA 逻辑"
        return True, "未发现明显重复逻辑"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "index.js"
        main_code = read_file(main_path)
        if not main_code:
            return False, "index.js 不存在"
        if re.search(r'new GPAStore\(', main_code) and "args.db" in main_code:
            return True, "index.js 将 --db 参数传递给 new GPAStore()"
        if "new GPAStore" in main_code and "db" in main_code:
            return True, "index.js 中检测到 GPAStore 与 db 同时出现"
        return False, "index.js 未将 --db 参数传递给存储层构造"

    def _check_module_separation(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        if "readFileSync" in self.commands_code or "fs." in self.commands_code: return False, "命令文件中发现直接文件读取"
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
        evaluate("calc 调用 calcGPA", self._check_calc_uses_store, 3)
        evaluate("--plan 解析", self._check_plan_parsing, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1

        evaluate("测试: 非法成绩", self._check_invalid_grade_test, 2)
        evaluate("测试: pass_fail排除", self._check_pass_fail_test, 2)
        evaluate("测试: 空课程", self._check_empty_courses_test, 2)
        evaluate("--plan 使用存储层方法", self._check_plan_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)
        return results, score


class JavaChecker(GPABaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "gpa" / "commands" / "GpaCommands.java"
        self.commands_code = read_file(self.commands_path)
        self.test_path = None
        for candidate in [
            self.dir / "src" / "test" / "java" / "com" / "interview" / "gpa" / "GpaCommandsTest.java",
            self.dir / "src" / "test" / "java" / "com" / "interview" / "gpa" / "GpaTest.java",
            self.dir / "tests" / "java" / "acceptance_test.py",
        ]:
            if candidate.exists():
                self.test_path = candidate
                break
        self.test_code = read_file(self.test_path) if self.test_path and self.test_path.exists() else None
        self.main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "gpa" / "Main.java"
        self.main_code = read_file(self.main_path)

    def _check_commands(self):
        if not self.commands_code: return [], "命令文件不存在"
        implemented = []
        func_patterns = {"calc": r"public static void cmdCalc\(", "detail": r"public static void cmdDetail\(", "predict": r"public static void cmdPredict\(", "rank": r"public static void cmdRank\("}
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 500]
                if 'TODO: implement' not in chunk: implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code: return False, "命令文件不存在"
        has_ref = "GPAStore" in self.commands_code
        calls = re.findall(r'GPAStore\.getInstance\(\)\.\w+\(', self.commands_code)
        if has_ref and calls: return True, f"已引用 GPAStore 并调用 {len(calls)} 次"
        if not has_ref: return False, "未引用 GPAStore"
        return False, "引用 GPAStore 但未调用"

    def _check_calc_uses_gpa(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calcGPA" in self.commands_code: return True, "calc 命令调用 calcGPA"
        return False, "未检测到 calcGPA 调用"

    def _check_plan_parsing(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "plan" in self.commands_code.lower() or "--plan" in self.commands_code: return True, "检测到 --plan 参数解析"
        return False, "未检测到 --plan 解析"

    def _check_exit_codes(self):
        code = self.main_code or ""
        codes = set()
        for m in re.finditer(r'System\.exit\((\d)\)', code): codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 System.exit"
        return "2" in codes, msg

    def _check_param_validation(self):
        code = self.main_code or ""
        return "System.exit(2)" in code, "包含 System.exit(2) 错误处理"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        cases = re.findall(r'@Test\b', self.test_code)
        py_cases = re.findall(r'def test_\w+', self.test_code)
        total = len(cases) + len(py_cases)
        return total, f"发现 {total} 个测试方法"

    def _check_invalid_grade_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:invalid.*grade|非法.*成绩|bad.*grade)', self.test_code, re.IGNORECASE)), "检测到非法成绩测试模式"

    def _check_pass_fail_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:pass.?fail|p_f|passfail)', self.test_code, re.IGNORECASE)), "检测到pass_fail排除测试模式"

    def _check_empty_courses_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:empty|空.*课程|no.*course)', self.test_code, re.IGNORECASE)), "检测到空课程测试模式"

    def _check_plan_uses_store(self):
        if not self.commands_code: return False, "命令文件不存在"
        if "calcGPA" in self.commands_code or "predictGPA" in self.commands_code:
            return True, "predict 命令使用 store 方法"
        return False, "predict 命令未使用 store 方法"

    def _check_no_duplicate_logic(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        gpa_impl = re.findall(
            r'sum\s*\(.*?\*.*?\)'
            r'|[\w.()\[\]]+\s*\+=\s*[\w.()\[\]]+\s*\*\s*[\w.()\[\]]+'
            r'|\.?\breduce\s*\(.*?\*.*?\)'
            r'|mapToDouble\s*\(.*?\*.*?\)',
            self.commands_code, re.IGNORECASE,
        )
        if len(gpa_impl) >= 2: return False, f"发现 {len(gpa_impl)} 处自行实现GPA计算"
        return True, "未发现明显重复逻辑"

    def _check_persistence_db_arg(self):
        main_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "gpa" / "Main.java"
        main_code = read_file(main_path)
        if not main_code:
            return False, "Main.java 不存在"
        if re.search(r'new GPAStore\(', main_code) and re.search(r'args.*db|get\("db"\)', main_code):
            return True, "Main.java 将 --db 参数传递给 new GPAStore()"
        if "GPAStore" in main_code and "db" in main_code:
            return True, "Main.java 中检测到 GPAStore 与 db 同时出现"
        return False, "Main.java 未将 --db 参数传递给存储层构造"

    def _check_module_separation(self):
        if not self.commands_code: return True, "命令文件不存在（跳过）"
        if "new Course(" in self.commands_code and "GPAStore" not in self.commands_code:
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
        evaluate("calc 调用 calc_gpa", self._check_calc_uses_gpa, 3)
        evaluate("--plan 解析", self._check_plan_parsing, 3)
        evaluate("退出码正确", self._check_exit_codes, 2)
        evaluate("参数验证", self._check_param_validation, 2)
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1
        evaluate("测试: 非法成绩", self._check_invalid_grade_test, 2)
        evaluate("测试: pass_fail排除", self._check_pass_fail_test, 2)
        evaluate("测试: 空课程", self._check_empty_courses_test, 2)
        evaluate("--plan 使用存储层方法", self._check_plan_uses_store, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.commands_code or ""), 2)
        evaluate("持久化入口", self._check_persistence_db_arg, 3)
        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang):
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
    p = Path(project_dir)
    if (p / "commands" / "gpa.py").exists():
        return "python"
    if (p / "commands" / "gpa.js").exists():
        return "nodejs"
    if (p / "src" / "main" / "java" / "com" / "interview" / "gpa" / "Main.java").exists():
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

    STATIC_MAX_SCORE = 38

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

    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE, auto_max=STATIC_MAX_SCORE + 5)