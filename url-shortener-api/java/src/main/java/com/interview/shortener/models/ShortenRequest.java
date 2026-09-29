package com.interview.shortener.models;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

/** 创建短链的请求体 */
public record ShortenRequest(
        @NotBlank(message = "url must not be empty") String url,
        @JsonProperty("custom_code")
        @Pattern(regexp = "^[A-Za-z0-9_-]{4,16}$", message = "custom_code must be 4-16 chars of [A-Za-z0-9_-]")
        String customCode,
        @JsonProperty("ttl_seconds") @Min(value = 1, message = "ttl_seconds must be >= 1") Integer ttlSeconds) {
}
