#include "comm.h"

/* ============================================================
 * 扩展题2: 消息分片
 * ============================================================
 *
 * 当消息负载超过单次传输限制时，需要将消息分片发送。
 *
 * 分片规则:
 *   - 每个分片的 type = MSG_FRAGMENT
 *   - 每个分片的 id = 原始消息的 id（用于标识同一消息）
 *   - 每个分片的 payload 为原始消息 payload 的一段
 *   - 每段大小为 frag_size（最后一段可能更小）
 *
 * 重组规则:
 *   - 按 fragments 数组顺序拼接 payload
 *   - result 的 id = 第一个分片的 id
 *   - result 的 length = 所有分片 length 之和
 *   - result 的 type = MSG_REQUEST（重组后恢复原始类型）
 *
 * 示例:
 *   原始消息: payload="ABCDEFGH", length=8, frag_size=3
 *   分片0: payload="ABC", length=3
 *   分片1: payload="DEF", length=3
 *   分片2: payload="GH",  length=2
 *   重组后: payload="ABCDEFGH", length=8
 *
 * 实现提示:
 *   - fragment: 计算分片数 count = ceil(length / frag_size)
 *     检查 count <= max_frag，逐段拷贝
 *   - reassemble: 遍历fragments，拼接payload，累加length
 *     检查总长度不超过 MAX_PAYLOAD
 */

int message_fragment(const Message *msg, Message *fragments,
                     int max_frag, int frag_size) {
    /* TODO: 实现此函数 */
    (void)msg; (void)fragments; (void)max_frag; (void)frag_size;
    return -1;
}

int message_reassemble(const Message *fragments, int count, Message *result) {
    /* TODO: 实现此函数 */
    (void)fragments; (void)count; (void)result;
    return -1;
}