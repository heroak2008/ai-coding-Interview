#include "comm.h"

/* ============================================================
 * 基础题3: 客户端
 * ============================================================
 *
 * 客户端通过 Channel 与服务端通信。
 *
 * 通信流程:
 *   1. client_connect: 在Server中分配一个Channel，建立连接
 *   2. client_send: 将Message序列化后写入Channel的c2s缓冲区
 *   3. client_recv: 从Channel的s2c缓冲区读取数据并反序列化为Message
 *   4. client_disconnect: 断开连接
 *
 * 实现提示:
 *   - connect: 在server->channels中分配一个新Channel，channel_init初始化
 *   - send: 调用message_serialize序列化，再channel_write(DIR_C2S)写入
 *   - recv: 先channel_read读12字节header，再读payload，组装Message
 *   - 更新 last_activity 时间戳
 */

int client_connect(Client *client, Server *server) {
    /* TODO: 实现此函数 */
    (void)client; (void)server;
    return -1;
}

int client_send(Client *client, const Message *msg) {
    /* TODO: 实现此函数 */
    (void)client; (void)msg;
    return -1;
}

int client_recv(Client *client, Message *msg) {
    /* TODO: 实现此函数 */
    (void)client; (void)msg;
    return -1;
}

void client_disconnect(Client *client) {
    /* TODO: 实现此函数 */
    (void)client;
}