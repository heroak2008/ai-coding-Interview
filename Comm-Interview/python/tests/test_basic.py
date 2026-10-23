"""基础测试 - 使用 unittest 框架（Python标准库）"""

import unittest
import sys
import os
import struct

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.protocol import (
    Message, MessageType, message_serialize, message_deserialize,
    HEADER_FORMAT, HEADER_SIZE
)
from src.channel import Channel, Direction, CHANNEL_BUF_SIZE
from src.client import Client
from src.server import Server


class TestProtocol(unittest.TestCase):
    """基础题1: 消息序列化/反序列化 测试"""

    def test_serialize_basic(self):
        """基本序列化"""
        msg = Message(type=MessageType.REQUEST, id=42, payload=b'hello')
        data = message_serialize(msg)

        self.assertEqual(len(data), 17)  # 12 + 5
        mtype, mid, mlen = struct.unpack(HEADER_FORMAT, data[:HEADER_SIZE])
        self.assertEqual(mtype, MessageType.REQUEST.value)
        self.assertEqual(mid, 42)
        self.assertEqual(mlen, 5)
        self.assertEqual(data[HEADER_SIZE:], b'hello')

    def test_serialize_empty_payload(self):
        """空负载序列化"""
        msg = Message(type=MessageType.HEARTBEAT, id=1, payload=b'')
        data = message_serialize(msg)

        self.assertEqual(len(data), 12)

    def test_serialize_response(self):
        """响应消息序列化"""
        msg = Message(type=MessageType.RESPONSE, id=99, payload=b'world')
        data = message_serialize(msg)

        mtype, mid, mlen = struct.unpack(HEADER_FORMAT, data[:HEADER_SIZE])
        self.assertEqual(mtype, MessageType.RESPONSE.value)
        self.assertEqual(mid, 99)
        self.assertEqual(data[HEADER_SIZE:], b'world')

    def test_deserialize_basic(self):
        """基本反序列化"""
        data = struct.pack(HEADER_FORMAT, MessageType.RESPONSE.value, 99, 5) + b'world'
        msg = message_deserialize(data)

        self.assertEqual(msg.type, MessageType.RESPONSE)
        self.assertEqual(msg.id, 99)
        self.assertEqual(msg.length, 5)
        self.assertEqual(msg.payload, b'world')

    def test_serialize_deserialize_roundtrip(self):
        """序列化→反序列化往返测试"""
        orig = Message(type=MessageType.REQUEST, id=123, payload=b'0123456789')
        data = message_serialize(orig)
        restored = message_deserialize(data)

        self.assertEqual(restored.type, orig.type)
        self.assertEqual(restored.id, orig.id)
        self.assertEqual(restored.length, orig.length)
        self.assertEqual(restored.payload, orig.payload)

    def test_deserialize_empty_payload(self):
        """空负载反序列化"""
        data = struct.pack(HEADER_FORMAT, MessageType.HEARTBEAT.value, 1, 0)
        msg = message_deserialize(data)

        self.assertEqual(msg.type, MessageType.HEARTBEAT)
        self.assertEqual(msg.length, 0)
        self.assertEqual(msg.payload, b'')

    def test_deserialize_invalid_data(self):
        """无效数据反序列化"""
        with self.assertRaises(ValueError):
            message_deserialize(b'short')

        with self.assertRaises(ValueError):
            data = struct.pack(HEADER_FORMAT, 1, 1, 100) + b'too short'
            message_deserialize(data)


    def test_binary_payload_roundtrip(self):
        original = Message(type=MessageType.REQUEST, id=8, payload=b'a\x00b\xff')
        restored = message_deserialize(message_serialize(original))
        self.assertEqual(restored.payload, original.payload)

    def test_negative_payload_length(self):
        with self.assertRaises(ValueError):
            message_deserialize(struct.pack(HEADER_FORMAT, 1, 1, -1))


