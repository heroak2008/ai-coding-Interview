package com.interview.taskmanager;

import com.interview.taskmanager.storage.TaskStore;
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
public abstract class TaskTestSupport {

    @Autowired
    protected TaskStore store;

    @LocalServerPort
    protected int port;

    protected TestRestTemplate rest = new TestRestTemplate();

    /** 每个测试前清空存储 */
    @BeforeEach
    void resetStore() {
        store.flush();
    }

    protected String baseUrl() {
        return "http://127.0.0.1:" + port;
    }
}
