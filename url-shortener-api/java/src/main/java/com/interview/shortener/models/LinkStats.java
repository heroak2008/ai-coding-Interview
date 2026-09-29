package com.interview.shortener.models;

import com.fasterxml.jackson.annotation.JsonProperty;

/** 短链点击统计响应 */
public record LinkStats(
        String code,
        String url,
        int clicks,
        @JsonProperty("created_at") String createdAt) {
}
