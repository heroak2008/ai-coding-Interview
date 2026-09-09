"""
自动化评审脚本 — git-analyzer

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 动态验收需要 git 在 PATH 中。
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
# 静态分析基类 — git-analyzer 专属
# ============================================================

class GitAnalyzerBaseChecker(BaseChecker):
    """git-analyzer 语言无关的检查逻辑"""

    COMMANDS = [
        ("summary",   "summary 命令已实现"),
        ("authors",   "authors 命令已实现"),
        ("files",     "files 命令已实现"),
        ("commits",   "commits 命令已实现"),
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


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(GitAnalyzerBaseChecker):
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
            "summary":  r"def cmd_summary\(",
            "authors":  r"def cmd_authors\(",
            "files":    r"def cmd_files\(",
            "commits":  r"def cmd_commits\(",
        }
        for name, pattern in func_patterns.items():
            match = re.search(pattern, self.commands_code)
            if match:
                # 检查函数体是否含 "TODO: implement" 桩文本
                chunk = self.commands_code[match.end():match.end() + 800]
                # 先找到下一个 def 或文件末尾
                next_def = re.search(r'^def ', chunk, re.MULTILINE)
                body = chunk[:next_def.start()] if next_def else chunk
                if 'TODO: implement' not in body:
                    implemented.append(name)
        missing = [c[0] for c in self.COMMANDS if c[0] not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_import = "from storage.gitlog import" in self.commands_code or \
                     "from storage import" in self.commands_code
        store_calls = re.findall(
            r'store\.(get_summary|get_authors|get_files|get_commits)\(',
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
        has_sort = "args.sort" in self.commands_code
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_sort and has_exit2:
            return True, "包含参数验证 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 sort 校验不明确"
        return False, "缺少参数验证或 sys.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        # 期望至少 0, 2
        return "2" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'\.commits?\b',   # "X commits"
            r'changes\b',      # "X changes"
            r'print\(.*:.*\d', # formatted print with numbers
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 1, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)  # \s* 兼容类方法缩进
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 检查 sort 校验是否重复出现
        sort_validations = re.findall(
            r'args\.sort\s*(?:not\s+in|!=)',
            self.commands_code,
        )
        if len(sort_validations) >= 3:
            return False, f"sort 校验重复 {len(sort_validations)} 次，建议提取"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 命令处理函数中不应直接调用 subprocess
        if "subprocess" in self.commands_code:
            return False, "命令文件中发现 subprocess 调用，应通过 store 层"
        return True, "命令文件职责分离正确"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'print\([^)]*错误', self.commands_code)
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

        # 测试模式
        test_patterns = {
            "非法参数测试": r'(?:invalid|非法).*sort|sort.*(?:invalid|非法)',
            "日期过滤测试": r'--since|--until',
            "空结果测试": r'(?:no\s+commits|no\s+authors|no\s+files|no\s+match)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # F7: commits --grep 消息过滤 (2pts)
        evaluate("F7 消息过滤", self._check_grep_filter, 2)
        # F8: authors 时间窗聚合 (3pts)
        evaluate("F8 时间窗作者聚合", self._check_authors_window, 3)
        # F9: --format json JSON 输出 (2pts)
        evaluate("F9 JSON 输出", self._check_format_json, 2)
        # F10: summary 概览统计 (2pts)
        evaluate("F10 概览统计", self._check_summary_output, 2)

        return results, score

    def _check_format_json(self):
        """F9: --format json 输出机器可读 JSON（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        has_json_usage = "json" in self.commands_code.lower()
        has_dump = "json.dumps" in self.commands_code or \
                   "asdict" in self.commands_code or \
                   "__dict__" in self.commands_code
        if has_json_usage and has_dump:
            return True, "--format json 参数 + JSON 序列化均已实现"
        if has_json_usage:
            return False, "有 json 分支但未发现 JSON 序列化调用"
        return False, "未实现 --format json 输出"

    def _check_summary_output(self):
        """F10: summary 输出 total_commits/total_authors 等统计字段。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'def cmd_summary\(.*?\n(.*?)(?=\ndef |\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(1) if m else ""
        if not body or "TODO: implement" in body:
            return False, "summary 命令未实现"
        if "total_commits" in body or "total_authors" in body:
            return True, "summary 已输出概览统计字段"
        return False, "未发现 total_commits/total_authors 等统计字段输出"

    def _check_grep_filter(self):
        """F7: commits --grep 消息子串过滤（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--grep" in main_code or "grep" in self.commands_code
        has_filter = bool(re.search(
            r'(?:\.lower\(\)|\.upper\(\)|\.includes|\.includes\(|in\s+\w+\.message|message.*find)',
            self.commands_code
        ))
        if has_flag and has_filter:
            return True, "--grep 参数 + 消息过滤逻辑均已实现"
        if has_flag:
            return False, "有 --grep 参数但未发现消息过滤逻辑"
        return False, "未实现 commits --grep 消息过滤"

    def _check_authors_window(self):
        """F8: authors --since/--until 需用 get_commits 自行聚合。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--since" in main_code
        # cmd_authors 函数体内使用 get_commits（而非仅 get_authors）
        m = re.search(r'def cmd_authors\(.*?\n(.*?)(?=\ndef |\Z)', self.commands_code, re.DOTALL)
        body = m.group(1) if m else ""
        has_aggregation = "get_commits(" in body and bool(
            re.search(r'(?:count|\+ ?1|len\(|append)', body)
        )
        if has_flag and has_aggregation:
            return True, "authors 时间窗通过 get_commits 聚合实现"
        if "get_commits(" in body:
            return True, "authors 时间窗通过 get_commits 聚合实现"
        return False, "authors 时间窗未使用 get_commits 聚合（get_authors 不支持时间过滤）"


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(GitAnalyzerBaseChecker):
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
            "summary":  r"function cmdSummary\(",
            "authors":  r"function cmdAuthors\(",
            "files":    r"function cmdFiles\(",
            "commits":  r"function cmdCommits\(",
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
        has_import = 'require("' in self.commands_code and "gitlog" in self.commands_code
        store_calls = re.findall(
            r'store\.(getSummary|getAuthors|getFiles|getCommits)\(',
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
        has_sort = "args.sort" in self.commands_code
        has_exit2 = "process.exit(2)" in self.commands_code
        if has_sort and has_exit2:
            return True, "包含参数验证 + exit(2)"
        if has_exit2:
            return True, "包含 exit(2)，但 sort 校验不明确"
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
            r'\.commits?\b',
            r'changes\b',
            r'console\.log\(.*\d',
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

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        sort_validations = re.findall(
            r'args\.sort\s*(?:!==|!=)',
            self.commands_code,
        )
        if len(sort_validations) >= 3:
            return False, f"sort 校验重复 {len(sort_validations)} 次"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        if "execSync" in self.commands_code or "spawn" in self.commands_code:
            return False, "命令文件中发现子进程调用，应通过 store 层"
        return True, "命令文件职责分离正确"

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

        test_patterns = {
            "非法参数测试": r'(?:invalid|非法).*sort|sort.*(?:invalid|非法)',
            "日期过滤测试": r'--since|--until',
            "空结果测试": r'(?:no\s+commits|no\s+authors|no\s+files|no\s+match)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # F7: commits --grep 消息过滤 (2pts)
        evaluate("F7 消息过滤", self._check_grep_filter, 2)
        # F8: authors 时间窗聚合 (3pts)
        evaluate("F8 时间窗作者聚合", self._check_authors_window, 3)
        # F9: --format json JSON 输出 (2pts)
        evaluate("F9 JSON 输出", self._check_format_json, 2)
        # F10: summary 概览统计 (2pts)
        evaluate("F10 概览统计", self._check_summary_output, 2)

        return results, score

    def _check_format_json(self):
        """F9: --format json 输出机器可读 JSON（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        has_json_usage = "json" in self.commands_code.lower()
        has_dump = "JSON.stringify" in self.commands_code
        if has_json_usage and has_dump:
            return True, "--format json 参数 + JSON 序列化均已实现"
        if has_json_usage:
            return False, "有 json 分支但未发现 JSON 序列化调用"
        return False, "未实现 --format json 输出"

    def _check_summary_output(self):
        """F10: summary 输出 totalCommits/totalAuthors 等统计字段。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        m = re.search(r'cmdSummary.*?\{(.*?)(?=\n(?:async )?function cmd|\Z)',
                      self.commands_code, re.DOTALL)
        body = m.group(1) if m else ""
        if not body or "TODO: implement" in body:
            return False, "summary 命令未实现"
        if "totalCommits" in body or "totalAuthors" in body:
            return True, "summary 已输出概览统计字段"
        return False, "未发现 totalCommits/totalAuthors 等统计字段输出"

    def _check_grep_filter(self):
        """F7: commits --grep 消息子串过滤（命令层实现）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--grep" in main_code or "grep" in self.commands_code
        has_filter = bool(re.search(
            r'(?:\.lower\(\)|\.upper\(\)|\.includes|\.includes\(|in\s+\w+\.message|message.*find)',
            self.commands_code
        ))
        if has_flag and has_filter:
            return True, "--grep 参数 + 消息过滤逻辑均已实现"
        if has_flag:
            return False, "有 --grep 参数但未发现消息过滤逻辑"
        return False, "未实现 commits --grep 消息过滤"

    def _check_authors_window(self):
        """F8: authors --since/--until 需用 getCommits 自行聚合。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "index.js") or ""
        has_flag = "--since" in main_code
        # cmdAuthors 函数体内使用 getCommits（而非仅 getAuthors）
        m = re.search(r'cmdAuthors.*?\{(.*?)(?=\n(?:async )?function cmd|\Z)', self.commands_code, re.DOTALL)
        body = m.group(1) if m else self.commands_code
        has_aggregation = "getCommits(" in body and bool(
            re.search(r'(?:count|\+ ?1|length|push|\+\+)', body)
        )
        if has_flag and has_aggregation:
            return True, "authors 时间窗通过 getCommits 聚合实现"
        if "getCommits(" in body:
            return True, "authors 时间窗通过 getCommits 聚合实现"
        return False, "authors 时间窗未使用 getCommits 聚合（getAuthors 不支持时间过滤）"



# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例。返回 (passed, total, details)

    验收脚本在题库侧 tests/ 目录运行，自带确定性 git 仓库夹具
    （fixtures.TempRepo / createTempRepo，含 1 个 merge 提交、3 位作者），
    通过 CANDIDATE_PROJECT_DIR 环境变量定位候选人项目。
    """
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
            timeout=120,  # 夹具需逐个创建确定性 git 仓库，放宽时限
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

    STATIC_MAX_SCORE = 46  # 37 基础项 + F7(2) + F8(3) + F9(2) + F10(2)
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
