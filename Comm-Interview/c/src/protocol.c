#include "comm.h"

/* ============================================================
 * 基础题1: 消息序列化/反序列化
 * ============================================================
 *
 * 序列化格式（二进制，共 12 + length 字节）:
 *
 *   偏移    字段      大小
 *   [0-3]   type      4字节 (int)
 *   [4-7]   id        4字节 (int)
 *   [8-11]  length    4字节 (int)
 *   [12...] payload   length字节
 *
 * 实现提示:
 *   - 使用 memcpy 进行二进制拷贝
 *   - 注意检查 buf_size 是否足够
 *   - 反序列化时注意检查 length 是否超过 MAX_PAYLOAD
 */

int message_serialize(const Message *msg, char *buf, int buf_size) {
    /* TODO: 实现此函数 */
    (void)msg; (void)buf; (void)buf_size;
    return -1;
}

int message_deserialize(Message *msg, const char *buf, int buf_size) {
    /* TODO: 实现此函数 */
    (void)msg; (void)buf; (void)buf_size;
    return -1;
}