package com.interview.kvstore;

import com.interview.kvstore.storage.KvStore;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/** Key-Value Store API — 应用入口 */

@SpringBootApplication
public class KvStoreApiApplication {

    public static void main(String[] args) {
        SpringApplication.run(KvStoreApiApplication.class, args);
    }

    @RestController
    static class HealthController {

        /** 健康检查端点 — 确认服务正常运行 */
        @GetMapping("/health")
        public Map<String, String> healthCheck() {
            return Map.of("status", "ok");
        }
    }

    /** 时钟注入请求体。time 为 Unix 秒（整数或浮点），null 恢复真实时钟。 */
    record ClockRequest(Double time) {
    }

    @RestController
    static class TestClockController {

        /**
         * 测试支持端点 — 注入/清除 KV_CLOCK 确定性时钟
         *
         * 供验收测试在运行时推进存储层时钟（TTL 测试无需 sleep）。
         * 属于预置测试基础设施，请勿删除。
         */
        @PutMapping("/__test__/clock")
        public ResponseEntity<?> setTestClock(@RequestBody(required = false) ClockRequest req) {
            Double time = req == null ? null : req.time();
            if (time == null) {
                KvStore.setClockOverride(null);
            } else if (!Double.isFinite(time)) {
                return ResponseEntity.badRequest().body(
                        Map.of("error", "time must be a finite number (unix seconds) or null"));
            } else {
                KvStore.setClockOverride(time);
            }
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("kv_clock", KvStore.clockOverrideValue());
            return ResponseEntity.ok(body);
        }
    }
}
