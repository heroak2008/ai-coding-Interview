"""
自动化评审脚本 — schema-validator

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
import shutil
import subprocess
import sys
import tempfile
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
# 静态分析基类 — schema-validator 专属
# ============================================================

class SchemaValidatorBaseChecker(BaseChecker):
    """schema-validator 语言无关的检查逻辑。

    评分维度基于 FEATURES.md 的 F1-F4 功能与题目说明.md 的验收标准：
        - F1 基础校验 validate()
        - F2 类型强转
        - F3 optional 语义
        - F4 嵌套 Schema
    """

    FEATURES = [
        ("F1", "基础校验 validate"),
        ("F2", "类型强转"),
        ("F3", "optional 语义"),
        ("F4", "嵌套 Schema"),
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.engine_path = None
        self.engine_code = None
        self.schema_path = None
        self.schema_code = None
        self.validators_path = None
        self.validators_code = None
        self.init_path = None
        self.init_code = None

    # ---- 子类需实现的检查方法 ----
    def _check_validate_implemented(self):
        raise NotImplementedError

    def _check_type_coercion(self):
        raise NotImplementedError

    def _check_optional_semantics(self):
        raise NotImplementedError

    def _check_nested_schema(self):
        raise NotImplementedError


    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError

    def _run_acceptance_tests(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(SchemaValidatorBaseChecker):
    """Python 实现的静态检查。

    检查 sv/storage/validator_engine.py、sv/models/schema.py、
    sv/models/validators.py、sv/__init__.py 以及测试文件。
    """

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.engine_path = self.dir / "sv" / "storage" / "validator_engine.py"
        self.engine_code = read_file(self.engine_path)
        self.schema_path = self.dir / "sv" / "models" / "schema.py"
        self.schema_code = read_file(self.schema_path)
        self.validators_path = self.dir / "sv" / "models" / "validators.py"
        self.validators_code = read_file(self.validators_path)
        self.init_path = self.dir / "sv" / "__init__.py"
        self.init_code = read_file(self.init_path)
        # 测试文件：优先项目内 tests/test_*.py，回退到项目外 tests/python/acceptance_test.py
        self.test_path = self.dir / "tests" / "test_validator.py"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("test_*.py")) if (self.dir / "tests").exists() else []
            parent_acceptance = self.dir.parent / "tests" / "python" / "acceptance_test.py"
            if candidates:
                self.test_path = candidates[0]
            elif parent_acceptance.exists():
                self.test_path = parent_acceptance
        self.test_code = read_file(self.test_path)

    def _extract_function_body(self, code, func_pattern, max_chars=2000):
        """从 Python 代码中提取指定函数的函数体文本（剥离注释和文档字符串）。"""
        if not code:
            return ""
        match = re.search(func_pattern, code)
        if not match:
            return ""
        chunk = code[match.end():match.end() + max_chars]
        next_def = re.search(r'^def ', chunk, re.MULTILINE)
        body = chunk[:next_def.start()] if next_def else chunk
        return self._strip_python_comments(body)

    @staticmethod
    def _strip_python_comments(text):
        """剥离 Python 注释（# 单行）和文档字符串（''' / \"\"\"）。"""
        text = re.sub(r'"""[\s\S]*?"""', '', text)
        text = re.sub(r"'''[\s\S]*?'''", '', text)
        lines = []
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith('#'):
                continue
            if '#' in line:
                in_string = False
                quote_char = None
                result = []
                i = 0
                while i < len(line):
                    ch = line[i]
                    if in_string:
                        result.append(ch)
                        if ch == quote_char and (i == 0 or line[i - 1] != '\\'):
                            in_string = False
                    else:
                        if ch in ('"', "'"):
                            in_string = True
                            quote_char = ch
                            result.append(ch)
                        elif ch == '#':
                            break
                        else:
                            result.append(ch)
                    i += 1
                lines.append(''.join(result))
            else:
                lines.append(line)
        return '\n'.join(lines)

    def _check_validate_implemented(self):
        """F1: validate() 核心实现 — 不再是 not_implemented 桩代码。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'def validate\(')
        if not body:
            return False, "未找到 validate 函数"
        if "not_implemented" in body or "Validate() not implemented" in body:
            return False, "validate 仍为 not_implemented 桩代码"
        if "TODO" in body and "implement" in body.lower():
            return False, "validate 含 TODO implement 标记"
        return True, "validate 已实现（非桩代码）"

    def _check_type_coercion(self):
        """F2: 类型强转 — validate 中调用 _coerce_type 并处理强转错误。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'def validate\(')
        if not body:
            return False, "未找到 validate 函数"
        has_coerce_call = "_coerce_type" in body and re.search(r'_coerce_type\s*\(', body)
        has_type_error = re.search(r'rule\s*=\s*["\']type["\']|rule=["\']type["\']', body) or \
                         '"type"' in body or "'type'" in body
        if has_coerce_call and has_type_error:
            return True, "validate 调用 _coerce_type 并收集 type 错误"
        if has_coerce_call:
            return True, "validate 调用 _coerce_type 做类型强转"
        return False, "validate 未调用 _coerce_type"

    def _check_optional_semantics(self):
        """F3: optional 语义 — 缺失字段填 default，值为 None 跳过校验，必填缺失报 required。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'def validate\(')
        if not body:
            return False, "未找到 validate 函数"
        checks = []
        if re.search(r'\.optional\b', body) or "optional" in body:
            checks.append("引用 optional")
        if "default" in body:
            checks.append("引用 default")
        if re.search(r'["\']required["\']', body):
            checks.append("报 required 错误")
        if len(checks) >= 2:
            return True, f"optional 语义已处理 ({', '.join(checks)})"
        if len(checks) == 1:
            return False, f"optional 语义不完整 ({checks[0]})"
        return False, "validate 未处理 optional 语义"

    def _check_nested_schema(self):
        """F4: 嵌套 Schema — 递归调用 validate 并拼接嵌套路径。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'def validate\(')
        if not body:
            return False, "未找到 validate 函数"
        has_nested_ref = "nested_schema" in body
        has_recursive_call = re.search(r'validate\s*\(', body) is not None and has_nested_ref
        has_path_concat = re.search(
            r'f["\']\{[^}]*\}\.\{[^}]*\}["\']|field_path.*\.|BuildNestedPath|.*\..*err',
            body
        ) is not None or "." in body and has_nested_ref
        if has_recursive_call and has_path_concat:
            return True, "递归校验嵌套 Schema 并拼接路径"
        if has_recursive_call:
            return True, "递归校验嵌套 Schema"
        if has_nested_ref:
            return False, "引用了 nested_schema 但未递归调用 validate"
        return False, "validate 未处理嵌套 Schema"


    def _check_no_duplicate_logic(self):
        """检查 validate 中是否存在明显重复逻辑。"""
        if not self.engine_code:
            return True, "引擎文件不存在（跳过）"
        body = self._extract_function_body(self.engine_code, r'def validate\(')
        if not body:
            return True, "未找到 validate（跳过）"
        coerce_calls = len(re.findall(r'_coerce_type\s*\(', body))
        if coerce_calls > 3:
            return False, f"_coerce_type 调用 {coerce_calls} 次，可能存在重复"
        validate_calls = len(re.findall(r'validate\s*\(', body))
        if validate_calls > 2:
            return False, f"validate 递归调用 {validate_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _run_acceptance_tests(self):
        """运行 Python 验收测试。"""
        acceptance_path = (
            Path(__file__).resolve().parent.parent
            / "tests"
            / "python"
            / "acceptance_test.py"
        )
        if not acceptance_path or not acceptance_path.exists():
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
        m = re.search(r'结果:\s*(\d+)\s*/\s*(\d+)\s*通过', output)
        if m:
            passed, total = int(m.group(1)), int(m.group(2))
            return passed, total, f"验收测试通过 {passed}/{total}"
        m = re.search(r'(\d+)\s*/\s*(\d+)\s*通过', output)
        if m:
            passed, total = int(m.group(1)), int(m.group(2))
            return passed, total, f"验收测试通过 {passed}/{total}"
        if result.returncode == 0:
            cases = re.findall(r'^\s*def test_\w+', self.test_code or "", re.MULTILINE)
            total = len(cases) if cases else 4
            return total, total, f"验收测试全部通过 ({total}/{total})"
        return 0, 0, f"验收测试执行失败 (exit={result.returncode})"

    def check_all(self):
        """运行所有静态检查，返回 (results, score)。"""
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. F1 validate 核心实现 (6pts)
        evaluate("F1 validate 核心实现", self._check_validate_implemented, 6)

        # 2. F2 类型强转 (4pts)
        evaluate("F2 类型强转", self._check_type_coercion, 4)

        # 3. F3 optional 语义 (3pts)
        evaluate("F3 optional 语义", self._check_optional_semantics, 3)

        # 4. F4 嵌套 Schema (4pts)
        evaluate("F4 嵌套 Schema", self._check_nested_schema, 4)

        # 5. 测试用例数量 (3pts)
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

        # 6. 测试模式检查 (4 项各 1pt = 4pts)
        test_patterns = {
            "错误收集非短路": r'(?:non.?shortcircuit|非短路|collect all errors|all errors|is_valid\s+is\s+False|is_valid\s*==\s*False)',
            "类型强转测试": r'(?:type.?coercion|强转|string.?to.?int|"\d+"|coerce)',
            "optional 缺失": r'(?:optional.*missing|optional.*default|optional.*None|缺失.*填充|optional_field)',
            "嵌套 Schema": r'(?:nested.*schema|嵌套.*Schema|address\.city|\.city|nested_schema|field_path.*\.)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 1 if ok else 0,
            }
            if ok:
                score += 1

        # 7. 无重复逻辑 (2pts)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        return results, score


