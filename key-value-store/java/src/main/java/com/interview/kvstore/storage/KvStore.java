package com.interview.kvstore.storage;

import org.springframework.stereotype.Component;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 内存键值存储层
 *
 * 提供完整的键值操作，支持 TTL 过期和线程安全。已完整实现，无需修改。
 *
 * 测试支持：KV_CLOCK 环境变量可注入确定性时钟（Unix 秒，整数或浮点）。
 * 设置后存储层的"当前时间"取该值而非真实时钟，TTL 相关测试无需 sleep
 * 即可精确控制时间推进。服务端另提供 PUT /__test__/clock 端点供 HTTP
 * 验收测试在运行时调整该值（JVM 环境变量不可变，运行时注入通过
 * {@link #setClockOverride} 实现，语义与 Python/Node 版一致）。
 */

@Component
public class KvStore {

    /** 条目快照 — 供路由层组装响应，避免暴露内部可变结构。 */
    public record EntrySnapshot(String value, Integer ttlSeconds, String createdAt, String expiresAt) {
    }

    private static final class Entry {
        String value;
        Integer ttlSeconds;
        String createdAt;
        String expiresAt;
    }

    /** 时钟覆盖值（Unix 秒）。null 表示使用真实时钟。启动时读一次 KV_CLOCK。 */
    private static volatile Double clockOverride = parseEnvClock();

    private final Map<String, Entry> data = new HashMap<>();

    private static Double parseEnvClock() {
        String raw = System.getenv("KV_CLOCK");
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        try {
            double value = Double.parseDouble(raw);
            return Double.isFinite(value) ? value : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** 当前时间。KV_CLOCK 注入时取其值（Unix 秒）。 */
    public static OffsetDateTime now() {
        Double fake = clockOverride;
        if (fake != null) {
            return Instant.ofEpochMilli((long) (fake * 1000)).atOffset(ZoneOffset.UTC);
        }
        return OffsetDateTime.now(ZoneOffset.UTC);
    }

    /** 注入/清除确定性时钟（供 PUT /__test__/clock 使用）。null 恢复真实时钟。 */
    public static void setClockOverride(Double unixSeconds) {
        clockOverride = unixSeconds;
    }

    /** 当前注入的时钟值（Unix 秒），未注入返回 null。 */
    public static Double clockOverrideValue() {
        return clockOverride;
    }

    private static String format(OffsetDateTime time) {
        return time.format(DateTimeFormatter.ISO_OFFSET_DATE_TIME);
    }

    /** 存储键值对。返回 created_at ISO 字符串。 */
    public synchronized String set(String key, String value, Integer ttlSeconds) {
        OffsetDateTime now = now();
        Entry entry = new Entry();
        entry.value = value;
        entry.ttlSeconds = ttlSeconds;
        entry.createdAt = format(now);
        entry.expiresAt = ttlSeconds != null
                ? format(now.plusSeconds(ttlSeconds))
                : null;
        data.put(key, entry);
        return entry.createdAt;
    }

    /** 获取键值。过期返回 null。 */
    public synchronized String get(String key) {
        Entry entry = data.get(key);
        if (entry == null) {
            return null;
        }
        if (isExpired(entry)) {
            data.remove(key);
            return null;
        }
        return entry.value;
    }

    /**
     * 获取完整条目（value / ttl_seconds / created_at），过期返回 null。
     *
     * 当路由层需要返回完整 KVItem 而不仅是 value 时，应使用本方法，
     * 不要直接访问内部数据结构（会绕过锁并耦合内部结构）。
     */
    public synchronized EntrySnapshot getEntry(String key) {
        Entry entry = data.get(key);
        if (entry == null) {
            return null;
        }
        if (isExpired(entry)) {
            data.remove(key);
            return null;
        }
        return new EntrySnapshot(entry.value, entry.ttlSeconds, entry.createdAt, entry.expiresAt);
    }

    /** 删除键。返回 true 表示存在，false 表示不存在。 */
    public synchronized boolean delete(String key) {
        return data.remove(key) != null;
    }

    /** 列出所有未过期的键，可选前缀过滤（传 null 返回全部）。 */
    public synchronized List<String> keys(String prefix) {
        data.entrySet().removeIf(e -> isExpired(e.getValue()));
        List<String> result = new ArrayList<>(data.keySet());
        if (prefix != null) {
            result.removeIf(k -> !k.startsWith(prefix));
        }
        return result;
    }

    /** 检查键是否存在（未过期）。 */
    public synchronized boolean exists(String key) {
        return get(key) != null;
    }

    /** 清空所有键。 */
    public synchronized void flush() {
        data.clear();
    }

    /** 检查条目是否过期。 */
    private static boolean isExpired(Entry entry) {
        if (entry.expiresAt == null) {
            return false;
        }
        OffsetDateTime expiresAt = OffsetDateTime.parse(entry.expiresAt);
        return expiresAt.isBefore(now());
    }
}
