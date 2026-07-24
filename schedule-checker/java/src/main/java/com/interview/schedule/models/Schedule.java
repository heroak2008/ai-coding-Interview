package com.interview.schedule.models;

public class Schedule {
    private final String id;
    private final String title;
    private final String date;
    private final String startTime;
    private final String endTime;
    private final String location;

    public Schedule(String id, String title, String date, String startTime, String endTime, String location) {
        this.id = id;
        this.title = title;
        this.date = date;
        this.startTime = startTime;
        this.endTime = endTime;
        this.location = location != null ? location : "";
    }

    public String getId() { return id; }
    public String getTitle() { return title; }
    public String getDate() { return date; }
    public String getStartTime() { return startTime; }
    public String getEndTime() { return endTime; }
    public String getLocation() { return location; }
}