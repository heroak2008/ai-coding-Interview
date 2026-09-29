package com.interview.kvstore.models;

import java.util.List;

/** 键列表响应 */
public record KeyList(List<String> keys, int count) {
}
