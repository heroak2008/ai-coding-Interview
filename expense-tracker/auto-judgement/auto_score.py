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

_behavior_spec = importlib.util.spec_from_file_location(
    "expense_behavior_checks", Path(__file__).with_name("behavior_checks.py")
)
_behavior = importlib.util.module_from_spec(_behavior_spec)
_behavior_spec.loader.exec_module(_behavior)


class ExpenseTrackerChecker(BaseChecker):
    LEVELS = {
        "baseline": ["analyze"],
        "L1": ["--group-by"],
        "L2": ["--budget", "--trend"],
        "L3": ["--dedup", "--overflow"],
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.lang = self._detect_lang()
        if self.lang == "python":
            self.main_path = self.dir / "main.py"
            self.analyzer_path = self.dir / "services" / "analyzer.py"
            self.test_path = self.dir.parent / "tests" / "python" / "acceptance_test.py"
        elif self.lang == "java":
            self.main_path = self.dir / "src" / "main" / "java" / "expensetracker" / "Main.java"
            self.analyzer_path = self.dir / "src" / "main" / "java" / "expensetracker" / "service" / "Analyzer.java"
            self.test_path = self.dir.parent / "tests" / "java" / "AcceptanceTest.java"
        elif self.lang == "nodejs":
            self.main_path = self.dir / "main.js"
            self.analyzer_path = self.dir / "services" / "analyzer.js"
            self.test_path = self.dir.parent / "tests" / "nodejs" / "acceptance_test.js"
        else:
            self.main_path = self.dir / "main.py"
            self.analyzer_path = self.dir / "services" / "analyzer.py"
            self.test_path = self.dir.parent / "tests" / "python" / "acceptance_test.py"
        self.main_code = read_file(self.main_path)
        self.analyzer_code = read_file(self.analyzer_path)
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _detect_lang(self):
        if (self.dir / "main.py").exists():
            return "python"
        if (self.dir / "pom.xml").exists():
            return "java"
        if (self.dir / "package.json").exists():
            return "nodejs"
        return "python"

    def _check_baseline(self):
        if not self.main_code:
            return False, f"入口文件不存在 ({self.lang})"
        if self.lang == "python" and "analyze" in self.main_code and "CsvLoader" in self.main_code:
            return True, "基线功能完整 (Python)"
        if self.lang == "java" and "analyze" in self.main_code and "CsvLoader" in self.main_code:
            return True, "基线功能完整 (Java)"
        if self.lang == "nodejs" and "analyze" in self.main_code and "CsvLoader" in self.main_code:
            return True, "基线功能完整 (Node.js)"
        return False, "基线功能不完整"

    def _check_l1(self):
        if not self.main_code:
            return False, "入口文件不存在"
        if "--group-by" in self.main_code or "group_by" in self.main_code or "groupBy" in self.main_code:
            return True, "L1 --group-by 已实现"
        if self.analyzer_code and "group" in self.analyzer_code.lower():
            return True, "L1 分组统计已实现"
        return False, "L1 未实现"

    def _check_l2(self):
        if not self.main_code:
            return False, "入口文件不存在"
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
            return False, "入口文件不存在"
        has_dedup = "--dedup" in self.main_code or "dedup" in self.main_code.lower()
        has_overflow = "--overflow" in self.main_code or "overflow" in self.main_code.lower()
        if has_dedup and has_overflow:
            return True, "L3 --dedup 和 --overflow 已实现"
        return False, "L3 未完整实现"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在", {}
        if self.lang == "python":
            cases = re.findall(r'^def test_(\w+)', self.test_code, re.MULTILINE)
        elif self.lang == "java":
            cases = re.findall(r'void\s+test(\w+)\s*\(', self.test_code)
        elif self.lang == "nodejs":
            cases = re.findall(r'function\s+test(\w+)|const\s+test(\w+)\s*=|test(\w+)\s*=\s*\(', self.test_code)
            cases = [c1 or c2 or c3 for c1, c2, c3 in cases]
        else:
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
            level_ok = cnt >= 3
            level_score = 1 if level_ok else 0
            results[f"{level} 测试分布"] = {
                "pass": level_ok,
                "message": f"{level} 命名测试 {cnt} 个（需 >= 3，命名前缀 test_{level.lower()}_）",
                "score": level_score,
            }
            score += level_score

        return results, score


if __name__ == "__main__":
    # 默认自动检测语言目录：python > java > nodejs
    if len(sys.argv) > 1:
        project_dir = sys.argv[1]
    else:
        _base = Path(__file__).resolve().parent.parent
        if (_base / "python" / "main.py").exists():
            project_dir = str(_base / "python")
        elif (_base / "java" / "pom.xml").exists():
            project_dir = str(_base / "java")
        elif (_base / "nodejs" / "package.json").exists():
            project_dir = str(_base / "nodejs")
        else:
            project_dir = str(_base / "python")
    checker = ExpenseTrackerChecker(project_dir)
    results, static_score = checker.check_all()
    STATIC_MAX_SCORE = 41  # 基线5 + L1(8) + L2(10) + L3(10) + 测试数量5 + 每级分布3
    print_static_results(results, static_score, STATIC_MAX_SCORE)
    print("\n以上静态检查仅供诊断，不计入功能分。")
    behavior = _behavior.run_checks(project_dir)
    if behavior['status'] != 'checked':
        print("验收环境不可用，不生成自动分: " + behavior['error'])
        sys.exit(2)
    for item in behavior['checks']:
        print(f"{'PASS' if item['passed'] else 'FAIL'}: {item['level']} {item['name']} (+{item['awarded']}) {item['error']}")
    print("累计完成级别: " + ', '.join(behavior['completed_levels']))
    print_summary(0, behavior['score'], 0, dynamic_max=42, static_label="静态诊断（不计分）")
