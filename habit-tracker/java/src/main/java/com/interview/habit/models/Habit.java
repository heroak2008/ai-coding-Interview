package com.interview.habit.models;

public class Habit {
    private final String name;
    private final int targetDays;
    private final String createdAt;

    public Habit(String name, int targetDays, String createdAt) {
        this.name = name;
        this.targetDays = targetDays;
        this.createdAt = createdAt;
    }

    public String getName() { return name; }
    public int getTargetDays() { return targetDays; }
    public String getCreatedAt() { return createdAt; }
}