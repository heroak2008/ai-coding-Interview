"""基础题4: 服务端

服务端管理多个Channel连接，接收并处理客户端请求。
"""

import time
from .protocol import Message, MessageType, message_serialize, message_deserialize, HEADER_SIZE
from .channel import Channel, Direction


MAX_CHANNELS = 10


class Server:
    """服务端

    属性:
        channels: 连接的Channel列表
        running: 服务端运行状态
    """

    def __init__(self):
        self.channels = []
        self.running = False

    def init(self):
        """初始化服务端"""
        # TODO: 实现此方法
        pass

    def accept(self):
        """接受连接

        查找有数据待读的Channel（模拟accept）。

        Returns:
            Channel对象，无连接返回None
        """
        # TODO: 实现此方法
        pass

    def recv(self, channel):
        """接收消息

        从Channel的c2s缓冲区读取并反序列化Message。

        Args:
            channel: Channel对象

        Returns:
            Message对象，失败返回None
        """
        # TODO: 实现此方法
        pass

    def send(self, channel, msg):
        """发送消息

        将Message序列化后写入Channel的s2c缓冲区。

        Args:
            channel: Channel对象
            msg: Message对象

        Returns:
            bool: 发送是否成功
        """
        # TODO: 实现此方法
        pass