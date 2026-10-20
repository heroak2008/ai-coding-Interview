#ifndef COMM_H
#define COMM_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* ============================================================
 * 常量定义
 * ============================================================ */

#define MAX_PAYLOAD 256        /* 消息负载最大长度 */
#define CHANNEL_BUF_SIZE 1024  /* 通道缓冲区大小 */
#define MAX_CHANNELS 10        /* 服务端最大连接数 */

/* ============================================================
 * 消息协议定义
 * ============================================================ */

/* 消息类型 */
typedef enum {
    MSG_REQUEST = 1,    /* 请求消息 */
    MSG_RESPONSE = 2,   /* 响应消息 */
    MSG_HEARTBEAT = 3,  /* 心跳消息 */
    MSG_FRAGMENT = 4    /* 分片消息 */
} MessageType;

/* 消息头（12字节） */
typedef struct {
    MessageType type;   /* 消息类型 */
    int id;             /* 消息ID */
    int length;         /* 负载数据长度 */
} MessageHeader;

/* 完整消息 */
typedef struct {
    MessageHeader header;
    char payload[MAX_PAYLOAD];
} Message;

/* 通信方向 */
typedef enum {
    DIR_C2S = 0,   /* 客户端 -> 服务端 */
    DIR_S2C = 1    /* 服务端 -> 客户端 */
} Direction;

/* ============================================================
 * 通信通道（模拟TCP连接）
 * ============================================================ */

typedef struct {
    /* 客户端 -> 服务端 缓冲区 */
    char c2s_buf[CHANNEL_BUF_SIZE];
    int c2s_write;      /* 写位置 */
    int c2s_read;       /* 读位置 */
    int c2s_len;        /* 当前数据长度 */

    /* 服务端 -> 客户端 缓冲区 */
    char s2c_buf[CHANNEL_BUF_SIZE];
    int s2c_write;
    int s2c_read;
    int s2c_len;

    int connected;       /* 连接状态 */
    time_t last_activity;/* 最后活动时间 */
} Channel;

/* ============================================================
 * 服务端
 * ============================================================ */

typedef struct {
    Channel channels[MAX_CHANNELS];
    int channel_count;
    int running;
} Server;

/* ============================================================
 * 客户端
 * ============================================================ */

typedef struct {
    Channel *channel;
    int connected;
    int next_msg_id;
} Client;

/* ============================================================
 * 基础题 API
 * ============================================================ */

/*
 * 基础题1: 消息序列化/反序列化
 *
 * 序列化格式（二进制）:
 *   [0-3]   type    (4字节, int)
 *   [4-7]   id      (4字节, int)
 *   [8-11]  length  (4字节, int)
 *   [12...] payload (length字节)
 *
 * 总长度 = 12 + length
 */

/* 将Message序列化为字节流，返回写入的字节数，失败返回-1 */
int message_serialize(const Message *msg, char *buf, int buf_size);

/* 将字节流反序列化为Message，返回读取的字节数，失败返回-1 */
int message_deserialize(Message *msg, const char *buf, int buf_size);

/*
 * 基础题2: 通道读写
 *
 * Channel 是一个环形缓冲区，模拟TCP连接的双向数据流。
 * 每个Channel有两个缓冲区：c2s（客户端->服务端）和 s2c（服务端->客户端）
 */

/* 初始化通道 */
void channel_init(Channel *ch);

/* 向通道写入数据
 * dir: DIR_C2S 或 DIR_S2C
 * 返回写入的字节数，缓冲区满返回-1
 */
int channel_write(Channel *ch, Direction dir, const char *data, int len);

/* 从通道读取数据
 * dir: DIR_C2S 或 DIR_S2C
 * 返回读取的字节数，无数据返回0
 */
int channel_read(Channel *ch, Direction dir, char *data, int len);

/*
 * 基础题3: 客户端
 */

/* 客户端连接到服务端，成功返回0，失败返回-1 */
int client_connect(Client *client, Server *server);

/* 客户端发送消息，成功返回0，失败返回-1 */
int client_send(Client *client, const Message *msg);

/* 客户端接收消息，成功返回0，失败返回-1 */
int client_recv(Client *client, Message *msg);

/* 客户端断开连接 */
void client_disconnect(Client *client);

/*
 * 基础题4: 服务端
 */

/* 初始化服务端 */
void server_init(Server *server);

/* 服务端接受连接，返回可用的Channel指针，无连接返回-1 */
int server_accept(Server *server, Channel **channel);

/* 服务端接收消息，成功返回0，失败返回-1 */
int server_recv(Server *server, Channel *channel, Message *msg);

/* 服务端发送消息，成功返回0，失败返回-1 */
int server_send(Server *server, Channel *channel, const Message *msg);

/* ============================================================
 * 扩展题 API
 * ============================================================ */

/*
 * 扩展题1: 心跳机制
 *
 * 客户端定期发送心跳消息维持连接
 * 服务端检查超时连接并断开
 */

/* 客户端发送心跳，成功返回0，失败返回-1 */
int client_send_heartbeat(Client *client);

/* 服务端检查超时连接
 * timeout_sec: 超时秒数
 * 返回被断开的连接数
 */
int server_check_timeout(Server *server, int timeout_sec);

/*
 * 扩展题2: 消息分片
 *
 * 将大消息拆分为多个小分片发送，接收端重新组装
 */

/* 将消息分片
 * msg: 原始消息
 * fragments: 输出的分片数组（调用者分配）
 * max_frag: 最大分片数
 * frag_size: 每片负载大小
 * 返回分片数量，失败返回-1
 */
int message_fragment(const Message *msg, Message *fragments,
                     int max_frag, int frag_size);

/* 重新组装分片消息
 * fragments: 分片数组
 * count: 分片数量
 * result: 输出的完整消息
 * 返回0成功，-1失败
 */
int message_reassemble(const Message *fragments, int count, Message *result);

#endif /* COMM_H */