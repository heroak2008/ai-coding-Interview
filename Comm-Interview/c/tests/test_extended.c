#include "comm.h"
#include <assert.h>
#include <time.h>

/* ============================================================
 * 扩展测试框架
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
 * 扩展题1: 心跳机制 测试
 * ============================================================ */

void test_heartbeat_basic(void) {
    TEST_BEGIN("heartbeat - 基本心跳");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    int ret = client_send_heartbeat(&client);
    ASSERT_INT_EQ(ret, 0, "心跳发送应成功");

    /* 服务端应收到心跳消息 */
    Channel *ch;
    server_accept(&server, &ch);
    Message msg;
    ret = server_recv(&server, ch, &msg);
    ASSERT_INT_EQ(ret, 0, "服务端接收应成功");
    ASSERT_INT_EQ(msg.header.type, MSG_HEARTBEAT, "应为心跳类型");
    ASSERT_INT_EQ(msg.header.length, 0, "心跳负载应为0");
    TEST_PASS();
}

void test_heartbeat_multiple(void) {
    TEST_BEGIN("heartbeat - 多次心跳");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    for (int i = 0; i < 5; i++) {
        int ret = client_send_heartbeat(&client);
        ASSERT_INT_EQ(ret, 0, "心跳发送应成功");
    }

    /* 服务端应收到5个心跳 */
    Channel *ch;
    server_accept(&server, &ch);
    for (int i = 0; i < 5; i++) {
        Message msg;
        int ret = server_recv(&server, ch, &msg);
        ASSERT_INT_EQ(ret, 0, "接收应成功");
        ASSERT_INT_EQ(msg.header.type, MSG_HEARTBEAT, "应为心跳类型");
    }
    TEST_PASS();
}

void test_heartbeat_timeout(void) {
    TEST_BEGIN("heartbeat - 超时断开");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    /* 模拟超时：手动设置 last_activity 为很久以前 */
    client.channel->last_activity = time(NULL) - 100;

    /* 检查超时，timeout=10秒 */
    int disconnected = server_check_timeout(&server, 10);
    ASSERT_INT_EQ(disconnected, 1, "应断开1个连接");
    ASSERT_INT_EQ(client.channel->connected, 0, "channel应已断开");
    TEST_PASS();
}

void test_heartbeat_no_timeout(void) {
    TEST_BEGIN("heartbeat - 未超时保持连接");
    Server server;
    server_init(&server);

    Client client;
    client_connect(&client, &server);

    /* 刚连接，不应超时 */
    int disconnected = server_check_timeout(&server, 10);
    ASSERT_INT_EQ(disconnected, 0, "不应断开任何连接");
    ASSERT_INT_EQ(client.channel->connected, 1, "channel应仍连接");
    TEST_PASS();
}

void test_heartbeat_mixed(void) {
    TEST_BEGIN("heartbeat - 混合超时");
    Server server;
    server_init(&server);

    Client c1, c2, c3;
    client_connect(&c1, &server);
    client_connect(&c2, &server);
    client_connect(&c3, &server);

    /* c1 和 c3 超时，c2 正常 */
    c1.channel->last_activity = time(NULL) - 100;
    c2.channel->last_activity = time(NULL);
    c3.channel->last_activity = time(NULL) - 100;

    int disconnected = server_check_timeout(&server, 10);
    ASSERT_INT_EQ(disconnected, 2, "应断开2个连接");
    ASSERT_INT_EQ(c1.channel->connected, 0, "c1应已断开");
    ASSERT_INT_EQ(c2.channel->connected, 1, "c2应仍连接");
    ASSERT_INT_EQ(c3.channel->connected, 0, "c3应已断开");
    TEST_PASS();
}

/* ============================================================
 * 扩展题2: 消息分片 测试
 * ============================================================ */

void test_fragment_basic(void) {
    TEST_BEGIN("fragment - 基本分片");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 8;
    memcpy(msg.payload, "ABCDEFGH", 8);

    Message fragments[10];
    int count = message_fragment(&msg, fragments, 10, 3);

    ASSERT_INT_EQ(count, 3, "应分为3片");
    ASSERT_INT_EQ(fragments[0].header.type, MSG_FRAGMENT, "类型应为FRAGMENT");
    ASSERT_INT_EQ(fragments[0].header.length, 3, "第1片长度应为3");
    ASSERT_TRUE(memcmp(fragments[0].payload, "ABC", 3) == 0, "第1片内容不匹配");
    ASSERT_INT_EQ(fragments[1].header.length, 3, "第2片长度应为3");
    ASSERT_TRUE(memcmp(fragments[1].payload, "DEF", 3) == 0, "第2片内容不匹配");
    ASSERT_INT_EQ(fragments[2].header.length, 2, "第3片长度应为2");
    ASSERT_TRUE(memcmp(fragments[2].payload, "GH", 2) == 0, "第3片内容不匹配");
    TEST_PASS();
}

void test_fragment_exact_division(void) {
    TEST_BEGIN("fragment - 整除分片");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 9;
    memcpy(msg.payload, "ABCDEFGHI", 9);

    Message fragments[10];
    int count = message_fragment(&msg, fragments, 10, 3);

    ASSERT_INT_EQ(count, 3, "应分为3片");
    ASSERT_INT_EQ(fragments[0].header.length, 3, "每片长度应为3");
    ASSERT_INT_EQ(fragments[1].header.length, 3, "每片长度应为3");
    ASSERT_INT_EQ(fragments[2].header.length, 3, "每片长度应为3");
    TEST_PASS();
}

