package com.interview.shortener.models;

import java.util.List;

/** 短链列表响应 */
public record LinkList(List<LinkItem> links, int count) {
}
