"""env-file-manager tests (Python)

在临时 .env 文件上运行 CLI 命令并验证输出内容（而非仅退出码）。
候选人需要将测试从 7 个扩展到 8+ 个。
"""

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

from fixtures import (
    BASE_ENV,
    PROD_ENV,
    MERGE_OVR_ENV,
    INVALID_ENV,
    EMPTY_ENV,
    TempEnv,
)


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """运行 env-file-manager CLI。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
    )


# ============================================================
# 用例 1: parse 输出键值对，跳过注释与空行
# ============================================================
def test_parse_entries():
    """用例 1: parse 输出键值对，注释与空行不进入结果"""
    with TempEnv() as ctx:
        path = ctx.write(".env", BASE_ENV)
        result = run_cli(["parse", str(path)])
        assert result.returncode == 0, (
            f"parse 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "APP_NAME" in result.stdout, "输出应包含 APP_NAME"
        assert "MyApp" in result.stdout, "输出应包含 APP_NAME 的值"
        assert "QUOTED" in result.stdout and "hello world" in result.stdout, (
            '引号值 KEY="hello world" 应解析出不含引号的值（请检查命令层是否直接输出存储层 EnvEntry.value）'
        )
        assert "#" not in result.stdout.replace("hello world", "").replace("single value", ""), (
            "注释行不应出现在 parse 输出中"
        )
        assert "SINGLE" in result.stdout and "single value" in result.stdout, "单引号值也应解析"
        print("PASS: 用例 1 — parse 输出键值对，注释与空行被跳过")


# ============================================================
# 用例 2: parse 空文件
# ============================================================
def test_parse_empty_file():
    """用例 2: parse 空文件返回 0 且不崩溃"""
    with TempEnv() as ctx:
        path = ctx.write(".env.empty", EMPTY_ENV)
        result = run_cli(["parse", str(path)])
        assert result.returncode == 0, (
            f"空文件 parse 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "TODO" not in result.stdout, "TODO 桩不应作为合法输出"
        print("PASS: 用例 2 — parse 空文件返回 0")


# ============================================================
# 用例 3: diff 三类差异（added/changed/removed）
# ============================================================
def test_diff_types():
    """用例 3: diff 输出 added/changed/removed 三类差异"""
    with TempEnv() as ctx:
        file1 = ctx.write(".env.base", "APP_NAME=MyApp\nDB_HOST=localhost\nDB_PORT=5432\n")
        file2 = ctx.write(".env.prod", PROD_ENV)
        result = run_cli(["diff", str(file1), str(file2)])
        assert result.returncode == 0, (
            f"diff 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "REDIS_URL" in result.stdout, "新增键 REDIS_URL 应出现在差异中"
        assert "added" in result.stdout.lower(), "新增差异应标记为 added"
        assert "DB_HOST" in result.stdout, "值变化的 DB_HOST 应出现在差异中"
        assert "changed" in result.stdout.lower(), "值变化差异应标记为 changed"
        assert "localhost" in result.stdout and "db.prod.example.com" in result.stdout, (
            "changed 差异应同时展示旧值与新值"
        )
        assert "APP_NAME" in result.stdout, "被删除的 APP_NAME 应出现在差异中"
        assert "removed" in result.stdout.lower(), "删除差异应标记为 removed"
        print("PASS: 用例 3 — diff 输出 added/changed/removed 三类差异")


# ============================================================
# 用例 4: diff 无差异时不输出差异条目
# ============================================================
def test_diff_identical_files():
    """用例 4: diff 两个相同文件时无差异条目"""
    with TempEnv() as ctx:
        file1 = ctx.write(".env.a", "A=1\nB=2\n")
        file2 = ctx.write(".env.b", "A=1\nB=2\n")
        result = run_cli(["diff", str(file1), str(file2)])
        assert result.returncode == 0, (
            f"diff 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        assert "TODO" not in result.stdout, "TODO 桩不应作为合法输出"
        lowered = result.stdout.lower()
        assert "added" not in lowered and "removed" not in lowered and "changed" not in lowered, (
            "两个内容相同的文件 diff 时不应输出任何差异条目"
        )
        print("PASS: 用例 4 — diff 相同文件无差异条目")


# ============================================================
# 用例 5: merge 默认 overwrite 策略
# ============================================================
def test_merge_overwrite():
    """用例 5: merge 默认策略下 file2 覆盖同名键"""
    with TempEnv() as ctx:
        file1 = ctx.write(".env.base", "APP_NAME=MyApp\nDB_HOST=localhost\nKEEP=from-base\n")
        file2 = ctx.write(".env.prod", MERGE_OVR_ENV)
        result = run_cli(["merge", str(file1), str(file2)])
        assert result.returncode == 0, (
            f"merge 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        db_pos = result.stdout.find("DB_HOST")
        assert db_pos != -1, "输出应包含 DB_HOST"
        after_db = result.stdout[db_pos:]
        assert "localhost" not in after_db.split("\n")[0], (
            "默认 overwrite 策略下 DB_HOST 行不应再保留 file1 的 localhost"
        )
        assert "prod-host" in result.stdout, "覆盖值 prod-host 应出现在输出中"
        assert "KEEP" in result.stdout and "from-base" in result.stdout, "file1 独有键应保留"
        assert "ONLY_IN_OVERRIDE" in result.stdout, "file2 新增键应并入结果"
        print("PASS: 用例 5 — merge 默认 overwrite：file2 覆盖同名键")


# ============================================================
# 用例 6: merge --strategy skip 保留 file1
# ============================================================
def test_merge_skip_strategy():
    """用例 6: merge --strategy skip 时冲突键保留 file1 的值"""
    with TempEnv() as ctx:
        file1 = ctx.write(".env.base", "DB_HOST=localhost\nKEEP=from-base\n")
        file2 = ctx.write(".env.prod", MERGE_OVR_ENV)
        result = run_cli(["merge", str(file1), str(file2), "--strategy", "skip"])
        assert result.returncode == 0, (
            f"merge --strategy skip 应返回 0，实际 {result.returncode}（stderr: {result.stderr.strip()}）"
        )
        # 合并结果行形如 "KEY = value"；冲突清单行可能另含 file2 的值，仅校验合并结果
        key_value_lines = [
            line for line in result.stdout.split("\n")
            if "=" in line and not line.strip().startswith("#")
        ]
        db_lines = [l for l in key_value_lines if l.split("=")[0].strip() == "DB_HOST"]
        assert db_lines, "输出应包含合并结果中的 DB_HOST 行"
        assert any("localhost" in l for l in db_lines), (
            "skip 策略应保留 file1 的 DB_HOST=localhost（请检查命令层是否把 --strategy 透传给存储层 merge）"
        )
        assert not any("prod-host" in l for l in db_lines), (
            "skip 策略下合并结果的 DB_HOST 行不应是 file2 的 prod-host"
        )
        assert any("ONLY_IN_OVERRIDE" in l for l in key_value_lines), "file2 新增键仍应并入结果"
        print("PASS: 用例 6 — merge --strategy skip 保留 file1 冲突值")


# ============================================================
# 用例 7: validate 检出格式错误，合法文件通过
# ============================================================
def test_validate():
    """用例 7: validate 检出无等号/空键名/重复键，合法文件无错误"""
    with TempEnv() as ctx:
        bad = ctx.write(".env.bad", INVALID_ENV)
        result = run_cli(["validate", str(bad)])
        assert result.returncode != 0, "含格式错误的文件 validate 应返回非零退出码"
        assert "3" in result.stdout or "no '='" in result.stdout.lower() or "no =" in result.stdout.lower(), (
            "应输出错误数（3 处）或错误描述"
        )
        assert "DUP_KEY" in result.stdout, "重复键 DUP_KEY 应被检出"
        assert "GOOD_KEY" not in result.stdout.split("\n")[0], "合法键不应被报为错误"

        good = ctx.write(".env.good", "A=1\nB=2\n")
        ok = run_cli(["validate", str(good)])
        assert ok.returncode == 0, (
            f"合法文件 validate 应返回 0，实际 {ok.returncode}（stderr: {ok.stderr.strip()}）"
        )
        print("PASS: 用例 7 — validate 检出无等号/空键名/重复键")


# ============================================================
# 用例 8: 文件不存在返回非零退出码
# ============================================================
def test_missing_file_error():
    """用例 8: 输入文件不存在返回非零退出码"""
    with TempEnv() as ctx:
        result = run_cli(["parse", str(ctx.missing_path())])
        assert result.returncode != 0, "文件不存在应返回非零退出码"
        assert "TODO" not in result.stdout, "TODO 桩不应作为合法输出"
        print("PASS: 用例 8 — 输入文件不存在返回非零退出码")


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    """运行所有tests。"""
    print("Running acceptance tests for env-file-manager (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("parse entries", test_parse_entries),
        ("parse empty file", test_parse_empty_file),
        ("diff types", test_diff_types),
        ("diff identical files", test_diff_identical_files),
        ("merge overwrite", test_merge_overwrite),
        ("merge skip strategy", test_merge_skip_strategy),
        ("validate", test_validate),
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
