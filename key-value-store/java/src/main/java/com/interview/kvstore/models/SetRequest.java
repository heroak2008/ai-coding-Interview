package com.interview.kvstore.models;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;

/** 设置键值的请求体 */
public record SetRequest(
        @NotBlank(message = "key must not be empty") String key,
        String value,
        @JsonProperty("ttl_seconds") @Min(value = 1, message = "ttl_seconds must be >= 1") Integer ttlSeconds) {
}
