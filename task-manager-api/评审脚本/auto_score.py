"""
自动化评审脚本

对候选人交付的代码进行静态分析 + 动态验收，输出建议评分。

用法:
    python auto_score.py <project_dir> [--port PORT]

示例:
    python auto_score.py ../python
    python auto_score.py ../nodejs --port 8080

要求:
    pip install requests
"""

import os
import re
import sys
import json
from pathlib import Path


# ============================================================
# 基础工具
# ============================================================

def read_file(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


# ============================================================
# 静态分析基类 — 语言无关的检查逻辑
# ============================================================

class BaseChecker:
    def __init__(self, project_dir):
        self.dir = Path(project_dir).resolve()
        self.routes_path = None
        self.routes_code = None
        self.test_path = None
        self.test_code = None

    # ---- 端点覆盖检查 ----

    ENDPOINTS = {
        "POST /tasks":        (201, "创建任务"),
        "GET /tasks":         (200, "查询列表"),
        "GET /tasks?status":  (200, "按状态过滤"),
        "GET /tasks/:id":     (200, "获取单个"),
        "PATCH /tasks/:id/status": (200, "更新状态"),
        "DELETE /tasks/:id":  (204, "删除任务"),
    }

    def _check_endpoints(self):
        raise NotImplementedError

    # ---- 存储层使用 ----

    def _check_store_usage(self):
        raise NotImplementedError

    # ---- 错误格式 ----

    def _check_error_format(self):
        raise NotImplementedError

    # ---- 状态码 ----

    def _check_status_codes(self):
        raise NotImplementedError

    # ---- updatedAt 刷新 ----

    def _check_updated_at(self):
        raise NotImplementedError

    # ---- 硬编码端口 ----

    def _check_no_hardcoded_port(self):
        code = self.routes_code or ""
        pattern = r"(?:port|PORT)\s*[=:]\s*\d{4,5}"
        hardcoded = re.findall(pattern, code)
        if hardcoded:
            return (False, f"发现硬编码端口: {hardcoded}")
        return (True, "未在路由文件中发现硬编码端口")

    # ---- 路由不直接操作数据结构 ----

    def _check_no_raw_data_ops(self):
        raise NotImplementedError

    # ---- 重复逻辑 ----

    def _check_no_duplicate_logic(self):
        raise NotImplementedError

    # ---- 测试数量 ----

    def _count_test_cases(self):
        raise NotImplementedError

    # ---- 测试模式 ----

    def _check_test_pattern(self, patterns, match_all=False):
        """在测试代码中搜索指定模式。返回命中的模式列表。"""
        if not self.test_code:
            return []
        found = []
        for name, pat in patterns.items():
            if re.search(pat, self.test_code):
                found.append(name)
        return found


# ============================================================
# Python / FastAPI 检查器
# ============================================================

class PythonChecker(BaseChecker):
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
                pattern = rf'@router\.patch\s*\(\s*"/\{{\w+}}/status"\s*[,)]'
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
        return False, "路由中未发现 updated_at 更新逻辑"

    def _check_no_raw_data_ops(self):
        if not self.routes_code:
            return True, "路由文件不存在（跳过）"
        suspicious = re.findall(
            r'(?:\.append\(|\.pop\(|del\s+\w+\[|\w+\[[^\]]+\]\s*=)',
            self.routes_code
        )
        if suspicious:
            return False, f"发现直接操作数据结构的嫌疑: {suspicious[:2]}"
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
        # 计算 def test_xxx 函数数量（排除辅助函数）
        cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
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
            "非法status 400": r'(?:invalid|illegal|wrong|bad).*status.*400|status.*400.*(?:invalid|illegal)',
            "不存在ID 404": r'(?:not.?found|nonexistent|non.?exist|fake|unknown|invalid.*id|不存在).*404|404.*(?:not.?found|不存在)',
            "删除后查询": r'delete.*get|delete.*query|删除.*查询|查询.*删除',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {"pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0}
            if ok:
                score += 2

        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("路由不直接操作数据", self._check_no_raw_data_ops, 2)
        evaluate("无硬编码端口", self._check_no_hardcoded_port, 2)

        return results, score


# ============================================================
# Node.js / Express 检查器
# ============================================================

class NodeChecker(BaseChecker):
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
                if "status" in chunk and re.search(
                    r'(?:req\.query|query)\.?\s*\.?\s*status',
                    chunk
                ):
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
        # DELETE /tasks/:id
        match = re.search(r'router\.delete\s*\(\s*["\']/:id', self.routes_code)
        if match:
            chunk = self.routes_code[match.end():match.end() + 1000]
            if "res.status(501)" not in chunk:
                implemented.append("DELETE /tasks/:id")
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
        status_validations = re.findall(
            r'(?:status|VALID_STATUSES).*(?:includes|indexOf|===|!==)',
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
            "非法status 400": r'(?:invalid|illegal|wrong|bad).*status.*400|status.*400.*(?:invalid|illegal)',
            "不存在ID 404": r'(?:not.?found|nonexistent|non.?exist|fake|unknown|invalid.*id).*404|404.*(?:not.?found)',
            "删除后查询": r'delete.*get|get.*after.*delete',
        }
        found = self._check_test_pattern(test_patterns)
        for name in test_patterns:
            ok = name in found
            results[f"测试: {name}"] = {"pass": ok, "message": "已检测到" if ok else "未检测到", "score": 2 if ok else 0}
            if ok:
                score += 2

        evaluate("无重复逻辑", self._check_no_duplicate_logic, 2)
        evaluate("路由不直接操作数据", self._check_no_raw_data_ops, 2)
        evaluate("无硬编码端口", self._check_no_hardcoded_port, 2)

        return results, score


# ============================================================
# 动态验收测试
# ============================================================

import requests as req_lib

def run_acceptance_tests(base_url):
    """运行 4 个基础验收用例。返回 (passed, total, details)"""
    total = 4
    passed = 0
    details = []
    task_id = None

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
                passed += 1  # 状态码对就计分
                details.append("✓ 空 title 返回 400（响应无 error 字段）")
        else:
            details.append(f"✗ 空 title 期望 400 实际 {r.status_code}")
    except Exception as e:
        details.append(f"✗ 空 title 异常: {e}")

    # 用例 3: 更新状态
    if task_id:
        try:
            r = req_lib.patch(f"{base_url}/tasks/{task_id}/status", json={
                "status": "done"
            }, timeout=5)
            if r.status_code == 200:
                data = r.json()
                if data.get("status") == "done" and data.get("updatedAt"):
                    passed += 1
                    details.append("✓ 更新状态 200 + updatedAt")
                else:
                    details.append(f"✗ 更新状态 200 但响应不完整: {data}")
            else:
                details.append(f"✗ 更新状态 期望 200 实际 {r.status_code}")
        except Exception as e:
            details.append(f"✗ 更新状态 异常: {e}")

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
    port = "3000"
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

    static_max = sum(
        v["score"] for v in results.values()
        if isinstance(v, dict) and "score" in v
    )
    # 重新计算：总满分需计算各检查点的理论最高分
    STATIC_MAX_SCORE = 37  # 4+4+3+3+2+3+2+2+2+2+2+2+2+2 = 37... let me recount
    # Endpoint:4 Store:4 Error:3 Status:3 UpdatedAt:2 TestCount:3
    # 3 test patterns * 2 = 6, NoDup:2 NoRawOps:2 NoHardcoded:2 = 37
    STATIC_MAX_SCORE = 37

    for label, r in results.items():
        if isinstance(r, dict):
            icon = "✓" if r["pass"] else "✗"
            print(f"  {icon} {label}: {r['message']} (+{r['score']})")

    print(f"\n静态得分: {static_score}/{STATIC_MAX_SCORE}")

    # ---- 动态验收 ----
    print()
    print("=" * 60)
    print("动态验收 (需要服务已启动)")
    print("=" * 60)

    base_url = f"http://localhost:{port}"
    passed, total, details = run_acceptance_tests(base_url)

    for d in details:
        print(f"  {d}")

    dynamic_score = int(passed / total * 5) if total > 0 else 0
    print(f"\n动态得分: {dynamic_score}/5")

    # ---- 汇总 ----
    total_score = static_score + dynamic_score
    total_max = STATIC_MAX_SCORE + 5  # 42

    print()
    print("=" * 60)
    print("建议评分汇总")
    print("=" * 60)
    print(f"  静态分析: {static_score}/{STATIC_MAX_SCORE}")
    print(f"  动态验收: {dynamic_score}/5")
    print(f"  自动评分: {total_score}/{total_max}")

    # 折算到 42 分制（自动评分占 100 分中的约 42 分）
    auto_max = 42
    auto_score = total_score
    print()
    print(f"  自动评分建议: {auto_score}/{auto_max} 分")
    print(f"  （此分数对应总评分中约 {auto_max} 分的可自动化部分）")
    print()
    print(f"  剩余 {100 - auto_max} 分需面试官人工评定")
    print(f"  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解")
    print()


if __name__ == "__main__":
    main()
