"""基础题3: 客户端

客户端通过 Channel 与服务端通信。
"""

import time
from .protocol import Message, MessageType, message_serialize, message_deserialize, HEADER_SIZE
from .channel import Channel, Direction


class Client:
    """客户端

    属性:
        channel: 与服务端的通信通道
        connected: 连接状态
        next_msg_id: 下一个消息ID
    """

    def __init__(self):
        self.channel = None
        self.connected = False
        self.next_msg_id = 1

    def connect(self, server):
        """连接到服务端

        在server中分配一个新Channel，建立连接。

        Args:
            server: Server对象

        Returns:
            bool: 连接是否成功
        """
        # TODO: 实现此方法
        pass

    def send(self, msg):
        """发送消息

        将Message序列化后写入Channel的c2s缓冲区。

        Args:
            msg: Message对象

        Returns:
            bool: 发送是否成功
        """
        # TODO: 实现此方法
        pass

    def recv(self):
        """接收消息

        从Channel的s2c缓冲区读取数据并反序列化为Message。

        Returns:
            Message对象，失败返回None
        """
        # TODO: 实现此方法
        pass

    def disconnect(self):
        """断开连接"""
        # TODO: 实现此方法
        pass