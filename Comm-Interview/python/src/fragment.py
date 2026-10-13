"""扩展题2: 消息分片

将大消息拆分为多个小分片发送，接收端重新组装。
"""

from .protocol import Message, MessageType


def message_fragment(msg, frag_size):
    """将消息分片

    将大消息的payload按 frag_size 拆分为多个分片。
    每个分片的 type = MSG_FRAGMENT，id = 原始消息的 id。

    Args:
        msg: 原始Message对象
        frag_size: 每片负载大小

    Returns:
        list[Message]: 分片列表

    示例:
        msg.payload = b"ABCDEFGH" (8字节), frag_size = 3
        分片0: payload = b"ABC" (3字节)
        分片1: payload = b"DEF" (3字节)
        分片2: payload = b"GH"  (2字节)
    """
    # TODO: 实现此函数
    pass


def message_reassemble(fragments):
    """重新组装分片消息

    将分片列表按顺序拼接payload，恢复原始消息。

    Args:
        fragments: Message分片列表

    Returns:
        Message: 重组后的完整消息，失败返回None

    规则:
        - result.id = fragments[0].id
        - result.type = MessageType.REQUEST
        - result.payload = 所有分片payload顺序拼接
    """
    # TODO: 实现此函数
    pass