package com.interview.secondhand.routes;

import com.interview.secondhand.models.ItemStatus;
import com.interview.secondhand.storage.ItemStore;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/items")
public class ItemController {

    @Autowired
    private ItemStore store;

    // ================================================================
    // F1: POST /items — 发布商品
    // ================================================================
    @PostMapping
    public ResponseEntity<?> createItem(@RequestBody Map<String, Object> body) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F2: GET /items — 查看商品列表
    // ================================================================
    @GetMapping
    public ResponseEntity<?> listItems(@RequestParam(required = false) String status) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F3: GET /items/{id} — 获取商品详情
    // ================================================================
    @GetMapping("/{id}")
    public ResponseEntity<?> getItem(@PathVariable String id) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F4: PATCH /items/{id}/reserve — 预留商品
    // ================================================================
    @PatchMapping("/{id}/reserve")
    public ResponseEntity<?> reserveItem(@PathVariable String id, @RequestBody Map<String, Object> body) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F5: PATCH /items/{id}/complete — 完成交易
    // ================================================================
    @PatchMapping("/{id}/complete")
    public ResponseEntity<?> completeItem(@PathVariable String id) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F6: DELETE /items/{id} — 下架商品
    // ================================================================
    @DeleteMapping("/{id}")
    public ResponseEntity<?> deleteItem(@PathVariable String id) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }
}