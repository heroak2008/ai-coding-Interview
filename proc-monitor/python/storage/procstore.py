"""进程指标采集层

封装 /proc/[pid]/ 文件读取，提供结构化指标访问。已完整实现，无需修改。

生产实现读真实 /proc；测试可通过两条路径注入固定指标：
  1. 进程内注入（pytest 单元测试）：调用 set_test_store(FakeProcStore())
  2. 子进程环境变量（acceptance 验收）：设置 PROC_MONITOR_FAKE=1

不论哪条路径，命令层统一用 ``from storage.procstore import store``
拿到一个稳定访问器，调用 ``store.get_metrics(pid)`` 即可。
"""

import os
from pathlib import Path
from typing import Optional

from models.metrics import ProcessMetrics


class ProcStore:
    """进程指标采集层（生产实现，读真实 /proc）。"""

    def get_metrics(self, pid: int) -> Optional[ProcessMetrics]:
        """采集单个进程指标。pid 不存在或不可读返回 None。"""
        try:
            return self._read_proc(pid)
        except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError):
            return None

    def get_many(self, pids: list[int]) -> list[ProcessMetrics]:
        """批量采集，跳过不存在/不可读的 pid。"""
        result = []
        for pid in pids:
            m = self.get_metrics(pid)
            if m is not None:
                result.append(m)
        return result

    def _read_proc(self, pid: int) -> Optional[ProcessMetrics]:
        proc_dir = Path("/proc") / str(pid)
        if not proc_dir.is_dir():
            return None

        # /proc/[pid]/stat: pid (comm) state ... utime stime ... starttime
        stat_fields = self._read_stat(proc_dir / "stat")
        if stat_fields is None:
            return None

        # /proc/[pid]/status: Threads / VmRSS
        threads, vm_rss_kb = self._read_status(proc_dir / "status")
        if threads is None:
            return None

        # /proc/[pid]/fd: 文件描述符数
        fd_count = self._count_fds(proc_dir / "fd")

        # 运行时长
        uptime_seconds = self._compute_uptime(proc_dir, stat_fields)

        return ProcessMetrics(
            pid=pid,
            name=stat_fields["comm"],
            state=stat_fields["state"],
            memory_mb=round(vm_rss_kb / 1024.0, 2) if vm_rss_kb else 0.0,
            fd_count=fd_count,
            thread_count=threads,
            uptime_seconds=uptime_seconds,
            cpu_jiffies=stat_fields["utime"] + stat_fields["stime"],
        )

    def _read_stat(self, stat_path: Path) -> Optional[dict]:
        if not stat_path.is_file():
            return None
        raw = stat_path.read_text()
        # comm 可能含空格/括号，用括号匹配提取
        lparen = raw.find("(")
        rparen = raw.rfind(")")
        if lparen < 0 or rparen < 0:
            return None
        comm = raw[lparen + 1:rparen]
        rest = raw[rparen + 1:].split()
        # rest[0] = state, 之后字段索引从 1 起
        # 参考 man proc：utime=14, stime=15, starttime=22（rest 基）
        fields_after_comm = rest
        state = fields_after_comm[0]
        utime = int(fields_after_comm[11])
        stime = int(fields_after_comm[12])
        starttime = int(fields_after_comm[19])
        return {"comm": comm, "state": state, "utime": utime, "stime": stime, "starttime": starttime}

    def _read_status(self, status_path: Path):
        if not status_path.is_file():
            return None, None
        threads = None
        vm_rss_kb = 0
        for line in status_path.read_text().splitlines():
            if line.startswith("Threads:"):
                threads = int(line.split()[1])
            elif line.startswith("VmRSS:"):
                parts = line.split()
                vm_rss_kb = int(parts[1]) if len(parts) >= 2 else 0
        return threads, vm_rss_kb

    def _count_fds(self, fd_dir: Path) -> int:
        if not fd_dir.is_dir():
            return 0
        try:
            return len(list(fd_dir.iterdir()))
        except PermissionError:
            return 0

    def _compute_uptime(self, proc_dir: Path, stat_fields: dict) -> int:
        try:
            uptime_s = float(Path("/proc/uptime").read_text().split()[0])
            hz = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
            starttime_ticks = stat_fields["starttime"]
            return max(0, int(uptime_s - starttime_ticks / hz))
        except Exception:
            return 0


class FakeProcStore:
    """固定指标的假采集层，用于测试。

    4 个进程覆盖正常 / fd 超限 / 僵尸 / 内存超限 场景，
    让所有命令的测试可复现。
    """

    METRICS: dict[int, ProcessMetrics] = {
        1001: ProcessMetrics(1001, "worker-a", "R", 120.0, 15, 3, 3600),
        1002: ProcessMetrics(1002, "worker-b", "S", 450.0, 1200, 8, 7200),
        1003: ProcessMetrics(1003, "worker-c", "Z", 0.0, 0, 1, 0),
        1004: ProcessMetrics(1004, "worker-d", "R", 800.0, 30, 50, 1800),
    }

    def get_metrics(self, pid: int) -> Optional[ProcessMetrics]:
        return self.METRICS.get(pid)

    def get_many(self, pids: list[int]) -> list[ProcessMetrics]:
        return [self.METRICS[p] for p in pids if p in self.METRICS]


# ============================================================
# 稳定访问器：委托到当前解析的后端
# ============================================================
_test_store = None


def set_test_store(store):
    """注入测试用采集层（用于 pytest 单元测试，进程内）。"""
    global _test_store
    _test_store = store


def _resolve_store():
    """解析当前应使用的后端：注入 > 环境变量 > 生产。"""
    if _test_store is not None:
        return _test_store
    if os.environ.get("PROC_MONITOR_FAKE") == "1":
        return FakeProcStore()
    return _REAL_STORE


_REAL_STORE = ProcStore()


class _StoreAccessor:
    """稳定访问器：``from storage.procstore import store`` 拿到的就是这个对象。
    对 ``store`` 的每次调用都委托到当前解析的后端，因此 set_test_store()
    和 PROC_MONITOR_FAKE 环境变量都能在运行时生效。"""

    def get_metrics(self, pid: int) -> Optional[ProcessMetrics]:
        return _resolve_store().get_metrics(pid)

    def get_many(self, pids: list[int]) -> list[ProcessMetrics]:
        return _resolve_store().get_many(pids)


store = _StoreAccessor()
