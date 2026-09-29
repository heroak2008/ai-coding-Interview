"""Log Parser 自动化评审脚本

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir|python>

示例:
    python auto_score.py python                 # 评审题库自带的 python 骨架
    python auto_score.py E:\\candidate\\pkg     # 评审候选包目录

动态验收运行题库侧 tests/python/acceptance_test.py（候选人不可修改），
通过 CANDIDATE_PROJECT_DIR 环境变量指向被评审项目。
"""

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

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

STATIC_MAX_SCORE = 11  # 命令覆盖(5) + 存储层对接(4) + 测试用例数量(2)
ACCEPTANCE_TOTAL = 7


class LogParserChecker(BaseChecker):
    COMMANDS = ["parse", "stats", "errors", "timeline"]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "parse.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_parse.py"
        alt_test = self.dir / "tests" / "test_commands.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        for cmd in self.COMMANDS:
            fn_name = f"cmd_{cmd}"
            pattern = rf'def {fn_name}\('
            match = re.search(pattern, self.commands_code)
            if match:
                chunk = self.commands_code[match.end():match.end() + 500]
                if "TODO: implement" not in chunk:
                    implemented.append(cmd)
        missing = [c for c in self.COMMANDS if c not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_import = "from storage.logstore import" in self.commands_code or \
                     "from storage import" in self.commands_code
        has_calls = bool(re.search(r'(?:store|LogStore)\.\w+\(', self.commands_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        return False, "未正确使用 store"

    def _count_test_cases(self):
        """统计含 assert 断言的测试函数（空壳与仅注释提及 assert 的不计入）。"""
        if not self.test_code:
            return 0, "测试文件不存在"
        # 函数体边界：到下一个 def/class（任意缩进）为止（greedy + lookahead 截断）；
        # 去掉注释与 docstring 后仍需出现 assert，才认定为有效断言
        body_pattern = r'(?:(?!\n\s*(?:def |class )).)*'
        count = 0
        for match in re.finditer(
            r'def (test_\w+)\s*\([^)]*\):(' + body_pattern + r')',
            self.test_code,
            re.DOTALL,
        ):
            body = re.sub(r'"""(?:.|\n)*?"""', '', match.group(2))
            body = re.sub(r'#.*', '', body)
            if re.search(r'^\s*assert\b', body, re.MULTILINE):
                count += 1
        return count, f"发现 {count} 个含断言的测试函数"

    def check_all(self):
        score = 0
        results = {}

        implemented, missing = self._check_commands()
        cmd_ok = len(missing) == 0
        results["命令覆盖"] = {
            "pass": cmd_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 5 if cmd_ok else (3 if len(implemented) >= 3 else 0),
        }
        score += results["命令覆盖"]["score"]

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        evaluate("存储层对接", self._check_store_usage, 4)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)")
                       + "（数量仅供参考，以动态验收为准）",
            "score": 2 if test_ok else (1 if count >= 4 else 0),
        }
        score += results["测试用例数量"]["score"]

        return results, score


# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir):
    """运行 7 个基础验收用例。返回 (passed, total, details)"""
    total = ACCEPTANCE_TOTAL
    passed = 0
    details = []

    # 功能分只能来自题库侧验收脚本，不能执行候选人可修改的测试文件。
    acceptance_dir = Path(__file__).resolve().parent.parent / "tests"
    test_script = acceptance_dir / "python" / "acceptance_test.py"

    try:
        env = os.environ.copy()
        env["CANDIDATE_PROJECT_DIR"] = str(Path(project_dir).resolve())
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [sys.executable, str(test_script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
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
        if passed == 0 and "FAIL:" not in output:
            details.append(f"✗ tests未能运行（stderr: {result.stderr.strip()[:200]}）")
    except Exception as e:
        details.append(f"✗ tests异常: {e}")

    passed = min(passed, total)
    return passed, total, details


# ============================================================
# 主入口
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "main.py").exists() and (p / "commands").is_dir():
        return "python"
    return None


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "python"
    # 允许从任意目录以语言名（python）指代题库内预置项目
    project_dir = arg
    if arg in ("python", "nodejs", "java") and not Path(arg).exists():
        project_dir = Path(__file__).resolve().parent.parent / arg

    lang = detect_language(project_dir)
    if not lang:
        print(f"错误: 无法识别项目语言 ({arg})")
        print("确保 main.py 与 commands/ 目录存在")
        sys.exit(1)

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    # ---- 静态分析 ----
    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    checker = LogParserChecker(project_dir)
    results, static_score = checker.check_all()

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    # ---- 动态验收 ----
    print()
    print("=" * 60)
    print("动态验收")
    print("=" * 60)

    passed, total, details = run_acceptance_tests(project_dir)

    for d in details:
        print(f"  {d}")

    dynamic_score = round(passed / total * 5, 1) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)


if __name__ == "__main__":
    main()
