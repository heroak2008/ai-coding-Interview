#include "comm.h"

/* ============================================================
 * 基础题4: 服务端
 * ============================================================
 *
 * 服务端管理多个Channel连接，接收并处理客户端请求。
 *
 * 通信流程:
 *   1. server_init: 初始化服务端结构
 *   2. server_accept: 查找有数据待读的Channel（模拟accept）
 *   3. server_recv: 从Channel的c2s缓冲区读取并反序列化Message
 *   4. server_send: 将Message序列化后写入Channel的s2c缓冲区
 *
 * 实现提示:
 *   - init: memset清零，设置running=1
 *   - accept: 遍历channels，找到connected且c2s_len > 0的Channel
 *   - recv: 与client_recv类似，但方向为DIR_C2S
 *   - send: 与client_send类似，但方向为DIR_S2C
 *   - 更新 last_activity 时间戳
 */

void server_init(Server *server) {
    /* TODO: 实现此函数 */
    (void)server;
}

int server_accept(Server *server, Channel **channel) {
    /* TODO: 实现此函数 */
    (void)server; (void)channel;
    return -1;
}

int server_recv(Server *server, Channel *channel, Message *msg) {
    /* TODO: 实现此函数 */
    (void)server; (void)channel; (void)msg;
    return -1;
}

int server_send(Server *server, Channel *channel, const Message *msg) {
    /* TODO: 实现此函数 */
    (void)server; (void)channel; (void)msg;
    return -1;
}