"""
共享评分框架 — 供各考题的 auto_score.py 引用。

提供:
    read_file()                — 读取文件内容
    BaseChecker                — 绑定公共检查方法
    print_static_results()     — 打印静态分析逐项结果
    print_summary()            — 打印建议评分汇总
"""

import contextlib
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


def _configure_utf8_output():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")


_configure_utf8_output()


def read_file(path):
    """读取 UTF-8 文件，不存在返回 None。"""
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def resolve_java_env():
    """解析 JAVA_HOME 和 Maven 路径，返回 (java_home, mvn_cmd, env)。

    Maven 查找优先级:
        1. MAVEN_HOME 环境变量下的 bin/mvn.cmd (Windows) 或 bin/mvn (Unix)
        2. 系统 PATH 中的 mvn
        3. 回退到 "mvn"（依赖 PATH）
    """
    java_home = os.environ.get("JAVA_HOME", "")
    mvn_home = os.environ.get("MAVEN_HOME", "")
    env = os.environ.copy()

    if java_home:
        env["JAVA_HOME"] = java_home
        env["PATH"] = env.get("PATH", "") + os.pathsep + os.path.join(java_home, "bin")

    if mvn_home:
        if os.name == "nt":
            candidate = os.path.join(mvn_home, "bin", "mvn.cmd")
        else:
            candidate = os.path.join(mvn_home, "bin", "mvn")
        if os.path.exists(candidate):
            mvn_cmd = candidate
        else:
            mvn_cmd = shutil.which("mvn") or "mvn"
        env["PATH"] = env.get("PATH", "") + os.pathsep + os.path.join(mvn_home, "bin")
    else:
        mvn_cmd = shutil.which("mvn") or "mvn"

    return java_home, mvn_cmd, env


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


def _find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


class _WindowsJob:
    """Own a Windows process tree and kill all members when closed."""

    KILL_ON_JOB_CLOSE = 0x00002000
    EXTENDED_LIMIT_INFORMATION = 9

    def __init__(self, process):
        import ctypes
        from ctypes import wintypes

        class IoCounters(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_ulonglong),
                ("WriteOperationCount", ctypes.c_ulonglong),
                ("OtherOperationCount", ctypes.c_ulonglong),
                ("ReadTransferCount", ctypes.c_ulonglong),
                ("WriteTransferCount", ctypes.c_ulonglong),
                ("OtherTransferCount", ctypes.c_ulonglong),
            ]

        class BasicLimitInformation(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class ExtendedLimitInformation(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BasicLimitInformation),
                ("IoInfo", IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE,
            ctypes.c_int,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        kernel32.SetInformationJobObject.restype = wintypes.BOOL
        kernel32.AssignProcessToJobObject.argtypes = [
            wintypes.HANDLE,
            wintypes.HANDLE,
        ]
        kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        self._kernel32 = kernel32
        self._handle = kernel32.CreateJobObjectW(None, None)
        if not self._handle:
            raise ctypes.WinError(ctypes.get_last_error())

        information = ExtendedLimitInformation()
        information.BasicLimitInformation.LimitFlags = self.KILL_ON_JOB_CLOSE
        if not kernel32.SetInformationJobObject(
            self._handle,
            self.EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(information),
            ctypes.sizeof(information),
        ):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())
        if not kernel32.AssignProcessToJobObject(
            self._handle,
            wintypes.HANDLE(process._handle),
        ):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self._handle:
            self._kernel32.CloseHandle(self._handle)
            self._handle = None


def _process_group_exists(process_id):
    try:
        os.killpg(process_id, 0)
        return True
    except ProcessLookupError:
        return False


def _stop_process(process, windows_job=None):
    if os.name == "nt":
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
        if windows_job:
            windows_job.close()
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        return

    if _process_group_exists(process.pid):
        os.killpg(process.pid, signal.SIGTERM)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and _process_group_exists(process.pid):
            time.sleep(0.1)
        if _process_group_exists(process.pid):
            os.killpg(process.pid, signal.SIGKILL)
    if process.poll() is None:
        process.wait(timeout=5)


def _read_server_output(log_file):
    log_file.flush()
    log_file.seek(0)
    return log_file.read()


@contextlib.contextmanager
def start_project_server(project_dir, language, port=None, timeout=15):
    """Start an API candidate on an isolated port and stop it afterwards."""
    project_path = Path(project_dir).resolve()
    selected_port = int(port) if port is not None else _find_free_port()
    environment = os.environ.copy()

    if language == "python":
        command = [
            sys.executable,
            "-m",
            "uvicorn",
            "main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(selected_port),
        ]
    elif language == "nodejs":
        command = ["node", "index.js"]
        environment["PORT"] = str(selected_port)
    else:
        raise ValueError(f"不支持的服务语言: {language}")

    log_file = tempfile.TemporaryFile(
        mode="w+",
        encoding="utf-8",
        errors="replace",
    )
    try:
        process = subprocess.Popen(
            command,
            cwd=str(project_path),
            env=environment,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=os.name != "nt",
        )
    except Exception:
        log_file.close()
        raise
    try:
        windows_job = _WindowsJob(process) if os.name == "nt" else None
    except Exception:
        process.kill()
        process.wait(timeout=5)
        log_file.close()
        raise
    base_url = f"http://127.0.0.1:{selected_port}"
    deadline = time.monotonic() + timeout

    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                output = _read_server_output(log_file)
                raise RuntimeError(
                    f"候选服务启动失败（退出码 {process.returncode}）\n{output}"
                )
            try:
                with urllib.request.urlopen(
                    f"{base_url}/health",
                    timeout=1,
                ) as response:
                    if response.status == 200:
                        yield base_url
                        return
            except (OSError, urllib.error.URLError):
                time.sleep(0.2)
        raise TimeoutError(f"候选服务在 {timeout} 秒内未通过健康检查")
    finally:
        _stop_process(process, windows_job)
        log_file.close()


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
    normalized_score = (
        round(total_score / total_max * auto_max, 1)
        if total_max > 0
        else 0.0
    )

    print()
    print("=" * 60)
    print("建议评分汇总")
    print("=" * 60)
    print(f"  {static_label}: {static_score}/{static_max}")
    print(f"  动态验收: {dynamic_score}/{dynamic_max}")
    print(f"  原始检查分: {total_score}/{total_max}")
    print()
    print(f"  自动评分建议: {normalized_score}/{auto_max} 分")
    print(f"  （此分数对应总评分中约 {auto_max} 分的可自动化部分）")
    print()
    print(f"  剩余 {100 - auto_max} 分需面试官人工评定")
    print(f"  人工维度: 需求拆解、AI 使用过程、调试过程、沟通表达、代码讲解")
    print()
    return normalized_score
