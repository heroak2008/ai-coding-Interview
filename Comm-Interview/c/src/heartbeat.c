#include "comm.h"

/* ============================================================
 * 扩展题1: 心跳机制
 * ============================================================
 *
 * 心跳机制用于检测连接是否存活。
 *
 * 工作原理:
 *   - 客户端定期发送 MSG_HEARTBEAT 类型消息
 *   - 每次通信（包括心跳）都更新 last_activity 时间戳
 *   - 服务端定期检查所有连接的 last_activity
 *   - 超过 timeout_sec 未活动的连接被标记为断开
 *
 * 实现提示:
 *   - client_send_heartbeat: 构造type=MSG_HEARTBEAT, length=0的消息
 *     调用client_send发送
 *   - server_check_timeout: 遍历所有channel，用time(NULL) - last_activity
 *     与timeout_sec比较，超时则设置connected=0
 */

int client_send_heartbeat(Client *client) {
    /* TODO: 实现此函数 */
    (void)client;
    return -1;
}

int server_check_timeout(Server *server, int timeout_sec) {
    /* TODO: 实现此函数 */
    (void)server; (void)timeout_sec;
    return -1;
}