"""进程资源监控数据模型"""

from dataclasses import dataclass


@dataclass
class ProcessMetrics:
    """单个进程的资源指标快照"""
    pid: int
    name: str
    state: str              # R/S/D/Z/T
    memory_mb: float        # RSS 物理内存（MB）
    fd_count: int           # 文件描述符数
    thread_count: int       # 线程数
    uptime_seconds: int     # 进程运行时长（秒）
    # 进阶项（F6+）
    cpu_jiffies: int = 0            # 累计 CPU jiffies（utime+stime）
    cpu_percent: float | None = None  # CPU 使用率（需双采样，进阶）


@dataclass
class Alert:
    """单条阈值告警"""
    pid: int
    metric: str             # memory / fd / thread
    value: float
    threshold: float
    severity: str           # warning / critical
