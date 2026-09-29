package com.interview.kvstore.models;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * 键元数据响应
 *
 * @param key                 键名
 * @param createdAt           创建时间（ISO 8601）
 * @param ttlSeconds          设置的 TTL 秒数，无 TTL 为 null
 * @param remainingTtlSeconds 剩余 TTL 秒数，无 TTL 为 null
 * @param sizeBytes           value 的 UTF-8 字节数
 */
public record KeyMeta(
        String key,
        @JsonProperty("created_at") String createdAt,
        @JsonProperty("ttl_seconds") Integer ttlSeconds,
        @JsonProperty("remaining_ttl_seconds") Double remainingTtlSeconds,
        @JsonProperty("size_bytes") int sizeBytes) {

    /** 组装 KeyMeta。 */
    public static KeyMeta createKeyMeta(String key, String createdAt, Integer ttlSeconds,
                                        Double remainingTtlSeconds, int sizeBytes) {
        return new KeyMeta(key, createdAt, ttlSeconds, remainingTtlSeconds, sizeBytes);
    }
}
