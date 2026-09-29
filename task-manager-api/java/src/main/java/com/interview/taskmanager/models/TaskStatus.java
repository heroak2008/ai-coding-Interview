package com.interview.taskmanager.models;

import com.fasterxml.jackson.annotation.JsonValue;

/** 任务状态枚举（JSON 值为 todo / in_progress / done） */
public enum TaskStatus {
    TODO("todo"),
    IN_PROGRESS("in_progress"),
    DONE("done");

    private final String value;

    TaskStatus(String value) {
        this.value = value;
    }

    @JsonValue
    public String value() {
        return value;
    }

    /** 按 JSON 值解析枚举，非法值抛出 IllegalArgumentException（由路由层转换为 400）。 */
    public static TaskStatus fromValue(String value) {
        for (TaskStatus status : values()) {
            if (status.value.equals(value)) {
                return status;
            }
        }
        throw new IllegalArgumentException("invalid status value: " + value);
    }
}
