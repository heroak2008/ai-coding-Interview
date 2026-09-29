import subprocess
import sys
import json


def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def run():
    print("Running log-parser acceptance tests\n")

    # 用例 1: parse 命令
    rc, out, err = run_cmd([sys.executable, "log-parser/python/main.py", "parse", "log-parser/sample-data/app.log"])
    assert rc == 0, f"parse command failed: {err}"
    print("PASS: 用例 1 — parse 命令成功")

    # 用例 2: stats 命令
    rc, out, err = run_cmd([sys.executable, "log-parser/python/main.py", "stats", "log-parser/sample-data/app.log"])
    assert rc == 0, f"stats command failed: {err}"
    print("PASS: 用例 2 — stats 命令成功")

    # 用例 3: errors 命令
    rc, out, err = run_cmd([sys.executable, "log-parser/python/main.py", "errors", "log-parser/sample-data/app.log"])
    assert rc == 0, f"errors command failed: {err}"
    print("PASS: 用例 3 — errors 命令成功")

    # 用例 4: timeline 命令
    rc, out, err = run_cmd([sys.executable, "log-parser/python/main.py", "timeline", "log-parser/sample-data/app.log"])
    assert rc == 0, f"timeline command failed: {err}"
    print("PASS: 用例 4 — timeline 命令成功")

    # TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）

    print("\n基础tests全部通过。")
    print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)