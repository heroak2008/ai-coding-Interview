# Python 客户端-服务端通信工具 - AI Coding 试题

> 环境要求: Python 3.10+，仅标准库（推荐双击 setup.cmd 自动校验环境）

> 做题时间：30分钟  
> 语言：Python（仅使用标准库，不依赖第三方库）  
> 工具：候选人可使用AI编程助手进行多轮对话

---

## 项目简介

本项目实现一个基于内存缓冲区的客户端-服务端通信工具。使用 `collections.deque` 模拟TCP连接的双向数据流，支持消息序列化、通道通信、心跳检测和消息分片等功能。

## 目录结构

```
python-comm-interview/
├── README.md            # 本文件
├── 基础.md              # 4道基础题说明
├── 扩展.md              # 2道扩展题说明
├── 面试官文件/           # 评分标准所在目录（不随候选包分发）
├── src/
│   ├── __init__.py      # 包初始化
│   ├── protocol.py      # 基础题1: 消息序列化/反序列化 [TODO]
│   ├── channel.py       # 基础题2: 通道读写 [TODO]
│   ├── client.py        # 基础题3: 客户端 [TODO]
│   ├── server.py        # 基础题4: 服务端 [TODO]
│   ├── heartbeat.py     # 扩展题1: 心跳机制 [TODO]
│   └── fragment.py      # 扩展题2: 消息分片 [TODO]
└── tests/
    ├── __init__.py      # 包初始化
    ├── test_basic.py    # 基础测试（21项）
    └── test_extended.py # 扩展测试（14项）
```

## 题目概览

### 基础题（100分，4题×25分）

| 题号 | 文件 | 函数/类 | 说明 |
|------|------|---------|------|
| 1 | src/protocol.py | message_serialize/deserialize | 消息序列化与反序列化 |
| 2 | src/channel.py | Channel.write/read/available | 双向通道读写 |
| 3 | src/client.py | Client.connect/send/recv | 客户端通信 |
| 4 | src/server.py | Server.accept/recv/send | 服务端通信 |

### 扩展题（100分，2题×50分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/heartbeat.py | client_send_heartbeat/server_check_timeout | 心跳检测与超时断开 |
| 2 | src/fragment.py | message_fragment/reassemble | 消息分片与重组 |

## 架构说明

### 通信模型

```
┌──────────┐    Channel     ┌──────────┐
│  Client  │ ◄───────────► │  Server  │
│          │   c2s / s2c   │          │
└──────────┘                └──────────┘

Channel 包含两个独立缓冲区:
  c2s_buf: 客户端写入 → 服务端读取 (deque)
  s2c_buf: 服务端写入 → 客户端读取 (deque)
```

### 消息格式

```
偏移    字段      大小
[0-3]   type      4字节 (MessageType, struct.pack 'i')
[4-7]   id        4字节 (int, struct.pack 'i')
[8-11]  length    4字节 (int, struct.pack 'i')
[12...] payload   length字节 (bytes)
```

### 消息类型

| 类型 | 值 | 说明 |
|------|-----|------|
| MSG_REQUEST | 1 | 请求消息 |
| MSG_RESPONSE | 2 | 响应消息 |
| MSG_HEARTBEAT | 3 | 心跳消息 |
| MSG_FRAGMENT | 4 | 分片消息 |

## 运行测试

```bash
# 运行基础测试
python -m unittest tests.test_basic -v

# 运行扩展测试
python -m unittest tests.test_extended -v

# 运行全部测试
python -m unittest discover -s tests -v
```

## 评分标准

评分标准由面试官持有，不在候选材料中。

| 等级 | 分数范围 | 说明 |
|------|----------|------|
| A | 180-200 | 全部或几乎全部通过 |
| B | 150-179 | 基础全通过，扩展大部分通过 |
| C | 120-149 | 基础大部分通过 |
| D | <120 | 基础未全部通过 |

## 注意事项

1. 仅使用Python标准库（`struct`, `enum`, `dataclasses`, `collections`, `time`, `unittest`），不依赖第三方库
2. 使用 `struct` 模块进行二进制序列化（`struct.pack/unpack`）
3. 使用 `collections.deque` 作为通道缓冲区
4. 使用 `dataclass` 和 `Enum` 简化数据结构定义
5. 题目逐层递进，建议按顺序完成
6. 扩展题依赖基础题的实现