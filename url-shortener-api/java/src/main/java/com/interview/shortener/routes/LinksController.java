package com.interview.shortener.routes;

import com.interview.shortener.storage.LinkStore;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** 短链路由处理器 */
@RestController
public class LinksController {

    private final LinkStore store;

    public LinksController(LinkStore store) {
        this.store = store;
    }

    // ================================================================
    // F1: POST /shorten — 创建短链
    // ================================================================
    @PostMapping("/shorten")
    public ResponseEntity<Map<String, String>> createShortLink() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F2: GET /links — 列出所有短链
    // ================================================================
    @GetMapping("/links")
    public ResponseEntity<Map<String, String>> listLinks() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F3: GET /links/{code} — 获取短链详情（含点击数）
    // ================================================================
    @GetMapping("/links/{code}")
    public ResponseEntity<Map<String, String>> getLink(@PathVariable String code) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F4: PATCH /links/{code} — 更新原始 URL 或 TTL（部分更新）
    // ================================================================
    @PatchMapping("/links/{code}")
    public ResponseEntity<Map<String, String>> updateLink(@PathVariable String code) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F5: DELETE /links/{code} — 删除短链
    // ================================================================
    @DeleteMapping("/links/{code}")
    public ResponseEntity<Map<String, String>> deleteLink(@PathVariable String code) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F7: GET /stats/{code} — 短链点击统计
    // ================================================================
    @GetMapping("/stats/{code}")
    public ResponseEntity<Map<String, String>> getLinkStats(@PathVariable String code) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F8: GET /urls — 按域名过滤短链列表
    // ================================================================
    @GetMapping("/urls")
    public ResponseEntity<Map<String, String>> listUrlsByDomain() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F6: GET /{code} — 302 重定向到原始 URL（注意：建议注册在最后，
    //     避免抢占 /links、/stats、/urls 等固定路径）
    // ================================================================
    @GetMapping("/{code}")
    public ResponseEntity<Map<String, String>> redirectLink(@PathVariable String code) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }
}
