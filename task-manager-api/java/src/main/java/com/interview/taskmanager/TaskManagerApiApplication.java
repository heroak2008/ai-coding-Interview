package com.interview.taskmanager;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** Task Manager API — 应用入口 */

@SpringBootApplication
public class TaskManagerApiApplication {

    public static void main(String[] args) {
        SpringApplication.run(TaskManagerApiApplication.class, args);
    }

    @RestController
    static class HealthController {

        /** 健康检查端点 — 确认服务正常运行 */
        @GetMapping("/health")
        public Map<String, String> healthCheck() {
            return Map.of("status", "ok");
        }
    }
}
