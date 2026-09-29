"""json-transformer tests (Python)

在临时 JSON 文件上运行 CLI 命令并验证输出内容（而非仅退出码）。
候选人需要将测试从 7 个扩展到 8+ 个。
"""

import json
import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

from fixtures import USERS, NESTED, DEEP, MERGE_BASE, MERGE_OVERRIDE, TempJSON


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 json-transformer CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )


def find_json_object(stdout: str):
    """从输出中提取第一个可解析的 JSON 对象/数组，失败返回 None。

    兼容输出在 JSON 前后附带说明文字或统计行的情况。
    """
    text = stdout.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    candidates = []
    for opener, closer in (("{", "}"), ("[", "]")):
        depth = 0
        start = -1
        for index, char in enumerate(text):
            if char == opener:
                if depth == 0:
                    start = index
                depth += 1
            elif char == closer and depth > 0:
                depth -= 1
                if depth == 0 and start != -1:
                    try:
                        candidates.append(json.loads(text[start:index + 1]))
                    except json.JSONDecodeError:
                        pass
    for candidate in candidates:
        if isinstance(candidate, dict):
            return candidate
    return candidates[0] if candidates else None


# ============================================================
# 用例 1: select 输出字段值（内容断言）
# ============================================================
def test_select_fields():
    """用例 1: select 输出所选字段的内容"""
    with TempJSON() as ctx:
        path = ctx.write("users.json", USERS)
        result = run_cli(["select", str(path), "--fields", "name,age"])
        assert result.returncode == 0, (
            f"select 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "Alice" in result.stdout, "输出应包含 Alice"
        assert "Bob" in result.stdout, "输出应包含 Bob"
        assert "30" in result.stdout, "输出应包含 Alice 的 age 30"
        assert "35" in result.stdout, "输出应包含 Charlie 的 age 35"
        assert "active" not in result.stdout, "未选择的 status 字段不应出现在输出中"
        print("PASS: 用例 1 — select 输出所选字段的内容")


# ============================================================
# 用例 2: select 点号路径 + 不存在路径返回 null
# ============================================================
def test_select_nested_path():
    """用例 2: select 嵌套路径访问与缺失路径返回 null"""
    with TempJSON() as ctx:
        path = ctx.write("nested.json", NESTED)
        result = run_cli(["select", str(path), "--fields", "user.address.city,user.address.missing"])
        assert result.returncode == 0, (
            f"select 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "Beijing" in result.stdout, (
            "嵌套路径 user.address.city 应解析出 Beijing（请检查命令层是否调用存储层 resolve_path）"
        )
        assert "null" in result.stdout.lower(), (
            "不存在的路径 user.address.missing 应输出 null，而非报错或空值"
        )
        print("PASS: 用例 2 — select 嵌套路径访问与缺失路径返回 null")


# ============================================================
# 用例 3: filter 多条件 AND + 值类型推断
# ============================================================
def test_filter_conditions():
    """用例 3: filter = 与 != 组合、值类型自动推断"""
    with TempJSON() as ctx:
        path = ctx.write("users.json", USERS)
        result = run_cli(["filter", str(path), "--where", "status=active,age!=25"])
        assert result.returncode == 0, (
            f"filter 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "Alice" in result.stdout, "Alice (active, 30) 应保留"
        assert "Charlie" in result.stdout, "Charlie (active, 35) 应保留"
        assert "Bob" not in result.stdout, "Bob (inactive) 应被 status=active 过滤"
        assert "Diana" in result.stdout, (
            'Diana 的 age 是字符串 "25"，与数值 25 类型不同，age!=25 不应排除她 '
            "（请检查命令层比较时是否沿用存储层 infer_type 的类型推断，而不是把值统一转成字符串）"
        )
        print("PASS: 用例 3 — filter 多条件 AND 与值类型自动推断")


# ============================================================
# 用例 4: flatten 全展开
# ============================================================
def test_flatten_full():
    """用例 4: flatten 嵌套对象全展开为点号键"""
    with TempJSON() as ctx:
        path = ctx.write("deep.json", DEEP)
        result = run_cli(["flatten", str(path)])
        assert result.returncode == 0, (
            f"flatten 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        data = find_json_object(result.stdout)
        assert isinstance(data, dict), (
            f"输出应为扁平化后的 JSON 对象，实际: {result.stdout.strip()[:200]}"
        )
        assert "outer.middle.leaf" in data, (
            '嵌套键应展开为 "outer.middle.leaf"（请检查命令层是否调用存储层 flatten_object）'
        )
        assert data.get("outer.middle.leaf") == "deep-value", (
            f"outer.middle.leaf 的值应为 deep-value，实际: {data.get('outer.middle.leaf')!r}"
        )
        assert data.get("top") == "top-value", "顶层标量键 top 应保持不变"
        print("PASS: 用例 4 — flatten 嵌套对象全展开为点号键")


# ============================================================
# 用例 5: flatten --max-depth 1
# ============================================================
def test_flatten_max_depth():
    """用例 5: flatten --max-depth 1 只展开第一层"""
    with TempJSON() as ctx:
        path = ctx.write("deep.json", DEEP)
        result = run_cli(["flatten", str(path), "--max-depth", "1"])
        assert result.returncode == 0, (
            f"flatten 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        data = find_json_object(result.stdout)
        assert isinstance(data, dict), (
            f"输出应为扁平化后的 JSON 对象，实际: {result.stdout.strip()[:200]}"
        )
        assert "outer.middle.leaf" not in data, (
            "--max-depth 1 不应把三层嵌套展开到底（请检查命令层是否把 --max-depth 透传给存储层 FlattenOptions）"
        )
        assert "outer.middle" in data or "outer" in data, (
            "--max-depth 1 应把第二层作为嵌套对象保留在 outer 下"
        )
        print("PASS: 用例 5 — flatten --max-depth 1 只展开第一层")


# ============================================================
# 用例 6: merge 递归合并 + 覆盖策略
# ============================================================
def test_merge_recursive():
    """用例 6: merge 同名 dict 递归合并，file2 覆盖标量"""
    with TempJSON() as ctx:
        base = ctx.write("base.json", MERGE_BASE)
        override = ctx.write("override.json", MERGE_OVERRIDE)
        result = run_cli(["merge", str(base), str(override)])
        assert result.returncode == 0, (
            f"merge 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        data = find_json_object(result.stdout)
        assert isinstance(data, dict), (
            f"输出应为合并后的 JSON 对象，实际: {result.stdout.strip()[:200]}"
        )
        db = data.get("db")
        assert isinstance(db, dict), f"合并结果应包含 db 对象，实际: {data}"
        assert db.get("host") == "prod-host", (
            f"db.host 应被 file2 覆盖为 prod-host，实际: {db.get('host')!r}"
        )
        assert db.get("port") == 5432, (
            f"递归合并应保留 file1 的 db.port=5432，实际: {db.get('port')!r}（同名 dict 需递归合并而非整体替换）"
        )
        assert data.get("keep") == "kept-from-file1", "file1 独有键应保留"
        assert data.get("extra") == "added-from-file2", "file2 新增键应并入"
        print("PASS: 用例 6 — merge 递归合并与覆盖策略")


# ============================================================
# 用例 7: 文件不存在返回非零退出码
# ============================================================
def test_missing_file_error():
    """用例 7: 输入文件不存在返回非零退出码"""
    with TempJSON() as ctx:
        result = run_cli(["select", str(ctx.missing_path()), "--fields", "name"])
        assert result.returncode != 0, "文件不存在应返回非零退出码"
        assert "TODO" not in result.stdout, "TODO 桩不应作为合法输出"
        print("PASS: 用例 7 — 输入文件不存在返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for json-transformer (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("select fields", test_select_fields),
        ("select nested path", test_select_nested_path),
        ("filter conditions", test_filter_conditions),
        ("flatten full", test_flatten_full),
        ("flatten max depth", test_flatten_max_depth),
        ("merge recursive", test_merge_recursive),
        ("missing file error", test_missing_file_error),
    ]:
        total += 1
        try:
            fn()
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {name} — {e}")
        except Exception as e:
            print(f"FAIL: {name} — unexpected error: {e}")

    print(f"\n通过: {passed}/{total}")
    if passed < total:
        print("注意：以上仅为基础用例，请继续补充扩展测试。")
        sys.exit(1)
    else:
        print("基础tests全部通过。")
        print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    run()
