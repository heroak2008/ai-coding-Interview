import subprocess
import sys


def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def run():
    print("Running env-file-manager acceptance tests\n")

    # 用例 1: parse 命令
    rc, out, err = run_cmd([sys.executable, "env-file-manager/python/main.py", "parse", "env-file-manager/sample-data/.env.base"])
    assert rc == 0, f"parse command failed: {err}"
    print("PASS: 用例 1 — parse 命令成功")

    # 用例 2: diff 命令
    rc, out, err = run_cmd([sys.executable, "env-file-manager/python/main.py", "diff", "env-file-manager/sample-data/.env.base", "env-file-manager/sample-data/.env.prod"])
    assert rc == 0, f"diff command failed: {err}"
    print("PASS: 用例 2 — diff 命令成功")

    # 用例 3: merge 命令
    rc, out, err = run_cmd([sys.executable, "env-file-manager/python/main.py", "merge", "env-file-manager/sample-data/.env.base", "env-file-manager/sample-data/.env.prod"])
    assert rc == 0, f"merge command failed: {err}"
    print("PASS: 用例 3 — merge 命令成功")

    # 用例 4: validate 命令
    rc, out, err = run_cmd([sys.executable, "env-file-manager/python/main.py", "validate", "env-file-manager/sample-data/.env.base"])
    assert rc == 0, f"validate command failed: {err}"
    print("PASS: 用例 4 — validate 命令成功")

    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）

    print("\n基础tests全部通过。")
    print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)