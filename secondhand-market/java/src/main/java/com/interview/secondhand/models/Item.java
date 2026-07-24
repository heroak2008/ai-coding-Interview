package com.interview.secondhand.models;

import java.time.Instant;

public class Item {
    private String id;
    private String title;
    private double price;
    private ItemStatus status;
    private String reservedBy;
    private Instant createdAt;
    private Instant updatedAt;

    public Item() {}

    public Item(String id, String title, double price, ItemStatus status,
                String reservedBy, Instant createdAt, Instant updatedAt) {
        this.id = id;
        this.title = title;
        this.price = price;
        this.status = status;
        this.reservedBy = reservedBy;
        this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    public String getId() { return id; }
    public void setId(String id) { this.id = id; }
    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }
    public double getPrice() { return price; }
    public void setPrice(double price) { this.price = price; }
    public ItemStatus getStatus() { return status; }
    public void setStatus(ItemStatus status) { this.status = status; }
    public String getReservedBy() { return reservedBy; }
    public void setReservedBy(String reservedBy) { this.reservedBy = reservedBy; }
    public Instant getCreatedAt() { return createdAt; }
    public void setCreatedAt(Instant createdAt) { this.createdAt = createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(Instant updatedAt) { this.updatedAt = updatedAt; }
}