"""
自动化评审脚本 — incremental-parser

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../go

注意: 本脚本不需要任何外部依赖（仅标准库）。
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


class IncrParserBaseChecker(BaseChecker):
    PARSERS = [
        ("JsonParser", "JSON 解析器已实现"),
        ("KvParser",   "KV 解析器已实现"),
        ("AutoDetect", "自动探测解析器已实现"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = None
        self.commands_code = None
        self.parsers_dir = None

    def _check_parsers(self):
        raise NotImplementedError

    def _check_base_parser_inheritance(self):
        raise NotImplementedError

    def _check_can_parse_accuracy(self):
        raise NotImplementedError

    def _check_autodetect(self):
        raise NotImplementedError

    def _check_stats_command(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _run_acceptance_tests(self):
        raise NotImplementedError


class PythonChecker(IncrParserBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "parse_cmd.py"
        self.commands_code = read_file(self.commands_path)
        self.parsers_dir = self.dir / "parsers"
        self.test_path = self.dir / "tests" / "test_parsers.py"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            parent_acceptance = self.dir.parent / "tests" / "python" / "acceptance_test.py"
            if candidates:
                self.test_path = candidates[0]
            elif parent_acceptance.exists():
                self.test_path = parent_acceptance
        self.test_code = read_file(self.test_path)

    def _check_parsers(self):
        implemented = []
        missing = []
        parser_files = {
            "JsonParser": self.parsers_dir / "json_parser.py",
            "KvParser":   self.parsers_dir / "kv_parser.py",
        }
        for name, path in parser_files.items():
            code = read_file(path)
            if code and "class" in code and "BaseParser" in code:
                implemented.append(name)
            else:
                missing.append(name)
        auto_code = read_file(self.parsers_dir / "auto_detect_parser.py")
        if auto_code and "class" in auto_code:
            implemented.append("AutoDetect")
        else:
            missing.append("AutoDetect")
        return implemented, missing

    def _check_base_parser_inheritance(self):
        parser_files = list(self.parsers_dir.glob("*_parser.py"))
        if not parser_files:
            return False, "未找到解析器文件"
        all_inherit = True
        for pf in parser_files:
            if pf.name == "base_parser.py":
                continue
            code = read_file(pf) or ""
            if "BaseParser" not in code:
                all_inherit = False
                break
        if all_inherit:
            return True, "所有解析器均继承 BaseParser"
        return False, "存在未继承 BaseParser 的解析器"

    def _check_can_parse_accuracy(self):
        json_code = read_file(self.parsers_dir / "json_parser.py") or ""
        kv_code = read_file(self.parsers_dir / "kv_parser.py") or ""
        checks = []
        if 'startswith' in json_code and '{' in json_code:
            checks.append("JsonParser can_parse 检查 { 开头")
        if '=' in kv_code and '{' in kv_code:
            checks.append("KvParser can_parse 排除 JSON 行")
        if len(checks) >= 1:
            return True, "; ".join(checks)
        return False, "can_parse 判定逻辑不完善"

    def _check_autodetect(self):
        auto_code = read_file(self.parsers_dir / "auto_detect_parser.py") or ""
        if not auto_code:
            return False, "AutoDetectParser 未实现"
        has_can_parse = "can_parse" in auto_code
        has_parse = "parse" in auto_code
        has_fallback = "skip" in auto_code.lower() or "strict" in auto_code.lower() or "none" in auto_code.lower()
        if has_can_parse and has_parse:
            return True, "AutoDetectParser 已实现 can_parse + parse"
        return False, "AutoDetectParser 实现不完整"


    def _check_stats_command(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        func_match = re.search(r'def cmd_stats\(', self.commands_code)
        if func_match:
            chunk = self.commands_code[func_match.end():func_match.end() + 600]
            if 'TODO: implement' not in chunk:
                return True, "stats 命令已实现"
        return False, "stats 命令未实现"


    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        implemented, missing = self._check_parsers()
        parser_ok = len(missing) == 0
        results["解析器覆盖"] = {
            "pass": parser_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 6 if parser_ok else (3 if len(implemented) >= 1 else 0),
        }
        if parser_ok:
            score += 6
        elif len(implemented) >= 1:
            score += 3

        evaluate("BaseParser 继承", self._check_base_parser_inheritance, 3)
        evaluate("can_parse 判定", self._check_can_parse_accuracy, 3)
        evaluate("自动探测解析器", self._check_autodetect, 4)
        evaluate("stats 命令", self._check_stats_command, 4)

        count, msg = self._count_test_cases()
        test_ok = count >= 6
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 6)"),
            "score": 4 if test_ok else (1 if count >= 4 else 0),
        }
        if test_ok:
            score += 4
        elif count >= 4:
            score += 1

        test_patterns = {
            "JSON 解析": r'(?:json|JSON|JsonParser)',
            "KV 解析": r'(?:kv|KV|KvParser)',
            "混合格式": r'(?:mixed|混合|auto_detect|AutoDetect)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 1 if ok else 0,
            }
            if ok:
                score += 1

        return results, score

    def _run_acceptance_tests(self):
        acceptance_path = (
            Path(__file__).resolve().parent.parent
            / "tests"
            / "python"
            / "acceptance_test.py"
        )
        if not acceptance_path.exists():
            return 0, 0, "验收测试文件不存在"
        try:
            env = os.environ.copy()
            env["CANDIDATE_PROJECT_DIR"] = str(self.dir)
            result = subprocess.run(
                [sys.executable, str(acceptance_path)],
                capture_output=True, text=True, timeout=60,
                cwd=str(acceptance_path.parent),
                env=env,
            )
            output = result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return 0, 0, "验收测试执行超时"
        except Exception as e:
            return 0, 0, f"验收测试执行异常: {e}"
        m = re.search(r'通过:\s*(\d+)\s*/\s*(\d+)', output)
        if m:
            passed, total = int(m.group(1)), int(m.group(2))
            return passed, total, f"验收测试通过 {passed}/{total}"
        m = re.search(r'passed\s+(\d+)', output, re.IGNORECASE)
        if m:
            passed = int(m.group(1))
            m2 = re.search(r'(?:failed|errors)\s+(\d+)', output, re.IGNORECASE)
            failed = int(m2.group(1)) if m2 else 0
            total = passed + failed
            return passed, total, f"验收测试通过 {passed}/{total}"
        if result.returncode == 0:
            cases = re.findall(r'^\s*def test_\w+', self.test_code or "", re.MULTILINE)
            total = len(cases) if cases else 4
            return total, total, f"验收测试全部通过 ({total}/{total})"
        return 0, 0, f"验收测试执行失败 (exit={result.returncode})"


class GoChecker(IncrParserBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "parse_cmd.go"
        self.commands_code = read_file(self.commands_path)
        self.parsers_dir = self.dir / "parsers"
        self.test_path = self.dir / "../tests"/ "go" / "acceptance_test.go"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("*_test.go"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path)

    def _check_parsers(self):
        implemented = []
        missing = []
        parser_files = {
            "JsonParser": self.parsers_dir / "json_parser.go",
            "KvParser":   self.parsers_dir / "kv_parser.go",
        }
        for name, path in parser_files.items():
            code = read_file(path)
            if code and "func" in code and "Parser" in code:
                implemented.append(name)
            else:
                missing.append(name)
        auto_code = read_file(self.parsers_dir / "auto_detect_parser.go")
        if auto_code and "func" in auto_code:
            implemented.append("AutoDetect")
        else:
            missing.append("AutoDetect")
        return implemented, missing

    def _check_base_parser_inheritance(self):
        parser_files = list(self.parsers_dir.glob("*_parser.go"))
        if not parser_files:
            return False, "未找到解析器文件"
        all_impl = True
        for pf in parser_files:
            if pf.name == "base_parser.go":
                continue
            code = read_file(pf) or ""
            if "Parser" not in code:
                all_impl = False
                break
        if all_impl:
            return True, "所有解析器均实现 Parser 接口"
        return False, "存在未实现 Parser 接口的解析器"

    def _check_can_parse_accuracy(self):
        json_code = read_file(self.parsers_dir / "json_parser.go") or ""
        kv_code = read_file(self.parsers_dir / "kv_parser.go") or ""
        checks = []
        if 'HasPrefix' in json_code or 'prefix' in json_code.lower():
            checks.append("JsonParser CanParse 检查前缀")
        if 'Contains' in kv_code or '=' in kv_code:
            checks.append("KvParser CanParse 检查键值格式")
        if len(checks) >= 1:
            return True, "; ".join(checks)
        return False, "CanParse 判定逻辑不完善"

    def _check_autodetect(self):
        auto_code = read_file(self.parsers_dir / "auto_detect_parser.go") or ""
        if not auto_code:
            return False, "自动探测解析器未实现"
        has_can_parse = "CanParse" in auto_code
        has_parse = "Parse" in auto_code
        if has_can_parse or has_parse:
            return True, "自动探测解析器已实现"
        return False, "自动探测解析器实现不完整"


    def _check_stats_command(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        if "CmdStats" in self.commands_code and "TODO" not in self.commands_code.split("CmdStats")[1][:200]:
            return True, "stats 命令已实现"
        return False, "stats 命令未实现"


    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'func Test\w+', self.test_code)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _run_acceptance_tests(self):
        acceptance_path = (
            Path(__file__).resolve().parent.parent
            / "tests"
            / "go"
            / "acceptance_test.go"
        )
        if not acceptance_path.exists():
            return 0, 0, "验收测试文件不存在"
        test_dir = str(acceptance_path.parent)
        try:
            env = os.environ.copy()
            env["CANDIDATE_PROJECT_DIR"] = str(self.dir)
            result = subprocess.run(
                ["go", "test", "-v", "-count=1", "-run", "Test", "."],
                capture_output=True, text=True, timeout=120,
                cwd=test_dir,
                env=env,
            )
            output = result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return 0, 0, "验收测试执行超时"
        except FileNotFoundError:
            return 0, 0, "未找到 go 命令"
        except Exception as e:
            return 0, 0, f"验收测试执行异常: {e}"
        passed = len(re.findall(r'^--- PASS:\s+', output, re.MULTILINE))
        failed = len(re.findall(r'^--- FAIL:\s+', output, re.MULTILINE))
        total = passed + failed
        if total == 0:
            m = re.search(r'ok\s+\S+\s+(\d+)', output)
            if m and result.returncode == 0:
                cases = re.findall(r'func Test\w+', self.test_code or "")
                total = len(cases) if cases else 4
                return total, total, f"验收测试全部通过 ({total}/{total})"
            return 0, 0, f"未能解析测试结果 (exit={result.returncode})"
        return passed, total, f"验收测试通过 {passed}/{total}"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        implemented, missing = self._check_parsers()
        parser_ok = len(missing) == 0
        results["解析器覆盖"] = {
            "pass": parser_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 6 if parser_ok else (3 if len(implemented) >= 1 else 0),
        }
        if parser_ok:
            score += 6
        elif len(implemented) >= 1:
            score += 3

        evaluate("Parser 接口实现", self._check_base_parser_inheritance, 3)
        evaluate("CanParse 判定", self._check_can_parse_accuracy, 3)
        evaluate("自动探测解析器", self._check_autodetect, 4)
        evaluate("stats 命令", self._check_stats_command, 4)

        count, msg = self._count_test_cases()
        test_ok = count >= 6
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 6)"),
            "score": 4 if test_ok else (1 if count >= 4 else 0),
        }
        if test_ok:
            score += 4
        elif count >= 4:
            score += 1
        test_patterns = {
            "JSON 解析": r'(?:json|JSON|JsonParser)',
            "KV 解析": r'(?:kv|KV|KvParser)',
            "混合格式": r'(?:mixed|混合|auto_detect|AutoDetect)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 1 if ok else 0,
            }
            if ok:
                score += 1

        return results, score


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python auto_score.py <project_dir>")
        print("示例: python auto_score.py ../python")
        print("      python auto_score.py ../go")
        sys.exit(1)

    project_dir = sys.argv[1]
    lang = "go" if project_dir.endswith("go") else "python"

    if lang == "python":
        checker = PythonChecker(project_dir)
    else:
        checker = GoChecker(project_dir)

    results, static_score = checker.check_all()
    static_max = 27
    print_static_results(results, static_score, static_max)

    dynamic_max = 5
    passed, total, msg = checker._run_acceptance_tests()
    print(f"\n动态验收: {msg}")
    if total > 0:
        dynamic_score = round(passed / total * dynamic_max, 1)
    else:
        dynamic_score = 0
    print(f"  动态得分: {dynamic_score}/{dynamic_max} (通过 {passed}/{total} 用例)")
    print_summary(static_score, dynamic_score, static_max, dynamic_max)