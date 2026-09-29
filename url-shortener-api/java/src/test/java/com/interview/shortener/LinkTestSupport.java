package com.interview.shortener;

import com.interview.shortener.storage.LinkStore;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.boot.test.web.server.LocalServerPort;

/**
 * 测试辅助工具
 *
 * 提供随机端口启动的应用与 TestRestTemplate，可直接在测试中使用。
 * 在此基础上编写你的测试类（示例见下），在 java/ 目录运行: mvn test
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
public abstract class LinkTestSupport {

    @Autowired
    protected LinkStore store;

    @LocalServerPort
    protected int port;

    protected TestRestTemplate rest = new TestRestTemplate();

    /** 每个测试前清空存储并恢复默认短码起点 */
    @BeforeEach
    void resetStore() {
        store.flush();
        store.reseed(null);
    }

    @AfterEach
    void restoreSeed() {
        store.reseed(null);
    }

    protected String baseUrl() {
        return "http://127.0.0.1:" + port;
    }
}
