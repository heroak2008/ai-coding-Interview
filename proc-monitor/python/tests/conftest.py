"""测试辅助工具

提供 FakeProcStore（固定指标的假采集层）和 pytest fixture，
让所有命令的测试可复现，无需依赖真实进程。

使用方式（pytest 单元测试）：
    from storage.procstore import set_test_store, FakeProcStore
    set_test_store(FakeProcStore())   # 进程内注入
    # 或在测试中用 fixture：def test_xxx(fake_store): ...
"""

import sys
from pathlib import Path

# 将项目 python 目录加入 path 以便导入 storage 模块
_PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(_PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJECT_DIR))

from storage.procstore import FakeProcStore, set_test_store  # noqa: E402

__all__ = ["FakeProcStore", "set_test_store", "fake_store", "SAMPLE_PIDS"]


# 4 个样例进程 pid（与 FakeProcStore.METRICS 对应）
SAMPLE_PIDS = ["1001", "1002", "1003", "1004"]


def fake_store():
    """pytest fixture：注入 FakeProcStore 并返回它。"""
    store = FakeProcStore()
    set_test_store(store)
    return store
