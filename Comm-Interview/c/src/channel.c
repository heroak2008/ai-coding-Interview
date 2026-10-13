#include "comm.h"

/* ============================================================
 * 基础题2: 通道读写
 * ============================================================
 *
 * Channel 模拟TCP连接的双向数据流，使用环形缓冲区实现。
 *
 * 每个Channel包含两个独立缓冲区:
 *   c2s: 客户端写入 -> 服务端读取
 *   s2c: 服务端写入 -> 客户端读取
 *
 * 环形缓冲区原理:
 *   - write_pos: 下一个写入位置
 *   - read_pos:  下一个读取位置
 *   - len:       当前缓冲区中数据长度
 *   - 写入: buf[write_pos] = data; write_pos = (write_pos + 1) % SIZE
 *   - 读取: data = buf[read_pos];  read_pos = (read_pos + 1) % SIZE
 *
 * 实现提示:
 *   - 根据 dir 选择对应的缓冲区和位置变量
 *   - 写入时检查是否有足够空间 (len + write_len <= CHANNEL_BUF_SIZE)
 *   - 读取时检查是否有足够数据 (len >= read_len)
 *   - 使用取模运算实现环形
 */

void channel_init(Channel *ch) {
    /* TODO: 实现此函数 */
    (void)ch;
}

int channel_write(Channel *ch, Direction dir, const char *data, int len) {
    /* TODO: 实现此函数 */
    (void)ch; (void)dir; (void)data; (void)len;
    return -1;
}

int channel_read(Channel *ch, Direction dir, char *data, int len) {
    /* TODO: 实现此函数 */
    (void)ch; (void)dir; (void)data; (void)len;
    return -1;
}