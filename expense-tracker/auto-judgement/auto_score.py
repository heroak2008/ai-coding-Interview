"""Expense Tracker 自动化评审脚本（逐级闯关）"""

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


class ExpenseTrackerChecker(BaseChecker):
    LEVELS = {
        "baseline": ["analyze"],
        "L1": ["--group-by"],
        "L2": ["--budget", "--trend"],
        "L3": ["--dedup", "--overflow"],
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.main_path = self.dir / "main.py"
        self.main_code = read_file(self.main_path)
        self.analyzer_path = self.dir / "services" / "analyzer.py"
        self.analyzer_code = read_file(self.analyzer_path)
        self.test_path = self.dir.parent / "tests" / "python" / "acceptance_test.py"
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_baseline(self):
        if not self.main_code:
            return False, "main.py 不存在"
        if "analyze" in self.main_code and "CsvLoader" in self.main_code:
            return True, "基线功能完整"
        return False, "基线功能不完整"

    def _check_l1(self):
        if not self.main_code:
            return False, "main.py 不存在"
        if "--group-by" in self.main_code or "group_by" in self.main_code:
            return True, "L1 --group-by 已实现"
        if self.analyzer_code and "group" in self.analyzer_code.lower():
            return True, "L1 分组统计已实现"
        return False, "L1 未实现"

    def _check_l2(self):
        if not self.main_code:
            return False, "main.py 不存在"
        has_budget = "--budget" in self.main_code or "budget" in self.main_code.lower()
        has_trend = "--trend" in self.main_code or "trend" in self.main_code.lower()
        if has_budget and has_trend:
            return True, "L2 --budget 和 --trend 已实现"
        if has_budget:
            return False, "L2 仅实现 --budget，缺少 --trend"
        if has_trend:
            return False, "L2 仅实现 --trend，缺少 --budget"
        return False, "L2 未实现"

    def _check_l3(self):
        if not self.main_code:
            return False, "main.py 不存在"
        has_dedup = "--dedup" in self.main_code or "dedup" in self.main_code.lower()
        has_overflow = "--overflow" in self.main_code or "overflow" in self.main_code.lower()
        if has_dedup and has_overflow:
            return True, "L3 --dedup 和 --overflow 已实现"
        return False, "L3 未完整实现"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在", {}
        cases = re.findall(r'^def test_(\w+)', self.test_code, re.MULTILINE)
        per_level = {"L1": 0, "L2": 0, "L3": 0}
        for name in cases:
            lower = name.lower()
            for level in per_level:
                if lower.startswith(level.lower()):
                    per_level[level] += 1
        return len(cases), f"发现 {len(cases)} 个测试函数", per_level

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        evaluate("基线功能", self._check_baseline, 5)
        evaluate("L1 分组统计", self._check_l1, 8)
        evaluate("L2 预算与趋势", self._check_l2, 10)
        evaluate("L3 重复检测与溢出", self._check_l3, 10)

        count, msg, per_level = self._count_test_cases()
        test_ok = count >= 9
        level_detail = "".join(f" {k}:{v}" for k, v in per_level.items())
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + f" ({level_detail.strip()})" + (" (达标)" if test_ok else " (不达标，需要 >= 9)"),
            "score": 5 if test_ok else (3 if count >= 6 else (1 if count >= 3 else 0)),
        }
        score += results["测试用例数量"]["score"]

        for level, cnt in per_level.items():
            results[f"{level} 测试分布"] = {
                "pass": cnt >= 3,
                "message": f"{level} 命名测试 {cnt} 个（建议 >= 3，命名前缀 test_{level.lower()}_）",
                "score": 0,
            }

        return results, score


if __name__ == "__main__":
    project_dir = sys.argv[1] if len(sys.argv) > 1 else "../python"
    checker = ExpenseTrackerChecker(project_dir)
    results, score = checker.check_all()
    print_static_results(results)
    print_summary(score)