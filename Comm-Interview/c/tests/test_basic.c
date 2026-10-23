#include "comm.h"
#include <assert.h>

/* ============================================================
 * 基础测试框架
 * ============================================================ */

static int test_count = 0;
static int test_passed = 0;

#define TEST_BEGIN(name) \
    do { test_count++; printf("  [测试 %d] %s ... ", test_count, name); } while (0)

#define TEST_PASS() \
    do { printf("通过\n"); test_passed++; } while (0)

#define TEST_FAIL(msg) \
    do { printf("失败: %s\n", msg); } while (0)

#define ASSERT_TRUE(cond, msg) \
    if (!(cond)) { TEST_FAIL(msg); return; }

#define ASSERT_INT_EQ(a, b, msg) \
    if ((a) != (b)) { TEST_FAIL(msg); return; }

#define ASSERT_STR_EQ(a, b, msg) \
    if (strcmp((a), (b)) != 0) { TEST_FAIL(msg); return; }

/* ============================================================
 * 基础题1: 消息序列化/反序列化 测试
 * ============================================================ */

void test_serialize_basic(void) {
    TEST_BEGIN("serialize - 基本序列化");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 42;
    msg.header.length = 5;
    memcpy(msg.payload, "hello", 5);

    char buf[512];
    int len = message_serialize(&msg, buf, sizeof(buf));

    ASSERT_INT_EQ(len, 17, "序列化长度应为17(12+5)");
    ASSERT_TRUE(buf[0] == MSG_REQUEST, "type不匹配");

    int id;
    memcpy(&id, buf + 4, 4);
    ASSERT_INT_EQ(id, 42, "id不匹配");

    int length;
    memcpy(&length, buf + 8, 4);
    ASSERT_INT_EQ(length, 5, "length不匹配");

    ASSERT_TRUE(memcmp(buf + 12, "hello", 5) == 0, "payload不匹配");
    TEST_PASS();
}

void test_binary_payload_roundtrip(void) {
    TEST_BEGIN("binary payload - 嵌入零字节往返");
    Message original = {0}, restored = {0};
    original.header.type = MSG_REQUEST;
    original.header.id = 8;
    original.header.length = 4;
    const unsigned char payload[] = {'a', 0, 'b', 255};
    memcpy(original.payload, payload, 4);
    char buffer[16];
    ASSERT_INT_EQ(message_serialize(&original, buffer, sizeof(buffer)), 16, "字节数错误");
    ASSERT_INT_EQ(message_deserialize(&restored, buffer, 16), 16, "读取字节数错误");
    ASSERT_TRUE(memcmp(restored.payload, payload, 4) == 0, "二进制负载被截断");
    TEST_PASS();
}

void test_deserialize_invalid_lengths(void) {
    TEST_BEGIN("deserialize - 非法长度");
    Message result = {0};
    char buffer[12] = {0};
    int negative = -1;
    memcpy(buffer + 8, &negative, 4);
    ASSERT_INT_EQ(message_deserialize(&result, buffer, 12), -1, "负长度应拒绝");
    ASSERT_INT_EQ(message_deserialize(&result, buffer, 8), -1, "不足头长度应拒绝");
    TEST_PASS();
}

void test_serialize_empty_payload(void) {
    TEST_BEGIN("serialize - 空负载");
    Message msg;
    msg.header.type = MSG_HEARTBEAT;
    msg.header.id = 1;
    msg.header.length = 0;

    char buf[512];
    int len = message_serialize(&msg, buf, sizeof(buf));

    ASSERT_INT_EQ(len, 12, "空负载长度应为12");
    TEST_PASS();
}

void test_serialize_buffer_too_small(void) {
    TEST_BEGIN("serialize - 缓冲区不足");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 100;
    memset(msg.payload, 'x', 100);

    char buf[50];
    int len = message_serialize(&msg, buf, sizeof(buf));

    ASSERT_INT_EQ(len, -1, "缓冲区不足应返回-1");
    TEST_PASS();
}

