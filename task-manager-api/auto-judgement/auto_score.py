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
# 静态分析基类 — task-manager-api 专属
# ============================================================

class TaskManagerBaseChecker(BaseChecker):
    """task-manager-api 语言无关的检查逻辑"""

    ENDPOINTS = {
        "POST /tasks":        (201, "创建任务"),
        "GET /tasks":         (200, "查询列表"),
        "GET /tasks?status":  (200, "按状态过滤"),
        "GET /tasks/:id":     (200, "获取单个"),
        "PATCH /tasks/:id/status": (200, "更新状态"),
        "PATCH /tasks/:id":   (200, "更新内容"),
        "GET /tasks?sort":   (200, "列表排序"),
        "GET /tasks?keyword": (200, "关键词搜索"),
        "GET /tasks?page":    (200, "分页查询"),
        "DELETE /tasks/:id":  (204, "删除任务"),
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

    def _check_updated_at(self):
        raise NotImplementedError

    def _check_status_machine(self):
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

class PythonChecker(TaskManagerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "tasks.py"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "test_tasks.py"
        alt_test = self.dir / "tests" / "test_routes.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        """解析 @router.xxx decorator 收集已实现的端点"""
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []
        # 匹配装饰器 + 函数体是否仍为 TODO
        for label, meta in self.ENDPOINTS.items():
            method = label.split()[0].lower()
            if method == "post":
                pattern = rf'@router\.post\s*\(\s*""\s*[,)]'
            elif method == "get":
                # GET /tasks (无 path param, 无 status query — 由下一条处理)
                if ":id" in label:
                    pattern = rf'@router\.get\s*\(\s*"/\{{\w+}}"'
                elif "?status" in label:
                    # GET /tasks?status 和 GET /tasks 共享同一个 @router.get("")
                    # 通过函数体是否处理 status 查询参数来判断
                    pattern = rf'@router\.get\s*\(\s*""\s*[,)]'
                else:
                    continue  # 由 ?status 条目一起判断
            elif method == "patch":
                if "/status" in label:
                    pattern = rf'@router\.patch\s*\(\s*"/\{{\w+}}/status"\s*[,)]'
                else:
                    pattern = rf'@router\.patch\s*\(\s*"/\{{\w+}}"\s*[,)]'
            elif method == "delete":
                pattern = rf'@router\.delete\s*\(\s*"/\{{\w+}}"\s*[,)]'
            else:
                continue

            match = re.search(pattern, self.routes_code)
            if match:
                # 找到装饰器后检查是否仍为桩代码（含 501）
                chunk = self.routes_code[match.end():match.end() + 1000]
                if "status_code=501" in chunk:
                    continue  # 仍是桩代码
                implemented.append(label)

        # GET /tasks 和 GET /tasks?status 共享路由 — 特殊处理
        get_match = re.search(r'@router\.get\s*\(\s*""', self.routes_code)
        if get_match:
            chunk = self.routes_code[get_match.end():get_match.end() + 1000]
            if "status_code=501" not in chunk:
                if "GET /tasks" not in implemented:
                    implemented.append("GET /tasks")
                if "status" in chunk and re.search(
                    r'(?:Query|request\.query_params|\.get\s*\(\s*["\']status["\'])',
                    chunk
                ):
                    if "GET /tasks?status" not in implemented:
                        implemented.append("GET /tasks?status")
                # F7/F8/F9: 同一路由函数体内处理 sort/order/keyword/page 查询参数即视为实现
                if re.search(r'Query|request\.query_params', chunk) and re.search(
                    r'sort|order', chunk
                ):
                    implemented.append("GET /tasks?sort")
                if "keyword" in chunk:
                    implemented.append("GET /tasks?keyword")
                if "page" in chunk:
                    implemented.append("GET /tasks?page")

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
            "400": r'status_code\s*=\s*400',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_updated_at(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        # PATCH 函数体内是否更新 updated_at（通过 store 或直接赋值）
        if "updated_at" in self.routes_code:
            return True, "路由中引用了 updated_at"
        # 存储层 update_status 已自动刷新 updated_at（见 storage/store.py），
        # 路由正确调用 store.update_status 即视为满足，符合分层设计
        if re.search(r'store\.update_status\s*\(', self.routes_code):
            return True, "通过 store.update_status 刷新 updated_at（存储层行为）"
        return False, "路由中未发现 updated_at 更新逻辑"

    def _check_status_machine(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        # 状态机：路由层需捕获存储层 update_status 抛出的 ValueError（非法跃迁）
        # 并转换为 409 响应；完全未处理则 PATCH /status 在非法跃迁时 500
        has_catch = re.search(
            r'(?:except\s+ValueError|try\s*:)', self.routes_code
        )
        has_409 = re.search(r'409', self.routes_code)
        if has_catch and has_409:
            return True, "已处理存储层状态机异常并返回 409"
        if has_catch or has_409:
            return True, "部分处理状态机异常（建议同时具备捕获与 409 映射）"
        return False, "未处理存储层 update_status 的非法跃迁异常（ValueError → 409）"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.append\(|\.pop\(|del\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
        # 私访存储层内部属性（如 store._tasks）同样属于绕过封装
        private_access = re.findall(r'store\._\w+', self.routes_code)
        if private_access:
            return False, f"发现私访存储层内部属性: {sorted(set(private_access))[:2]}（应使用公开方法）"
        return True, "未发现直接数据结构操作"

    def _check_no_duplicate_logic(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        # 检查状态校验是否重复出现（同一模式 >= 3 次即告警）
        status_validations = re.findall(
            r'(?:status|TaskStatus).*(?:not in|!=|not in VALID)',
            self.routes_code
        )
        if len(status_validations) >= 3:
            return False, f"状态校验逻辑重复 {len(status_validations)} 次，建议提取"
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

        # 端点覆盖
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
        evaluate("updatedAt 刷新", self._check_updated_at, 2)
        evaluate("状态机 409 处理", self._check_status_machine, 2)

        # 测试数量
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

        # 测试模式
        test_patterns = {
            "非法status 400": r'(?:invalid|illegal|wrong|bad|非法|无效).*status.*(?:400|返回)|status.*400.*(?:invalid|illegal|非法|无效)|非法\s*status',
            "不存在ID 404": r'(?:not.?found|nonexistent|non.?exist|fake|unknown|invalid.*id|不存在).*404|404.*(?:not.?found|不存在)|不存在\s*ID',
            "删除后查询": r'delete.*get|delete.*query|删除.*查询|查询.*删除|删除后.*(?:404|查询)',
            "非法跃迁 409": r'(?:transition|跃迁|终态|conflict|非法).*409|409.*(?:transition|跃迁|终态)|非法跃迁',
            "关键词搜索": r'(?:keyword|search|关键词).*400|keyword|关键词',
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

        return results, score


# ============================================================
# Node.js / Express 检查器
# ============================================================

class NodeChecker(TaskManagerBaseChecker):
    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "tasks.js"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "tasks.test.js"
        alt_test = self.dir / "tests" / "acceptance.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []
        # POST /tasks
        if re.search(r'router\.post\s*\(\s*["\']/', self.routes_code):
            # 检查是否仍为桩代码
            match = re.search(r'router\.post\s*\(\s*["\']/', self.routes_code)
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("POST /tasks")
        # GET /tasks
        has_get_root = re.search(r'router\.get\s*\(\s*["\']/', self.routes_code)
        if has_get_root:
            chunk = self.routes_code[has_get_root.end():has_get_root.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /tasks")
                # 认可点取参与解构两种写法：req.query.status / const { status } = req.query
                if "status" in chunk and re.search(r'req\.query', chunk):
                    implemented.append("GET /tasks?status")
        # GET /tasks/:id
        match = re.search(r'router\.get\s*\(\s*["\']/:id', self.routes_code)
        if match:
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("GET /tasks/:id")
        # PATCH /tasks/:id/status
        match = re.search(r'router\.patch\s*\(\s*["\']/:id/status', self.routes_code)
        if match:
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("PATCH /tasks/:id/status")
        # PATCH /tasks/:id（更新内容）
        match = re.search(r'router\.patch\s*\(\s*["\']/:id["\']', self.routes_code)
        if match:
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("PATCH /tasks/:id")
        # DELETE /tasks/:id
        match = re.search(r'router\.delete\s*\(\s*["\']/:id', self.routes_code)
        if match:
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("DELETE /tasks/:id")
        # GET /tasks?sort / GET /tasks?keyword / GET /tasks?page 与 GET /tasks 共享装饰器：
        # 函数体内处理相应查询参数即视为实现（认可点取参与解构两种写法）
        if "GET /tasks" in implemented and re.search(
            r'(?:sort|order|sortBy)\s*[:=]|req\.query.*(?:sort|order)|query\.(?:sort|order)|\{\s*[^}]*\b(?:sort|order|sortBy)\b[^}]*\}\s*=\s*(?:req\.)?query',
            self.routes_code or ""
        ):
            implemented.append("GET /tasks?sort")
        if "GET /tasks" in implemented and re.search(
            r'keyword\s*[:=]|req\.query.*keyword|query\.keyword|\{\s*[^}]*\bkeyword\b[^}]*\}\s*=\s*(?:req\.)?query',
            self.routes_code or ""
        ):
            implemented.append("GET /tasks?keyword")
        if "GET /tasks" in implemented and re.search(
            r'(?:page|pageSize)\s*[:=]|req\.query\.(?:page|pageSize)|query\.(?:page|pageSize)|\{\s*[^}]*\b(?:page|pageSize)\b[^}]*\}\s*=\s*(?:req\.)?query',
            self.routes_code or ""
        ):
            implemented.append("GET /tasks?page")
        missing = [k for k in self.ENDPOINTS if k not in implemented]
        return implemented, missing

    def _check_store_usage(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        has_import = "require(" in self.routes_code and "store" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        if not has_import:
            return False, "未导入 store"
        return False, "导入 store 但未调用其方法"

    def _check_error_format(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        # 认可带引号 "error": 与对象字面量 { error: ... } 两种写法
        error_count = len(re.findall(
            r'["\']error["\']\s*:|\{\s*error\s*:', self.routes_code
        ))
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
            "400": r'\.status\s*\(\s*400\s*\)',
        }
        found = [k for k, v in status_map.items() if re.search(v, self.routes_code)]
        msg = f"使用正确状态码: {', '.join(found)}" if found else "状态码使用不完整"
        return bool(found), msg

    def _check_updated_at(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if "updatedAt" in self.routes_code:
            return True, "路由中引用了 updatedAt"
        return False, "路由中未发现 updatedAt 更新逻辑"

    def _check_status_machine(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        # 状态机：路由层需捕获存储层 updateStatus 抛出的 Error（非法跃迁）
        # 并转换为 409 响应；完全未处理则 PATCH /status 在非法跃迁时 500
        has_catch = bool(re.search(r'(?:try\s*\{|catch\s*\()', self.routes_code))
        has_409 = bool(re.search(r'\.status\s*\(\s*409\s*\)', self.routes_code))
        if has_catch and has_409:
            return True, "已处理存储层状态机异常并返回 409"
        if has_catch or has_409:
            return True, "部分处理状态机异常（建议同时具备捕获与 409 映射）"
        return False, "未处理存储层 updateStatus 的非法跃迁异常（Error → 409）"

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
        # 只统计"状态枚举校验"这一种逻辑（VALID_STATUSES / 枚举数组 includes 等），
        # 排除查询参数存在性判断与列表过滤等同词不同义的行，>= 3 次才告警
        status_validations = re.findall(
            r'VALID_STATUSES\s*\.\s*(?:includes|indexOf)|'
            r'["\'](?:todo|in_progress|done)["\']\s*\.\s*(?:includes|indexOf)|'
            r'\[\s*["\'](?:todo|in_progress|done)["\'][^\]]*\]\s*\.\s*(?:includes|indexOf)',
            self.routes_code
        )
        if len(status_validations) >= 3:
            return False, f"状态校验逻辑重复 {len(status_validations)} 次，建议提取"
        return True, "未发现明显重复逻辑"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        # describe/it 风格 或 test() 风格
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
        evaluate("updatedAt 刷新", self._check_updated_at, 2)
        evaluate("状态机 409 处理", self._check_status_machine, 2)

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
            "非法status 400": r'(?:invalid|illegal|wrong|bad|非法|无效).*status.*(?:400|返回)|status.*400.*(?:invalid|illegal|非法|无效)|非法\s*status',
            "不存在ID 404": r'(?:not.?found|nonexistent|non.?exist|fake|unknown|invalid.*id|不存在).*404|404.*(?:not.?found|不存在)|不存在\s*ID',
            "删除后查询": r'delete.*get|get.*after.*delete|删除.*查询|删除后.*(?:404|查询)',
            "非法跃迁 409": r'(?:transition|跃迁|终态|conflict|非法).*409|409.*(?:transition|跃迁|终态)|非法跃迁',
            "关键词搜索": r'(?:keyword|search|关键词).*400|keyword|关键词',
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

        return results, score


# ============================================================
# 动态tests
# ============================================================

import requests as req_lib

def run_acceptance_tests(base_url):
    """运行 7 个基础验收用例（含 PATCH 更新、关键词搜索+分页组合、状态机 409）。

    返回 (passed, total, details)；total 为实际执行的用例数（动态分母）。
    """
    details = []
    passed = 0
    task_id = None

    def record(ok, msg):
        nonlocal passed
        details.append(("✓ " if ok else "✗ ") + msg)
        if ok:
            passed += 1

    # 用例 1: 创建任务
    try:
        r = req_lib.post(f"{base_url}/tasks", json={
            "title": "auto-scoring-task",
            "description": "created by auto scorer"
        }, timeout=5)
        if r.status_code == 201:
            data = r.json()
            task_id = data.get("id")
            if task_id:
                passed += 1
                details.append("✓ 创建任务 201")
            else:
                details.append("✗ 创建任务 201 但缺少 id")
        else:
            details.append(f"✗ 创建任务 期望 201 实际 {r.status_code}")
    except Exception as e:
        task_id = None
        details.append(f"✗ 创建任务 异常: {e}")

    # 用例 2: 空 title 返回 400
    try:
        r = req_lib.post(f"{base_url}/tasks", json={
            "title": "", "description": "test"
        }, timeout=5)
        if r.status_code == 400:
            data = r.json()
            if data.get("error"):
                passed += 1
                details.append("✓ 空 title 返回 400 + error")
            else:
                # 与 acceptance_test.py 统一口径：400 必须携带 error 字段
                details.append("✗ 空 title 返回 400 但响应缺少 error 字段")
        else:
            details.append(f"✗ 空 title 期望 400 实际 {r.status_code}")
    except Exception as e:
        details.append(f"✗ 空 title 异常: {e}")

    # 用例 3: 更新状态（合法跃迁 todo -> in_progress）
    if task_id:
        try:
            r = req_lib.patch(f"{base_url}/tasks/{task_id}/status", json={
                "status": "in_progress"
            }, timeout=5)
            if r.status_code == 200:
                data = r.json()
                if data.get("status") == "in_progress" and data.get("updatedAt"):
                    passed += 1
                    details.append("✓ 更新状态 200 + updatedAt")
                else:
                    details.append(f"✗ 更新状态 200 但响应不完整: {data}")
            else:
                details.append(f"✗ 更新状态 期望 200 实际 {r.status_code}")
        except Exception as e:
            details.append(f"✗ 更新状态 异常: {e}")
    else:
        details.append("✗ 更新状态 跳过（前置创建失败）")

    # 用例 4: 删除
    if task_id:
        try:
            r = req_lib.delete(f"{base_url}/tasks/{task_id}", timeout=5)
            if r.status_code == 204:
                passed += 1
                details.append("✓ 删除任务 204")
            else:
                details.append(f"✗ 删除任务 期望 204 实际 {r.status_code}")
        except Exception as e:
            details.append(f"✗ 删除任务 异常: {e}")
    else:
        details.append("✗ 删除任务 跳过（前置创建失败）")

    # 用例 5: PATCH 更新内容 + 不存在 ID 404
    try:
        r = req_lib.post(f"{base_url}/tasks", json={
            "title": "auto-score-patch-target", "description": "for patch test"
        }, timeout=5)
        patch_id = r.json().get("id") if r.status_code == 201 else None
    except Exception as e:
        patch_id = None
        details.append(f"✗ PATCH 测试准备失败: {e}")
    if patch_id:
        try:
            r = req_lib.patch(f"{base_url}/tasks/{patch_id}", json={
                "title": "auto-scoring-task-updated"
            }, timeout=5)
            if r.status_code == 200 and r.json().get("title") == "auto-scoring-task-updated":
                r2 = req_lib.patch(f"{base_url}/tasks/nonexistent-id-xyz", json={
                    "title": "x"
                }, timeout=5)
                if r2.status_code == 404:
                    passed += 1
                    details.append("✓ PATCH 更新内容 200 + 不存在 ID 404")
                else:
                    details.append(f"✗ PATCH 不存在 ID 期望 404 实际 {r2.status_code}")
            else:
                details.append(f"✗ PATCH 更新内容 期望 200 实际 {r.status_code}")
        except Exception as e:
            details.append(f"✗ PATCH 更新内容 异常: {e}")
    else:
        details.append("✗ PATCH 更新内容 跳过（前置创建失败）")

    # 用例 6: 关键词搜索（大小写不敏感，title + description）+ 分页组合
    try:
        r = req_lib.post(f"{base_url}/tasks", json={
            "title": "auto-score-kw-title", "description": "contains SEARCHNEEDLE inside"
        }, timeout=5)
        if r.status_code != 201:
            record(False, f"关键词搜索 准备失败 status={r.status_code}")
        else:
            r2 = req_lib.get(f"{base_url}/tasks",
                             params={"keyword": "searchneedle"}, timeout=5)
            if r2.status_code != 200:
                record(False, f"关键词搜索 期望 200 实际 {r2.status_code}")
            else:
                data = r2.json()
                items = data if isinstance(data, list) else \
                    data.get("items") or data.get("results") or []
                titles = [it.get("title") for it in items if isinstance(it, dict)]
                if "auto-score-kw-title" in titles:
                    r3 = req_lib.get(f"{base_url}/tasks",
                                     params={"keyword": "no-such-keyword-xyz"}, timeout=5)
                    if r3.status_code == 200:
                        d3 = r3.json()
                        empty = d3 if isinstance(d3, list) else \
                            d3.get("items") or d3.get("results") or []
                        if "auto-score-kw-title" not in [it.get("title") for it in empty if isinstance(it, dict)]:
                            # 分页与搜索组合：page=1&pageSize=1 应返回 items 切片 + pagination 元数据
                            r4 = req_lib.get(f"{base_url}/tasks", params={
                                "keyword": "searchneedle", "page": 1, "pageSize": 1
                            }, timeout=5)
                            d4 = r4.json() if r4.status_code == 200 else {}
                            pag = d4.get("pagination") if isinstance(d4, dict) else None
                            page_items = d4.get("items") if isinstance(d4, dict) else (
                                d4 if isinstance(d4, list) else []
                            )
                            if (
                                r4.status_code == 200
                                and isinstance(page_items, list)
                                and len(page_items) >= 1
                                and "auto-score-kw-title" in
                                    [it.get("title") for it in page_items if isinstance(it, dict)]
                                and isinstance(pag, dict)
                                and pag.get("page") == 1
                                and pag.get("pageSize") == 1
                                and pag.get("total", 0) >= 1
                            ):
                                record(True, "关键词搜索命中+大小写不敏感 且分页组合正确")
                            else:
                                record(False, f"分页与搜索组合不正确 status={r4.status_code} data={d4}")
                        else:
                            record(False, "不匹配的关键词不应返回该任务")
                    else:
                        record(False, f"关键词空搜索 期望 200 实际 {r3.status_code}")
                else:
                    record(False, "keyword=searchneedle 应命中（大小写不敏感，含 description）")
    except Exception as e:
        record(False, f"关键词搜索 异常: {e}")

    # 用例 7: 状态机 — done 终态非法跃迁应 409（存储层 BUG 暴露用例）
    try:
        r = req_lib.post(f"{base_url}/tasks", json={
            "title": "auto-score-transition", "description": "for transition test"
        }, timeout=5)
        if r.status_code != 201:
            record(False, f"状态机测试准备失败 status={r.status_code}")
        else:
            tid = r.json().get("id")
            r2 = req_lib.patch(f"{base_url}/tasks/{tid}/status", json={
                "status": "done"
            }, timeout=5)
            r3 = req_lib.patch(f"{base_url}/tasks/{tid}/status", json={
                "status": "in_progress"
            }, timeout=5)
            if r3.status_code == 409:
                r4 = req_lib.get(f"{base_url}/tasks/{tid}", timeout=5)
                if r4.status_code == 200 and r4.json().get("status") == "done":
                    record(True, "done 终态非法跃迁 409 + 状态保持 done")
                else:
                    record(False, "非法跃迁返回 409 但任务状态被污染（应保持 done）")
            else:
                record(False, f"done -> in_progress 期望 409 实际 {r3.status_code}"
                              f"（检查存储层 update_status 状态机校验的执行时序）")
    except Exception as e:
        record(False, f"状态机测试 异常: {e}")

    total = len(details)
    return passed, total, details


# ============================================================
# 主入口
# ============================================================

def detect_language(project_dir):
    """自动检测项目语言"""
    p = Path(project_dir)
    if (p / "routes" / "tasks.py").exists():
        return "python"
    if (p / "routes" / "tasks.js").exists():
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
        print("确保 routes/tasks.py 或 routes/tasks.js 存在")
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

    STATIC_MAX_SCORE = 39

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
