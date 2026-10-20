"""扩展题1: 心跳机制

客户端定期发送心跳消息维持连接，
服务端检查超时连接并断开。
"""

import time
from .protocol import Message, MessageType
from .channel import Direction


def client_send_heartbeat(client):
    """客户端发送心跳

    构造 MSG_HEARTBEAT 类型消息（无负载）并发送。

    Args:
        client: Client对象

    Returns:
        bool: 发送是否成功
    """
    # TODO: 实现此函数
    pass


def server_check_timeout(server, timeout_sec):
    """服务端检查超时连接

    遍历所有连接的Channel，检查 last_activity 时间戳。
    超过 timeout_sec 未活动的连接被断开（connected=False）。

    Args:
        server: Server对象
        timeout_sec: 超时秒数

    Returns:
        int: 被断开的连接数
    """
    # TODO: 实现此函数
    pass