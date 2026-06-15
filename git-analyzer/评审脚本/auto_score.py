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

import os
import re
import subprocess
import sys
from pathlib import Path


# ============================================================
# 基础工具
# ============================================================

def read_file(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


# ============================================================
# 静态分析基类
# ============================================================

class BaseChecker:
    """语言无关的检查逻辑基类"""

    def __init__(self, project_dir):
        self.dir = Path(project_dir).resolve()
        self.commands_path = None
        self.commands_code = None
        self.test_path = None
        self.test_code = None

    # ---- 命令覆盖检查 ----

    COMMANDS = [
        ("summary",   "summary 命令已实现"),
        ("authors",   "authors 命令已实现"),
        ("files",     "files 命令已实现"),
        ("commits",   "commits 命令已实现"),
    ]

    def _check_commands(self):
        raise NotImplementedError

    # ---- 公共检查 ----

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

    def _check_test_pattern(self, patterns):
        if not self.test_code:
            return []
        found = []
        for name, pat in patterns.items():
            if re.search(pat, self.test_code):
                found.append(name)
        return found

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _check_module_separation(self):
        raise NotImplementedError

    def _check_error_messages(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(BaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "analyze.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_analyze.py"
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
        cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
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

        return results, score


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(BaseChecker):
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

        return results, score


# ============================================================
# 动态验收测试
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 4 个基础验收用例。返回 (passed, total, details)"""
    total = 4
    passed = 0
    details = []

    acceptance_dir = Path(__file__).resolve().parent.parent / "验收测试"
    if lang == "python":
        test_script = acceptance_dir / "python" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
    else:
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js"
        cmd = ["node", str(test_script)]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(acceptance_dir),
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
        details.append(f"✗ 验收测试异常: {e}")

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

    STATIC_MAX_SCORE = 37
    # 4+4+3+3+2+3+2+2+2+2+2+2+2+2 = 37
    # Endpoint:4 Store:4 Param:3 Exit:3 Format:2 TestCount:3
    # 3 patterns * 2 = 6, NoDup:2 Sep:2 Errors:2 = 37
    STATIC_MAX_SCORE = 37

    for label, r in results.items():
        if isinstance(r, dict):
            icon = "✓" if r["pass"] else "✗"
            print(f"  {icon} {label}: {r['message']} (+{r['score']})")

    print(f"\n静态得分: {static_score}/{STATIC_MAX_SCORE}")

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
    total_score = static_score + dynamic_score
    total_max = STATIC_MAX_SCORE + 5

    print()
    print("=" * 60)
    print("建议评分汇总")
    print("=" * 60)
    print(f"  静态分析: {static_score}/{STATIC_MAX_SCORE}")
    print(f"  动态验收: {dynamic_score}/5")
    print(f"  自动评分: {total_score}/{total_max}")

    auto_max = 42
    auto_score = total_score
    print()
    print(f"  自动评分建议: {auto_score}/{auto_max} 分")
    print(f"  （此分数对应总评分中约 {auto_max} 分的可自动化部分）")
    print()
    print(f"  剩余 {100 - auto_max} 分需面试官人工评定")
    print(f"  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解")
    print()


if __name__ == "__main__":
    main()
