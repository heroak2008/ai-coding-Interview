package com.interview.shortener.storage;

import org.springframework.stereotype.Component;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 内存短链存储层
 *
 * 提供完整的短链操作：创建（含短码生成与冲突检测）、解析（点击计数）、
 * TTL 过期、更新与删除，线程安全。已完整实现，无需修改。
 *
 * 测试支持：SHORTENER_SEED 环境变量可注入确定性短码起点（非负整数）。
 * 设置后短码计数器从该值起步逐次 +1（base62 编码，字母在前数字在后），
 * 短码序列可预期；未设置时默认 62^5（首个短码 baaaaa，保持 6 位）。
 * 服务端另提供 PUT /__test__/seed 端点供 HTTP 验收测试在运行时重置起点。
 */

/** base62 字母表（字母在前数字在后）。 */
final class Base62 {

    static final String ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";

    private Base62() {
    }

    /** 将非负整数编码为 base62 字符串（高位在前，0 编码为 "a"）。 */
    static String encode(long value) {
        if (value == 0) {
            return ALPHABET.substring(0, 1);
        }
        StringBuilder digits = new StringBuilder();
        long remaining = value;
        while (remaining > 0) {
            int remainder = (int) (remaining % ALPHABET.length());
            digits.append(ALPHABET.charAt(remainder));
            remaining /= ALPHABET.length();
        }
        return digits.reverse().toString();
    }
}

@Component
public class LinkStore {

    /** 条目快照 — 供路由层组装响应，避免暴露内部可变结构。 */
    public record EntrySnapshot(String code, String url, boolean custom, int clicks,
                                Integer ttlSeconds, String createdAt, String expiresAt) {
    }

    private static final class Entry {
        String code;
        String url;
        boolean custom;
        int clicks;
        Integer ttlSeconds;
        String createdAt;
        String expiresAt;
    }

    static final int CODE_LENGTH = 6;
    /** 默认起点 62^5：保证默认序列首个短码即为 6 位（baaaaa）。 */
    static final long DEFAULT_SEED = (long) Math.pow(Base62.ALPHABET.length(), CODE_LENGTH - 1);

    private final Map<String, Entry> data = new HashMap<>();
    private long counter = initialCounter();

    /** 短码计数器起点：SHORTENER_SEED 环境变量（非负整数），未设置或非法用默认值。 */
    private static long initialCounter() {
        String raw = System.getenv("SHORTENER_SEED");
        if (raw == null || raw.isEmpty()) {
            return DEFAULT_SEED;
        }
        try {
            long seed = Long.parseLong(raw);
            return seed >= 0 ? seed : DEFAULT_SEED;
        } catch (NumberFormatException e) {
            return DEFAULT_SEED;
        }
    }

    private static String format(OffsetDateTime time) {
        return time.format(DateTimeFormatter.ISO_OFFSET_DATE_TIME);
    }

    /** 创建短链。返回完整条目；custom_code 已被占用（未过期）时返回 null。 */
    public synchronized EntrySnapshot create(String url, String customCode, Integer ttlSeconds) {
        String code;
        if (customCode != null) {
            Entry existing = data.get(customCode);
            if (existing != null && !isExpired(existing)) {
                return null;
            }
            code = customCode;
        } else {
            code = nextCode();
        }
        Entry entry = newEntry(code, url, customCode != null, ttlSeconds);
        data.put(code, entry);
        return snapshot(entry);
    }

    /** 解析短码：点击数 +1 并返回原始 URL。不存在或已过期返回 null。 */
    public synchronized String resolve(String code) {
        Entry entry = data.get(code);
        if (entry == null) {
            return null;
        }
        if (isExpired(entry)) {
            data.remove(code);
            return null;
        }
        entry.clicks++;
        return entry.url;
    }

    /**
     * 获取完整条目（不增加点击数）。不存在或已过期返回 null。
     *
     * 当路由层需要返回完整 LinkItem 时，应使用本方法，
     * 不要直接访问内部数据结构（会绕过锁并耦合内部结构）。
     */
    public synchronized EntrySnapshot get(String code) {
        Entry entry = data.get(code);
        if (entry == null) {
            return null;
        }
        if (isExpired(entry)) {
            data.remove(code);
            return null;
        }
        return snapshot(entry);
    }

    /**
     * 更新原始 URL 或 TTL（部分更新）。返回更新后的完整条目；不存在返回 null。
     *
     * created_at 保持不变；传入 ttl_seconds 时基于当前时间重算 expires_at。
     */
    public synchronized EntrySnapshot update(String code, String url, Integer ttlSeconds) {
        Entry entry = data.get(code);
        if (entry == null) {
            return null;
        }
        if (isExpired(entry)) {
            data.remove(code);
            return null;
        }
        if (url != null) {
            entry.url = url;
        }
        if (ttlSeconds != null) {
            entry.ttlSeconds = ttlSeconds;
            entry.expiresAt = format(OffsetDateTime.now(ZoneOffset.UTC).plusSeconds(ttlSeconds));
        }
        return snapshot(entry);
    }

    /** 删除短链。返回 true 表示存在，false 表示不存在。 */
    public synchronized boolean delete(String code) {
        return data.remove(code) != null;
    }

    /** 列出所有未过期的短链条目。 */
    public synchronized List<EntrySnapshot> list() {
        data.entrySet().removeIf(e -> isExpired(e.getValue()));
        List<EntrySnapshot> result = new ArrayList<>();
        for (Entry entry : data.values()) {
            result.add(snapshot(entry));
        }
        return result;
    }

    /** 检查短码是否存在（未过期）。 */
    public synchronized boolean exists(String code) {
        return get(code) != null;
    }

    /**
     * 重置短码计数器起点（供 PUT /__test__/seed 测试端点使用）。
     *
     * seed 为 null 时恢复 SHORTENER_SEED 环境变量/默认起点。返回重置后的起点。
     */
    public synchronized long reseed(Long seed) {
        counter = seed == null ? initialCounter() : seed;
        return counter;
    }

    /** 清空所有短链（测试支持）。 */
    public synchronized void flush() {
        data.clear();
    }

    /** 生成下一个顺序短码（调用方需持有锁）。 */
    private String nextCode() {
        String code = Base62.encode(counter);
        counter++;
        return code;
    }

    private static Entry newEntry(String code, String url, boolean custom, Integer ttlSeconds) {
        OffsetDateTime now = OffsetDateTime.now(ZoneOffset.UTC);
        Entry entry = new Entry();
        entry.code = code;
        entry.url = url;
        entry.custom = custom;
        entry.clicks = 0;
        entry.ttlSeconds = ttlSeconds;
        entry.createdAt = format(now);
        entry.expiresAt = ttlSeconds != null ? format(now.plusSeconds(ttlSeconds)) : null;
        return entry;
    }

    private static EntrySnapshot snapshot(Entry entry) {
        return new EntrySnapshot(entry.code, entry.url, entry.custom, entry.clicks,
                entry.ttlSeconds, entry.createdAt, entry.expiresAt);
    }

    /** 检查条目是否过期。 */
    private static boolean isExpired(Entry entry) {
        if (entry.expiresAt == null) {
            return false;
        }
        return OffsetDateTime.parse(entry.expiresAt).isBefore(OffsetDateTime.now(ZoneOffset.UTC));
    }
}
