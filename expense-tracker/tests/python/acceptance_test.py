import subprocess
import sys
import json


def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def run():
    print("Running expense-tracker acceptance tests\n")

    # 用例 1: 基线 analyze 命令
    rc, out, err = run_cmd([sys.executable, "expense-tracker/python/main.py", "analyze", "--input", "expense-tracker/sample-data/expenses.csv"])
    assert rc == 0, f"analyze command failed: {err}"
    result = json.loads(out)
    assert result["summary"]["count"] > 0, "Should have expenses"
    assert result["summary"]["total"] > 0, "Total should be positive"
    print("PASS: 用例 1 — 基线 analyze 命令成功")

    # 用例 2: 验证输出包含 summary 和 expenses
    assert "summary" in result
    assert "expenses" in result
    assert "total" in result["summary"]
    assert "count" in result["summary"]
    print("PASS: 用例 2 — 输出结构正确")

    # TODO: 候选人请在此扩展更多测试用例（L1/L2/L3 每级至少新增 3 个，目标 >= 9 个）
    # 建议命名前缀：test_l1_xxx、test_l2_xxx、test_l3_xxx，便于自动评分脚本统计每级分布

    print("\n基础tests全部通过。")
    print("注意：以上仅为基础用例，请继续补充扩展测试。")


if __name__ == "__main__":
    try:
        run()
    except AssertionError as e:
        print(f"\ntests失败。\n{e}")
        sys.exit(1)