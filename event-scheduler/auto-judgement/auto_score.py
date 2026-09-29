"""
Event Scheduler 自动化评审脚本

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
# 静态分析 — Python / FastAPI 检查器
# ============================================================

class EventSchedulerChecker(BaseChecker):
    ENDPOINTS = {
        "POST /events": (201, "创建事件"),
        "GET /events": (200, "查询列表"),
        "GET /events?status": (200, "按状态过滤"),
        "GET /events/:id": (200, "获取单个"),
        "PATCH /events/:id": (200, "更新事件"),
        "DELETE /events/:id": (204, "删除事件"),
        "POST /events/tick": (200, "推进时间"),
    }

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "events.py"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "test_events.py"
        alt_test = self.dir / "tests" / "test_routes.py"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []
        for label in self.ENDPOINTS:
            method = label.split()[0].lower()
            if method == "post" and "tick" in label:
                pattern = r'@router\.post\s*\(\s*"/tick"'
            elif method == "post":
                pattern = r'@router\.post\s*\(\s*""'
            elif method == "get" and ":id" in label:
                pattern = r'@router\.get\s*\(\s*"/\{\w+}"'
            elif method == "get":
                pattern = r'@router\.get\s*\(\s*""'
            elif method == "patch":
                pattern = r'@router\.patch\s*\(\s*"/\{\w+}"'
            elif method == "delete":
                pattern = r'@router\.delete\s*\(\s*"/\{\w+}"'
            else:
                continue
            match = re.search(pattern, self.routes_code)
            if match:
                chunk = self.routes_code[match.end():match.end() + 1000]
                if "status_code=501" not in chunk:
                    implemented.append(label)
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

    def _check_tick_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.tick\s*\(', self.routes_code):
            return True, "已调用 store.tick()"
        return False, "未调用 store.tick()"

    def _check_status_transition(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.transition_status\s*\(', self.routes_code):
            return True, "已调用 store.transition_status()"
        return False, "未调用 store.transition_status()"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        cases = re.findall(r'^\s*def test_\w+', self.test_code, re.MULTILINE)
        return len(cases), f"发现 {len(cases)} 个测试函数"

    def check_all(self):
        score = 0
        results = {}

        implemented, missing = self._check_endpoints()
        endpoint_ok = len(missing) == 0
        results["端点覆盖"] = {
            "pass": endpoint_ok,
            "message": f"已实现: {implemented}" + (f"，缺失: {missing}" if missing else ""),
            "score": 5 if endpoint_ok else (3 if len(implemented) >= 5 else 0),
        }
        score += results["端点覆盖"]["score"]

        def evaluate(label, fn, max_score):
            nonlocal score
            ok, msg = fn()
            results[label] = {"pass": ok, "message": msg, "score": max_score if ok else 0}
            if ok:
                score += max_score

        evaluate("存储层对接", self._check_store_usage, 4)
        evaluate("tick 实现", self._check_tick_implementation, 5)
        evaluate("状态转换实现", self._check_status_transition, 5)

        count, msg = self._count_test_cases()
        test_ok = count >= 8
        results["测试用例数量"] = {
            "pass": test_ok,
            "message": msg + (" (达标)" if test_ok else " (不达标，需要 >= 8)"),
            "score": 4 if test_ok else (2 if count >= 4 else 0),
        }
        score += results["测试用例数量"]["score"]

        evaluate("无硬编码端口", lambda: self._check_no_hardcoded_port(self.routes_code), 2)

        return results, score


# ============================================================
# 静态分析 — Node.js / Express 检查器
# ============================================================

class NodeEventSchedulerChecker(EventSchedulerChecker):
    """与 Python 版同构的 Node 检查器：装饰器语法与桩标记不同，其余逻辑一致。"""

    def __init__(self, project_dir):
        super().__init__(project_dir)
        self.routes_path = self.dir / "routes" / "events.js"
        self.routes_code = read_file(self.routes_path)
        self.test_path = self.dir / "tests" / "events.test.js"
        alt_test = self.dir / "tests" / "acceptance.test.js"
        if not self.test_path.exists() and alt_test.exists():
            self.test_path = alt_test
        self.test_code = read_file(self.test_path) if self.test_path.exists() else None

    def _check_endpoints(self):
        if not self.routes_code:
            return [], "路由文件不存在"
        implemented = []
        for label in self.ENDPOINTS:
            method = label.split()[0].lower()
            if method == "post" and "tick" in label:
                pattern = r'router\.post\s*\(\s*["\']/tick["\']'
            elif method == "post":
                pattern = r'router\.post\s*\(\s*["\']/["\']'
            elif method == "get" and ":id" in label:
                pattern = r'router\.get\s*\(\s*["\']/:\w+["\']'
            elif method == "get":
                pattern = r'router\.get\s*\(\s*["\']/["\']'
            elif method == "patch":
                pattern = r'router\.patch\s*\(\s*["\']/:\w+["\']'
            elif method == "delete":
                pattern = r'router\.delete\s*\(\s*["\']/:\w+["\']'
            else:
                continue
            match = re.search(pattern, self.routes_code)
            if match:
                chunk = self.routes_code[match.end():match.end() + 1000]
                if "res.status(501)" not in chunk:
                    implemented.append(label)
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

    def _check_tick_implementation(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.tick\s*\(', self.routes_code):
            return True, "已调用 store.tick()"
        return False, "未调用 store.tick()"

    def _check_status_transition(self):
        if not self.routes_code:
            return False, "路由文件不存在"
        if re.search(r'store\.transitionStatus\s*\(', self.routes_code):
            return True, "已调用 store.transitionStatus()"
        return False, "未调用 store.transitionStatus()"

    def _count_test_cases(self):
        if not self.test_code:
            return 0, "测试文件不存在"
        it_cases = re.findall(r'\bit\s*\(', self.test_code)
        test_cases = re.findall(r'\btest\s*\(', self.test_code)
        total = len(it_cases) + len(test_cases)
        return total, f"发现 {total} 个测试用例"


# ============================================================
# 动态验收
# ============================================================

import requests as req_lib

# 固定的测试时间锚点（ISO 8601，UTC），保证 tick 用例确定性
T_PAST = "2029-12-31T23:59:59Z"
T_DUE = "2030-01-01T12:00:00Z"
T_AFTER = "2030-01-02T00:00:00Z"
TRIGGER_AT = "2030-01-01T12:00:00Z"


def run_acceptance_tests(base_url):
    """运行 7 个基础验收用例（创建/查询/列表过滤/PATCH/tick/删除/状态机）。

    tick 用例通过请求体注入固定的 now 值精确控制时间推进，
    无需 sleep，结果可复现。返回 (passed, total, details)。
    """
    details = []
    passed = 0

    def record(ok, msg):
        nonlocal passed
        details.append(("✓ " if ok else "✗ ") + msg)
        if ok:
            passed += 1

    def create_event(name, trigger_at=TRIGGER_AT):
        return req_lib.post(f"{base_url}/events", json={
            "name": name,
            "description": "auto-score",
            "triggerAt": trigger_at,
        }, timeout=5)

    # 用例 1: 创建事件 201 + camelCase 契约
    event_id = None
    try:
        r = create_event("auto-score-create")
        if r.status_code != 201:
            record(False, f"创建事件 期望 201 实际 {r.status_code}")
        else:
            data = r.json()
            event_id = data.get("id")
            if (
                event_id
                and data.get("name") == "auto-score-create"
                and data.get("triggerAt")
                and data.get("createdAt")
                and data.get("updatedAt")
                and "trigger_at" not in data
                and data.get("status") == "scheduled"
            ):
                record(True, "创建事件 201 + camelCase 字段契约")
            else:
                record(False, f"创建事件 201 但字段契约不符: {sorted(data)}")
    except Exception as e:
        record(False, f"创建事件 异常: {e}")

    # 用例 2: 空 name 返回 400
    try:
        r = req_lib.post(f"{base_url}/events", json={
            "name": "", "triggerAt": TRIGGER_AT
        }, timeout=5)
        if r.status_code == 400:
            record(True, "空 name 返回 400")
        else:
            record(False, f"空 name 期望 400 实际 {r.status_code}")
    except Exception as e:
        record(False, f"空 name 异常: {e}")

    # 用例 3: 获取单个 + 不存在 404
    try:
        if not event_id:
            record(False, "获取单个事件 跳过（前置创建失败）")
        else:
            r = req_lib.get(f"{base_url}/events/{event_id}", timeout=5)
            r2 = req_lib.get(f"{base_url}/events/nonexistent-id-xyz", timeout=5)
            if r.status_code == 200 and r.json().get("id") == event_id \
                    and r2.status_code == 404:
                record(True, "获取单个 200 + 不存在 404")
            else:
                record(False, f"获取单个 {r.status_code} / 不存在 {r2.status_code}"
                              f"（期望 200 / 404）")
    except Exception as e:
        record(False, f"获取单个事件 异常: {e}")

    # 用例 4: 列表查询 + 按状态过滤（含非法状态 400）
    list_id = None
    try:
        r = create_event("auto-score-filter")
        list_id = r.json().get("id") if r.status_code == 201 else None
        if not list_id:
            record(False, f"过滤测试准备失败 status={r.status_code}")
        else:
            r2 = req_lib.get(f"{base_url}/events", timeout=5)
            items2 = r2.json() if isinstance(r2.json(), list) else \
                r2.json().get("items", [])
            ok_list = r2.status_code == 200 and any(
                it.get("id") == list_id for it in items2 if isinstance(it, dict)
            )
            r3 = req_lib.get(f"{base_url}/events?status=scheduled", timeout=5)
            items3 = r3.json() if isinstance(r3.json(), list) else \
                r3.json().get("items", [])
            ok_filter = r3.status_code == 200 and all(
                it.get("status") == "scheduled" for it in items3
            ) and any(it.get("id") == list_id for it in items3)
            r4 = req_lib.get(f"{base_url}/events?status=not_a_status", timeout=5)
            if ok_list and ok_filter and r4.status_code in (400, 422):
                record(True, "列表 + 状态过滤 + 非法状态 400/422")
            elif not ok_list:
                record(False, f"列表查询异常 status={r2.status_code}")
            elif not ok_filter:
                record(False, f"状态过滤异常 status={r3.status_code}")
            else:
                record(False, f"非法状态过滤 期望 400/422 实际 {r4.status_code}")
    except Exception as e:
        record(False, f"过滤测试 异常: {e}")

    # 用例 5: tick 触发到期事件（含边界与幂等）
    try:
        r_before = create_event("auto-score-future", "2031-01-01T00:00:00Z")
        r_due = create_event("auto-score-due", T_DUE)
        if r_before.status_code != 201 or r_due.status_code != 201:
            record(False, f"tick 测试准备失败 status={r_before.status_code}/{r_due.status_code}")
        else:
            before_id = r_before.json().get("id")
            due_id = r_due.json().get("id")
            # now == triggerAt 边界：到达即触发
            rt = req_lib.post(f"{base_url}/events/tick", json={"now": T_DUE}, timeout=5)
            r_due_after = req_lib.get(f"{base_url}/events/{due_id}", timeout=5)
            r_before_after = req_lib.get(f"{base_url}/events/{before_id}", timeout=5)
            ok = (
                rt.status_code == 200
                and r_due_after.status_code == 200
                and r_due_after.json().get("status") == "triggered"
                and r_before_after.status_code == 200
                and r_before_after.json().get("status") == "scheduled"
            )
            # 幂等：再次 tick 已 triggered 的事件不回退
            rt2 = req_lib.post(f"{base_url}/events/tick", json={"now": T_AFTER}, timeout=5)
            r_due_final = req_lib.get(f"{base_url}/events/{due_id}", timeout=5)
            idempotent = (
                rt2.status_code == 200
                and r_due_final.status_code == 200
                and r_due_final.json().get("status") == "triggered"
            )
            if ok and idempotent:
                record(True, "tick 触发到期事件（含边界 + 幂等）")
            elif not ok:
                due_status = r_due_after.json().get("status") \
                    if r_due_after.status_code == 200 else r_due_after.status_code
                record(False, f"tick 边界异常 tick={rt.status_code} due={due_status}"
                              f"（期望 triggered，检查 trigger_at <= now 的边界）")
            else:
                record(False, "tick 幂等性异常：已触发事件状态被回退")
    except Exception as e:
        record(False, f"tick 测试 异常: {e}")

    # 用例 6: PATCH 更新 + 状态机约束
    try:
        r = create_event("auto-score-patch")
        if r.status_code != 201:
            record(False, f"PATCH 测试准备失败 status={r.status_code}")
        else:
            pid = r.json().get("id")
            rp = req_lib.patch(f"{base_url}/events/{pid}", json={
                "name": "auto-score-patched"
            }, timeout=5)
            r404 = req_lib.patch(f"{base_url}/events/nonexistent-id-xyz", json={
                "name": "x"
            }, timeout=5)
            # 合法跃迁 scheduled -> triggered (tick) -> completed (手动)
            req_lib.post(f"{base_url}/events/tick", json={"now": T_AFTER}, timeout=5)
            rc = req_lib.patch(f"{base_url}/events/{pid}", json={
                "status": "completed"
            }, timeout=5)
            # 非法跃迁：scheduled 直接到 completed 应被拒绝且不污染状态
            r_new = create_event("auto-score-skip")
            nid = r_new.json().get("id")
            rj = req_lib.patch(f"{base_url}/events/{nid}", json={
                "status": "completed"
            }, timeout=5)
            rj_after = req_lib.get(f"{base_url}/events/{nid}", timeout=5)
            ok = (
                rp.status_code == 200 and rp.json().get("name") == "auto-score-patched"
                and r404.status_code == 404
                and rc.status_code == 200 and rc.json().get("status") == "completed"
                and rj.status_code in (400, 409)
                and rj_after.status_code == 200
                and rj_after.json().get("status") == "scheduled"
            )
            if ok:
                record(True, "PATCH 更新 + 状态机约束（合法/非法跃迁）")
            elif rp.status_code != 200:
                record(False, f"PATCH 更新 期望 200 实际 {rp.status_code}")
            elif rc.status_code != 200:
                record(False, f"triggered -> completed 期望 200 实际 {rc.status_code}")
            else:
                skip_status = rj_after.json().get("status") \
                    if rj_after.status_code == 200 else rj_after.status_code
                record(False, f"非法跃迁 scheduled -> completed 期望 400/409 实际 {rj.status_code}，"
                              f"且被拒绝后状态应为 scheduled，实际 {skip_status}")
    except Exception as e:
        record(False, f"PATCH/状态机测试 异常: {e}")

    # 用例 7: 删除事件
    try:
        r = create_event("auto-score-delete")
        if r.status_code != 201:
            record(False, f"删除测试准备失败 status={r.status_code}")
        else:
            did = r.json().get("id")
            rd = req_lib.delete(f"{base_url}/events/{did}", timeout=5)
            rg = req_lib.get(f"{base_url}/events/{did}", timeout=5)
            rd2 = req_lib.delete(f"{base_url}/events/{did}", timeout=5)
            if rd.status_code == 204 and rg.status_code == 404 and rd2.status_code == 404:
                record(True, "删除 204 + 删除后 404 + 重复删除 404")
            else:
                record(False, f"删除 {rd.status_code}/{rg.status_code}/{rd2.status_code}"
                              f"（期望 204/404/404）")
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
    if (p / "routes" / "events.py").exists():
        return "python"
    if (p / "routes" / "events.js").exists():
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
        print("确保 routes/events.py 或 routes/events.js 存在")
        sys.exit(1)

    print(f"检测到项目: {lang}")
    print(f"项目路径: {Path(project_dir).resolve()}")
    print()

    # ---- 静态分析 ----
    print("=" * 60)
    print("静态分析")
    print("=" * 60)

    checker = EventSchedulerChecker(project_dir) if lang == "python" \
        else NodeEventSchedulerChecker(project_dir)
    results, static_score = checker.check_all()

    STATIC_MAX_SCORE = 25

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
