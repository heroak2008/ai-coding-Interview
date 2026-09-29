package com.interview.kvstore.routes;

import com.interview.kvstore.storage.KvStore;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** 键值路由处理器 */
@RestController
@RequestMapping("/kv")
public class KvController {

    private final KvStore store;

    public KvController(KvStore store) {
        this.store = store;
    }

    // ================================================================
    // F1: POST /kv — 设置键值
    // ================================================================
    @PostMapping
    public ResponseEntity<Map<String, String>> setKey() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F2: GET /kv/{key} — 获取键值
    // ================================================================
    @GetMapping("/{key}")
    public ResponseEntity<Map<String, String>> getKey(@PathVariable String key) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F3: DELETE /kv/{key} — 删除键
    // ================================================================
    @DeleteMapping("/{key}")
    public ResponseEntity<Map<String, String>> deleteKey(@PathVariable String key) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F4: GET /kv — 列出所有键（支持 ?prefix=xxx）
    // ================================================================
    @GetMapping
    public ResponseEntity<Map<String, String>> listKeys() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F5: DELETE /kv — 清空所有键
    // ================================================================
    @DeleteMapping
    public ResponseEntity<Map<String, String>> flushAll() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F6: PATCH /kv/{key} — 更新值或 TTL（部分更新）
    // ================================================================
    @PatchMapping("/{key}")
    public ResponseEntity<Map<String, String>> updateKey(@PathVariable String key) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F7: POST /kv/batch — 批量设置
    // ================================================================
    @PostMapping("/batch")
    public ResponseEntity<Map<String, String>> batchSet() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F8: GET /kv/{key}/meta — 键元数据
    // ================================================================
    @GetMapping("/{key}/meta")
    public ResponseEntity<Map<String, String>> getKeyMeta(@PathVariable String key) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }
}
