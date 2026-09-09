"""
自动化评审脚本 — json-diff

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir>

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs

注意: 本脚本不需要任何外部依赖（仅标准库）。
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
# 静态分析基类 — json-diff 专属
# ============================================================

class JsonDiffBaseChecker(BaseChecker):
    """json-diff 语言无关的检查逻辑"""

    COMMANDS = [
        ("diff",    "diff 命令已实现"),
        ("keys",    "keys 命令已实现"),
        ("summary", "summary 命令已实现"),
        ("strict",  "strict 命令已实现"),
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

    def _check_file_load_error_handling(self):
        raise NotImplementedError

    def _check_nested_type_mismatch(self):
        raise NotImplementedError

    def _check_null_vs_missing(self):
        raise NotImplementedError


# ============================================================
# Python 检查器
# ============================================================

class PythonChecker(JsonDiffBaseChecker):
    # 禁用的现成 diff 库（禁库政策）——本题考核手写 JSON 深度比较
    LIB_PATTERNS = [
        r'\bimport\s+deepdiff\b',
        r'\bfrom\s+deepdiff\b',
        r'\bimport\s+dictdiffer\b',
        r'\bfrom\s+dictdiffer\b',
        r'\bimport\s+jsondiff\b',
        r'\bfrom\s+jsondiff\b',
        r'\bimport\s+json_tools\b',
        r'\bfrom\s+json_tools\b',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "diff.py"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "test_diff.py"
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
            "diff":    r"def cmd_diff\(",
            "keys":    r"def cmd_keys\(",
            "summary": r"def cmd_summary\(",
            "strict":  r"def cmd_strict\(",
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
        has_import = "from storage.jsonloader import" in self.commands_code or \
                     "from storage import" in self.commands_code
        load_calls = re.findall(
            r'loader\.(load|deep_compare)\(',
            self.commands_code,
        )
        if has_import and load_calls:
            unique = set(load_calls)
            return True, f"已导入 loader 并调用 {len(load_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 loader"
        return False, "导入 loader 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "exists" in self.commands_code or "FileNotFoundError" in self.commands_code
        has_exit2 = "sys.exit(2)" in self.commands_code
        if has_file_check or has_exit2:
            return True, "包含参数验证或 exit(2)"
        # 预置架构将错误处理集中在 main.py（try/except FileNotFoundError/ValueError），
        # 命令函数通过 loader 异常向上传递即视为利用了集中式校验
        main_code = read_file(self.dir / "main.py") or ""
        if "FileNotFoundError" in main_code and "loader.load(" in self.commands_code:
            return True, "利用 main.py 集中式错误处理（loader 异常上抛）"
        return False, "缺少参数验证或 sys.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'sys\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        # Also check main.py for exit codes
        main_code = read_file(self.dir / "main.py")
        if main_code:
            for m in re.finditer(r'sys\.exit\((\d)\)', main_code):
                codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 sys.exit 调用"
        return "1" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'print\(.*:.*→',       # diff output format "path: type — old → new"
            r'added=|removed=|changed=',  # summary format
            r'Only in',             # keys output
            r'No differences found', # no diff message
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 2, f"发现 {found} 类格式化输出模式"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)  # \s* 兼容类方法缩进
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def _check_no_duplicate_logic(self):
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # Check if loader.load calls are repeated unnecessarily
        # 4 个命令各加载 2 个文件属正常用法（8 次），超过才算重复
        load_calls = self.commands_code.count("loader.load(")
        if load_calls > 8:
            return False, f"loader.load 调用 {load_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 json.load/open 读文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用 diff 库导入（{pat}）"
        # 命令处理函数中不应直接调用 json.load/open
        if "json.load" in self.commands_code or "open(" in self.commands_code:
            return False, "命令文件中发现直接文件操作，应通过 loader 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_nested_type_mismatch(self):
        """F9: 嵌套类型不匹配逐层报告（strict 透传 + 点号路径输出）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        # strict 命令必须把 strict=True 透传给存储层递归比较
        has_strict_pass = "strict=True" in self.commands_code or \
                          "deep_compare(" in self.commands_code and "strict" in self.commands_code
        # 差异路径按点号格式输出（存储层生成，命令层需保留完整 path 而非仅末段键名）
        has_path_output = "e.path" in self.commands_code or "entry.path" in self.commands_code or \
                          ".path" in self.commands_code
        if has_strict_pass and has_path_output:
            return True, "strict 透传 + 嵌套路径输出均已实现"
        if has_strict_pass:
            return False, "已透传 strict 但输出未保留嵌套路径"
        return False, "未将 strict=True 透传给 deep_compare"

    def _check_null_vs_missing(self):
        """F10: null 与缺键区分（存在性用 in 判断，不得用假值判断吞掉 null）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        # 命令层必须实际调用存储层深度比较，F10 语义才有落点（桩代码不给分）
        if "deep_compare(" not in self.commands_code:
            return False, "未调用 loader.deep_compare，null 语义无从体现"
        # 假值判断是 null 杀手：if not v / if not value 会把 null 与缺键混同
        has_bad_null_check = any(
            re.search(rf'if\s+not\s+{name}\s*[:\]]', self.commands_code)
            for name in ("v", "value", "val", "old_value", "new_value")
        )
        has_presence_check = " in obj" in self.commands_code or \
                             " in data" in self.commands_code or \
                             ".get(" in self.commands_code or \
                             "is None" in self.commands_code
        if has_bad_null_check:
            return False, "发现 if not v 假值判断，会把 null 与缺键/假值混同（F10）"
        if has_presence_check:
            return True, "键存在性判断未使用假值捷径（null 安全）"
        return True, "未发现假值判断（null 语义未破坏）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'print\([^)]*错误', self.commands_code)
        return len(errors) >= 1, f"发现 {len(errors)} 处错误消息"

    def _check_file_load_error_handling(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        # Check for try/except handling of FileNotFoundError
        has_try = "try:" in self.commands_code
        has_except = "except" in self.commands_code
        main_code = read_file(self.dir / "main.py") or ""
        has_main_try = "try:" in main_code
        has_main_except = "FileNotFoundError" in main_code or "ValueError" in main_code
        if (has_try and has_except) or (has_main_try and has_main_except):
            return True, "检测到文件加载错误处理"
        return False, "未检测到文件加载错误处理（try/except）"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 命令覆盖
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

        # 2. 存储层对接
        evaluate("存储层对接", self._check_store_usage, 4)

        # 3. 参数验证
        evaluate("参数验证", self._check_param_validation, 3)

        # 4. 退出码正确
        evaluate("退出码正确", self._check_exit_codes, 3)

        # 5. 格式化输出
        evaluate("格式化输出", self._check_formatted_output, 2)

        # 6. 测试用例数量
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

        # 7-9. 测试模式检查
        test_patterns = {
            "类型严格比较": r'(?:strict|type_mismatch|TYPE_MISMATCH)',
            "嵌套路径": r'(?:a\.b\.c|\.c["\']|nested|嵌套)',
            "键比较": r'(?:Only in file|keys|Both files have)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        # 10. 无重复逻辑
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        # 11. 模块职责分离
        evaluate("模块职责分离", self._check_module_separation, 2)

        # 12. 清晰错误消息
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # 13. 文件加载错误处理
        evaluate("文件加载错误处理", self._check_file_load_error_handling, 2)

        # 14. F5: 数组元素级对比 (3pts)
        evaluate("F5 数组元素级对比", self._check_arrays_mode, 3)

        # 15. F6: summary --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: keys --deep 嵌套键路径 (3pts)
        evaluate("F7 嵌套键路径比较", self._check_deep_keys, 3)

        # 17. F8: diff --ignore-keys (2pts)
        evaluate("F8 忽略指定键", self._check_ignore_keys, 2)

        # 18. F9: 嵌套类型不匹配语义 (2pts)
        evaluate("F9 嵌套类型不匹配", self._check_nested_type_mismatch, 2)

        # 19. F10: null 与缺键区分 (2pts)
        evaluate("F10 null与缺键区分", self._check_null_vs_missing, 2)

        return results, score

    def _check_ignore_keys(self):
        """F8: diff --ignore-keys 忽略指定键（嵌套生效）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "ignore" not in self.commands_code.lower():
            return False, "未实现 --ignore-keys"
        if re.search(r'ignore.*(?:split|,\s*\])|\.split\(', self.commands_code):
            return True, "已实现 --ignore-keys 忽略逻辑"
        return True, "检测到 ignore 相关实现"

    def _check_arrays_mode(self):
        """F5: --arrays 数组元素级对比。需要参数注册 + 命令层下标递归逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--arrays" in main_code or "arrays" in self.commands_code
        has_index_logic = bool(re.search(
            r'(?:enumerate\s*\(|\[\s*\d+\s*\]|range\s*\(\s*len|\[i\]|\[\s*\{)',
            self.commands_code
        ))
        if has_flag and has_index_logic:
            return True, "--arrays 参数 + 下标递归逻辑均已实现"
        if has_flag:
            return False, "有 --arrays 参数但未发现数组下标递归逻辑"
        return False, "未实现 --arrays 数组元素级对比"

    def _check_format_json(self):
        """F6: summary --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--format" in main_code or "format" in self.commands_code
        has_json_output = "json.dumps" in self.commands_code or "json.dumps" in main_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 summary --format json 结构化输出"

    def _check_deep_keys(self):
        """F7: keys --deep 嵌套键路径比较。需要参数注册 + 递归键路径收集逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "main.py") or ""
        has_flag = "--deep" in main_code or "deep" in self.commands_code
        has_path_logic = bool(re.search(
            r'(?:f["\'].*\{.*\}\.|["\']\.["\']|prefix.*key|path.*key)',
            self.commands_code
        )) and ("items()" in self.commands_code or "isinstance" in self.commands_code)
        if has_flag and has_path_logic:
            return True, "--deep 参数 + 嵌套键路径递归逻辑均已实现"
        if has_flag:
            return False, "有 --deep 参数但未发现嵌套键路径收集逻辑"
        return False, "未实现 keys --deep 嵌套键路径比较"


# ============================================================
# Node.js 检查器
# ============================================================

class NodeChecker(JsonDiffBaseChecker):
    # 禁用的现成 diff 库（禁库政策）—— require / import 两种形式
    LIB_PATTERNS = [
        r'require\s*\(\s*["\']deep-diff["\']',
        r'require\s*\(\s*["\']deep-object-diff["\']',
        r'require\s*\(\s*["\']json-diff["\']',
        r'require\s*\(\s*["\']jsondiffpatch["\']',
        r'require\s*\(\s*["\']microdiff["\']',
        r'from\s+["\']deep-diff["\']',
        r'from\s+["\']deep-object-diff["\']',
        r'from\s+["\']json-diff["\']',
        r'from\s+["\']jsondiffpatch["\']',
        r'from\s+["\']microdiff["\']',
    ]

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.commands_path = self.dir / "commands" / "diff.js"
        self.commands_code = read_file(self.commands_path)
        self.test_path = self.dir / "tests" / "diff.test.js"
        self.test_code = read_file(self.test_path)

    def _check_commands(self):
        if not self.commands_code:
            return [], "命令文件不存在"
        implemented = []
        func_patterns = {
            "diff":    r"function cmdDiff\(",
            "keys":    r"function cmdKeys\(",
            "summary": r"function cmdSummary\(",
            "strict":  r"function cmdStrict\(",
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
        has_import = 'require("' in self.commands_code and "jsonloader" in self.commands_code
        load_calls = re.findall(
            r'loader\.(load|deepCompare)\(',
            self.commands_code,
        )
        if has_import and load_calls:
            unique = set(load_calls)
            return True, f"已导入 loader 并调用 {len(load_calls)} 次 ({', '.join(sorted(unique))})"
        if not has_import:
            return False, "未导入 loader"
        return False, "导入 loader 但未调用其方法"

    def _check_param_validation(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_file_check = "exists" in self.commands_code
        has_exit2 = "process.exit(2)" in self.commands_code
        # Also check index.js
        index_code = read_file(self.dir / "index.js") or ""
        has_index_exit2 = "process.exit(2)" in index_code
        if has_file_check or has_exit2 or has_index_exit2:
            return True, "包含参数验证或 exit(2)"
        return False, "缺少参数验证或 process.exit(2)"

    def _check_exit_codes(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        codes = set()
        for m in re.finditer(r'process\.exit\((\d)\)', self.commands_code):
            codes.add(m.group(1))
        # Also check index.js
        index_code = read_file(self.dir / "index.js") or ""
        for m in re.finditer(r'process\.exit\((\d)\)', index_code):
            codes.add(m.group(1))
        msg = f"发现退出码: {', '.join(sorted(codes))}" if codes else "未发现 process.exit 调用"
        return "1" in codes, msg

    def _check_formatted_output(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        patterns = [
            r'console\.log\(.*→',       # diff output format
            r'added=|removed=|changed=',  # summary format
            r'Only in',                  # keys output
            r'No differences found',     # no diff message
        ]
        found = sum(1 for p in patterns if re.search(p, self.commands_code))
        return found >= 2, f"发现 {found} 类格式化输出模式"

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
        # 4 个命令各加载 2 个文件属正常用法（8 次），超过才算重复
        load_calls = self.commands_code.count("loader.load(")
        if load_calls > 8:
            return False, f"loader.load 调用 {load_calls} 次，可能存在重复"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        """禁库 + 不直接 readFileSync/JSON.parse 读文件。"""
        if not self.commands_code:
            return True, "命令文件不存在（跳过）"
        # 禁库检查
        for pat in self.LIB_PATTERNS:
            if re.search(pat, self.commands_code, re.IGNORECASE):
                return False, f"发现禁用 diff 库导入（{pat}）"
        if "readFileSync" in self.commands_code or "JSON.parse" in self.commands_code:
            return False, "命令文件中发现直接文件操作，应通过 loader 层"
        return True, "命令文件职责分离正确（无禁库、无直读）"

    def _check_nested_type_mismatch(self):
        """F9: 嵌套类型不匹配逐层报告（strict 透传 + 点号路径输出）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        # strict 命令必须把 strict=true 透传给存储层递归比较
        has_strict_pass = "deepCompare(" in self.commands_code and "true" in self.commands_code
        # 差异路径按点号格式输出（存储层生成，命令层需保留完整 path 而非仅末段键名）
        has_path_output = ".path" in self.commands_code
        if has_strict_pass and has_path_output:
            return True, "strict 透传 + 嵌套路径输出均已实现"
        if has_strict_pass:
            return False, "已透传 strict 但输出未保留嵌套路径"
        return False, "未将 strict=true 透传给 deepCompare"

    def _check_null_vs_missing(self):
        """F10: null 与缺键区分（存在性用 in 判断，不得用假值判断吞掉 null）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        # 命令层必须实际调用存储层深度比较，F10 语义才有落点（桩代码不给分）
        if "deepCompare(" not in self.commands_code:
            return False, "未调用 loader.deepCompare，null 语义无从体现"
        # 假值判断是 null 杀手：if (!v) / if (!value) 会把 null 与缺键混同
        has_bad_null_check = any(
            re.search(rf'if\s*\(\s*!\s*{name}\s*\)', self.commands_code)
            for name in ("v", "value", "val", "old_value", "new_value")
        )
        has_presence_check = " in obj" in self.commands_code or \
                             " in data" in self.commands_code or \
                             " in d1" in self.commands_code or \
                             " in d2" in self.commands_code or \
                             "!== undefined" in self.commands_code or \
                             "=== null" in self.commands_code or \
                             "!== null" in self.commands_code
        if has_bad_null_check:
            return False, "发现 if (!v) 假值判断，会把 null 与缺键/假值混同（F10）"
        if has_presence_check:
            return True, "键存在性判断未使用假值捷径（null 安全）"
        return True, "未发现假值判断（null 语义未破坏）"

    def _check_error_messages(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        errors = re.findall(r'错误', self.commands_code)
        return len(errors) >= 1, f"发现 {len(errors)} 处错误消息"

    def _check_file_load_error_handling(self):
        if not self.commands_code:
            return False, "命令文件不存在"
        has_try = "try {" in self.commands_code
        has_catch = "catch" in self.commands_code
        index_code = read_file(self.dir / "index.js") or ""
        has_index_try = "try {" in index_code
        has_index_catch = "catch" in index_code
        if (has_try and has_catch) or (has_index_try and has_index_catch):
            return True, "检测到文件加载错误处理"
        return False, "未检测到文件加载错误处理（try/catch）"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 命令覆盖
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

        # 2. 存储层对接
        evaluate("存储层对接", self._check_store_usage, 4)

        # 3. 参数验证
        evaluate("参数验证", self._check_param_validation, 3)

        # 4. 退出码正确
        evaluate("退出码正确", self._check_exit_codes, 3)

        # 5. 格式化输出
        evaluate("格式化输出", self._check_formatted_output, 2)

        # 6. 测试用例数量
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

        # 7-9. 测试模式检查
        test_patterns = {
            "类型严格比较": r'(?:strict|type_mismatch|TYPE_MISMATCH)',
            "嵌套路径": r'(?:a\.b\.c|nested|嵌套)',
            "键比较": r'(?:Only in file|keys|Both files have)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {
                "pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0,
            }
            if ok:
                score += 2

        # 10. 无重复逻辑
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        # 11. 模块职责分离
        evaluate("模块职责分离", self._check_module_separation, 2)

        # 12. 清晰错误消息
        evaluate("清晰错误消息", self._check_error_messages, 2)

        # 13. 文件加载错误处理
        evaluate("文件加载错误处理", self._check_file_load_error_handling, 2)

        # 14. F5: 数组元素级对比 (3pts)
        evaluate("F5 数组元素级对比", self._check_arrays_mode, 3)

        # 15. F6: summary --format json (2pts)
        evaluate("F6 结构化输出", self._check_format_json, 2)

        # 16. F7: keys --deep 嵌套键路径 (3pts)
        evaluate("F7 嵌套键路径比较", self._check_deep_keys, 3)

        # 17. F8: diff --ignore-keys (2pts)
        evaluate("F8 忽略指定键", self._check_ignore_keys, 2)

        # 18. F9: 嵌套类型不匹配语义 (2pts)
        evaluate("F9 嵌套类型不匹配", self._check_nested_type_mismatch, 2)

        # 19. F10: null 与缺键区分 (2pts)
        evaluate("F10 null与缺键区分", self._check_null_vs_missing, 2)

        return results, score

    def _check_ignore_keys(self):
        """F8: diff --ignore-keys 忽略指定键（嵌套生效）。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        if "ignore" not in self.commands_code.lower():
            return False, "未实现 --ignore-keys"
        if re.search(r'ignore.*(?:split|,\s*\])|\.split\(', self.commands_code):
            return True, "已实现 --ignore-keys 忽略逻辑"
        return True, "检测到 ignore 相关实现"

    def _check_arrays_mode(self):
        """F5: --arrays 数组元素级对比。需要参数注册 + 命令层下标递归逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "index.js") or ""
        has_flag = "--arrays" in main_code or "arrays" in self.commands_code
        has_index_logic = bool(re.search(
            r'(?:forEach|\[\s*\d+\s*\]|for\s*\(.{0,20}length|\[i\]|\[\s*\{)',
            self.commands_code
        ))
        if has_flag and has_index_logic:
            return True, "--arrays 参数 + 下标递归逻辑均已实现"
        if has_flag:
            return False, "有 --arrays 参数但未发现数组下标递归逻辑"
        return False, "未实现 --arrays 数组元素级对比"

    def _check_format_json(self):
        """F6: summary --format json 结构化输出。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "index.js") or ""
        has_flag = "--format" in main_code or "format" in self.commands_code
        has_json_output = "JSON.stringify" in self.commands_code or "JSON.stringify" in main_code
        if has_flag and has_json_output:
            return True, "--format json 参数 + JSON 序列化输出均已实现"
        if has_json_output:
            return True, "已实现 JSON 序列化输出"
        return False, "未实现 summary --format json 结构化输出"

    def _check_deep_keys(self):
        """F7: keys --deep 嵌套键路径比较。需要参数注册 + 递归键路径收集逻辑。"""
        if not self.commands_code:
            return False, "命令文件不存在"
        main_code = read_file(self.dir / "index.js") or ""
        has_flag = "--deep" in main_code or "deep" in self.commands_code
        has_path_logic = bool(re.search(
            r'(?:`\$\{.*\}\.|"\."|\'\.\'|prefix.*key|path.*key)',
            self.commands_code
        )) and ("Object.keys" in self.commands_code or "Object.entries" in self.commands_code)
        if has_flag and has_path_logic:
            return True, "--deep 参数 + 嵌套键路径递归逻辑均已实现"
        if has_flag:
            return False, "有 --deep 参数但未发现嵌套键路径收集逻辑"
        return False, "未实现 keys --deep 嵌套键路径比较"


# ============================================================
# 动态tests
# ============================================================

def run_acceptance_tests(project_dir, lang):
    """运行 7 个基础验收用例。返回 (passed, total, details)"""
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
            timeout=30,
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
    if (p / "commands" / "diff.py").exists():
        return "python"
    if (p / "commands" / "diff.js").exists():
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
        print("确保 commands/diff.py 或 commands/diff.js 存在")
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

    STATIC_MAX_SCORE = 51  # 37 基础项 + F5(3) + F6(2) + F7(3) + F8(2) + F9(2) + F10(2)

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