class TestChannel(unittest.TestCase):
    """基础题2: 通道读写 测试"""

    def test_channel_init(self):
        """初始化通道"""
        ch = Channel()
        self.assertEqual(ch.available(Direction.C2S), 0)
        self.assertEqual(ch.available(Direction.S2C), 0)
        self.assertFalse(ch.connected)

    def test_channel_write_read(self):
        """基本读写"""
        ch = Channel()
        ch.connected = True

        written = ch.write(Direction.C2S, b'hello')
        self.assertEqual(written, 5)
        self.assertEqual(ch.available(Direction.C2S), 5)

        data = ch.read(Direction.C2S, 5)
        self.assertEqual(data, b'hello')
        self.assertEqual(ch.available(Direction.C2S), 0)

    def test_channel_directions(self):
        """双向独立"""
        ch = Channel()
        ch.connected = True

        ch.write(Direction.C2S, b'abc')
        ch.write(Direction.S2C, b'xyz')

        self.assertEqual(ch.available(Direction.C2S), 3)
        self.assertEqual(ch.available(Direction.S2C), 3)

        self.assertEqual(ch.read(Direction.C2S, 3), b'abc')
        self.assertEqual(ch.read(Direction.S2C, 3), b'xyz')

    def test_channel_partial_read(self):
        """部分读取"""
        ch = Channel()
        ch.connected = True

        ch.write(Direction.C2S, b'hello world')
        data = ch.read(Direction.C2S, 5)
        self.assertEqual(data, b'hello')
        self.assertEqual(ch.available(Direction.C2S), 6)

        data = ch.read(Direction.C2S, 6)
        self.assertEqual(data, b' world')

    def test_channel_read_empty(self):
        """空通道读取"""
        ch = Channel()
        ch.connected = True

        data = ch.read(Direction.C2S, 5)
        self.assertEqual(data, b'')

    def test_channel_write_overflow(self):
        """缓冲区溢出"""
        ch = Channel()
        ch.connected = True

        big = b'x' * CHANNEL_BUF_SIZE
        written = ch.write(Direction.C2S, big)
        self.assertEqual(written, CHANNEL_BUF_SIZE)

        with self.assertRaises(ValueError):
            ch.write(Direction.C2S, b'overflow')


class TestClient(unittest.TestCase):
    """基础题3: 客户端 测试"""

    def test_client_connect(self):
        """连接服务端"""
        server = Server()
        server.init()

        client = Client()
        ret = client.connect(server)

        self.assertTrue(ret)
        self.assertTrue(client.connected)
        self.assertIsNotNone(client.channel)
        self.assertEqual(len(server.channels), 1)

    def test_client_send_recv(self):
        """发送和接收"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        # 客户端发送请求
        req = Message(type=MessageType.REQUEST, id=1, payload=b'hello')
        ret = client.send(req)
        self.assertTrue(ret)

        # 服务端接收
        ch = server.accept()
        self.assertIsNotNone(ch)
        recv = server.recv(ch)
        self.assertIsNotNone(recv)
        self.assertEqual(recv.type, MessageType.REQUEST)
        self.assertEqual(recv.id, 1)
        self.assertEqual(recv.payload, b'hello')

        # 服务端发送响应
        resp = Message(type=MessageType.RESPONSE, id=1, payload=b'world')
        server.send(ch, resp)

        # 客户端接收响应
        client_resp = client.recv()
        self.assertIsNotNone(client_resp)
        self.assertEqual(client_resp.type, MessageType.RESPONSE)
        self.assertEqual(client_resp.payload, b'world')

    def test_client_disconnect(self):
        """断开连接"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)
        client.disconnect()

        self.assertFalse(client.connected)

    def test_multiple_clients(self):
        """多客户端"""
        server = Server()
        server.init()

        c1 = Client()
        c2 = Client()
        r1 = c1.connect(server)
        r2 = c2.connect(server)

        self.assertTrue(r1)
        self.assertTrue(r2)
        self.assertEqual(len(server.channels), 2)
        self.assertIsNot(c1.channel, c2.channel)


class TestServer(unittest.TestCase):
    """基础题4: 服务端 测试"""

    def test_server_init(self):
        """初始化服务端"""
        server = Server()
        server.init()

        self.assertTrue(server.running)
        self.assertEqual(len(server.channels), 0)

    def test_server_accept(self):
        """接受连接"""
        server = Server()
        server.init()

        # 无连接时accept返回None
        ch = server.accept()
        self.assertIsNone(ch)

        # 客户端连接并发送数据
        client = Client()
        client.connect(server)

        msg = Message(type=MessageType.REQUEST, id=1, payload=b'')
        client.send(msg)

        ch = server.accept()
        self.assertIsNotNone(ch)

    def test_server_echo(self):
        """回显服务"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        # 发送消息
        req = Message(type=MessageType.REQUEST, id=1, payload=b'ping')
        client.send(req)

        # 服务端接收并回显
        ch = server.accept()
        recv = server.recv(ch)

        resp = Message(type=MessageType.RESPONSE, id=recv.id, payload=recv.payload)
        server.send(ch, resp)

        # 客户端接收回显
        result = client.recv()
        self.assertEqual(result.type, MessageType.RESPONSE)
        self.assertEqual(result.payload, b'ping')

    def test_server_multiple_channels(self):
        """多通道处理"""
        server = Server()
        server.init()

        c1 = Client()
        c2 = Client()
        c1.connect(server)
        c2.connect(server)

        c1.send(Message(type=MessageType.REQUEST, id=1, payload=b'from1'))
        c2.send(Message(type=MessageType.REQUEST, id=2, payload=b'from2'))

        ch1 = server.accept()
        msg1 = server.recv(ch1)
        self.assertEqual(msg1.payload, b'from1')

        ch2 = server.accept()
        msg2 = server.recv(ch2)
        self.assertEqual(msg2.payload, b'from2')


if __name__ == '__main__':
    unittest.main(verbosity=2)
