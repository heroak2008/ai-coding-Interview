package com.interview.taskmanager.routes;

import com.interview.taskmanager.storage.TaskStore;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** 任务路由处理器 */
@RestController
@RequestMapping("/tasks")
public class TasksController {

    private final TaskStore store;

    public TasksController(TaskStore store) {
        this.store = store;
    }

    // ================================================================
    // F1: POST /tasks — 创建任务
    // ================================================================
    @PostMapping
    public ResponseEntity<Map<String, String>> createTask() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F2: GET /tasks — 查询任务列表
    // F3: GET /tasks?status=xxx — 按状态过滤
    // ================================================================
    @GetMapping
    public ResponseEntity<Map<String, String>> listTasks() {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F4: GET /tasks/{id} — 获取单个任务
    // ================================================================
    @GetMapping("/{task_id}")
    public ResponseEntity<Map<String, String>> getTask(@PathVariable("task_id") String taskId) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F5: PATCH /tasks/{id}/status — 更新任务状态
    // ================================================================
    @PatchMapping("/{task_id}/status")
    public ResponseEntity<Map<String, String>> updateStatus(@PathVariable("task_id") String taskId) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F6: PATCH /tasks/{id} — 更新任务内容（title/description）
    // ================================================================
    @PatchMapping("/{task_id}")
    public ResponseEntity<Map<String, String>> updateTask(@PathVariable("task_id") String taskId) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }

    // ================================================================
    // F5: DELETE /tasks/{id} — 删除任务
    // ================================================================
    @DeleteMapping("/{task_id}")
    public ResponseEntity<Map<String, String>> deleteTask(@PathVariable("task_id") String taskId) {
        // TODO: implement
        return ResponseEntity.status(501).body(Map.of("error", "not implemented"));
    }
}
