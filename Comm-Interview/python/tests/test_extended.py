"""扩展测试 - 使用 unittest 框架（Python标准库）"""

import unittest
import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.protocol import Message, MessageType
from src.client import Client
from src.server import Server
from src.heartbeat import client_send_heartbeat, server_check_timeout
from src.fragment import message_fragment, message_reassemble


class TestHeartbeat(unittest.TestCase):
    """扩展题1: 心跳机制 测试"""

    def test_heartbeat_basic(self):
        """基本心跳"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        ret = client_send_heartbeat(client)
        self.assertTrue(ret)

        ch = server.accept()
        msg = server.recv(ch)
        self.assertEqual(msg.type, MessageType.HEARTBEAT)
        self.assertEqual(msg.length, 0)

    def test_heartbeat_multiple(self):
        """多次心跳"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        for _ in range(5):
            ret = client_send_heartbeat(client)
            self.assertTrue(ret)

        ch = server.accept()
        for _ in range(5):
            msg = server.recv(ch)
            self.assertIsNotNone(msg)
            self.assertEqual(msg.type, MessageType.HEARTBEAT)

    def test_heartbeat_timeout(self):
        """超时断开"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        # 模拟超时
        client.channel.last_activity = time.time() - 100

        disconnected = server_check_timeout(server, 10)
        self.assertEqual(disconnected, 1)
        self.assertFalse(client.channel.connected)

    def test_heartbeat_no_timeout(self):
        """未超时保持连接"""
        server = Server()
        server.init()

        client = Client()
        client.connect(server)

        disconnected = server_check_timeout(server, 10)
        self.assertEqual(disconnected, 0)
        self.assertTrue(client.channel.connected)

    def test_heartbeat_mixed(self):
        """混合超时"""
        server = Server()
        server.init()

        c1 = Client()
        c2 = Client()
        c3 = Client()
        c1.connect(server)
        c2.connect(server)
        c3.connect(server)

        # c1 和 c3 超时
        c1.channel.last_activity = time.time() - 100
        c2.channel.last_activity = time.time()
        c3.channel.last_activity = time.time() - 100

        disconnected = server_check_timeout(server, 10)
        self.assertEqual(disconnected, 2)
        self.assertFalse(c1.channel.connected)
        self.assertTrue(c2.channel.connected)
        self.assertFalse(c3.channel.connected)


class TestFragment(unittest.TestCase):
    """扩展题2: 消息分片 测试"""

    def test_fragment_basic(self):
        """基本分片"""
        msg = Message(type=MessageType.REQUEST, id=1, payload=b'ABCDEFGH')
        fragments = message_fragment(msg, 3)

        self.assertEqual(len(fragments), 3)
        self.assertEqual(fragments[0].type, MessageType.FRAGMENT)
        self.assertEqual(fragments[0].id, 1)
        self.assertEqual(fragments[0].payload, b'ABC')
        self.assertEqual(fragments[1].payload, b'DEF')
        self.assertEqual(fragments[2].payload, b'GH')

    def test_fragment_exact_division(self):
        """整除分片"""
        msg = Message(type=MessageType.REQUEST, id=1, payload=b'ABCDEFGHI')
        fragments = message_fragment(msg, 3)

        self.assertEqual(len(fragments), 3)
        for frag in fragments:
            self.assertEqual(len(frag.payload), 3)

    def test_fragment_single(self):
        """单片（无需分片）"""
        msg = Message(type=MessageType.REQUEST, id=1, payload=b'abc')
        fragments = message_fragment(msg, 10)

        self.assertEqual(len(fragments), 1)
        self.assertEqual(fragments[0].payload, b'abc')

    def test_fragment_empty(self):
        """空消息分片"""
        msg = Message(type=MessageType.REQUEST, id=1, payload=b'')
        fragments = message_fragment(msg, 3)

        self.assertEqual(len(fragments), 1)
        self.assertEqual(fragments[0].length, 0)

    def test_fragment_preserves_id(self):
        """分片保留原始ID"""
        msg = Message(type=MessageType.REQUEST, id=42, payload=b'ABCDEFGH')
        fragments = message_fragment(msg, 3)

        for frag in fragments:
            self.assertEqual(frag.id, 42)

    def test_reassemble_basic(self):
        """基本重组"""
        fragments = [
            Message(type=MessageType.FRAGMENT, id=1, payload=b'ABC'),
            Message(type=MessageType.FRAGMENT, id=1, payload=b'DEF'),
            Message(type=MessageType.FRAGMENT, id=1, payload=b'GH'),
        ]

        result = message_reassemble(fragments)
        self.assertIsNotNone(result)
        self.assertEqual(result.id, 1)
        self.assertEqual(result.type, MessageType.REQUEST)
        self.assertEqual(result.payload, b'ABCDEFGH')

    def test_fragment_reassemble_roundtrip(self):
        """分片→重组往返测试"""
        orig = Message(type=MessageType.REQUEST, id=42, payload=b'0123456789ABCDEFGHIJ')
        fragments = message_fragment(orig, 6)
        result = message_reassemble(fragments)

        self.assertIsNotNone(result)
        self.assertEqual(result.id, orig.id)
        self.assertEqual(result.payload, orig.payload)

    def test_reassemble_single(self):
        """单片重组"""
        fragments = [
            Message(type=MessageType.FRAGMENT, id=5, payload=b'test'),
        ]

        result = message_reassemble(fragments)
        self.assertEqual(result.id, 5)
        self.assertEqual(result.payload, b'test')

    def test_reassemble_empty(self):
        """空分片重组"""
        fragments = [
            Message(type=MessageType.FRAGMENT, id=1, payload=b''),
        ]

        result = message_reassemble(fragments)
        self.assertEqual(result.payload, b'')


if __name__ == '__main__':
    unittest.main(verbosity=2)