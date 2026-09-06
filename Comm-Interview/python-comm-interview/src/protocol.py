"""基础题1: 消息序列化/反序列化

定义通信协议的数据结构和序列化/反序列化函数。
使用 struct 模块进行二进制编解码（Python标准库）。
"""

import struct
from enum import Enum
from dataclasses import dataclass, field


class MessageType(Enum):
    REQUEST = 1
    RESPONSE = 2
    HEARTBEAT = 3
    FRAGMENT = 4


@dataclass
class Message:
    type: MessageType
    id: int
    payload: bytes = b''

    @property
    def length(self):
        return len(self.payload)


HEADER_FORMAT = 'iii'   # 3个int: type, id, length
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 12字节


def message_serialize(msg):
    """将Message序列化为字节流

    序列化格式（二进制，共 12 + length 字节）:
        [0-3]   type      4字节 (int)
        [4-7]   id        4字节 (int)
        [8-11]  length    4字节 (int)
        [12...] payload   length字节

    Args:
        msg: Message对象

    Returns:
        bytes: 序列化后的字节流
    """
    # TODO: 实现此函数
    pass


def message_deserialize(data):
    """将字节流反序列化为Message

    Args:
        data: 字节流（bytes或bytearray）

    Returns:
        Message对象

    Raises:
        ValueError: 数据长度不足或payload长度不匹配时
    """
    # TODO: 实现此函数
    pass