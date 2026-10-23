"""
自动化评审脚本 — cron-doctor

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 动态验收通过子进程运行 acceptance_test.py / acceptance-test.js，
      使用 TempCrontab 固定夹具 + BASE_FROM 基准时间，完全可复现。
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

_extra_spec = importlib.util.spec_from_file_location("cron_extra_checks", Path(__file__).with_name("extra_checks.py"))
_extra = importlib.util.module_from_spec(_extra_spec)
_extra_spec.loader.exec_module(_extra)


# ============================================================
# 静态分析基类 — cron-doctor 专属
# ============================================================

class CronDoctorBaseChecker(BaseChecker):
    """cron-doctor 语言无关的检查逻辑"""

    COMMANDS = [
        ("lint",     "lint 命令已实现"),
        ("list",     "list 命令已实现"),
        ("next",     "next 命令已实现"),
        ("stats",    "stats 命令已实现"),
        ("overlaps", "overlaps 命令已实现"),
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

    def _check_invalid_expr_test(self):
        raise NotImplementedError

    def _check_next_trigger_test(self):
        raise NotImplementedError

    def _check_overlaps_test(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError

    def _check_error_messages(self):
        raise NotImplementedError

    def _check_stats_impl(self):
        raise NotImplementedError

    def _check_json_format(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(CronDoctorBaseChecker):
    # 禁用的定时库（禁库政策）
    LIB_PATTERNS = [
        r'\bcroniter\b',
        r'\bapscheduler\b',
        r'\bcron_parser\b',
        r'\bfrom\s+cron\b',
        r'\bimport\s+cron\b',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "doctor.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_doctor.py"
        if not self.test_path.exists():
            # 测试质量分只统计候选人自己编写的测试文件；
            # 题库侧 tests/ 验收脚本不计入，否则无测试的候选人也能得分。
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "lint":     r"def cmd_lint\(",
            "list":     r"def cmd_list\(",
            "next":     r"def cmd_next\(",
            "stats":    r"def cmd_stats\(",
            "overlaps": r"def cmd_overlaps\(",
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
        has_import = "from storage.cronstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(r'store\.load\s*\(', self.commands_code)
        if has_import and store_calls:
            return True, f"已导入 store 并调用 load {len(store_calls)} 次"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用 load"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_from_check = bool(re.search(
            r'(?:from_dt|--from|from_time|isoformat|fromisoformat|ValueError)',
            self.commands_code
        ))
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_from_check and has_exit2:
            return True, "包含 --from 解析 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 --from 校验不明确"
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
            r'ljust|rjust|center',
            r'format\(',
            r'\.2f',
            r'f["\'].*\{.*\}.*["\']',
            r'isoformat\(',
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_invalid_expr_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:99|invalid|非法|never|永不触发|bad)',
            self.test_code, re.IGNORECASE,
        )), "检测到无效表达式测试"

    def _check_next_trigger_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_next = "next" in self.test_code.lower() and (
            "--from" in self.test_code or "from_time" in self.test_code.lower()
        )
        return has_next, "检测到 next 触发时间测试" if has_next else "未检测到 next 测试"

    def _check_overlaps_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_overlaps = "overlaps" in self.test_code.lower() and (
            "--duration" in self.test_code or "duration" in self.test_code.lower()
        )
        return has_overlaps, "检测到重叠检测测试" if has_overlaps else "未检测到 overlaps 测试"

    def _check_no_duplicate_logic(self):
        """匹配器抽取检查：应有公共匹配函数，next/stats/overlaps 不应各自重复字段解析。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        has_matcher = bool(re.search(
            r'def\s+(?:_?match\w*|_?field\w*|field_to\w*|parse_field\w*|_?expand\w*)',
            self.commands_code,
        ))
        if has_matcher:
            return True, "已抽取匹配器函数"
        # 无抽取时检查字段解析是否在多命令重复
        parse_hits = len(re.findall(r'\*/|\bsplit\s*\(\s*["\'][-,]', self.commands_code))
        if parse_hits >= 6:
            return False, f"字段解析逻辑重复 {parse_hits} 处，建议提取匹配器"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 open crontab 文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用定时库导入（{pat}）"
        # 直接文件读取（应通过 store.load）
        if re.search(r'open\s*\(', self.commands_code):
            return False, "命令文件中发现直接 open()，应通过 store.load()"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误消息"

    def _check_stats_impl(self):
        """F5: stats 命令实现触发次数统计。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'def cmd_stats.*?(?=\ndef |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "stats 命令未实现"
        has_count = bool(re.search(r'count|len|计数|次数', body, re.IGNORECASE))
        has_iter = bool(re.search(r'while|for .* in|range\(|迭代|<=|<', body))
        if has_count and has_iter:
            return True, "stats 已实现触发次数统计"
        if has_count:
            return True, "stats 含 count 输出（迭代逻辑未明确）"
        return False, "未发现统计逻辑"

    def _check_json_format(self):
        """F6: next/list/stats --format json。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        has_format = "--format" in self.commands_code or "format" in self.commands_code.lower()
        has_json = "json.dumps" in self.commands_code or "json.dump" in self.commands_code
        if has_json and has_format:
            return True, "支持 --format json 输出"
        if has_json:
            return True, "含 JSON 输出（format 选项未明确）"
        return False, "未实现 JSON 输出"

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
        evaluate("格式化输出", self._check_formatted_output, 3)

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

        evaluate("测试: 无效表达式", self._check_invalid_expr_test, 2)
        evaluate("测试: next 触发时间", self._check_next_trigger_test, 2)
        evaluate("测试: 重叠检测", self._check_overlaps_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离+禁库", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        evaluate("F5 stats 统计", self._check_stats_impl, 3)
        evaluate("F6 json 输出", self._check_json_format, 2)

        return results, score


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(CronDoctorBaseChecker):
    # 禁用的定时库（禁库政策）—— require 形式
    LIB_PATTERNS = [
        r'require\s*\(\s*["\']cron["\']\)',
        r'require\s*\(\s*["\']cron-parser["\']\)',
        r'require\s*\(\s*["\']node-cron["\']\)',
        r'require\s*\(\s*["\']croner["\']\)',
        r'require\s*\(\s*["\']cronti["\']\)',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "doctor.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "doctor.test.js"
        if not self.test_path.exists():
            # 测试质量分只统计候选人自己编写的测试文件；
            # 题库侧 tests/ 验收脚本不计入，否则无测试的候选人也能得分。
            candidates = sorted((self.dir / "tests").glob("*.test.js"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "lint":     r"function cmdLint\(",
            "list":     r"function cmdList\(",
            "next":     r"function cmdNext\(",
            "stats":    r"function cmdStats\(",
            "overlaps": r"function cmdOverlaps\(",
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
        has_import = 'require(' in self.commands_code and "cronstore" in self.commands_code
        store_calls = re.findall(r'store\.load\s*\(', self.commands_code)
        if has_import and store_calls:
            return True, f"已导入 store 并调用 load {len(store_calls)} 次"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用 load"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_from_check = bool(re.search(
            r'(?:fromDt|fromTime|--from|new Date\(|isNaN)',
            self.commands_code
        ))
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_from_check and has_exit2:
            return True, "包含 --from 解析 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 --from 校验不明确"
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
            r'padEnd|padStart',
            r'toFixed\(',
            r'console\.log\(.*\d',
            r'`.*\$\{.*\}.*`',
            r'toISOString\(',
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\bit\s*\(', self.test_code)
        test_cases = re.findall(r'\btest\s*\(', self.test_code)
        total = len(it_cases) + len(test_cases)
        return total, f"发现 {total} 个测试用例"

    def _check_invalid_expr_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:99|invalid|非法|never|永不触发|bad)',
            self.test_code, re.IGNORECASE,
        )), "检测到无效表达式测试"

    def _check_next_trigger_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_next = "next" in self.test_code.lower() and (
            "--from" in self.test_code or "fromTime" in self.test_code
        )
        return has_next, "检测到 next 触发时间测试" if has_next else "未检测到 next 测试"

    def _check_overlaps_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_overlaps = "overlaps" in self.test_code.lower() and (
            "--duration" in self.test_code or "duration" in self.test_code.lower()
        )
        return has_overlaps, "检测到重叠检测测试" if has_overlaps else "未检测到 overlaps 测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        has_matcher = bool(re.search(
            r'function\s+(?:_?match\w*|_?field\w*|fieldTo\w*|parseField\w*|_?expand\w*)',
            self.commands_code,
        ))
        if has_matcher:
            return True, "已抽取匹配器函数"
        parse_hits = len(re.findall(r'\*/|\.split\s*\(\s*["\'][-,]', self.commands_code))
        if parse_hits >= 6:
            return False, f"字段解析逻辑重复 {parse_hits} 处，建议提取匹配器"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 readFileSync crontab 文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用定时库导入（{pat}）"
        if re.search(r'readFileSync\s*\(', self.commands_code):
            return False, "命令文件中发现直接 readFileSync()，应通过 store.load()"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误消息"

    def _check_stats_impl(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'function cmdStats.*?(?=\nfunction |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "stats 命令未实现"
        has_count = bool(re.search(r'count|length|计数|次数', body, re.IGNORECASE))
        has_iter = bool(re.search(r'while|for\s*\(.*\)|range|迭代|<=|<', body))
        if has_count and has_iter:
            return True, "stats 已实现触发次数统计"
        if has_count:
            return True, "stats 含 count 输出（迭代逻辑未明确）"
        return False, "未发现统计逻辑"

    def _check_json_format(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_format = "--format" in self.commands_code or "format" in self.commands_code.lower()
        has_json = "JSON.stringify" in self.commands_code
        if has_json and has_format:
            return True, "支持 --format json 输出"
        if has_json:
            return True, "含 JSON 输出（format 选项未明确）"
        return False, "未实现 JSON 输出"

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
        evaluate("格式化输出", self._check_formatted_output, 3)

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

        evaluate("测试: 无效表达式", self._check_invalid_expr_test, 2)
        evaluate("测试: next 触发时间", self._check_next_trigger_test, 2)
        evaluate("测试: 重叠检测", self._check_overlaps_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离+禁库", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        evaluate("F5 stats 统计", self._check_stats_impl, 3)
        evaluate("F6 json 输出", self._check_json_format, 2)

        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 4 个基础用例与 2 个补充探针。返回 (passed, total, details)。"""
    total = 6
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
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(acceptance_dir),
            env=env, encoding="utf-8", errors="replace",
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
        details.append(f"✗ 验收异常: {e}")

    # Four public cases plus two interviewer-owned behavior probes.
    passed = min(passed, 4)
    for ok, message in _extra.run_checks(project_dir, lang):
        passed += int(ok)
        details.append(('✓ ' if ok else '✗ ') + message)
    passed = min(passed, total)
    return passed, total, details


# ============================================================
# 语言检测
# ============================================================

def detect_language(project_dir):
    p = Path(project_dir)
    if (p / "commands" / "doctor.py").exists():
        return "python"
    if (p / "commands" / "doctor.js").exists():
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
        print("确保 commands/doctor.py 或 commands/doctor.js 存在")
        sys.exit(1)

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    checker = PythonChecker(project_dir) if lang == "python" else NodeChecker(project_dir)
    results, static_score = checker.check_all()

    STATIC_MAX_SCORE = 37  # 32 基础 + F5(3) + F6(2)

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


if __name__ == "__main__":
    main()
