"""
共享评分框架 — 供各考题的 auto_score.py 引用。

提供:
    read_file()                — 读取文件内容
    BaseChecker                — 绑定公共检查方法
    print_static_results()     — 打印静态分析逐项结果
    print_summary()            — 打印建议评分汇总
"""

import re
from pathlib import Path


def read_file(path):
    """读取 UTF-8 文件，不存在返回 None。"""
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


class BaseChecker:
    """语言无关的检查基类 — 提供所有考题共用的检查方法。"""

    def __init__(self, project_dir):
        self.dir = Path(project_dir).resolve()
        # 子类负责设置这些属性
        self.test_path = None
        self.test_code = None

    def _check_test_pattern(self, patterns):
        """在测试代码中搜索指定模式，返回命中的模式名列表。"""
        if not self.test_code:
            return []
        found = []
        for name, pat in patterns.items():
            # re.DOTALL：测试代码中“操作”和“断言”通常跨行（如先 delete 再 get），
            # 不用 DOTALL 会造成大量漏报
            if re.search(pat, self.test_code, re.DOTALL):
                found.append(name)
        return found

    def _check_no_hardcoded_port(self, code=None):
        """检查代码中是否存在硬编码端口号（如 port=3000）。"""
        code = code or ""
        pattern = r"(?:port|PORT)\s*[=:]\s*\d{4,5}"
        hardcoded = re.findall(pattern, code)
        if hardcoded:
            return (False, f"发现硬编码端口: {hardcoded}")
        return (True, "未发现硬编码端口")


def print_static_results(results, static_score, static_max):
    """逐项打印静态分析结果，含图标和得分。"""
    for label, r in results.items():
        if isinstance(r, dict):
            icon = "✓" if r["pass"] else "✗"
            print(f"  {icon} {label}: {r['message']} (+{r['score']})")
    print(f"\n静态得分: {static_score}/{static_max}")


def print_summary(static_score, dynamic_score,
                  static_max, dynamic_max=5, auto_max=42, *,
                  static_label="静态分析"):
    """打印建议评分汇总。"""
    total_score = static_score + dynamic_score
    total_max = static_max + dynamic_max

    print()
    print("=" * 60)
    print("建议评分汇总")
    print("=" * 60)
    print(f"  {static_label}: {static_score}/{static_max}")
    print(f"  动态验收: {dynamic_score}/{dynamic_max}")
    print(f"  自动评分: {total_score}/{total_max}")
    print()
    print(f"  自动评分建议: {total_score}/{auto_max} 分")
    print(f"  （此分数对应总评分中约 {auto_max} 分的可自动化部分）")
    print()
    print(f"  剩余 {100 - auto_max} 分需面试官人工评定")
    print(f"  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解")
    print()
