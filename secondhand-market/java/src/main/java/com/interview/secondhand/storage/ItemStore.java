package com.interview.secondhand.storage;

import com.interview.secondhand.models.Item;
import com.interview.secondhand.models.ItemStatus;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

@Component
public class ItemStore {

    private static final Set<String> VALID_TRANSITIONS = Set.of(
            "AVAILABLE->RESERVED", "RESERVED->SOLD", "RESERVED->AVAILABLE"
    );

    private final Map<String, Item> items = new ConcurrentHashMap<>();
    private final AtomicLong idCounter = new AtomicLong(1);

    public Item createItem(String title, double price) {
        if (price <= 0) {
            throw new IllegalArgumentException("Price must be positive, got " + price);
        }
        String id = String.valueOf(idCounter.getAndIncrement());
        Instant now = Instant.now();
        Item item = new Item(id, title, price, ItemStatus.AVAILABLE, null, now, now);
        items.put(id, item);
        return item;
    }

    public Item getItem(String itemId) {
        return items.get(itemId);
    }

    public List<Item> listItems(ItemStatus status) {
        if (status != null) {
            return items.values().stream().filter(i -> i.getStatus() == status).toList();
        }
        return new ArrayList<>(items.values());
    }

    /**
     * 转换商品状态。
     * 【隐藏】只允许合法转换路径：AVAILABLE→RESERVED, RESERVED→SOLD, RESERVED→AVAILABLE。
     * 【隐藏】转换后自动刷新 updatedAt。
     * 【隐藏】RESERVED 状态超过 30 分钟自动回到 AVAILABLE（由 checkReservationTimeout 触发）。
     */
    public Item transitionStatus(String itemId, ItemStatus newStatus, String reservedBy) {
        Item item = items.get(itemId);
        if (item == null) {
            throw new IllegalArgumentException("Item '" + itemId + "' not found");
        }
        checkReservationTimeout(item);
        String key = item.getStatus().name() + "->" + newStatus.name();
        if (!VALID_TRANSITIONS.contains(key)) {
            throw new IllegalArgumentException(
                    "Cannot transition from " + item.getStatus().name() + " to " + newStatus.name());
        }
        item.setStatus(newStatus);
        item.setUpdatedAt(Instant.now());
        if (newStatus == ItemStatus.RESERVED) {
            item.setReservedBy(reservedBy);
        } else if (newStatus == ItemStatus.AVAILABLE) {
            item.setReservedBy(null);
        }
        return item;
    }

    public boolean deleteItem(String itemId) {
        Item item = items.get(itemId);
        if (item == null) return false;
        if (item.getStatus() != ItemStatus.AVAILABLE) {
            throw new IllegalArgumentException("Cannot delete item in " + item.getStatus().name() + " status");
        }
        items.remove(itemId);
        return true;
    }

    private void checkReservationTimeout(Item item) {
        if (item.getStatus() == ItemStatus.RESERVED) {
            Duration elapsed = Duration.between(item.getUpdatedAt(), Instant.now());
            if (elapsed.toMinutes() > 30) {
                item.setStatus(ItemStatus.AVAILABLE);
                item.setReservedBy(null);
            }
        }
    }
}