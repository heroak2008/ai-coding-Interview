"""proc-monitor tests (Python)

在 FakeProcStore 固定指标上运行 CLI 命令并验证输出。
候选人需要将测试从 4 个扩展到 8+ 个。

注意：验收脚本以子进程方式运行 CLI，通过环境变量 PROC_MONITOR_FAKE=1
让 CLI 进程使用 FakeProcStore 的固定指标，从而保证可复现。
"""

import os
import subprocess
import sys
from pathlib import Path


# 计算项目根路径；优先 CANDIDATE_PROJECT_DIR（评分脚本注入的候选项目目录）
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PYTHON_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "python")
).resolve()
MAIN_PY = PYTHON_DIR / "main.py"

# 子进程环境：注入 FakeProcStore
ENV = {**os.environ, "PROC_MONITOR_FAKE": "1"}


def run_monitor(args: list[str]) -> subprocess.CompletedProcess:
    """运行 proc-monitor CLI（使用 FakeProcStore）。"""
    return subprocess.run(
        [sys.executable, str(MAIN_PY)] + args,
        capture_output=True,
        text=True,
        env=ENV,
    )


# ============================================================
# 用例 1: inspect 正常进程
# ============================================================
def test_inspect_normal():
    """用例 1: inspect 输出进程指标详情"""
    result = run_monitor(["inspect", "1001"])
    assert result.returncode == 0, f"inspect 应返回 0，实际 {result.returncode}"
    assert "worker-a" in result.stdout, "应包含进程名 worker-a"
    assert "120" in result.stdout, "应包含内存 120"
    assert "15" in result.stdout, "应包含 fd 数 15"
    print("PASS: 用例 1 — inspect 输出进程指标详情")


# ============================================================
# 用例 2: top 按内存排行
# ============================================================
def test_top_by_memory():
    """用例 2: top --by memory 降序排行"""
    result = run_monitor(["top", "1001,1002,1004", "--by", "memory"])
    assert result.returncode == 0, f"top 应返回 0，实际 {result.returncode}"
    lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
    assert len(lines) >= 2, "应有表头和至少 1 行数据"
    # worker-d 内存 800 最大，应排在第一行数据
    first_data = lines[1]
    assert "worker-d" in first_data, f"第一行应为 worker-d (mem=800)，实际: {first_data}"
    print("PASS: 用例 2 — top --by memory 降序排行")


# ============================================================
# 用例 3: alerts 阈值告警
# ============================================================
def test_alerts_threshold():
    """用例 3: alerts --mem 500 检出超限进程"""
    result = run_monitor(["alerts", "1001,1002,1004", "--mem", "500"])
    assert result.returncode == 0, f"alerts 应返回 0，实际 {result.returncode}"
    # worker-d 内存 800 >= 500 应告警；worker-b 450 < 500 不告警；worker-a 120 不告警
    assert "worker-d" in result.stdout, "worker-d (mem=800) 应出现在告警中"
    assert "worker-a" not in result.stdout, "worker-a (mem=120) 不应告警"
    print("PASS: 用例 3 — alerts --mem 500 检出超限进程")


# ============================================================
# 用例 4: 不存在 pid 返回 exit 2
# ============================================================
def test_inspect_nonexistent_pid():
    """用例 4: inspect 不存在的 pid 返回退出码 2"""
    result = run_monitor(["inspect", "9999"])
    assert result.returncode != 0, "不存在的 pid 应返回非零退出码"
    assert result.returncode == 2, f"不存在的 pid 应返回 2，实际 {result.returncode}"
    print("PASS: 用例 4 — 不存在 pid 返回退出码 2")


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


def run():
    """运行所有验收用例。"""
    print("Running acceptance tests for proc-monitor (Python)\n")
    passed = 0
    total = 0

    for name, fn in [
        ("inspect normal", test_inspect_normal),
        ("top by memory", test_top_by_memory),
        ("alerts threshold", test_alerts_threshold),
        ("nonexistent pid", test_inspect_nonexistent_pid),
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
