"""
自动化评审脚本

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir> [--port PORT]

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs --port 8080

默认自动分配临时端口并负责启动、健康检查和关闭候选服务。

要求:
    pip install requests
"""

import importlib.util
import os
import re
import sys
import json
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
start_project_server = _base.start_project_server


# ============================================================
# 静态分析基类 — url-shortener-api 专属
# ============================================================

class UrlShortenerBaseChecker(BaseChecker):
    """url-shortener-api 语言无关的检查逻辑"""

    ENDPOINTS = {
        "POST /shorten":        (201, "创建短链"),
        "GET /:code":           (302, "短链重定向"),
        "GET /links":           (200, "列出短链"),
        "GET /links/:code":     (200, "短链详情"),
        "PATCH /links/:code":   (200, "更新短链"),
        "DELETE /links/:code":  (204, "删除短链"),
        "GET /stats/:code":     (200, "点击统计"),
        "GET /urls?domain":     (200, "按域名过滤"),
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = None
        self.routes_code = None

    def _check_endpoints(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_error_format(self):
        raise NotImplementedError

    def _check_status_codes(self):
        raise NotImplementedError

    def _check_click_counting(self):
        raise NotImplementedError

    def _check_no_raw_data_ops(self):
        raise NotImplementedError

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError


# ============================================================
# Python / FastAPI 检查器
# ============================================================

class PythonChecker(UrlShortenerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "links.py"
        self.routes_code = read_file(self.routes_path)
        # 模型层代码（用于认可 Pydantic 层面的入参校验，如 is_valid_url / pattern）
        self.models_code = read_file(self.dir / "models" / "link.py")
        self.test_path = self.dir / "tests" / "test_links.py"
        alt_test = self.dir / "tests" / "test_routes.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        if not self.test_path.exists():
            # 候选人可能用其他文件名（run-47 实为 test_api.py），glob 回退
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        """解析 @router.xxx decorator 收集已实现的端点"""
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        # POST /shorten — @router.post("/shorten")
        post_match = re.search(r'@router\.post\s*\(\s*"/shorten"', self.routes_code)
        if post_match:
            chunk = self.routes_code[post_match.end():post_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("POST /shorten")

        # GET /links — @router.get("/links")（含 ?domain= 过滤判定）
        get_links_match = re.search(r'@router\.get\s*\(\s*"/links"', self.routes_code)
        if get_links_match:
            chunk = self.routes_code[get_links_match.end():get_links_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /links")

        # GET /links/:code — @router.get("/links/{code}")
        get_link_match = re.search(r'@router\.get\s*\(\s*"/links/\{code\}"', self.routes_code)
        if get_link_match:
            chunk = self.routes_code[get_link_match.end():get_link_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /links/:code")

        # PATCH /links/:code — @router.patch("/links/{code}")
        patch_match = re.search(r'@router\.patch\s*\(\s*"/links/\{code\}"', self.routes_code)
        if patch_match:
            chunk = self.routes_code[patch_match.end():patch_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("PATCH /links/:code")

        # DELETE /links/:code — @router.delete("/links/{code}")
        del_match = re.search(r'@router\.delete\s*\(\s*"/links/\{code\}"', self.routes_code)
        if del_match:
            chunk = self.routes_code[del_match.end():del_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("DELETE /links/:code")

        # GET /:code — @router.get("/{code}")（重定向接口）
        redirect_match = re.search(r'@router\.get\s*\(\s*"/\{code\}"', self.routes_code)
        if redirect_match:
            chunk = self.routes_code[redirect_match.end():redirect_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /:code")

        # GET /stats/:code — @router.get("/stats/{code}")
        stats_match = re.search(r'@router\.get\s*\(\s*"/stats/\{code\}"', self.routes_code)
        if stats_match:
            chunk = self.routes_code[stats_match.end():stats_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /stats/:code")

        # GET /urls — @router.get("/urls")（按域名过滤）
        urls_match = re.search(r'@router\.get\s*\(\s*"/urls"', self.routes_code)
        if urls_match:
            chunk = self.routes_code[urls_match.end():urls_match.end() + 1000]
            if "status_code=501" not in chunk and "domain" in chunk:
                implemented.append("GET /urls?domain")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "from storage.linkstore import" in self.routes_code or \
                     "from storage import" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_error_format(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        error_count = len(re.findall(r'"error"\s*:', self.routes_code))
        if error_count >= 3:
            return True, f"发现 {error_count} 处错误响应使用 error 字段"
        if error_count > 0:
            return True, f"发现 {error_count} 处（建议所有错误统一格式）"
        return False, "未发现 error 字段格式的错误响应"

    def _check_status_codes(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        status_map = {
            "201": r'status_code\s*=\s*201',
            "204": r'status_code\s*=\s*204',
            "404": r'status_code\s*=\s*404',
            "400": r'status_code\s*=\s*400',
            "409": r'status_code\s*=\s*409',
            "302": r'status_code\s*=\s*302|RedirectResponse',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_click_counting(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.resolve\s*\(', self.routes_code):
            return True, "重定向通过 store.resolve() 完成点击计数"
        if "clicks" in self.routes_code:
            return True, "路由中引用了 clicks 计数逻辑"
        return False, "路由中未发现点击计数逻辑（应调用 store.resolve）"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.append\(|\.pop\(|del\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
        # 私访存储层内部属性（如 store._data）同样属于绕过封装
        private_access = re.findall(r'store\._\w+', self.routes_code)
        if private_access:
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法，如 get / resolve）"
        return True, "未发现直接数据结构操作"

    def _check_no_duplicate_logic(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        # 检查 url 校验是否重复出现
        url_validations = re.findall(
            r'(?:is_valid_url|url).*(?:not|invalid|empty|required|400)',
            self.routes_code
        )
        if len(url_validations) >= 3:
            return False, f"url 校验逻辑重复 {len(url_validations)} 次，建议提取"
        return True, "未发现明显重复逻辑"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        # 计算 def test_xxx 函数数量（排除辅助函数）；\s* 兼容类方法形式的缩进测试（如 class TestX: def test_y(self)）
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def check_all(self):
        """运行所有静态检查，返回 (dict, int)"""
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 端点覆盖 (4pts)
        implemented, missing = self._check_endpoints()
        endpoint_ok = len(missing) == 0
        results["端点覆盖"] = {
            "pass": endpoint_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 4 if endpoint_ok else (2 if len(implemented) >= 4 else 0),
        }
        if endpoint_ok:
            score += 4
        elif len(implemented) >= 4:
            score += 2

        # 2. 存储层对接 (4pts)
        evaluate("存储层对接", self._check_store_usage, 4)

        # 3. 错误格式统一 (3pts)
        evaluate("错误格式统一", self._check_error_format, 3)

        # 4. 状态码正确 (3pts)
        evaluate("状态码正确", self._check_status_codes, 3)

        # 5. 点击计数处理 (2pts)
        evaluate("点击计数处理", self._check_click_counting, 2)

        # 6. 测试用例数量 (3pts)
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

        # 7-9. 测试场景覆盖 (各 2pts)
        test_patterns = {
            "重定向302": r'302.*(?:redirect|location|重定向)|(?:redirect|location|重定向).*302',
            "短码冲突409": r'409.*(?:conflict|冲突|duplicate|已存在)|(?:conflict|冲突|duplicate|已存在).*409',
            "点击计数": r'clicks?.*(?:resolve|redirect|重定向|点击|==)|(?:resolve|重定向|点击).*clicks?',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {"pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0}
            if ok:
                score += 2

        # 10. 无重复逻辑 (2pts)
        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)

        # 11. 路由不直接操作数据 (2pts)
        evaluate("路由不直接操作数据", self._check_no_raw_data_ops, 2)

        # 12. 无硬编码端口 (2pts)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code), 2)

        # 13. url 参数校验 (2pts)
        if self.routes_code:
            # 路由层调用 is_valid_url，或模型层 Pydantic 约束（HttpUrl / pattern / 校验函数）
            has_url_validation = bool(re.search(
                r'(?:is_valid_url|HttpUrl|AnyUrl|urlparse)',
                self.routes_code
            )) or bool(re.search(
                r'(?:is_valid_url|HttpUrl|AnyUrl|pattern\s*=|urlparse)',
                self.models_code or ""
            ))
            results["url 参数校验"] = {
                "pass": has_url_validation,
                "message": "已检测到 URL 合法性校验" if has_url_validation else "未发现 URL 合法性校验逻辑",
                "score": 2 if has_url_validation else 0,
            }
            if has_url_validation:
                score += 2
        else:
            results["url 参数校验"] = {"pass": False, "message": "路由文件不存在", "score": 0}

        return results, score

# ============================================================
# Node.js / Express 检查器
# ============================================================

class NodeChecker(UrlShortenerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "links.js"
        self.routes_code = read_file(self.routes_path)
        self.models_code = read_file(self.dir / "models" / "link.js")
        self.test_path = self.dir / "tests" / "links.test.js"
        alt_test = self.dir / "tests" / "acceptance.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        if not self.test_path.exists():
            # 候选人可能用其他文件名，glob 回退
            candidates = sorted((self.dir / "tests").glob("*.test.js"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        # POST /shorten — router.post("/shorten")
        post_match = re.search(r'router\.post\s*\(\s*["\']/shorten["\']', self.routes_code)
        if post_match:
            chunk = self.routes_code[post_match.end():post_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("POST /shorten")

        # GET /links — router.get("/links")
        get_links_match = re.search(r'router\.get\s*\(\s*["\']/links["\']', self.routes_code)
        if get_links_match:
            chunk = self.routes_code[get_links_match.end():get_links_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /links")

        # GET /links/:code — router.get("/links/:code")
        get_link_match = re.search(r'router\.get\s*\(\s*["\']/links/:code["\']', self.routes_code)
        if get_link_match:
            chunk = self.routes_code[get_link_match.end():get_link_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /links/:code")

        # PATCH /links/:code — router.patch("/links/:code")
        patch_match = re.search(r'router\.patch\s*\(\s*["\']/links/:code["\']', self.routes_code)
        if patch_match:
            chunk = self.routes_code[patch_match.end():patch_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("PATCH /links/:code")

        # DELETE /links/:code — router.delete("/links/:code")
        del_match = re.search(r'router\.delete\s*\(\s*["\']/links/:code["\']', self.routes_code)
        if del_match:
            chunk = self.routes_code[del_match.end():del_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("DELETE /links/:code")

        # GET /:code — router.get("/:code")（重定向接口）
        redirect_match = re.search(r'router\.get\s*\(\s*["\']/:code["\']', self.routes_code)
        if redirect_match:
            chunk = self.routes_code[redirect_match.end():redirect_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /:code")

        # GET /stats/:code — router.get("/stats/:code")
        stats_match = re.search(r'router\.get\s*\(\s*["\']/stats/:code["\']', self.routes_code)
        if stats_match:
            chunk = self.routes_code[stats_match.end():stats_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /stats/:code")

        # GET /urls — router.get("/urls")（按域名过滤）
        urls_match = re.search(r'router\.get\s*\(\s*["\']/urls["\']', self.routes_code)
        if urls_match:
            chunk = self.routes_code[urls_match.end():urls_match.end() + 1000]
            if "res.status(501)" not in chunk:
                if "domain" in chunk and re.search(r'req\.query', chunk):
                    implemented.append("GET /urls?domain")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "require(" in self.routes_code and "linkstore" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_error_format(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        error_count = len(re.findall(r'["\']error["\']\s*:', self.routes_code))
        if error_count >= 3:
            return True, f"发现 {error_count} 处错误响应使用 error 字段"
        if error_count > 0:
            return True, f"发现 {error_count} 处（建议所有错误统一格式）"
        return False, "未发现 error 字段格式的错误响应"

    def _check_status_codes(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        status_map = {
            "201": r'\.status\s*\(\s*201\s*\)',
            "204": r'\.(?:status|sendStatus)\s*\(\s*204\s*\)',
            "404": r'\.status\s*\(\s*404\s*\)',
            "400": r'\.status\s*\(\s*400\s*\)',
            "409": r'\.status\s*\(\s*409\s*\)',
            "302": r'\.status\s*\(\s*302\s*\)|\.redirect\s*\(',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_click_counting(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.resolve\s*\(', self.routes_code):
            return True, "重定向通过 store.resolve() 完成点击计数"
        if "clicks" in self.routes_code:
            return True, "路由中引用了 clicks 计数逻辑"
        return False, "路由中未发现点击计数逻辑（应调用 store.resolve）"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.push\(|\.pop\(|\.splice\(|delete\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
        private_access = re.findall(r'store\._\w+', self.routes_code)
        if private_access:
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法，如 get / resolve）"
        return True, "未发现直接数据结构操作"

    def _check_no_duplicate_logic(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        url_validations = re.findall(
            r'(?:isValidUrl|url).*(?:not|invalid|empty|required|400)',
            self.routes_code
        )
        if len(url_validations) >= 3:
            return False, f"url 校验逻辑重复 {len(url_validations)} 次，建议提取"
        return True, "未发现明显重复逻辑"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\bit\s*\(', self.test_code)
        test_cases = re.findall(r'\btest\s*\(', self.test_code)
        total = len(it_cases) + len(test_cases)
        return total, f"发现 {total} 个测试用例"

    def check_all(self):
        score = 0
        results = {}

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        # 1. 端点覆盖
        implemented, missing = self._check_endpoints()
        endpoint_ok = len(missing) == 0
        results["端点覆盖"] = {
            "pass": endpoint_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 4 if endpoint_ok else (2 if len(implemented) >= 4 else 0),
        }
        if endpoint_ok:
            score += 4
        elif len(implemented) >= 4:
            score += 2

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("错误格式统一", self._check_error_format, 3)
        evaluate("状态码正确", self._check_status_codes, 3)
        evaluate("点击计数处理", self._check_click_counting, 2)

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
            "重定向302": r'302.*(?:redirect|location|重定向)|(?:redirect|location|重定向).*302',
            "短码冲突409": r'409.*(?:conflict|冲突|duplicate|已存在)|(?:conflict|冲突|duplicate|已存在).*409',
            "点击计数": r'clicks?.*(?:resolve|redirect|重定向|点击|===)|(?:resolve|重定向|点击).*clicks?',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {"pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0}
            if ok:
                score += 2

        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("路由不直接操作数据", self._check_no_raw_data_ops, 2)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code), 2)

        if self.routes_code:
            has_url_validation = bool(re.search(
                r'(?:isValidUrl|new URL\s*\(|URL\.canParse)',
                self.routes_code
            )) or bool(re.search(
                r'(?:isValidUrl|new URL\s*\(|URL\.canParse)',
                self.models_code or ""
            ))
            results["url 参数校验"] = {
                "pass": has_url_validation,
                "message": "已检测到 URL 合法性校验" if has_url_validation else "未发现 URL 合法性校验逻辑",
                "score": 2 if has_url_validation else 0,
            }
            if has_url_validation:
                score += 2
        else:
            results["url 参数校验"] = {"pass": False, "message": "路由文件不存在", "score": 0}

        return results, score


# ============================================================
# 动态tests
# ============================================================

import requests as req_lib

def run_acceptance_tests(base_url):
    """运行 7 个基础验收用例（含 F7 点击统计、F8 域名过滤、碰撞静默覆盖 BUG 暴露用例）。

    用例 5 通过预置的 SHORTENER_SEED 注入机制（PUT /__test__/seed）将短码
    计数器重置到已占用区间，确定性触发短码碰撞，无需依赖随机概率。
    返回 (passed, total, details)。
    """
    details = []
    passed = 0

    def record(ok, msg):
        nonlocal passed
        details.append(("✓ " if ok else "✗ ") + msg)
        if ok:
            passed += 1

    def set_seed(value):
        """重置短码计数器起点；None 恢复默认起点。返回是否成功。"""
        try:
            r = req_lib.put(f"{base_url}/__test__/seed",
                            json={"seed": value}, timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def seeded_create(url):
        """注入 seed=1000 后创建短链，返回 (code, status)；端点不可用时 status=0。"""
        if not set_seed(1000):
            return None, 0
        r = req_lib.post(f"{base_url}/shorten", json={"url": url}, timeout=5)
        code = r.json().get("code") if r.status_code == 201 else None
        return code, r.status_code

    # 用例 1: 创建短链 + 重定向
    try:
        r = req_lib.post(f"{base_url}/shorten", json={
            "url": "https://example.com/auto-score"
        }, timeout=5)
        if r.status_code == 201:
            data = r.json()
            code = data.get("code")
            if code and data.get("url") == "https://example.com/auto-score" and data.get("short_url"):
                # 验证重定向（不跟随跳转）
                r2 = req_lib.get(f"{base_url}/{code}", allow_redirects=False, timeout=5)
                if r2.status_code == 302 and r2.headers.get("Location") == "https://example.com/auto-score":
                    record(True, "创建短链 201 + 重定向 302")
                else:
                    record(False, f"重定向失败 status={r2.status_code} Location={r2.headers.get('Location')}")
            else:
                record(False, "创建短链 201 但响应不完整")
        else:
            record(False, f"创建短链 期望 201 实际 {r.status_code}")
    except Exception as e:
        record(False, f"创建短链 异常: {e}")

    # 用例 2: 访问不存在的短码
    try:
        r = req_lib.get(f"{base_url}/auto-score-nonexistent-xyz", allow_redirects=False, timeout=5)
        if r.status_code == 404:
            data = r.json()
            if data.get("error"):
                record(True, "不存在短码返回 404 + error")
            else:
                # 与 acceptance_test.py 统一口径：404 必须携带 error 字段
                record(False, "不存在短码返回 404 但响应缺少 error 字段")
        else:
            record(False, f"不存在短码 期望 404 实际 {r.status_code}")
    except Exception as e:
        record(False, f"不存在短码 异常: {e}")

    # 用例 3: 自定义短码冲突
    try:
        r = req_lib.post(f"{base_url}/shorten", json={
            "url": "https://example.com/first",
            "custom_code": "auto-conflict"
        }, timeout=5)
        if r.status_code == 201 and r.json().get("code") == "auto-conflict":
            r2 = req_lib.post(f"{base_url}/shorten", json={
                "url": "https://example.com/second",
                "custom_code": "auto-conflict"
            }, timeout=5)
            if r2.status_code == 409:
                # 与 404/400 用例口径一致：409 响应体也要求顶层 error 字段
                if "error" in r2.json():
                    record(True, "自定义短码冲突返回 409 + error 字段")
                else:
                    record(False, "自定义短码冲突返回 409 但响应缺少 error 字段")
            else:
                record(False, f"短码冲突 期望 409 实际 {r2.status_code}")
        else:
            record(False, f"自定义短码创建失败 status={r.status_code}")
    except Exception as e:
        record(False, f"短码冲突测试 异常: {e}")

    # 用例 4: 删除 + 验证
    try:
        r = req_lib.post(f"{base_url}/shorten", json={
            "url": "https://example.com/to-delete"
        }, timeout=5)
        if r.status_code == 201:
            code = r.json().get("code")
            r2 = req_lib.delete(f"{base_url}/links/{code}", timeout=5)
            if r2.status_code == 204:
                r3 = req_lib.get(f"{base_url}/links/{code}", timeout=5)
                if r3.status_code == 404:
                    record(True, "删除 204 + 再次获取 404")
                else:
                    record(False, f"删除后获取 期望 404 实际 {r3.status_code}")
            else:
                record(False, f"删除 期望 204 实际 {r2.status_code}")
        else:
            record(False, f"删除测试创建失败 status={r.status_code}")
    except Exception as e:
        record(False, f"删除测试 异常: {e}")

    # 用例 5: SHORTENER_SEED 碰撞静默覆盖（存储层 BUG 暴露用例）
    # 每次创建前都把计数器重置回同一已占用区间（seed=1000），
    # 第一次创建占用 base62(1000)，第二次若生成逻辑缺少占用检测，
    # 会再次返回 base62(1000) 并静默覆盖第一条记录。
    try:
        code_1, status_1 = seeded_create("https://example.com/collision-one")
        code_2, status_2 = seeded_create("https://example.com/collision-two")
        if status_1 == 0 or status_2 == 0:
            record(False, "碰撞测试依赖预置端点 PUT /__test__/seed，该端点不可用")
        elif status_1 != 201 or status_2 != 201:
            record(False, f"碰撞测试创建失败 status={status_1}/{status_2}")
        elif code_1 == code_2:
            # 存储层短码生成缺少占用检测：第二次创建返回相同短码并静默覆盖第一次
            record(False, f"短码碰撞静默覆盖：两次创建返回相同短码 {code_1}，"
                          "第二条记录覆盖了第一条（检查存储层短码生成是否缺少占用检测与跳过重试）")
        else:
            g1 = req_lib.get(f"{base_url}/links/{code_1}", timeout=5)
            g2 = req_lib.get(f"{base_url}/links/{code_2}", timeout=5)
            if g1.status_code == 200 and g2.status_code == 200:
                record(True, "SHORTENER_SEED 碰撞场景两次创建共存（无覆盖）")
            else:
                record(False, f"碰撞后记录丢失 {code_1}->{g1.status_code} "
                              f"{code_2}->{g2.status_code}（第二次创建覆盖了第一次）")
    except Exception as e:
        record(False, f"碰撞测试 异常: {e}")
    finally:
        set_seed(None)

    # 用例 6: 点击统计（重定向 3 次后 stats clicks == 3）
    try:
        r = req_lib.post(f"{base_url}/shorten", json={
            "url": "https://example.com/clicks"
        }, timeout=5)
        if r.status_code == 201:
            code = r.json().get("code")
            for _ in range(3):
                req_lib.get(f"{base_url}/{code}", allow_redirects=False, timeout=5)
            r2 = req_lib.get(f"{base_url}/stats/{code}", timeout=5)
            r3 = req_lib.get(f"{base_url}/stats/auto-score-nonexistent-xyz",
                             timeout=5)
            if r2.status_code == 200 and r2.json().get("clicks") == 3:
                if r3.status_code == 404:
                    record(True, "点击统计 重定向 3 次 clicks == 3 + 不存在 404")
                else:
                    record(False, f"不存在短码统计 期望 404 实际 {r3.status_code}")
            else:
                record(False, f"点击统计 期望 clicks=3 实际 status={r2.status_code} body={r2.text[:100]}")
        else:
            record(False, f"点击统计测试创建失败 status={r.status_code}")
    except Exception as e:
        record(False, f"点击统计测试 异常: {e}")

    # 用例 7: 按域名过滤 + 非法 URL
    try:
        r = req_lib.get(f"{base_url}/urls",
                        params={"domain": "filter-domain.example.org"}, timeout=5)
        empty_ok = r.status_code == 200 and r.json().get("count") == 0
        r1 = req_lib.post(f"{base_url}/shorten", json={
            "url": "https://filter-domain.example.org/a"
        }, timeout=5)
        r2 = req_lib.post(f"{base_url}/shorten", json={
            "url": "not-a-valid-url"
        }, timeout=5)
        r3 = req_lib.get(f"{base_url}/urls",
                         params={"domain": "filter-domain.example.org"}, timeout=5)
        if r3.status_code != 200:
            record(False, f"域名过滤 期望 200 实际 {r3.status_code}")
        else:
            data = r3.json()
            urls = [l.get("url") for l in data.get("links", [])]
            if (empty_ok and r1.status_code == 201
                    and data.get("count") == 1
                    and "https://filter-domain.example.org/a" in urls
                    and r2.status_code == 400 and r2.json().get("error")):
                record(True, "域名过滤空/命中 + 非法 URL 400 + error")
            elif r2.status_code != 400:
                record(False, f"非法 URL 期望 400 实际 {r2.status_code}")
            elif not empty_ok:
                record(False, f"域名无匹配时期望 count=0 实际 {r.json().get('count')}")
            else:
                record(False, f"域名过滤结果不完整 count={data.get('count')} urls={urls}")
    except Exception as e:
        record(False, f"域名过滤测试 异常: {e}")

    total = len(details)
    return passed, total, details

# ============================================================
# 主入口
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "routes" / "links.py").exists():
        return "python"
    if (p / "routes" / "links.js").exists():
        return "nodejs"
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    project_dir = sys.argv[1]
    # 允许从任意目录以语言名（python/nodejs）指代题库内预置项目
    if project_dir in ("python", "nodejs") and not Path(project_dir).exists():
        project_dir = Path(__file__).resolve().parent.parent / project_dir
    port = None
    for i, arg in enumerate(sys.argv[2:], 2):
        if arg == "--port" and i + 1 < len(sys.argv):
            port = sys.argv[i + 1]

    lang = detect_language(project_dir)
    if not lang:
        print(f"错误: 无法识别项目语言 ({project_dir})")
        print("确保 routes/links.py 或 routes/links.js 存在")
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

    print_static_results(results, static_score, STATIC_MAX_SCORE)

    # ---- 动态验收 ----
    print()
    print("=" * 60)
    print("动态验收 (自动启动隔离服务)")
    print("=" * 60)

    try:
        with start_project_server(project_dir, lang, port) as base_url:
            passed, total, details = run_acceptance_tests(base_url)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        passed, total, details = 0, 7, [f"✗ 无法启动候选服务: {error}"]

    for d in details:
        print(f"  {d}")

    dynamic_score = round(passed / total * 5, 1) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)


if __name__ == "__main__":
    main()
