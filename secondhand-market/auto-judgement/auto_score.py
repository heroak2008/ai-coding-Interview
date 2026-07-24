"""
自动化评审脚本 — secondhand-market
"""

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("base_checker", _ROOT / "base_checker.py")
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
read_file = _base.read_file
resolve_java_env = _base.resolve_java_env
BaseChecker = _base.BaseChecker
print_static_results = _base.print_static_results
print_summary = _base.print_summary


class SecondhandBaseChecker(BaseChecker):
    ENDPOINTS = {
        "POST /items": (201, "发布商品"),
        "GET /items": (200, "查看列表"),
        "GET /items/{id}": (200, "获取详情"),
        "PATCH /items/{id}/reserve": (200, "预留商品"),
        "PATCH /items/{id}/complete": (200, "完成交易"),
        "DELETE /items/{id}": (204, "下架商品"),
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = None
        self.routes_code = None

    def _check_endpoints(self): raise NotImplementedError
    def _check_store_usage(self): raise NotImplementedError
    def _check_transition_usage(self): raise NotImplementedError
    def _check_error_format(self): raise NotImplementedError
    def _check_status_codes(self): raise NotImplementedError
    def _count_test_cases(self): raise NotImplementedError
    def _check_invalid_transition_test(self): raise NotImplementedError
    def _check_delete_reserved_test(self): raise NotImplementedError
    def _check_not_found_test(self): raise NotImplementedError
    def _check_updated_at(self): raise NotImplementedError
    def _check_invalid_transition_handling(self): raise NotImplementedError
    def _check_no_duplicate_logic(self): raise NotImplementedError
    def _check_module_separation(self): raise NotImplementedError


class PythonChecker(SecondhandBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "items.py"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "test_items.py"
        alt = self.dir / "tests" / "test_routes.py"
        if not self.test_path.exists() and alt.exists(): self.test_path = alt
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code: return [], "路由文件不存在"
        implemented = []
        patterns = [
            ("POST /items", r'@router\.post\s*\(\s*""'), ("GET /items", r'@router\.get\s*\(\s*""'),
            ("GET /items/{id}", r'@router\.get\s*\(\s*"/\{\w+\}"'), ("PATCH /items/{id}/reserve", r'@router\.patch\s*\(\s*"/\{\w+\}/reserve"'),
            ("PATCH /items/{id}/complete", r'@router\.patch\s*\(\s*"/\{\w+\}/complete"'), ("DELETE /items/{id}", r'@router\.delete\s*\(\s*"/\{\w+\}"'),
        ]
        for label, pat in patterns:
            m = re.search(pat, self.routes_code)
            if m:
                chunk = self.routes_code[m.end():m.end() + 1000]
                if "status_code=501" not in chunk: implemented.append(label)
        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        has_import = "from storage.store import" in self.routes_code
        calls = re.findall(r'store\.(create_item|get_item|list_items|transition_status|delete_item)\(', self.routes_code)
        if has_import and calls: return True, f"已导入 store 并调用 {len(calls)} 次"
        if not has_import: return False, "未导入 store"
        return False, "导入 store 但未调用"

    def _check_transition_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "transition_status" in self.routes_code: return True, "reserve/complete 调用 transition_status"
        return False, "未检测到 transition_status 调用"

    def _check_error_format(self):
        if not self.routes_code: return False, "路由文件不存在"
        errors = re.findall(r'"error"\s*:', self.routes_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误响应"

    def _check_status_codes(self):
        if not self.routes_code: return False, "路由文件不存在"
        found = []
        for code, pat in [("201", r'status_code\s*=\s*201'), ("204", r'status_code\s*=\s*204'), ("400", r'status_code\s*=\s*400'), ("404", r'404')]:
            if re.search(pat, self.routes_code): found.append(code)
        return bool(found), f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        return len(re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)), "发现测试函数"

    def _check_invalid_transition_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:invalid|illegal|非法).*transition|transition.*(?:invalid|非法)|sold.*available|available.*sold', self.test_code, re.IGNORECASE)), "检测到非法状态转换测试"

    def _check_delete_reserved_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'delete.*reserved|reserved.*delete|删除.*预留|预留.*删除', self.test_code, re.IGNORECASE)), "检测到删除reserved商品测试"

    def _check_not_found_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'not.?found|404|不存在', self.test_code, re.IGNORECASE)), "检测到不存在ID测试"

    def _check_no_duplicate_logic(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        validations = re.findall(r'status.*not.*in|ItemStatus.*not.*in', self.routes_code, re.IGNORECASE)
        if len(validations) >= 3: return False, f"状态校验重复 {len(validations)} 次"
        return True, "未发现明显重复逻辑"

    def _check_updated_at(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "updated_at" in self.routes_code: return True, "检测到 updated_at 引用"
        return False, "未检测到 updated_at 引用"

    def _check_invalid_transition_handling(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "ValueError" in self.routes_code or "transition_status" in self.routes_code: return True, "检测到 ValueError 或 transition_status 处理"
        return False, "未检测到非法状态转换处理"

    def _check_module_separation(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        if re.search(r'self\._items|_items\[', self.routes_code): return False, "路由直接操作内部数据"
        return True, "路由职责分离正确"

    def check_all(self):
        score = 0; results = {}
        def evaluate(label, fn, ms):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": ms if ok else 0}
            if ok: score += ms

        implemented, missing = self._check_endpoints()
        ep_ok = len(missing) == 0
        results["端点覆盖"] = {"pass": ep_ok, "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""), "score": 4 if ep_ok else (2 if len(implemented) >= 3 else 0)}
        if ep_ok: score += 4
        elif len(implemented) >= 3: score += 2

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("状态机对接", self._check_transition_usage, 3)
        evaluate("错误格式统一", self._check_error_format, 3)
        evaluate("状态码正确", self._check_status_codes, 2)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1

        evaluate("测试: 非法状态转换", self._check_invalid_transition_test, 2)
        evaluate("测试: 删除reserved", self._check_delete_reserved_test, 2)
        evaluate("测试: 不存在ID", self._check_not_found_test, 2)
        evaluate("updatedAt 自动刷新", self._check_updated_at, 2)
        evaluate("非法状态转换处理", self._check_invalid_transition_handling, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code or ""), 2)
        return results, score


class NodeChecker(SecondhandBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "items.js"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "items.test.js"
        alt = self.dir / "tests" / "routes.test.js"
        if not self.test_path.exists() and alt.exists(): self.test_path = alt
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code: return [], "路由文件不存在"
        implemented = []
        patterns = [("POST /items", r'router\.post\s*\(\s*"/"'), ("GET /items", r'router\.get\s*\(\s*"/"'),
            ("GET /items/{id}", r'router\.get\s*\(\s*"/:id"'), ("PATCH /items/{id}/reserve", r'router\.patch\s*\(\s*"/:id/reserve"'),
            ("PATCH /items/{id}/complete", r'router\.patch\s*\(\s*"/:id/complete"'), ("DELETE /items/{id}", r'router\.delete\s*\(\s*"/:id"')]
        for label, pat in patterns:
            m = re.search(pat, self.routes_code)
            if m:
                chunk = self.routes_code[m.end():m.end() + 1000]
                if "501" not in chunk: implemented.append(label)
        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        has_import = 'require("' in self.routes_code and "store" in self.routes_code
        calls = re.findall(r'store\.(createItem|getItem|listItems|transitionStatus|deleteItem)\(', self.routes_code)
        if has_import and calls: return True, f"已导入 store 并调用 {len(calls)} 次"
        if not has_import: return False, "未导入 store"
        return False, "导入 store 但未调用"

    def _check_transition_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "transitionStatus" in self.routes_code: return True, "reserve/complete 调用 transitionStatus"
        return False, "未检测到 transitionStatus 调用"

    def _check_error_format(self):
        if not self.routes_code: return False, "路由文件不存在"
        errors = re.findall(r'["\']error["\']\s*:', self.routes_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误响应"

    def _check_status_codes(self):
        if not self.routes_code: return False, "路由文件不存在"
        found = []
        for code, pat in [("201", r'\.status\s*\(\s*201'), ("204", r'\.status\s*\(\s*204'), ("400", r'\.status\s*\(\s*400'), ("404", r'\.status\s*\(\s*404')]:
            if re.search(pat, self.routes_code): found.append(code)
        return bool(found), f"使用正确状态码: {', '.join(found)}" if found else "状态码不完整"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        return len(re.findall(r'\btest\s*\(|\bit\s*\(', self.test_code)), "发现测试用例"

    def _check_invalid_transition_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'invalid.*transition|sold.*available|available.*sold', self.test_code, re.IGNORECASE)), "检测到非法状态转换测试"

    def _check_delete_reserved_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'delete.*reserved|reserved.*delete', self.test_code, re.IGNORECASE)), "检测到删除reserved测试"

    def _check_not_found_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'not.?found|404', self.test_code, re.IGNORECASE)), "检测到不存在ID测试"

    def _check_no_duplicate_logic(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        return True, "未发现明显重复逻辑"

    def _check_updated_at(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "updatedAt" in self.routes_code: return True, "检测到 updatedAt 引用"
        return False, "未检测到 updatedAt 引用"

    def _check_invalid_transition_handling(self):
        if not self.routes_code: return False, "路由文件不存在"
        if ("try" in self.routes_code and "catch" in self.routes_code) or "transitionStatus" in self.routes_code: return True, "检测到 try/catch 或 transitionStatus 处理"
        return False, "未检测到非法状态转换处理"

    def _check_module_separation(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        if re.search(r'store\._items|_items\[', self.routes_code): return False, "路由直接操作内部数据"
        return True, "路由职责分离正确"

    def check_all(self):
        score = 0; results = {}
        def evaluate(label, fn, ms):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": ms if ok else 0}
            if ok: score += ms

        implemented, missing = self._check_endpoints()
        ep_ok = len(missing) == 0
        results["端点覆盖"] = {"pass": ep_ok, "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""), "score": 4 if ep_ok else (2 if len(implemented) >= 3 else 0)}
        if ep_ok: score += 4
        elif len(implemented) >= 3: score += 2

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("状态机对接", self._check_transition_usage, 3)
        evaluate("错误格式统一", self._check_error_format, 3)
        evaluate("状态码正确", self._check_status_codes, 2)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1

        evaluate("测试: 非法状态转换", self._check_invalid_transition_test, 2)
        evaluate("测试: 删除reserved", self._check_delete_reserved_test, 2)
        evaluate("测试: 不存在ID", self._check_not_found_test, 2)
        evaluate("updatedAt 自动刷新", self._check_updated_at, 2)
        evaluate("非法状态转换处理", self._check_invalid_transition_handling, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code or ""), 2)
        return results, score


class JavaChecker(SecondhandBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "src" / "main" / "java" / "com" / "interview" / "secondhand" / "routes" / "ItemController.java"
        self.routes_code = read_file(self.routes_path)
        self.test_path = None
        for candidate in [
            self.dir / "src" / "test" / "java" / "com" / "interview" / "secondhand" / "ItemControllerTest.java",
            self.dir / "src" / "test" / "java" / "com" / "interview" / "secondhand" / "ItemTest.java",
        ]:
            if candidate.exists():
                self.test_path = candidate
                break
        self.test_code = read_file(self.test_path) if self.test_path and self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code: return [], "路由文件不存在"
        implemented = []
        patterns = [("POST /items", r'@PostMapping'), ("GET /items", r'@GetMapping\s*\(\s*(?:""|/\{)'),
                     ("GET /items/{id}", r'@GetMapping\s*\(\s*"/\{'), ("PATCH /items/{id}/reserve", r'@PatchMapping\s*\(\s*"/\{[^}]+\}/reserve"'),
                     ("PATCH /items/{id}/complete", r'@PatchMapping\s*\(\s*"/\{[^}]+\}/complete"'), ("DELETE /items/{id}", r'@DeleteMapping\s*\(\s*"/\{')]
        for label, pat in patterns:
            m = re.search(pat, self.routes_code)
            if m:
                chunk = self.routes_code[m.end():m.end() + 600]
                if "501" not in chunk: implemented.append(label)
        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        has_ref = "ItemStore" in self.routes_code
        calls = re.findall(r'store\.\w+\(', self.routes_code)
        if has_ref and calls: return True, f"已引用 ItemStore 并调用 {len(calls)} 次"
        if not has_ref: return False, "未引用 ItemStore"
        return False, "引用 ItemStore 但未调用"

    def _check_transition_usage(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "transitionStatus" in self.routes_code: return True, "reserve/complete 调用 transitionStatus"
        return False, "未检测到 transitionStatus 调用"

    def _check_error_format(self):
        if not self.routes_code: return False, "路由文件不存在"
        errors = re.findall(r'"error"\s*:', self.routes_code)
        return len(errors) >= 2, f"发现 {len(errors)} 处错误响应"

    def _check_status_codes(self):
        if not self.routes_code: return False, "路由文件不存在"
        found = []
        for code, pat in [("201", r'status\s*\(\s*201|HttpStatus\.CREATED'), ("204", r'status\s*\(\s*204|HttpStatus\.NO_CONTENT'), ("400", r'status\s*\(\s*400|HttpStatus\.BAD_REQUEST'), ("404", r'status\s*\(\s*404|HttpStatus\.NOT_FOUND')]:
            if re.search(pat, self.routes_code): found.append(code)
        return bool(found), f"使用正确状态码: {', '.join(found)}" if found else "状态码不完整"

    def _count_test_cases(self):
        if not self.test_code: return 0, "测试文件不存在"
        return len(re.findall(r'@Test\b', self.test_code)), "发现测试方法"

    def _check_invalid_transition_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'(?:invalid|illegal).*transition|transition.*(?:invalid|illegal)|sold.*available|available.*sold', self.test_code, re.IGNORECASE)), "检测到非法状态转换测试"

    def _check_delete_reserved_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'delete.*reserved|reserved.*delete', self.test_code, re.IGNORECASE)), "检测到删除reserved测试"

    def _check_not_found_test(self):
        if not self.test_code: return False, "测试文件不存在"
        return bool(re.search(r'not.?found|404', self.test_code, re.IGNORECASE)), "检测到不存在ID测试"

    def _check_updated_at(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "updatedAt" in self.routes_code: return True, "检测到 updatedAt 引用"
        return False, "未检测到 updatedAt 引用"

    def _check_invalid_transition_handling(self):
        if not self.routes_code: return False, "路由文件不存在"
        if "IllegalArgumentException" in self.routes_code or "transitionStatus" in self.routes_code: return True, "检测到 IllegalArgumentException 或 transitionStatus 处理"
        return False, "未检测到非法状态转换处理"

    def _check_no_duplicate_logic(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        return True, "未发现明显重复逻辑"

    def _check_module_separation(self):
        if not self.routes_code: return True, "路由文件不存在（跳过）"
        if re.search(r'new Item\(', self.routes_code) and "ItemStore" not in self.routes_code:
            return False, "路由直接创建模型而非通过 store"
        return True, "路由职责分离正确"

    def check_all(self):
        score = 0; results = {}
        def evaluate(label, fn, ms):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": ms if ok else 0}
            if ok: score += ms
        implemented, missing = self._check_endpoints()
        ep_ok = len(missing) == 0
        results["端点覆盖"] = {"pass": ep_ok, "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""), "score": 4 if ep_ok else (2 if len(implemented) >= 3 else 0)}
        if ep_ok: score += 4
        elif len(implemented) >= 3: score += 2
        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("状态机对接", self._check_transition_usage, 3)
        evaluate("错误格式统一", self._check_error_format, 3)
        evaluate("状态码正确", self._check_status_codes, 2)
        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {"pass": test_ok, "message": msg + (" (达标)" if test_ok else " (不达标)"), "score": 3 if test_ok else (1 if count >= 4 else 0)}
        if test_ok: score += 3
        elif count >= 4: score += 1
        evaluate("测试: 非法状态转换", self._check_invalid_transition_test, 2)
        evaluate("测试: 删除reserved", self._check_delete_reserved_test, 2)
        evaluate("测试: 不存在ID", self._check_not_found_test, 2)
        evaluate("updatedAt 自动刷新", self._check_updated_at, 2)
        evaluate("非法状态转换处理", self._check_invalid_transition_handling, 2)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("模块职责分离", self._check_module_separation, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code or ""), 2)
        return results, score


# ============================================================
# 动态验收
# ============================================================

def run_acceptance_tests(project_dir, lang, port="8000"):
    """运行 4 个基础验收用例。返回 (passed, total, details)"""
    total = 4
    passed = 0
    details = []

    acceptance_dir = Path(__file__).resolve().parent.parent / "tests"
    project_dir_resolved = Path(project_dir).resolve()

    env = os.environ.copy()
    env["BASE_URL"] = f"http://localhost:{port}"

    if lang == "python":
        test_script = acceptance_dir / "python" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
        cwd = str(acceptance_dir)
    elif lang == "nodejs":
        test_script = acceptance_dir / "nodejs" / "acceptance-test.js"
        cmd = ["node", str(test_script)]
        cwd = str(acceptance_dir)
    elif lang == "java":
        test_script = acceptance_dir / "java" / "acceptance_test.py"
        cmd = [sys.executable, str(test_script)]
        cwd = str(acceptance_dir)
    else:
        return 0, total, [f"✗ 不支持的语言: {lang}"]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, cwd=cwd,
            encoding="utf-8", errors="replace", env=env,
        )
        output = (result.stdout or "") + (result.stderr or "")
        for line in output.split("\n"):
            if line.startswith("PASS:"):
                passed += 1
                details.append(f"✓ {line[6:].strip()}")
        for line in output.split("\n"):
            if line.startswith("FAIL:"):
                details.append(f"✗ {line[6:].strip()}")
    except Exception as e:
        details.append(f"✗ 验收测试异常: {e}")

    passed = min(passed, total)
    return passed, total, details


def detect_language(project_dir):
    p = Path(project_dir)
    if (p / "routes" / "items.py").exists():
        return "python"
    if (p / "routes" / "items.js").exists():
        return "nodejs"
    if (p / "src" / "main" / "java" / "com" / "interview" / "secondhand" / "Application.java").exists():
        return "java"
    return None


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python auto_score.py <project_dir> [--port PORT]")
        sys.exit(1)

    project_dir = sys.argv[1]
    port = "8000"
    for i, arg in enumerate(sys.argv[2:], 2):
        if arg == "--port" and i + 1 < len(sys.argv):
            port = sys.argv[i + 1]

    lang = detect_language(project_dir)

    if not lang:
        path_lower = project_dir.replace("\\", "/").lower()
        if path_lower.endswith("nodejs"):
            lang = "nodejs"
        elif path_lower.endswith("java"):
            lang = "java"
        else:
            lang = "python"

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    if lang == "python":
        checker = PythonChecker(project_dir)
    elif lang == "nodejs":
        checker = NodeChecker(project_dir)
    else:
        checker = JavaChecker(project_dir)

    results, static_score = checker.check_all()

    STATIC_MAX_SCORE = 35

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    print()
    print("=" * 60)
    print("动态验收 (需要服务已启动)")
    print("=" * 60)

    passed, total, details = run_acceptance_tests(project_dir, lang, port)

    for d in details:
        print(f"  {d}")

    dynamic_score = int(passed / total * 5) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)