void test_deserialize_basic(void) {
    TEST_BEGIN("deserialize - 基本反序列化");
    char buf[512];
    int type = MSG_RESPONSE;
    int id = 99;
    int length = 5;
    memcpy(buf, &type, 4);
    memcpy(buf + 4, &id, 4);
    memcpy(buf + 8, &length, 4);
    memcpy(buf + 12, "world", 5);

    Message msg;
    int len = message_deserialize(&msg, buf, 17);

    ASSERT_INT_EQ(len, 17, "反序列化长度应为17");
    ASSERT_INT_EQ(msg.header.type, MSG_RESPONSE, "type不匹配");
    ASSERT_INT_EQ(msg.header.id, 99, "id不匹配");
    ASSERT_INT_EQ(msg.header.length, 5, "length不匹配");
    ASSERT_TRUE(memcmp(msg.payload, "world", 5) == 0, "payload不匹配");
    TEST_PASS();
}

void test_serialize_deserialize_roundtrip(void) {
    TEST_BEGIN("serialize/deserialize - 往返测试");
    Message orig;
    orig.header.type = MSG_REQUEST;
    orig.header.id = 123;
    orig.header.length = 10;
    memcpy(orig.payload, "0123456789", 10);

    char buf[512];
    int slen = message_serialize(&orig, buf, sizeof(buf));
    ASSERT_TRUE(slen > 0, "序列化失败");

    Message restored;
    int dlen = message_deserialize(&restored, buf, slen);
    ASSERT_TRUE(dlen > 0, "反序列化失败");

    ASSERT_INT_EQ(restored.header.type, orig.header.type, "type不匹配");
    ASSERT_INT_EQ(restored.header.id, orig.header.id, "id不匹配");
    ASSERT_INT_EQ(restored.header.length, orig.header.length, "length不匹配");
    ASSERT_TRUE(memcmp(restored.payload, orig.payload, 10) == 0, "payload不匹配");
    TEST_PASS();
}

/* ============================================================
 * 基础题2: 通道读写 测试
 * ============================================================ */

void test_channel_init(void) {
    TEST_BEGIN("channel_init - 初始化通道");
    Channel ch;
    channel_init(&ch);

    ASSERT_INT_EQ(ch.c2s_len, 0, "c2s_len应为0");
    ASSERT_INT_EQ(ch.s2c_len, 0, "s2c_len应为0");
    ASSERT_INT_EQ(ch.c2s_write, 0, "c2s_write应为0");
    ASSERT_INT_EQ(ch.c2s_read, 0, "c2s_read应为0");
    ASSERT_INT_EQ(ch.connected, 0, "connected应为0");
    TEST_PASS();
}

void test_channel_write_read(void) {
    TEST_BEGIN("channel - 基本读写");
    Channel ch;
    channel_init(&ch);

    const char *data = "hello";
    int written = channel_write(&ch, DIR_C2S, data, 5);
    ASSERT_INT_EQ(written, 5, "应写入5字节");
    ASSERT_INT_EQ(ch.c2s_len, 5, "c2s_len应为5");

    char buf[10] = {0};
    int read = channel_read(&ch, DIR_C2S, buf, 5);
    ASSERT_INT_EQ(read, 5, "应读取5字节");
    ASSERT_STR_EQ(buf, "hello", "读取内容不匹配");
    ASSERT_INT_EQ(ch.c2s_len, 0, "读取后c2s_len应为0");
    TEST_PASS();
}

void test_channel_directions(void) {
    TEST_BEGIN("channel - 双向通信");
    Channel ch;
    channel_init(&ch);

    /* C2S 方向 */
    channel_write(&ch, DIR_C2S, "abc", 3);
    ASSERT_INT_EQ(ch.c2s_len, 3, "c2s_len应为3");
    ASSERT_INT_EQ(ch.s2c_len, 0, "s2c_len应为0");

    /* S2C 方向 */
    channel_write(&ch, DIR_S2C, "xyz", 3);
    ASSERT_INT_EQ(ch.s2c_len, 3, "s2c_len应为3");

    /* 读取各自方向 */
    char buf[10] = {0};
    channel_read(&ch, DIR_C2S, buf, 3);
    ASSERT_STR_EQ(buf, "abc", "C2S内容不匹配");

    memset(buf, 0, 10);
    channel_read(&ch, DIR_S2C, buf, 3);
    ASSERT_STR_EQ(buf, "xyz", "S2C内容不匹配");
    TEST_PASS();
}

