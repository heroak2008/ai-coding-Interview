package com.interview.shortener.models;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * 短链项视图 — 路由层组装响应用。
 *
 * @param code       短码
 * @param url        原始 URL
 * @param shortUrl   短链地址（由请求的基础地址与短码拼接）
 * @param clicks     点击次数
 * @param ttlSeconds 设置的 TTL 秒数，无 TTL 为 null
 * @param createdAt  创建时间（ISO 8601）
 * @param expiresAt  过期时间（ISO 8601），无 TTL 为 null
 */
public record LinkItem(
        String code,
        String url,
        @JsonProperty("short_url") String shortUrl,
        int clicks,
        @JsonProperty("ttl_seconds") Integer ttlSeconds,
        @JsonProperty("created_at") String createdAt,
        @JsonProperty("expires_at") String expiresAt) {

    /** 由存储层条目快照 + 拼接好的 short_url 组装 LinkItem。 */
    public static LinkItem createLinkItem(String code, String url, String shortUrl, int clicks,
                                          Integer ttlSeconds, String createdAt, String expiresAt) {
        return new LinkItem(code, url, shortUrl, clicks, ttlSeconds, createdAt, expiresAt);
    }
}
