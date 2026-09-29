"""Event Scheduler 自动化评审脚本"""

import importlib.util
import re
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
        has_import = "from storage.store import" in self.routes_code
        has_calls = bool(re.search(r'store\.\w+\(', self.routes_code))
        if has_import and has_calls:
            return True, "已导入 store 并调用其方法"
        return False, "未正确使用 store"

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
        cases = re.findall(r'^def test_\w+', self.test_code, re.MULTILINE)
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


if __name__ == "__main__":
    project_dir = sys.argv[1] if len(sys.argv) > 1 else "../python"
    checker = EventSchedulerChecker(project_dir)
    results, score = checker.check_all()
    print_static_results(results)
    print_summary(score)