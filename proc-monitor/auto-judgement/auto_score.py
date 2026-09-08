"""
自动化评审脚本 — proc-monitor

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 动态验收通过子进程运行 acceptance_test.py / acceptance-test.js，
      自动注入环境变量 PROC_MONITOR_FAKE=1 使用 FakeProcStore 固定指标。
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
# 静态分析基类 — proc-monitor 专属
# ============================================================

class ProcMonitorBaseChecker(BaseChecker):
    """proc-monitor 语言无关的检查逻辑"""

    COMMANDS = [
        ("inspect", "inspect 命令已实现"),
        ("top",     "top 命令已实现"),
        ("alerts",  "alerts 命令已实现"),
        ("summary", "summary 命令已实现"),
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

    def _check_nonexistent_pid_test(self):
        raise NotImplementedError

    def _check_alerts_test(self):
        raise NotImplementedError

    def _check_top_test(self):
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

class PythonChecker(ProcMonitorBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "monitor.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_monitor.py"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            parent_acceptance = self.dir.parent / "tests" / "python" / "acceptance_test.py"
            if candidates:
                self.test_path = candidates[0]
            elif parent_acceptance.exists():
                self.test_path = parent_acceptance
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        """检测每个函数体是否仍为 TODO 桩代码。"""
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "inspect": r"def cmd_inspect\(",
            "top":     r"def cmd_top\(",
            "alerts":  r"def cmd_alerts\(",
            "summary": r"def cmd_summary\(",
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
        has_import = "from storage.procstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(get_metrics|get_many)\(',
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
        # pid 不存在处理：None 判断 / not found / 不存在
        has_pid_check = bool(re.search(
            r'(?:is None|is not None|not found|不存在|没有找到)', self.commands_code
        )) or "None" in (self.commands_code or "")
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_pid_check and has_exit2:
            return True, "包含 pid 校验 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 pid 校验不明确"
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
            r'ljust|rjust|center',     # 对齐
            r'format\(',               # 字符串格式化
            r'\.2f',                   # 2 位小数
            r'f["\'].*\{.*\}.*["\']',  # f-string
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_nonexistent_pid_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:9999|nonexistent|non.?exist|not found|不存在|invalid.*pid|fake.*pid)',
            self.test_code, re.IGNORECASE,
        )), "检测到不存在 pid 测试模式"

    def _check_alerts_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_alerts = "alerts" in self.test_code.lower() and (
            "--mem" in self.test_code or "mem" in self.test_code.lower()
        )
        return has_alerts, "检测到阈值告警测试" if has_alerts else "未检测到告警测试"

    def _check_top_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_top = "top" in self.test_code.lower() and (
            "--by" in self.test_code or "sort" in self.test_code.lower()
        )
        return has_top, "检测到排行测试" if has_top else "未检测到排行测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 阈值检查重复出现 >=3 次建议提取公共函数
        threshold_checks = re.findall(
            r'(?:>=|>|memory|mem|fd|thread).*(?:threshold|阈值|>=)',
            self.commands_code, re.IGNORECASE,
        )
        # 更直接的：>= 出现次数（粗略代理阈值比较）
        ge_count = len(re.findall(r'>=', self.commands_code))
        if ge_count >= 5:
            return False, f"阈值比较逻辑出现 {ge_count} 次，建议提取公共检查"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 命令层不应直接读 /proc；真实 /proc 读取路径必含 "/proc/"
        if re.search(r'open\s*\(\s*["\']/proc', self.commands_code) or \
           '"/proc/' in self.commands_code or "'/proc/" in self.commands_code:
            return False, "命令文件中发现直接读 /proc，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误消息"

    def _check_stats_impl(self):
        """F5: stats 命令实现 min/max/mean 统计。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'def cmd_stats.*?(?=\ndef |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "stats 命令未实现"
        has_minmax = bool(re.search(r'min|max', body, re.IGNORECASE))
        has_mean = bool(re.search(r'mean|sum.*len|sum\s*/', body, re.IGNORECASE))
        if has_minmax and has_mean:
            return True, "stats 已实现 min/max/mean 统计"
        if has_minmax:
            return True, "stats 实现了 min/max（mean 未明确）"
        return False, "未发现统计逻辑"

    def _check_json_format(self):
        """F6: alerts --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'def cmd_alerts.*?(?=\ndef |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "alerts 命令未实现"
        has_format = "--format" in body or "format" in body.lower()
        has_json = "json.dumps" in body or "json.dump" in body
        if has_json and has_format:
            return True, "alerts 支持 --format json 输出"
        if has_json:
            return True, "alerts 含 JSON 输出（format 选项未明确）"
        return False, "alerts 未实现 JSON 输出"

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

        evaluate("测试: 不存在pid", self._check_nonexistent_pid_test, 2)
        evaluate("测试: 告警", self._check_alerts_test, 2)
        evaluate("测试: 排行", self._check_top_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # F5: stats 统计 (3pts)
        evaluate("F5 stats 统计", self._check_stats_impl, 3)

        # F6: alerts --format json (2pts)
        evaluate("F6 json 输出", self._check_json_format, 2)

        return results, score


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(ProcMonitorBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "monitor.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "monitor.test.js"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("*.test.js"))
            parent_acceptance = self.dir.parent / "tests" / "nodejs" / "acceptance-test.js"
            if candidates:
                self.test_path = candidates[0]
            elif parent_acceptance.exists():
                self.test_path = parent_acceptance
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "inspect": r"function cmdInspect\(",
            "top":     r"function cmdTop\(",
            "alerts":  r"function cmdAlerts\(",
            "summary": r"function cmdSummary\(",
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
        has_import = 'require(' in self.commands_code and "procstore" in self.commands_code
        store_calls = re.findall(
            r'store\.(getMetrics|getMany)\(',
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
        has_pid_check = bool(re.search(
            r'(?:=== null|!== null|not found|不存在|没有找到)', self.commands_code
        ))
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_pid_check and has_exit2:
            return True, "包含 pid 校验 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 pid 校验不明确"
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
            r'padEnd|padStart',          # 对齐
            r'toFixed\(',                # 数字格式化
            r'console\.log\(.*\d',       # 带数字的输出
            r'`.*\$\{.*\}.*`',           # 模板字符串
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

    def _check_nonexistent_pid_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        return bool(re.search(
            r'(?:9999|nonexistent|non.?exist|not found|不存在|invalid.*pid|fake.*pid)',
            self.test_code, re.IGNORECASE,
        )), "检测到不存在 pid 测试模式"

    def _check_alerts_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_alerts = "alerts" in self.test_code.lower() and (
            "--mem" in self.test_code or "mem" in self.test_code.lower()
        )
        return has_alerts, "检测到阈值告警测试" if has_alerts else "未检测到告警测试"

    def _check_top_test(self):
        if not self.test_code:
            return False, "测试文件不存在"
        has_top = "top" in self.test_code.lower() and (
            "--by" in self.test_code or "sort" in self.test_code.lower()
        )
        return has_top, "检测到排行测试" if has_top else "未检测到排行测试"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        ge_count = len(re.findall(r'>=', self.commands_code))
        if ge_count >= 5:
            return False, f"阈值比较逻辑出现 {ge_count} 次，建议提取公共检查"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 命令层不应直接读 /proc；注意排除 require("../storage/procstore") 模块名
        # 真实 /proc 读取路径形如 /proc/<pid>/stat，必含 "/proc/"
        if re.search(r"readFileSync\s*\(\s*['\"]/proc", self.commands_code) or \
           re.search(r"['\"`]/proc/", self.commands_code):
            return False, "命令文件中发现直接读 /proc，应通过 store 层"
        return True, "命令文件职责分离正确"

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
        has_minmax = bool(re.search(r'min|max', body, re.IGNORECASE))
        has_mean = bool(re.search(r'mean|sum.*len|sum\s*/', body, re.IGNORECASE))
        if has_minmax and has_mean:
            return True, "stats 已实现 min/max/mean 统计"
        if has_minmax:
            return True, "stats 实现了 min/max（mean 未明确）"
        return False, "未发现统计逻辑"

    def _check_json_format(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'function cmdAlerts.*?(?=\nfunction |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(0) if m else ""
        if not body or "TODO: implement" in body:
            return False, "alerts 命令未实现"
        has_format = "--format" in body or "format" in body.lower()
        has_json = "JSON.stringify" in body
        if has_json and has_format:
            return True, "alerts 支持 --format json 输出"
        if has_json:
            return True, "alerts 含 JSON 输出（format 选项未明确）"
        return False, "alerts 未实现 JSON 输出"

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

        evaluate("测试: 不存在pid", self._check_nonexistent_pid_test, 2)
        evaluate("测试: 告警", self._check_alerts_test, 2)
        evaluate("测试: 排行", self._check_top_test, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        evaluate("F5 stats 统计", self._check_stats_impl, 3)
        evaluate("F6 json 输出", self._check_json_format, 2)

        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 4 个基础验收用例。返回 (passed, total, details)"""
    total = 4
    passed = 0
    details = []

    candidate_tests = Path(project_dir).resolve().parent / "tests"
    repo_tests = Path(__file__).resolve().parent.parent / "tests"
    if lang == "python":
        acceptance_dir = candidate_tests if (candidate_tests / "python" / "acceptance_test.py").exists() else repo_tests
        test_script = acceptance_dir / "python" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
    else:
        acceptance_dir = candidate_tests if (candidate_tests / "nodejs" / "acceptance-test.js").exists() else repo_tests
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js"
        cmd = ["node", str(test_script)]

    # 注入 FakeProcStore 环境变量
    env = {**os.environ, "PROC_MONITOR_FAKE": "1"}

    try:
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
        details.append(f"✗ 验收异常: {e}")

    passed = min(passed, total)
    return passed, total, details


# ============================================================
# 语言检测
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "commands" / "monitor.py").exists():
        return "python"
    if (p / "commands" / "monitor.js").exists():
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
        print("确保 commands/monitor.py 或 commands/monitor.js 存在")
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

    STATIC_MAX_SCORE = 37  # 32 基础 + F5(3) + F6(2)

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
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)


if __name__ == "__main__":
    main()