void test_fragment_single(void) {
    TEST_BEGIN("fragment - 单片（无需分片）");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 3;
    memcpy(msg.payload, "abc", 3);

    Message fragments[10];
    int count = message_fragment(&msg, fragments, 10, 10);

    ASSERT_INT_EQ(count, 1, "应分为1片");
    ASSERT_INT_EQ(fragments[0].header.length, 3, "长度应为3");
    ASSERT_TRUE(memcmp(fragments[0].payload, "abc", 3) == 0, "内容不匹配");
    TEST_PASS();
}

void test_fragment_empty(void) {
    TEST_BEGIN("fragment - 空消息分片");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 0;

    Message fragments[10];
    int count = message_fragment(&msg, fragments, 10, 3);

    ASSERT_INT_EQ(count, 1, "空消息应分为1片");
    ASSERT_INT_EQ(fragments[0].header.length, 0, "长度应为0");
    TEST_PASS();
}

void test_fragment_too_many(void) {
    TEST_BEGIN("fragment - 超过最大分片数");
    Message msg;
    msg.header.type = MSG_REQUEST;
    msg.header.id = 1;
    msg.header.length = 100;
    memset(msg.payload, 'x', 100);

    Message fragments[3];
    int count = message_fragment(&msg, fragments, 3, 10);

    ASSERT_INT_EQ(count, -1, "超过最大分片数应返回-1");
    TEST_PASS();
}

void test_reassemble_basic(void) {
    TEST_BEGIN("reassemble - 基本重组");
    Message fragments[3];
    fragments[0].header.type = MSG_FRAGMENT;
    fragments[0].header.id = 1;
    fragments[0].header.length = 3;
    memcpy(fragments[0].payload, "ABC", 3);

    fragments[1].header.type = MSG_FRAGMENT;
    fragments[1].header.id = 1;
    fragments[1].header.length = 3;
    memcpy(fragments[1].payload, "DEF", 3);

    fragments[2].header.type = MSG_FRAGMENT;
    fragments[2].header.id = 1;
    fragments[2].header.length = 2;
    memcpy(fragments[2].payload, "GH", 2);

    Message result;
    int ret = message_reassemble(fragments, 3, &result);

    ASSERT_INT_EQ(ret, 0, "重组应成功");
    ASSERT_INT_EQ(result.header.length, 8, "总长度应为8");
    ASSERT_TRUE(memcmp(result.payload, "ABCDEFGH", 8) == 0, "重组内容不匹配");
    TEST_PASS();
}

void test_fragment_reassemble_roundtrip(void) {
    TEST_BEGIN("fragment/reassemble - 往返测试");
    Message orig;
    orig.header.type = MSG_REQUEST;
    orig.header.id = 42;
    orig.header.length = 20;
    memcpy(orig.payload, "0123456789ABCDEFGHIJ", 20);

    Message fragments[10];
    int count = message_fragment(&orig, fragments, 10, 6);
    ASSERT_TRUE(count > 0, "分片应成功");

    Message result;
    int ret = message_reassemble(fragments, count, &result);
    ASSERT_INT_EQ(ret, 0, "重组应成功");
    ASSERT_INT_EQ(result.header.length, 20, "总长度应为20");
    ASSERT_TRUE(memcmp(result.payload, orig.payload, 20) == 0, "内容应完全匹配");
    TEST_PASS();
}

void test_reassemble_single(void) {
    TEST_BEGIN("reassemble - 单片重组");
    Message fragments[1];
    fragments[0].header.type = MSG_FRAGMENT;
    fragments[0].header.id = 5;
    fragments[0].header.length = 4;
    memcpy(fragments[0].payload, "test", 4);

    Message result;
    int ret = message_reassemble(fragments, 1, &result);

    ASSERT_INT_EQ(ret, 0, "重组应成功");
    ASSERT_INT_EQ(result.header.length, 4, "长度应为4");
    ASSERT_TRUE(memcmp(result.payload, "test", 4) == 0, "内容不匹配");
    TEST_PASS();
}

/* ============================================================
 * 主函数
 * ============================================================ */

int main(void) {
    printf("========================================\n");
    printf("       扩展测试 (共14项)\n");
    printf("========================================\n\n");

    printf("【扩展题1: 心跳机制】\n");
    test_heartbeat_basic();
    test_heartbeat_multiple();
    test_heartbeat_timeout();
    test_heartbeat_no_timeout();
    test_heartbeat_mixed();

    printf("\n【扩展题2: 消息分片】\n");
    test_fragment_basic();
    test_fragment_exact_division();
    test_fragment_single();
    test_fragment_empty();
    test_fragment_too_many();
    test_reassemble_basic();
    test_fragment_reassemble_roundtrip();
    test_reassemble_single();

    printf("\n========================================\n");
    printf("  结果: %d/%d 通过\n", test_passed, test_count);
    printf("========================================\n");

    return test_passed == test_count ? 0 : 1;
}
