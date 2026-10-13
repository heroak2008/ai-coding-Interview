"""基础题2: 通道读写

使用内存缓冲区模拟TCP连接的双向数据流。
每个Channel包含两个独立的缓冲区：c2s 和 s2c。
"""

from enum import Enum
from collections import deque


class Direction(Enum):
    C2S = 0   # 客户端 -> 服务端
    S2C = 1   # 服务端 -> 客户端


CHANNEL_BUF_SIZE = 1024


class Channel:
    """通信通道，模拟TCP连接的双向数据流

    使用 deque 作为环形缓冲区，支持双向独立读写。

    属性:
        c2s_buf: 客户端 -> 服务端 缓冲区
        s2c_buf: 服务端 -> 客户端 缓冲区
        connected: 连接状态
        last_activity: 最后活动时间戳
    """

    def __init__(self):
        self.c2s_buf = deque()
        self.s2c_buf = deque()
        self.connected = False
        self.last_activity = 0.0

    def write(self, direction, data):
        """向通道写入数据

        Args:
            direction: Direction.C2S 或 Direction.S2C
            data: 要写入的字节数据（bytes）

        Returns:
            int: 写入的字节数

        Raises:
            ValueError: 缓冲区满或未连接
        """
        # TODO: 实现此方法
        pass

    def read(self, direction, size):
        """从通道读取数据

        Args:
            direction: Direction.C2S 或 Direction.S2C
            size: 要读取的字节数

        Returns:
            bytes: 读取到的字节数据，长度可能小于size
        """
        # TODO: 实现此方法
        pass

    def available(self, direction):
        """获取指定方向缓冲区中可读数据量

        Args:
            direction: Direction.C2S 或 Direction.S2C

        Returns:
            int: 可读字节数
        """
        # TODO: 实现此方法
        pass