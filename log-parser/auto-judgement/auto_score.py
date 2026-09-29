"""Log Parser 自动化评审脚本"""

import importlib.util
import re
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
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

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
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"),
            "score": 4 if test_ok else (2 if count >= 4 else 0),
        }
        score += results["测试用例数量"]["score"]

        return results, score


if __name__ == "__main__":
    project_dir = sys.argv[1] if len(sys.argv) > 1 else "../python"
    checker = LogParserChecker(project_dir)
    results, score = checker.check_all()
    print_static_results(results)
    print_summary(score)