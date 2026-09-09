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
# 静态分析基类 — key-value-store 专属
# ============================================================

class KeyValueStoreBaseChecker(BaseChecker):
    """key-value-store 语言无关的检查逻辑"""

    ENDPOINTS = {
        "POST /kv":          (201, "设置键值"),
        "GET /kv/:key":      (200, "获取键值"),
        "DELETE /kv/:key":   (204, "删除键"),
        "GET /kv":           (200, "列出键"),
        "GET /kv?prefix":    (200, "前缀过滤"),
        "DELETE /kv":        (204, "清空所有键"),
        "PATCH /kv/:key":    (200, "更新键值"),
        "POST /kv/batch":    (200, "批量设置"),
        "GET /kv/:key/meta": (200, "键元数据"),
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

    def _check_ttl_handling(self):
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

class PythonChecker(KeyValueStoreBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "kv.py"
        self.routes_code = read_file(self.routes_path)
        # 模型层代码（用于认可 Pydantic 层面的入参校验，如 min_length）
        self.models_code = read_file(self.dir / "models" / "kv.py")
        self.test_path = self.dir / "tests" / "test_kv.py"
        alt_test = self.dir / "tests" / "test_routes.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        """解析 @router.xxx decorator 收集已实现的端点"""
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        # POST /kv — @router.post("") with body parsing
        post_match = re.search(r'@router\.post\s*\(\s*""', self.routes_code)
        if post_match:
            chunk = self.routes_code[post_match.end():post_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("POST /kv")

        # GET /kv/:key — @router.get("/{key}")
        get_key_match = re.search(r'@router\.get\s*\(\s*"/\{key\}"', self.routes_code)
        if get_key_match:
            chunk = self.routes_code[get_key_match.end():get_key_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /kv/:key")

        # DELETE /kv/:key — @router.delete("/{key}")
        del_key_match = re.search(r'@router\.delete\s*\(\s*"/\{key\}"', self.routes_code)
        if del_key_match:
            chunk = self.routes_code[del_key_match.end():del_key_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("DELETE /kv/:key")

        # GET /kv and GET /kv?prefix — @router.get("")
        get_root_match = re.search(r'@router\.get\s*\(\s*""', self.routes_code)
        if get_root_match:
            chunk = self.routes_code[get_root_match.end():get_root_match.end() + 1000]
            if "status_code=501" not in chunk:
                if "GET /kv" not in implemented:
                    implemented.append("GET /kv")
                if "prefix" in chunk and re.search(
                    r'(?:Query|request\.query_params|\.get\s*\(\s*["\']prefix["\'])',
                    chunk
                ):
                    if "GET /kv?prefix" not in implemented:
                        implemented.append("GET /kv?prefix")

        # DELETE /kv — @router.delete("")
        del_root_match = re.search(r'@router\.delete\s*\(\s*""', self.routes_code)
        if del_root_match:
            chunk = self.routes_code[del_root_match.end():del_root_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("DELETE /kv")

        # PATCH /kv/:key — @router.patch("/{key}")
        patch_match = re.search(r'@router\.patch\s*\(\s*"/\{key\}"', self.routes_code)
        if patch_match:
            chunk = self.routes_code[patch_match.end():patch_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("PATCH /kv/:key")

        # POST /kv/batch — @router.post("/batch")
        batch_match = re.search(r'@router\.post\s*\(\s*"/batch"', self.routes_code)
        if batch_match:
            chunk = self.routes_code[batch_match.end():batch_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("POST /kv/batch")

        # GET /kv/:key/meta — @router.get("/{key}/meta")
        meta_match = re.search(r'@router\.get\s*\(\s*"/\{key\}/meta"', self.routes_code)
        if meta_match:
            chunk = self.routes_code[meta_match.end():meta_match.end() + 1000]
            if "status_code=501" not in chunk:
                implemented.append("GET /kv/:key/meta")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "from storage.kvstore import" in self.routes_code or \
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
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_ttl_handling(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if "ttl_seconds" in self.routes_code or "ttl" in self.routes_code.lower():
            return True, "路由中引用了 ttl_seconds 或过期逻辑"
        return False, "路由中未发现 TTL 处理逻辑"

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
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法，如 get_entry）"
        return True, "未发现直接数据结构操作"

    def _check_no_duplicate_logic(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        # 检查 key 校验是否重复出现
        key_validations = re.findall(
            r'(?:key|Key).*(?:not|empty|required|===|!=|not in)',
            self.routes_code
        )
        if len(key_validations) >= 3:
            return False, f"key 校验逻辑重复 {len(key_validations)} 次，建议提取"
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

        # 5. TTL 过期处理 (2pts)
        evaluate("TTL 过期处理", self._check_ttl_handling, 2)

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

        # 7. 测试: TTL 过期后 404 (2pts)
        test_patterns = {
            "TTL过期后404": r'(?:ttl|TTL|expir|过期).*404|sleep.*\d.*404|404.*(?:ttl|过期)',
            "前缀过滤": r'(?:prefix|前缀|pref).*(?:filter|过滤|key)',
            "flush后验证": r'(?:flush|清空|clear).*key|key.*(?:flush|清空|clear)',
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

        # 13. key 参数校验 (2pts)
        if self.routes_code:
            # 路由层手动校验，或模型层 Pydantic 约束（FEATURES 允许"由 Pydantic 自动校验"）
            has_key_validation = bool(re.search(
                r'(?:min_length|empty|required|len\s*\(\s*req\.key|not\s+key|key\s*==\s*""|key\s*==\s*\'\')',
                self.routes_code
            )) or bool(re.search(
                r'(?:min_length|max_length|pattern\s*=)',
                self.models_code or ""
            ))
            results["key 参数校验"] = {
                "pass": has_key_validation,
                "message": "已检测到空 key 校验" if has_key_validation else "未发现空 key 校验逻辑",
                "score": 2 if has_key_validation else 0,
            }
            if has_key_validation:
                score += 2
        else:
            results["key 参数校验"] = {"pass": False, "message": "路由文件不存在", "score": 0}

        return results, score


# ============================================================
# Node.js / Express 检查器
# ============================================================

class NodeChecker(KeyValueStoreBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "kv.js"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "kv.test.js"
        alt_test = self.dir / "tests" / "acceptance.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        # POST /kv — router.post("/")
        post_match = re.search(r'router\.post\s*\(\s*["\']/["\']', self.routes_code)
        if post_match:
            chunk = self.routes_code[post_match.end():post_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("POST /kv")

        # GET /kv/:key — router.get("/:key")
        get_key_match = re.search(r'router\.get\s*\(\s*["\']/:key["\']', self.routes_code)
        if get_key_match:
            chunk = self.routes_code[get_key_match.end():get_key_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /kv/:key")

        # DELETE /kv/:key — router.delete("/:key")
        del_key_match = re.search(r'router\.delete\s*\(\s*["\']/:key["\']', self.routes_code)
        if del_key_match:
            chunk = self.routes_code[del_key_match.end():del_key_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("DELETE /kv/:key")

        # GET /kv — router.get("/")
        get_root_match = re.search(r'router\.get\s*\(\s*["\']/["\']', self.routes_code)
        if get_root_match:
            chunk = self.routes_code[get_root_match.end():get_root_match.end() + 1000]
            if "res.status(501)" not in chunk:
                if "GET /kv" not in implemented:
                    implemented.append("GET /kv")
                if "prefix" in chunk and re.search(
                    r'(?:req\.query|query)\.?\s*\.?\s*prefix',
                    chunk
                ):
                    if "GET /kv?prefix" not in implemented:
                        implemented.append("GET /kv?prefix")

        # DELETE /kv — router.delete("/")
        del_root_match = re.search(r'router\.delete\s*\(\s*["\']/["\']', self.routes_code)
        if del_root_match:
            chunk = self.routes_code[del_root_match.end():del_root_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("DELETE /kv")

        # PATCH /kv/:key — router.patch("/:key")
        patch_match = re.search(r'router\.patch\s*\(\s*["\']/:key["\']', self.routes_code)
        if patch_match:
            chunk = self.routes_code[patch_match.end():patch_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("PATCH /kv/:key")

        # POST /kv/batch — router.post("/batch")
        batch_match = re.search(r'router\.post\s*\(\s*["\']/batch["\']', self.routes_code)
        if batch_match:
            chunk = self.routes_code[batch_match.end():batch_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("POST /kv/batch")

        # GET /kv/:key/meta — router.get("/:key/meta")
        meta_match = re.search(r'router\.get\s*\(\s*["\']/:key/meta["\']', self.routes_code)
        if meta_match:
            chunk = self.routes_code[meta_match.end():meta_match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /kv/:key/meta")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "require(" in self.routes_code and "kvstore" in self.routes_code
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
            "204": r'\.status\s*\(\s*204\s*\)',
            "404": r'\.status\s*\(\s*404\s*\)',
            "400": r'\.status\s*\(\s*400\s*\)',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_ttl_handling(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if "ttl" in self.routes_code.lower() or "expir" in self.routes_code.lower():
            return True, "路由中引用了 TTL 或过期逻辑"
        return False, "路由中未发现 TTL 处理逻辑"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.push\(|\.pop\(|\.splice\(|delete\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
        return True, "未发现直接数据结构操作"

    def _check_no_duplicate_logic(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        key_validations = re.findall(
            r'(?:key|Key).*(?:not|empty|required|===|!==|length)',
            self.routes_code
        )
        if len(key_validations) >= 3:
            return False, f"key 校验逻辑重复 {len(key_validations)} 次，建议提取"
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
        evaluate("TTL 过期处理", self._check_ttl_handling, 2)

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
            "TTL过期后404": r'(?:ttl|TTL|expir|过期).*404|sleep.*\d.*404|404.*(?:ttl|过期)',
            "前缀过滤": r'(?:prefix|前缀|pref).*(?:filter|过滤|key)',
            "flush后验证": r'(?:flush|清空|clear).*key|key.*(?:flush|清空|clear)',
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
            has_key_validation = bool(re.search(
                r'(?:!key|!req\.body\.key|key\s*===?\s*""|key\s*===?\s*\'\'|empty|required|!\.length)',
                self.routes_code
            ))
            results["key 参数校验"] = {
                "pass": has_key_validation,
                "message": "已检测到空 key 校验" if has_key_validation else "未发现空 key 校验逻辑",
                "score": 2 if has_key_validation else 0,
            }
            if has_key_validation:
                score += 2
        else:
            results["key 参数校验"] = {"pass": False, "message": "路由文件不存在", "score": 0}

        return results, score


# ============================================================
# 动态tests
# ============================================================

import requests as req_lib

def run_acceptance_tests(base_url):
    """运行 8 个基础验收用例（含 TTL 边界暴露、F6 PATCH、F7 batch、F8 meta）。

    TTL 用例通过预置的 KV_CLOCK 时钟注入机制（PUT /__test__/clock）精确
    控制时间推进，无需 sleep，结果可复现。
    返回 (passed, total, details)。
    """
    details = []
    passed = 0

    def record(ok, msg):
        nonlocal passed
        details.append(("✓ " if ok else "✗ ") + msg)
        if ok:
            passed += 1

    def set_clock(value):
        """注入确定性时钟（Unix 秒）；None 恢复真实时钟。返回是否成功。"""
        try:
            r = req_lib.put(f"{base_url}/__test__/clock",
                            json={"time": value}, timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    # 用例 1: 设置键值 + 获取
    try:
        r = req_lib.post(f"{base_url}/kv", json={
            "key": "auto-score-key",
            "value": "auto-score-value"
        }, timeout=5)
        if r.status_code == 201:
            data = r.json()
            if data.get("key") == "auto-score-key" and data.get("value") == "auto-score-value":
                # 验证 GET
                r2 = req_lib.get(f"{base_url}/kv/auto-score-key", timeout=5)
                if r2.status_code == 200 and r2.json().get("value") == "auto-score-value":
                    record(True, "设置+获取键值 201+200")
                else:
                    record(False, f"获取键值失败 status={r2.status_code}")
            else:
                record(False, "设置键值 201 但响应不完整")
        else:
            record(False, f"设置键值 期望 201 实际 {r.status_code}")
    except Exception as e:
        record(False, f"设置键值 异常: {e}")

    # 用例 2: 获取不存在的键
    try:
        r = req_lib.get(f"{base_url}/kv/auto-score-nonexistent-xyz", timeout=5)
        if r.status_code == 404:
            data = r.json()
            if data.get("error"):
                record(True, "不存在键返回 404 + error")
            else:
                # 与 acceptance_test.py 统一口径：404 必须携带 error 字段
                record(False, "不存在键返回 404 但响应缺少 error 字段")
        else:
            record(False, f"不存在键 期望 404 实际 {r.status_code}")
    except Exception as e:
        record(False, f"不存在键 异常: {e}")

    # 用例 3: TTL 过期（KV_CLOCK 注入时间推进，无 sleep）
    try:
        if not set_clock(100):
            record(False, "TTL 测试依赖预置端点 PUT /__test__/clock，该端点不可用")
        else:
            r = req_lib.post(f"{base_url}/kv", json={
                "key": "auto-score-ttl",
                "value": "ttl-value",
                "ttl_seconds": 50
            }, timeout=5)
            if r.status_code != 201:
                record(False, f"TTL 设置失败 status={r.status_code}")
            else:
                set_clock(140)  # 未到期（过期时刻 T=150）
                r2 = req_lib.get(f"{base_url}/kv/auto-score-ttl", timeout=5)
                set_clock(151)  # 已过过期时刻
                r3 = req_lib.get(f"{base_url}/kv/auto-score-ttl", timeout=5)
                if r2.status_code == 200 and r3.status_code == 404:
                    record(True, "TTL 过期后返回 404（KV_CLOCK 推进）")
                else:
                    record(False, f"TTL 过期 到期前 status={r2.status_code}（期望 200），"
                                  f"过期后 status={r3.status_code}（期望 404）")
    except Exception as e:
        record(False, f"TTL 测试 异常: {e}")
    finally:
        set_clock(None)

    # 用例 4: TTL 边界 — 恰好到达过期时刻应立即过期（存储层边界 BUG 暴露用例）
    try:
        if not set_clock(200):
            record(False, "TTL 边界测试依赖预置端点 PUT /__test__/clock，该端点不可用")
        else:
            r = req_lib.post(f"{base_url}/kv", json={
                "key": "auto-score-ttl-boundary",
                "value": "v",
                "ttl_seconds": 50
            }, timeout=5)
            if r.status_code != 201:
                record(False, f"TTL 边界设置失败 status={r.status_code}")
            else:
                set_clock(250)  # 恰好等于过期时刻（200 + 50）
                r2 = req_lib.get(f"{base_url}/kv/auto-score-ttl-boundary", timeout=5)
                if r2.status_code == 404:
                    record(True, "TTL 恰好到期边界返回 404")
                else:
                    record(False, f"TTL 恰好到期（now == expires_at）期望 404 实际 "
                                  f"{r2.status_code}（检查存储层过期判断边界 < / <=）")
    except Exception as e:
        record(False, f"TTL 边界测试 异常: {e}")
    finally:
        set_clock(None)

    # 用例 5: 删除 + 验证
    try:
        r = req_lib.post(f"{base_url}/kv", json={
            "key": "auto-score-delete",
            "value": "delete-value"
        }, timeout=5)
        if r.status_code == 201:
            r2 = req_lib.delete(f"{base_url}/kv/auto-score-delete", timeout=5)
            if r2.status_code == 204:
                r3 = req_lib.get(f"{base_url}/kv/auto-score-delete", timeout=5)
                if r3.status_code == 404:
                    record(True, "删除 204 + 再次获取 404")
                else:
                    record(False, f"删除后获取 期望 404 实际 {r3.status_code}")
            else:
                record(False, f"删除 期望 204 实际 {r2.status_code}")
        else:
            record(False, f"删除测试设置失败 status={r.status_code}")
    except Exception as e:
        record(False, f"删除测试 异常: {e}")

    # 用例 6: PATCH 更新 + 不存在键 404
    try:
        r = req_lib.post(f"{base_url}/kv", json={
            "key": "auto-score-patch",
            "value": "old-value"
        }, timeout=5)
        if r.status_code == 201:
            r2 = req_lib.patch(f"{base_url}/kv/auto-score-patch", json={
                "value": "new-value"
            }, timeout=5)
            r3 = req_lib.get(f"{base_url}/kv/auto-score-patch", timeout=5)
            if r2.status_code == 200 and r3.status_code == 200 and \
               r3.json().get("value") == "new-value":
                r4 = req_lib.patch(f"{base_url}/kv/auto-score-nonexistent-patch",
                                   json={"value": "x"}, timeout=5)
                if r4.status_code == 404:
                    record(True, "PATCH 更新值 200 + 不存在键 404")
                else:
                    record(False, f"PATCH 不存在键 期望 404 实际 {r4.status_code}")
            else:
                record(False, f"PATCH 更新失败 status={r2.status_code}")
        else:
            record(False, f"PATCH 测试设置失败 status={r.status_code}")
    except Exception as e:
        record(False, f"PATCH 测试 异常: {e}")

    # 用例 7: POST /kv/batch 批量设置（部分失败不影响其他项）
    try:
        r = req_lib.post(f"{base_url}/kv/batch", json=[
            {"key": "batch-ok", "value": "1"},
            {"key": "", "value": "bad"},
            {"key": "batch-ok2", "value": "2", "ttl_seconds": 60},
        ], timeout=5)
        if r.status_code == 200:
            data = r.json()
            items = data if isinstance(data, list) else \
                data.get("results") or data.get("items") or []
            errors = [it for it in items if isinstance(it, dict) and it.get("error")]
            r2 = req_lib.get(f"{base_url}/kv/batch-ok", timeout=5)
            r3 = req_lib.get(f"{base_url}/kv/batch-ok2", timeout=5)
            if r2.status_code == 200 and r3.status_code == 200 and len(errors) == 1:
                record(True, "批量设置部分成功 + 失败项不影响")
            elif r2.status_code != 200 or r3.status_code != 200:
                record(False, "批量设置成功项未能写入")
            else:
                record(False, "批量设置未按项返回失败信息（空 key 项应含 error）")
        else:
            record(False, f"批量设置 期望 200 实际 {r.status_code}")
    except Exception as e:
        record(False, f"批量设置 异常: {e}")

    # 用例 8: GET /kv/:key/meta 键元数据
    try:
        if not set_clock(1000):
            record(False, "键元数据测试依赖预置端点 PUT /__test__/clock，该端点不可用")
        else:
            r = req_lib.post(f"{base_url}/kv", json={
                "key": "auto-score-meta",
                "value": "hello",
                "ttl_seconds": 100
            }, timeout=5)
            if r.status_code != 201:
                record(False, f"键元数据测试设置失败 status={r.status_code}")
            else:
                set_clock(1030)
                r2 = req_lib.get(f"{base_url}/kv/auto-score-meta/meta", timeout=5)
                r3 = req_lib.get(f"{base_url}/kv/auto-score-nonexistent-meta/meta",
                                 timeout=5)
                if r2.status_code != 200:
                    record(False, f"键元数据 期望 200 实际 {r2.status_code}")
                else:
                    data = r2.json()
                    remaining = data.get("remaining_ttl_seconds")
                    ok = (
                        data.get("created_at")
                        and data.get("ttl_seconds") == 100
                        and remaining is not None and 0 < remaining <= 70
                        and data.get("size_bytes") == 5
                    )
                    if ok and r3.status_code == 404:
                        record(True, "键元数据字段完整 + 不存在键 404")
                    elif not ok:
                        record(False, f"键元数据字段不完整: {data}")
                    else:
                        record(False, f"不存在键元数据 期望 404 实际 {r3.status_code}")
    except Exception as e:
        record(False, f"键元数据测试 异常: {e}")
    finally:
        set_clock(None)

    total = len(details)
    return passed, total, details


# ============================================================
# 主入口
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "routes" / "kv.py").exists():
        return "python"
    if (p / "routes" / "kv.js").exists():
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
        print("确保 routes/kv.py 或 routes/kv.js 存在")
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
        passed, total, details = 0, 8, [f"✗ 无法启动候选服务: {error}"]

    for d in details:
        print(f"  {d}")

    dynamic_score = round(passed / total * 5, 1) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    print_summary(static_score, dynamic_score, STATIC_MAX_SCORE)


if __name__ == "__main__":
    main()
