package com.interview.taskmanager.models;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

/** 任务模型 */
public class Task {

    private final String id;
    private String title;
    private String description;
    private TaskStatus status;
    private final OffsetDateTime createdAt;
    private OffsetDateTime updatedAt;

    public Task(String id, String title, String description, TaskStatus status,
                OffsetDateTime createdAt, OffsetDateTime updatedAt) {
        this.id = id;
        this.title = title;
        this.description = description;
        this.status = status;
        this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    /** 以给定标题创建新任务（id 自动生成，status 默认为 todo）。 */
    public static Task newTask(String title, String description) {
        OffsetDateTime now = OffsetDateTime.now(ZoneOffset.UTC);
        return new Task(UUID.randomUUID().toString(), title, description,
                TaskStatus.TODO, now, now);
    }

    public String getId() {
        return id;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }

    public TaskStatus getStatus() {
        return status;
    }

    public void setStatus(TaskStatus status) {
        this.status = status;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }

    public OffsetDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(OffsetDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }
}
