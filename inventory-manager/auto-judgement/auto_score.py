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
import re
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
start_project_server = _base.start_project_server


# ============================================================
# 静态分析基类 — inventory-manager 专属
# ============================================================

class InventoryManagerBaseChecker(BaseChecker):
    """inventory-manager 语言无关的检查逻辑"""

    ENDPOINTS = {
        "POST /items":             (201, "创建商品"),
        "GET /items":              (200, "查询列表"),
        "GET /items?status":       (200, "按状态过滤"),
        "GET /items/:id":          (200, "获取单个"),
        "POST /items/:id/reserve": (200, "预留库存"),
        "PATCH /items/:id/restock": (200, "补货"),
        "DELETE /items/:id":       (204, "删除商品"),
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = None
        self.routes_code = None

    def _check_endpoints(self):
        raise NotImplementedError

    def _check_store_usage(self):
        raise NotImplementedError

    def _check_reserve_implementation(self):
        raise NotImplementedError

    def _check_restock_implementation(self):
        raise NotImplementedError

    def _check_error_format(self):
        raise NotImplementedError

    def _check_status_codes(self):
        raise NotImplementedError

    def _check_camelcase_handling(self):
        raise NotImplementedError

    def _check_no_raw_data_ops(self):
        raise NotImplementedError

    def _count_test_cases(self):
        raise NotImplementedError


# ============================================================
# Python / FastAPI 检查器
# ============================================================

class PythonChecker(InventoryManagerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "items.py"
        self.routes_code = read_file(self.routes_path)
        # 模型层代码（用于认可 Pydantic alias 层面的 camelCase 处理）
        self.models_code = read_file(self.dir / "models" / "item.py")
        self.test_path = self.dir / "tests" / "test_items.py"
        for alt in ("test_routes.py", "test_api.py", "test_main.py"):
            if not self.test_path.exists() and (self.dir / "tests" / alt).exists():
                self.test_path = self.dir / "tests" / alt
        if not self.test_path.exists():
            # 候选人可能用其他文件名，glob 回退
            candidates = sorted((self.dir / "tests").glob("test_*.py"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        """解析 @router.xxx decorator 收集已实现的端点"""
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        patterns = {
            "POST /items": r'@router\.post\s*\(\s*""',
            "GET /items": r'@router\.get\s*\(\s*""',
            "GET /items/:id": r'@router\.get\s*\(\s*"/\{\w+\}"',
            "POST /items/:id/reserve": r'@router\.post\s*\(\s*"/\{\w+\}/reserve"',
            "PATCH /items/:id/restock": r'@router\.patch\s*\(\s*"/\{\w+\}/restock"',
            "DELETE /items/:id": r'@router\.delete\s*\(\s*"/\{\w+\}"',
        }
        for label, pattern in patterns.items():
            match = re.search(pattern, self.routes_code)
            if match:
                chunk = self.routes_code[match.end():match.end() + 1000]
                if "status_code=501" not in chunk:
                    implemented.append(label)
        # GET /items?status — @router.get("") 的查询参数过滤
        get_root = re.search(r'@router\.get\s*\(\s*""', self.routes_code)
        if get_root and "GET /items" in implemented:
            chunk = re.split(r'@router\.', self.routes_code[get_root.end():get_root.end() + 1000])[0]
            if "status" in chunk and re.search(r'(?:Query|status\s*[:=])', chunk):
                implemented.append("GET /items?status")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "from storage.store import" in self.routes_code or \
                     "from storage import" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_reserve_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.reserve\s*\(', self.routes_code):
            return True, "已调用 store.reserve()"
        return False, "未调用 store.reserve()"

    def _check_restock_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.restock\s*\(', self.routes_code):
            return True, "已调用 store.restock()"
        return False, "未调用 store.restock()"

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
            "422": r'status_code\s*=\s*422',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_camelcase_handling(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        # 路由层显式序列化 alias，或模型层 Pydantic alias（alias="reorderThreshold"）
        route_hit = bool(re.search(
            r'(?:reorderThreshold|createdAt|updatedAt|by_alias|alias_generator|response_model)',
            self.routes_code
        ))
        model_hit = bool(re.search(
            r'alias\s*=\s*["\'](?:reorderThreshold|createdAt|updatedAt)["\']',
            self.models_code or ""
        ))
        if route_hit or model_hit:
            return True, "已处理 camelCase 契约（alias 或显式序列化）"
        return False, "未发现 camelCase 字段映射处理（reorderThreshold/createdAt/updatedAt）"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.append\(|\.pop\(|del\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
        # 私访存储层内部属性（如 store._items）同样属于绕过封装
        private_access = re.findall(r'store\._\w+', self.routes_code)
        if private_access:
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法，如 get_item / reserve / restock）"
        return True, "未发现直接数据结构操作"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        # 计算 def test_xxx 函数数量；\s* 兼容类方法形式的缩进测试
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

        # 3. reserve 实现 (3pts)
        evaluate("reserve 实现", self._check_reserve_implementation, 3)

        # 4. restock 实现 (3pts)
        evaluate("restock 实现", self._check_restock_implementation, 3)

        # 5. 错误格式统一 (2pts)
        evaluate("错误格式统一", self._check_error_format, 2)

        # 6. 状态码正确 (2pts)
        evaluate("状态码正确", self._check_status_codes, 2)

        # 7. camelCase 契约 (2pts)
        evaluate("camelCase 契约", self._check_camelcase_handling, 2)

        # 8. 路由不直接操作数据 (2pts)
        evaluate("路由不直接操作数据", self._check_no_raw_data_ops, 2)

        # 9. 无硬编码端口 (2pts)
        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code), 2)

        # 10. 测试用例数量 (3pts)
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

        # 11-13. 测试场景覆盖 (各 2pts)
        test_patterns = {
            "库存不足422": r'(?:insufficient|不足|422).*(?:reserve|预留)|(?:reserve|预留).*(?:insufficient|不足|422)',
            "reserve清空边界": r'(?:恰好|清空|exact|equal).*(?:quantity|库存|reserve)|(?:reserve|预留).*(?:恰好|清空|exact)',
            "restock回补": r'(?:restock|补货|回补).*(?:quantity|库存)|.*(?:restock|补货).*(?:quantity|库存)',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {"pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0}
            if ok:
                score += 2

        return results, score


# ============================================================
# Node.js / Express 检查器
# ============================================================

class NodeChecker(InventoryManagerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "items.js"
        self.routes_code = read_file(self.routes_path)
        self.models_code = read_file(self.dir / "models" / "item.js")
        self.test_path = self.dir / "tests" / "items.test.js"
        for alt in ("acceptance.test.js", "api.test.js", "routes.test.js"):
            if not self.test_path.exists() and (self.dir / "tests" / alt).exists():
                self.test_path = self.dir / "tests" / alt
        if not self.test_path.exists():
            candidates = sorted((self.dir / "tests").glob("*.test.js"))
            if candidates:
                self.test_path = candidates[0]
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []

        patterns = {
            "POST /items": r'router\.post\s*\(\s*["\']/["\']',
            "GET /items": r'router\.get\s*\(\s*["\']/["\']',
            "GET /items/:id": r'router\.get\s*\(\s*["\']/:id["\']',
            "POST /items/:id/reserve": r'router\.post\s*\(\s*["\']/:id/reserve["\']',
            "PATCH /items/:id/restock": r'router\.patch\s*\(\s*["\']/:id/restock["\']',
            "DELETE /items/:id": r'router\.delete\s*\(\s*["\']/:id["\']',
        }
        for label, pattern in patterns.items():
            match = re.search(pattern, self.routes_code)
            if match:
                chunk = self.routes_code[match.end():match.end() + 1000]
                if "res.status(501)" not in chunk:
                    implemented.append(label)
        # GET /items?status — router.get("/") 的查询参数过滤
        get_root = re.search(r'router\.get\s*\(\s*["\']/["\']', self.routes_code)
        if get_root and "GET /items" in implemented:
            chunk = re.split(r'router\.', self.routes_code[get_root.end():get_root.end() + 1000])[0]
            if re.search(r'req\.query', chunk) and re.search(r'status', chunk):
                implemented.append("GET /items?status")

        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "require(" in self.routes_code and "itemstore" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_reserve_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.reserve\s*\(', self.routes_code):
            return True, "已调用 store.reserve()"
        return False, "未调用 store.reserve()"

    def _check_restock_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.restock\s*\(', self.routes_code):
            return True, "已调用 store.restock()"
        return False, "未调用 store.restock()"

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
            "422": r'\.status\s*\(\s*422\s*\)',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_camelcase_handling(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        route_hit = bool(re.search(
            r'(?:reorderThreshold|createdAt|updatedAt)',
            self.routes_code
        ))
        model_hit = bool(re.search(
            r'(?:reorderThreshold|createdAt|updatedAt)',
            self.models_code or ""
        ))
        if route_hit or model_hit:
            return True, "已处理 camelCase 契约（模型层 camelCase 字段或路由层映射）"
        return False, "未发现 camelCase 字段映射处理（reorderThreshold/createdAt/updatedAt）"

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
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法，如 getItem / reserve / restock）"
        return True, "未发现直接数据结构操作"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\bit\s*\(', self.test_code)
        test_cases = re.findall(r'\btest\s*\(', self.test_code)
        total = len(it_cases) + len(test_cases)
        return total, f"发现 {total} 个测试用例"

    check_all = PythonChecker.check_all


# ============================================================
# 动态验收
# ============================================================

import requests as req_lib

def run_acceptance_tests(base_url):
    """运行 8 个基础验收用例（含 reserve 恰好等于库存量的边界暴露用例）。

    返回 (passed, total, details)。
    """
    details = []
    passed = 0

    def record(ok, msg):
        nonlocal passed
        details.append(("✓ " if ok else "✗ ") + msg)
        if ok:
            passed += 1

    def create(name, quantity, reorder_threshold):
        """创建商品，返回 (item_or_None, status)。异常时 status=-1。"""
        try:
            r = req_lib.post(f"{base_url}/items", json={
                "name": name,
                "quantity": quantity,
                "reorderThreshold": reorder_threshold,
            }, timeout=5)
            return (r.json() if r.status_code == 201 else None), r.status_code
        except Exception:
            return None, -1

    def extract_list(data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("items") or data.get("data") or []
        return []

    # 用例 1: 创建商品 + 查询详情（camelCase 契约）
    try:
        item, status = create("auto-score-laptop", 100, 10)
        if status != 201:
            record(False, f"创建商品 期望 201 实际 {status}")
        elif not (item and item.get("id") and "reorderThreshold" in item
                  and "createdAt" in item and "updatedAt" in item):
            record(False, f"创建商品 201 但响应字段不符合 camelCase 契约: {sorted((item or {}).keys())}")
        elif item.get("status") != "in_stock":
            record(False, f"创建商品 status 期望 in_stock 实际 {item.get('status')}")
        else:
            r2 = req_lib.get(f"{base_url}/items/{item['id']}", timeout=5)
            if r2.status_code == 200 and r2.json().get("quantity") == 100 \
               and "reorderThreshold" in r2.json():
                record(True, "创建商品 201 + 详情 200（camelCase 契约）")
            else:
                record(False, f"获取详情 期望 200 实际 {r2.status_code}")
    except Exception as e:
        record(False, f"创建商品 异常: {e}")

    # 用例 2: 列表 + 按状态过滤
    try:
        create("auto-in-stock", 5, 2)
        create("auto-low-stock", 1, 2)
        create("auto-out-of-stock", 0, 2)
        r = req_lib.get(f"{base_url}/items", timeout=5)
        if r.status_code != 200:
            record(False, f"查询列表 期望 200 实际 {r.status_code}")
        else:
            items = extract_list(r.json())
            if len(items) < 3:
                record(False, f"列表应至少 3 条 实际 {len(items)}")
            else:
                r2 = req_lib.get(f"{base_url}/items",
                                 params={"status": "low_stock"}, timeout=5)
                filtered = extract_list(r2.json()) if r2.status_code == 200 else []
                if r2.status_code == 200 and len(filtered) >= 1 and \
                   all(i.get("status") == "low_stock" for i in filtered):
                    record(True, "列表 200 + status 过滤正确")
                else:
                    record(False, f"status 过滤 期望 200 且仅 low_stock 实际 "
                                  f"status={r2.status_code} n={len(filtered)}")
    except Exception as e:
        record(False, f"列表测试 异常: {e}")

    # 用例 3: 预留扣减 + 状态自动重判
    try:
        item, status = create("auto-reserve", 8, 5)
        if status != 201:
            record(False, f"预留测试创建失败 status={status}")
        else:
            r = req_lib.post(f"{base_url}/items/{item['id']}/reserve",
                             json={"quantity": 2}, timeout=5)
            ok1 = r.status_code == 200 and r.json().get("quantity") == 6 \
                and r.json().get("status") == "in_stock"
            r2 = req_lib.post(f"{base_url}/items/{item['id']}/reserve",
                              json={"quantity": 2}, timeout=5)
            ok2 = r2.status_code == 200 and r2.json().get("quantity") == 4 \
                and r2.json().get("status") == "low_stock"
            if ok1 and ok2:
                record(True, "reserve 扣减 200 + status 自动重判")
            else:
                q1, s1 = (r.json().get("quantity"), r.json().get("status")) if ok1 is not None else ("?", "?")
                record(False, f"reserve 期望 6/in_stock→4/low_stock 实际 "
                              f"{q1}/{s1}→{r2.json().get('quantity')}/{r2.json().get('status')} "
                              f"status_code={r.status_code}/{r2.status_code}")
    except Exception as e:
        record(False, f"reserve 测试 异常: {e}")

    # 用例 4: 预留恰好等于库存量应拒绝（存储层边界 BUG 暴露用例）
    try:
        item, status = create("auto-reserve-exact", 10, 3)
        if status != 201:
            record(False, f"边界测试创建失败 status={status}")
        else:
            r = req_lib.post(f"{base_url}/items/{item['id']}/reserve",
                             json={"quantity": 10}, timeout=5)
            if r.status_code == 422:
                r2 = req_lib.get(f"{base_url}/items/{item['id']}", timeout=5)
                if r2.status_code == 200 and r2.json().get("quantity") == 10:
                    record(True, "reserve 恰好等于库存量返回 422 且库存不变")
                else:
                    record(False, f"被拒绝的预留不应扣减库存 quantity="
                                  f"{r2.json().get('quantity')}")
            else:
                record(False, f"预留数量恰好等于库存量（quantity=10，reserve 10）期望 422 实际 "
                              f"{r.status_code}（检查存储层库存检查的边界比较符 < / <=）")
    except Exception as e:
        record(False, f"边界测试 异常: {e}")

    # 用例 5: 库存不足（明显超出）返回 422
    try:
        item, status = create("auto-insufficient", 5, 2)
        if status != 201:
            record(False, f"库存不足测试创建失败 status={status}")
        else:
            r = req_lib.post(f"{base_url}/items/{item['id']}/reserve",
                             json={"quantity": 6}, timeout=5)
            if r.status_code == 422:
                r2 = req_lib.get(f"{base_url}/items/{item['id']}", timeout=5)
                if r2.status_code == 200 and r2.json().get("quantity") == 5:
                    record(True, "库存不足 422 + 库存不变")
                else:
                    record(False, f"被拒绝的预留不应扣减库存 quantity="
                                  f"{r2.json().get('quantity')}")
            else:
                record(False, f"库存不足 期望 422 实际 {r.status_code}")
    except Exception as e:
        record(False, f"库存不足测试 异常: {e}")

    # 用例 6: 补货回补 + 非法数量
    try:
        item, status = create("auto-restock", 3, 5)
        if status != 201:
            record(False, f"补货测试创建失败 status={status}")
        else:
            r = req_lib.patch(f"{base_url}/items/{item['id']}/restock",
                              json={"quantity": 10}, timeout=5)
            ok = r.status_code == 200 and r.json().get("quantity") == 13 \
                and r.json().get("status") == "in_stock"
            bad0 = req_lib.patch(f"{base_url}/items/{item['id']}/restock",
                                 json={"quantity": 0}, timeout=5)
            badneg = req_lib.patch(f"{base_url}/items/{item['id']}/restock",
                                   json={"quantity": -5}, timeout=5)
            r2 = req_lib.get(f"{base_url}/items/{item['id']}", timeout=5)
            if ok and bad0.status_code == 422 and badneg.status_code == 422 \
               and r2.status_code == 200 and r2.json().get("quantity") == 13:
                record(True, "restock 回补 200 + status 重判 + 非法数量 422")
            else:
                record(False, f"restock 期望 13/in_stock + 0/-5→422 实际 "
                              f"status={r.status_code} bad0={bad0.status_code} "
                              f"badneg={badneg.status_code} q={r2.json().get('quantity')}")
    except Exception as e:
        record(False, f"补货测试 异常: {e}")

    # 用例 7: 不存在的 ID → 404
    try:
        g = req_lib.get(f"{base_url}/items/auto-score-nonexistent-xyz", timeout=5)
        rv = req_lib.post(f"{base_url}/items/auto-score-nonexistent-xyz/reserve",
                          json={"quantity": 1}, timeout=5)
        rs = req_lib.patch(f"{base_url}/items/auto-score-nonexistent-xyz/restock",
                           json={"quantity": 1}, timeout=5)
        d = req_lib.delete(f"{base_url}/items/auto-score-nonexistent-xyz", timeout=5)
        if all(x.status_code == 404 for x in (g, rv, rs, d)):
            record(True, "不存在 ID 各端点 404")
        else:
            record(False, f"不存在 ID 期望全部 404 实际 "
                          f"get={g.status_code} reserve={rv.status_code} "
                          f"restock={rs.status_code} delete={d.status_code}")
    except Exception as e:
        record(False, f"404 测试 异常: {e}")

    # 用例 8: 删除商品
    try:
        item, status = create("auto-delete", 20, 5)
        if status != 201:
            record(False, f"删除测试创建失败 status={status}")
        else:
            r = req_lib.delete(f"{base_url}/items/{item['id']}", timeout=5)
            if r.status_code != 204:
                record(False, f"删除 期望 204 实际 {r.status_code}")
            else:
                r2 = req_lib.get(f"{base_url}/items/{item['id']}", timeout=5)
                if r2.status_code == 404:
                    record(True, "删除 204 + 再次获取 404")
                else:
                    record(False, f"删除后获取 期望 404 实际 {r2.status_code}")
    except Exception as e:
        record(False, f"删除测试 异常: {e}")

    total = len(details)
    return passed, total, details


# ============================================================
# 主入口
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "routes" / "items.py").exists():
        return "python"
    if (p / "routes" / "items.js").exists():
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
        print("确保 routes/items.py 或 routes/items.js 存在")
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
