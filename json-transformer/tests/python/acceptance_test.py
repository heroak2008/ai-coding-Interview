import subprocess
import sys
import json


def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def run():
    print("Running json-transformer acceptance tests\n")

    # 用例 1: select 命令
    rc, out, err = run_cmd([sys.executable, "json-transformer/python/main.py", "select", "json-transformer/sample-data/users.json", "--fields", "name,age"])
    assert rc == 0, f"select command failed: {err}"
    print("PASS: 用例 1 — select 命令成功")

    # 用例 2: filter 命令
    rc, out, err = run_cmd([sys.executable, "json-transformer/python/main.py", "filter", "json-transformer/sample-data/users.json", "--where", "status=active"])
    assert rc == 0, f"filter command failed: {err}"
    print("PASS: 用例 2 — filter 命令成功")

    # 用例 3: flatten 命令
    rc, out, err = run_cmd([sys.executable, "json-transformer/python/main.py", "flatten", "json-transformer/sample-data/nested.json"])
    assert rc == 0, f"flatten command failed: {err}"
    print("PASS: 用例 3 — flatten 命令成功")

    # 用例 4: merge 命令
    rc, out, err = run_cmd([sys.executable, "json-transformer/python/main.py", "merge", "json-transformer/sample-data/base.json", "json-transformer/sample-data/override.json"])
    assert rc == 0, f"merge command failed: {err}"
    print("PASS: 用例 4 — merge 命令成功")

    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）

    print("\n基础tests全部通过。")
    print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)