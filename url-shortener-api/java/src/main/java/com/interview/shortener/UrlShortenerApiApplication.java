package com.interview.shortener;

import com.interview.shortener.storage.LinkStore;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/** URL Shortener API — 应用入口 */

@SpringBootApplication
public class UrlShortenerApiApplication {

    public static void main(String[] args) {
        SpringApplication.run(UrlShortenerApiApplication.class, args);
    }

    @RestController
    static class RootController {

        private final LinkStore store;

        RootController(LinkStore store) {
            this.store = store;
        }

        /** 健康检查端点 — 确认服务正常运行。 */
        @GetMapping("/health")
        public Map<String, String> healthCheck() {
            return Map.of("status", "ok");
        }

        /** 测试端点请求体：seed 为非负整数，null 恢复默认起点 */
        record SeedRequest(Long seed) {
        }

        /**
         * 测试支持端点（预置，非候选人任务）：重置短码计数器起点。
         *
         * body {"seed": 1000} 注入起点，{"seed": null} 恢复 SHORTENER_SEED
         * 环境变量/默认起点。供 HTTP 验收测试使短码序列可预期，请勿删除。
         */
        @PutMapping("/__test__/seed")
        public ResponseEntity<?> testSeed(@RequestBody(required = false) SeedRequest body) {
            Long seed = body == null ? null : body.seed();
            if (seed != null && (seed < 0 || seed != Math.floor(seed))) {
                return ResponseEntity.badRequest().body(
                        Map.of("error", "seed must be a non-negative integer"));
            }
            Map<String, Object> resp = new LinkedHashMap<>();
            resp.put("seed", store.reseed(seed));
            return ResponseEntity.ok(resp);
        }
    }
}
