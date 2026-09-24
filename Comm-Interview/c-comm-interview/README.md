# C 客户端-服务端通信工具 - AI Coding 面试题

> 面试时间：30分钟  
> 语言：C语言（仅使用C标准库，不依赖特殊库函数）  
> 工具：候选人可使用AI编程助手进行多轮对话

---

## 项目简介

本项目实现一个基于内存缓冲区的客户端-服务端通信工具。使用环形缓冲区模拟TCP连接的双向数据流，支持消息序列化、通道通信、心跳检测和消息分片等功能。

## 目录结构

```
c-comm-interview/
├── README.md            # 本文件
├── 基础.md              # 4道基础题说明
├── 扩展.md              # 2道扩展题说明
├── 面试官文件/           # 评分标准所在目录（不随候选包分发）
├── Makefile             # 编译配置
├── include/
│   └── comm.h           # 所有数据结构和API声明
├── src/
│   ├── protocol.c       # 基础题1: 消息序列化/反序列化 [TODO]
│   ├── channel.c        # 基础题2: 通道读写 [TODO]
│   ├── client.c         # 基础题3: 客户端 [TODO]
│   ├── server.c         # 基础题4: 服务端 [TODO]
│   ├── heartbeat.c      # 扩展题1: 心跳机制 [TODO]
│   └── fragment.c       # 扩展题2: 消息分片 [TODO]
└── tests/
    ├── test_basic.c     # 基础测试（17项）
    └── test_extended.c  # 扩展测试（13项）
```

## 题目概览

### 基础题（100分，4题×25分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/protocol.c | message_serialize/deserialize | 消息序列化与反序列化 |
| 2 | src/channel.c | channel_write/read | 环形缓冲区通道读写 |
| 3 | src/client.c | client_connect/send/recv | 客户端通信 |
| 4 | src/server.c | server_accept/recv/send | 服务端通信 |

### 扩展题（100分，2题×50分）

| 题号 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 1 | src/heartbeat.c | client_send_heartbeat/server_check_timeout | 心跳检测与超时断开 |
| 2 | src/fragment.c | message_fragment/reassemble | 消息分片与重组 |

## 架构说明

### 通信模型

```
┌──────────┐    Channel     ┌──────────┐
│  Client  │ ◄───────────► │  Server  │
│          │   c2s / s2c   │          │
└──────────┘                └──────────┘

Channel 包含两个环形缓冲区:
  c2s: 客户端写入 → 服务端读取
  s2c: 服务端写入 → 客户端读取
```

### 消息格式

```
偏移    字段      大小
[0-3]   type      4字节 (MessageType)
[4-7]   id        4字节 (int)
[8-11]  length    4字节 (int)
[12...] payload   length字节
```

### 消息类型

| 类型 | 值 | 说明 |
|------|-----|------|
| MSG_REQUEST | 1 | 请求消息 |
| MSG_RESPONSE | 2 | 响应消息 |
| MSG_HEARTBEAT | 3 | 心跳消息 |
| MSG_FRAGMENT | 4 | 分片消息 |

## 编译与测试

```bash
# 编译所有
make all

# 编译并运行基础测试
make test_basic
./test_basic

# 编译并运行扩展测试
make test_extended
./test_extended

# 运行全部测试
make test

# 清理
make clean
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

1. 仅使用C标准库（`stdio.h`, `stdlib.h`, `string.h`, `time.h`），不依赖第三方库
2. 注意内存管理：所有缓冲区为预分配的静态数组，无需动态分配
3. 环形缓冲区：写入和读取位置通过取模运算实现回绕
4. 题目逐层递进，建议按顺序完成
5. 扩展题依赖基础题的实现