package com.interview.kvstore.models;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * 键值项视图 — 路由层组装响应用。
 *
 * @param key        键名
 * @param value      值
 * @param ttlSeconds 设置的 TTL 秒数，无 TTL 为 null
 * @param createdAt  创建时间（ISO 8601）
 */
public record KvItem(
        String key,
        String value,
        @JsonProperty("ttl_seconds") Integer ttlSeconds,
        @JsonProperty("created_at") String createdAt) {

    /** 由存储层条目快照组装 KVItem。 */
    public static KvItem createKvItem(String key, String value, Integer ttlSeconds, String createdAt) {
        return new KvItem(key, value, ttlSeconds, createdAt);
    }
}