void test_channel_wraparound(void) {
    TEST_BEGIN("channel - 环形缓冲区回绕");
    Channel ch;
    channel_init(&ch);

    /* 写满再读再写，测试环形 */
    char big[CHANNEL_BUF_SIZE];
    memset(big, 'A', CHANNEL_BUF_SIZE);
    int w = channel_write(&ch, DIR_C2S, big, CHANNEL_BUF_SIZE);
    ASSERT_INT_EQ(w, CHANNEL_BUF_SIZE, "应写满缓冲区");

    /* 再写应失败 */
    w = channel_write(&ch, DIR_C2S, "x", 1);
    ASSERT_INT_EQ(w, -1, "缓冲区满应返回-1");

    /* 读出一半 */
    char out[CHANNEL_BUF_SIZE / 2];
    int r = channel_read(&ch, DIR_C2S, out, CHANNEL_BUF_SIZE / 2);
    ASSERT_INT_EQ(r, CHANNEL_BUF_SIZE / 2, "应读出一半");

    /* 再写应成功（环形回绕） */
    w = channel_write(&ch, DIR_C2S, "B", 1);
    ASSERT_INT_EQ(w, 1, "回绕后写入应成功");
    TEST_PASS();
}

void test_channel_read_empty(void) {
    TEST_BEGIN("channel - 空通道读取");
    Channel ch;
    channel_init(&ch);

    char buf[10];
    int r = channel_read(&ch, DIR_C2S, buf, 5);
    ASSERT_INT_EQ(r, 0, "空通道读取应返回0");
    TEST_PASS();
}

/* ============================================================
 * 基础题3: 客户端 测试
 * ============================================================ */

void test_client_connect(void) {
    TEST_BEGIN("client - 连接服务端");
    Server server;
    server_init(&server);

    Client client;
    int ret = client_connect(&client, &server);

    ASSERT_INT_EQ(ret, 0, "连接应成功");
    ASSERT_TRUE(client.connected == 1, "客户端应标记为已连接");
    ASSERT_TRUE(client.channel != NULL, "channel不应为NULL");
    ASSERT_INT_EQ(server.channel_count, 1, "服务端应有一个连接");
    TEST_PASS();
}

void test_client_send_recv(void) {
    TEST_BEGIN("client - 发送和接收");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    /* 客户端发送请求 */
    Message req;
    req.header.type = MSG_REQUEST;
    req.header.id = 1;
    req.header.length = 5;
    memcpy(req.payload, "hello", 5);

    int ret = client_send(&client, &req);
    ASSERT_INT_EQ(ret, 0, "发送应成功");

    /* 服务端接收 */
    Channel *ch;
    server_accept(&server, &ch);
    Message recv;
    ret = server_recv(&server, ch, &recv);
    ASSERT_INT_EQ(ret, 0, "服务端接收应成功");
    ASSERT_INT_EQ(recv.header.type, MSG_REQUEST, "type不匹配");
    ASSERT_INT_EQ(recv.header.id, 1, "id不匹配");
    ASSERT_INT_EQ(recv.header.length, 5, "length不匹配");
    ASSERT_TRUE(memcmp(recv.payload, "hello", 5) == 0, "payload不匹配");

    /* 服务端发送响应 */
    Message resp;
    resp.header.type = MSG_RESPONSE;
    resp.header.id = 1;
    resp.header.length = 5;
    memcpy(resp.payload, "world", 5);
    ret = server_send(&server, ch, &resp);
    ASSERT_INT_EQ(ret, 0, "服务端发送应成功");

    /* 客户端接收响应 */
    Message client_resp;
    ret = client_recv(&client, &client_resp);
    ASSERT_INT_EQ(ret, 0, "客户端接收应成功");
    ASSERT_INT_EQ(client_resp.header.type, MSG_RESPONSE, "响应type不匹配");
    ASSERT_TRUE(memcmp(client_resp.payload, "world", 5) == 0, "响应payload不匹配");
    TEST_PASS();
}

