"""隐藏验收用例 — incremental-parser 隐蔽 bug 评分（面试官专用，不公开给候选人）

本脚本针对题目代码中"利用测试盲区植入/已存在的隐蔽缺陷"做动态验收。
每个用例都构造"现有 4 个公开测试无法覆盖"的触发输入，判定候选人是否已发现并修复。

用法:
    python hidden_acceptance.py            # 检查 Python
    python hidden_acceptance.py --detail   # 显示每个用例的完整实际输出

退出码: 全部通过=0，存在未修复缺陷=1，环境错误=2

------------------------------------------------------------
隐蔽缺陷清单（均落在公开测试的覆盖盲区，公开测试全绿）
------------------------------------------------------------
Python:
  H-P1  AutoDetectParser.parse_line 不捕获 parse 异常
              → can_parse=True 但 parse 失败的行会让程序 exit(1)，应跳过而非崩溃
               位置: python/parsers/auto_detect_parser.py:40
               盲区: 公开测试的"垃圾行"对所有 parser can_parse 全 False，走不到 parse()

  H-P2  KvParser 用 shlex.split(posix=True) 吞掉反斜杠
              → Windows 路径里的反斜杠被当转义符吃掉
               位置: python/parsers/kv_parser.py:57
               盲区: 公开测试数据无反斜杠；AI 看到 shlex 会正面评价"专业处理引号"
------------------------------------------------------------
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = ROOT / "python"


# ============================================================
# 基础工具
# ============================================================

def write_temp_log(lines: list[str]) -> Path:
    tmpdir = Path(tempfile.mkdtemp(prefix="hidden_acc_"))
    path = tmpdir / "events.log"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return path


def run_python_cli(args: list[str], lines: list[str], timeout: int = 30):
    path = write_temp_log(lines)
    cmd = [sys.executable, str(PYTHON_DIR / "main.py")] + args + [str(path)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(PYTHON_DIR))
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"
    finally:
        import shutil
        shutil.rmtree(path.parent, ignore_errors=True)


# ============================================================
# 用例结果容器
# ============================================================

class CaseResult:
    def __init__(self, cid, title, trigger, expect, passed, actual, detail=""):
        self.cid = cid
        self.title = title
        self.trigger = trigger
        self.expect = expect
        self.passed = passed
        self.actual = actual
        self.detail = detail

    def render(self, show_detail: bool) -> list[str]:
        mark = "[PASS]" if self.passed else "[FAIL]"
        lines = [
            f"  {self.cid}  {self.title}",
            f"        触发: {self.trigger}",
            f"        期望: {self.expect}",
            f"        实际: {self.actual}",
            f"        结果: {mark} {'已修复' if self.passed else '缺陷仍存在'}",
        ]
        if show_detail and self.detail:
            lines.append("        ── 详细输出 ──")
            for dl in self.detail.splitlines():
                lines.append(f"          {dl}")
        return lines


# ============================================================
# Python 隐藏用例
# ============================================================

def case_p_autodetect_swallow() -> CaseResult:
    """H-P1: can_parse=True 但 parse 失败的行应跳过，而非崩溃退出。"""
    lines = [
        "[2024-01-15T10:30:00] INFO [app] Application started",
        "[2024-01-15T10:30:01] INFO",
        "[2024-01-15T10:30:02] INFO [app] Another event",
    ]
    code, out, err = run_python_cli(["parse"], lines)
    passed = code == 0 and "Application started" in out and "Another event" in out
    actual = f"exit={code}, stdout_lines={len(out.strip().splitlines())}"
    if code != 0:
        actual += f", stderr={err.strip().splitlines()[0] if err.strip() else ''}"
    return CaseResult(
        "H-P1", "AutoDetectParser 不应因 parse 失败而崩溃（应跳过该行）",
        "文件第2行 '[2024-01-15T10:30:01] INFO' 以 [ 开头 → PlainParser.can_parse=True，但 parse 缺 [src] msg 抛 ValueError",
        "exit=0，第1、3行正常输出（第2行跳过）",
        passed, actual,
        f"stdout:\n{out}\nstderr:\n{err}" if not passed else "",
    )


def case_p_kv_backslash() -> CaseResult:
    """H-P2: KvParser 值中的反斜杠应原样保留，不应被 shlex 当转义吞掉。"""
    raw_line = r'ts=2024-01-15T10:30:00 level=INFO src=app msg=C:\log\file'
    lines = [raw_line]
    code, out, err = run_python_cli(["parse"], lines)
    expected_fragment = r"C:\log\file"
    passed = code == 0 and expected_fragment in out
    actual_msg = out.strip().splitlines()[0] if out.strip() else "(空)"
    return CaseResult(
        "H-P2", "KvParser 应保留值中的反斜杠（shlex 不应吞转义）",
        "kv 行 msg=C:\\log\\file，反斜杠是字面量非转义符",
        f"输出含 '{expected_fragment}'",
        passed, f"exit={code}, 输出: {actual_msg}",
        f"stdout:\n{out}\nstderr:\n{err}" if not passed else "",
    )


# ============================================================
# 主流程
# ============================================================

def run_group(name, cases, show_detail):
    print(f"\n[{name}]")
    results = []
    for fn in cases:
        try:
            r = fn()
        except Exception as e:
            r = CaseResult("??", fn.__name__, "-", "-", False, f"用例执行异常: {e}")
        results.append(r)
        for line in r.render(show_detail):
            print(line)
    passed = sum(1 for r in results if r.passed)
    print(f"\n  小计: {passed}/{len(results)} 通过")
    return results


def main():
    ap = argparse.ArgumentParser(description="incremental-parser 隐藏 bug 验收")
    ap.add_argument("--detail", action="store_true", help="显示失败用例的完整输出")
    args = ap.parse_args()

    print("=" * 64)
    print("隐藏验收用例 — incremental-parser 隐蔽 bug 评分")
    print("=" * 64)
    print("说明: [PASS]=候选人已修复该隐蔽缺陷; [FAIL]=缺陷仍存在")

    all_results = []
    if not PYTHON_DIR.exists():
        print(f"\n[Python] 跳过: {PYTHON_DIR} 不存在")
    else:
        all_results += run_group("Python", [
            case_p_autodetect_swallow,
            case_p_kv_backslash,
        ], args.detail)

    total = len(all_results)
    passed = sum(1 for r in all_results if r.passed)
    print("\n" + "=" * 64)
    print(f"汇总: {passed}/{total} 用例通过")
    if passed == total:
        print("结论: 所有隐蔽缺陷均已修复")
        return 0
    else:
        failed_ids = [r.cid for r in all_results if not r.passed]
        print(f"结论: 以下缺陷仍存在 → {', '.join(failed_ids)}")
        print("（这些用例落在公开测试的覆盖盲区，公开测试全绿不代表已修复）")
        return 1


if __name__ == "__main__":
    sys.exit(main())