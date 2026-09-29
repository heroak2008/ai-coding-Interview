package com.interview.taskmanager.models;

import com.fasterxml.jackson.annotation.JsonProperty;

/** 创建任务的请求体 */
public record CreateTaskRequest(
        String title,
        @JsonProperty(value = "description", defaultValue = "") String description) {
}