void test_client_disconnect(void) {
    TEST_BEGIN("client - 断开连接");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);
    client_disconnect(&client);

    ASSERT_TRUE(client.connected == 0, "客户端应标记为未连接");
    TEST_PASS();
}

void test_client_multiple(void) {
    TEST_BEGIN("client - 多客户端");
    Server server;
    server_init(&server);

    Client c1, c2;
    int r1 = client_connect(&c1, &server);
    int r2 = client_connect(&c2, &server);

    ASSERT_INT_EQ(r1, 0, "第一个客户端应连接成功");
    ASSERT_INT_EQ(r2, 0, "第二个客户端应连接成功");
    ASSERT_INT_EQ(server.channel_count, 2, "应有两个连接");
    ASSERT_TRUE(c1.channel != c2.channel, "两个客户端的channel应不同");
    TEST_PASS();
}

/* ============================================================
 * 基础题4: 服务端 测试
 * ============================================================ */

void test_server_init(void) {
    TEST_BEGIN("server_init - 初始化服务端");
    Server server;
    server_init(&server);

    ASSERT_INT_EQ(server.channel_count, 0, "channel_count应为0");
    ASSERT_INT_EQ(server.running, 1, "running应为1");
    TEST_PASS();
}

void test_server_accept(void) {
    TEST_BEGIN("server - 接受连接");
    Server server;
    server_init(&server);

    Channel *ch;
    int ret = server_accept(&server, &ch);
    ASSERT_INT_EQ(ret, -1, "无连接时accept应返回-1");

    Client client;
    client_connect(&client, &server);

    /* 发送数据后才能accept */
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 0;
    client_send(&client, &msg);

    ret = server_accept(&server, &ch);
    ASSERT_INT_EQ(ret, 0, "有数据时accept应成功");
    ASSERT_TRUE(ch != NULL, "channel不应为NULL");
    TEST_PASS();
}

void test_server_echo(void) {
    TEST_BEGIN("server - 回显服务");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    /* 发送消息 */
    Message req;
    req.header.type = MSG_REQUEST;
    req.header.id = 1;
    req.header.length = 4;
    memcpy(req.payload, "ping", 4);
    client_send(&client, &req);

    /* 服务端接收并回显 */
    Channel *ch;
    server_accept(&server, &ch);
    Message recv;
    server_recv(&server, ch, &recv);

    recv.header.type = MSG_RESPONSE;
    server_send(&server, ch, &recv);

    /* 客户端接收回显 */
    Message resp;
    client_recv(&client, &resp);

    ASSERT_INT_EQ(resp.header.type, MSG_RESPONSE, "应为响应类型");
    ASSERT_TRUE(memcmp(resp.payload, "ping", 4) == 0, "回显内容应匹配");
    TEST_PASS();
}

/* ============================================================
 * 主函数
 * ============================================================ */

int main(void) {
    printf("========================================\n");
    printf("       基础测试 (共18项)\n");
    printf("========================================\n\n");

    printf("【基础题1: 消息序列化/反序列化】\n");
    test_serialize_basic();
    test_binary_payload_roundtrip();
    test_deserialize_invalid_lengths();
    test_serialize_empty_payload();
    test_serialize_buffer_too_small();
    test_deserialize_basic();
    test_serialize_deserialize_roundtrip();

    printf("\n【基础题2: 通道读写】\n");
    test_channel_init();
    test_channel_write_read();
    test_channel_directions();
    test_channel_wraparound();
    test_channel_read_empty();

    printf("\n【基础题3: 客户端】\n");
    test_client_connect();
    test_client_send_recv();
    test_client_disconnect();
    test_client_multiple();

    printf("\n【基础题4: 服务端】\n");
    test_server_init();
    test_server_accept();
    test_server_echo();

    printf("\n========================================\n");
    printf("  结果: %d/%d 通过\n", test_passed, test_count);
    printf("========================================\n");

    return test_passed == test_count ? 0 : 1;
}