# ============================================================
# Go 检查器
# ============================================================

class GoChecker(SchemaValidatorBaseChecker):
    """Go 实现的静态检查。

    检查 engine/engine.go、models/schema.go、validators/validators.go
    以及 main.go 中的 runDemo 与测试文件。
    """

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.engine_path = self.dir / "engine" / "engine.go"
        self.engine_code = read_file(self.engine_path)
        self.schema_path = self.dir / "models" / "schema.go"
        self.schema_code = read_file(self.schema_path)
        self.validators_path = self.dir / "validators" / "validators.go"
        self.validators_code = read_file(self.validators_path)
        self.init_path = self.dir / "main.go"
        self.init_code = read_file(self.init_path)
        # 测试文件：优先项目外 tests/go/acceptance_test.go，回退到项目内 *_test.go
        self.test_path = self.dir.parent / "tests" / "go" / "acceptance_test.go"
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("*_test.go")) if (self.dir / "tests").exists() else []
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path)

    def _extract_function_body(self, code, func_pattern, max_chars=3000):
        """从 Go 代码中提取指定函数的函数体文本（剥离注释）。"""
        if not code:
            return ""
        match = re.search(func_pattern, code)
        if not match:
            return ""
        chunk = code[match.end():match.end() + max_chars]
        next_func = re.search(r'^func ', chunk, re.MULTILINE)
        body = chunk[:next_func.start()] if next_func else chunk
        return self._strip_go_comments(body)

    @staticmethod
    def _strip_go_comments(text):
        """剥离 Go 注释（// 单行 和 /* */ 块注释）。"""
        text = re.sub(r'/\*[\s\S]*?\*/', '', text)
        lines = []
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith('//'):
                continue
            if '//' in line:
                in_string = False
                quote_char = None
                result = []
                i = 0
                while i < len(line):
                    ch = line[i]
                    if in_string:
                        result.append(ch)
                        if ch == quote_char and (i == 0 or line[i - 1] != '\\'):
                            in_string = False
                    else:
                        if ch in ('"', "'", '`'):
                            in_string = True
                            quote_char = ch
                            result.append(ch)
                        elif ch == '/' and i + 1 < len(line) and line[i + 1] == '/':
                            break
                        else:
                            result.append(ch)
                    i += 1
                lines.append(''.join(result))
            else:
                lines.append(line)
        return '\n'.join(lines)

    def _check_validate_implemented(self):
        """F1: Validate() 核心实现 — 不再是 not_implemented 桩代码。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'func Validate\(')
        if not body:
            return False, "未找到 Validate 函数"
        if "not_implemented" in body or "Validate() not implemented" in body:
            return False, "Validate 仍为 not_implemented 桩代码"
        if "TODO" in body and "implement" in body.lower():
            return False, "Validate 含 TODO implement 标记"
        return True, "Validate 已实现（非桩代码）"

    def _check_type_coercion(self):
        """F2: 类型强转 — Validate 中调用 CoerceType 并处理强转错误。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'func Validate\(')
        if not body:
            return False, "未找到 Validate 函数"
        has_coerce_call = re.search(r'CoerceType\s*\(', body) is not None
        has_type_error = re.search(r'Rule:\s*["\']type["\']|"type"', body) is not None
        if has_coerce_call and has_type_error:
            return True, "Validate 调用 CoerceType 并收集 type 错误"
        if has_coerce_call:
            return True, "Validate 调用 CoerceType 做类型强转"
        return False, "Validate 未调用 CoerceType"

    def _check_optional_semantics(self):
        """F3: optional 语义 — 缺失字段填 Default，必填缺失报 required。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'func Validate\(')
        if not body:
            return False, "未找到 Validate 函数"
        checks = []
        if "Optional" in body:
            checks.append("引用 Optional")
        if "Default" in body:
            checks.append("引用 Default")
        if re.search(r'["\']required["\']', body):
            checks.append("报 required 错误")
        if len(checks) >= 2:
            return True, f"optional 语义已处理 ({', '.join(checks)})"
        if len(checks) == 1:
            return False, f"optional 语义不完整 ({checks[0]})"
        return False, "Validate 未处理 optional 语义"

    def _check_nested_schema(self):
        """F4: 嵌套 Schema — 递归调用 Validate 并拼接嵌套路径。"""
        if not self.engine_code:
            return False, "校验引擎文件不存在"
        body = self._extract_function_body(self.engine_code, r'func Validate\(')
        if not body:
            return False, "未找到 Validate 函数"
        has_nested_ref = "NestedSchema" in body
        has_recursive_call = re.search(r'Validate\s*\(', body) is not None and has_nested_ref
        has_path_concat = "BuildNestedPath" in body or re.search(
            r'fmt\.Sprintf\([^)]*\.[^)]*\)|.*\+%s\.%s', body
        ) is not None
        if has_recursive_call and has_path_concat:
            return True, "递归校验嵌套 Schema 并拼接路径"
        if has_recursive_call:
            return True, "递归校验嵌套 Schema"
        if has_nested_ref:
            return False, "引用了 NestedSchema 但未递归调用 Validate"
        return False, "Validate 未处理嵌套 Schema"


    def _check_no_duplicate_logic(self):
        """检查 Validate 中是否存在明显重复逻辑。"""
        if not self.engine_code:
            return True, "引擎文件不存在（跳过）"
        body = self._extract_function_body(self.engine_code, r'func Validate\(')
        if not body:
            return True, "未找到 Validate（跳过）"
        coerce_calls = len(re.findall(r'CoerceType\s*\(', body))
        if coerce_calls > 3:
            return False, f"CoerceType 调用 {coerce_calls} 次，可能存在重复"
        validate_calls = len(re.findall(r'Validate\s*\(', body))
        if validate_calls > 2:
            return False, f"Validate 递归调用 {validate_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'func Test\w+', self.test_code)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _run_acceptance_tests(self):
        """运行 Go 验收测试。"""
        acceptance_path = (
            Path(__file__).resolve().parent.parent
            / "tests"
            / "go"
            / "acceptance_test.go"
        )
        if not acceptance_path.exists():
            return 0, 0, "验收测试文件不存在"
        try:
            with tempfile.TemporaryDirectory(prefix="schema-validator-tests-") as temp:
                test_dir = Path(temp)
                shutil.copy2(acceptance_path, test_dir / "acceptance_test.go")
                candidate_module = self.dir.as_posix()
                (test_dir / "go.mod").write_text(
                    "module schema-validator-tests\n\n"
                    "go 1.21\n\n"
                    "require schema-validator v0.0.0-00010101000000-000000000000\n",
                    encoding="utf-8",
                )
                subprocess.run(
                    [
                        "go",
                        "mod",
                        "edit",
                        f"-replace=schema-validator={candidate_module}",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=str(test_dir),
                )
                result = subprocess.run(
                    ["go", "test", "-v", "-count=1", "-run", "Test", "."],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=str(test_dir),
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
            m = re.search(r'ok\s+\S+\s+', output)
            if m and result.returncode == 0:
                cases = re.findall(r'func Test\w+', self.test_code or "")
                total = len(cases) if cases else 4
                return total, total, f"验收测试全部通过 ({total}/{total})"
            return 0, 0, f"未能解析测试结果 (exit={result.returncode})"
        return passed, total, f"验收测试通过 {passed}/{total}"

    def check_all(self):
        """运行所有静态检查，返回 (results, score)。"""
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. F1 Validate 核心实现 (6pts)
        evaluate("F1 Validate 核心实现", self._check_validate_implemented, 6)

        # 2. F2 类型强转 (4pts)
        evaluate("F2 类型强转", self._check_type_coercion, 4)

        # 3. F3 optional 语义 (3pts)
        evaluate("F3 optional 语义", self._check_optional_semantics, 3)

        # 4. F4 嵌套 Schema (4pts)
        evaluate("F4 嵌套 Schema", self._check_nested_schema, 4)

        # 5. 测试用例数量 (3pts)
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

        # 6. 测试模式检查 (4 项各 1pt = 4pts)
        test_patterns = {
            "错误收集非短路": r'(?:CollectAllErrors|non.?shortcircuit|len\(.*Errors\)\s*[!=]=\s*2|all errors|非短路)',
            "类型强转测试": r'(?:TypeCoercion|type.?coercion|强转|"30"|string.?to.?int)',
            "optional 缺失": r'(?:OptionalField|optional.*missing|optional.*nil|Optional:\s*true)',
            "嵌套 Schema": r'(?:NestedSchema|nested.*schema|address\.city|嵌套|FieldPath.*\.)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 1 if ok else 0,
            }
            if ok:
                score += 1

        # 7. 无重复逻辑 (2pts)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        return results, score


# ============================================================
# 主入口
# ============================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python auto_score.py <project_dir>")
        print("示例: python auto_score.py ../python")
        print("      python auto_score.py ../go")
        sys.exit(1)

    project_dir = sys.argv[1]
    resolved = Path(project_dir).resolve()
    lang = "go" if resolved.name == "go" else "python"

    if lang == "python":
        checker = PythonChecker(project_dir)
    else:
        checker = GoChecker(project_dir)

    results, static_score = checker.check_all()
    static_max = 26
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