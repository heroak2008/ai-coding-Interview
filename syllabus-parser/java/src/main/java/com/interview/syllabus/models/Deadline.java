package com.interview.syllabus.models;

public class Deadline {
    private final String title;
    private final String date;
    private final String course;
    private final String type;
    private final double weight;

    public Deadline(String title, String date, String course, String type, double weight) {
        this.title = title;
        this.date = date;
        this.course = course != null ? course : "";
        this.type = type != null ? type : "assignment";
        this.weight = weight;
    }

    public String getTitle() { return title; }
    public String getDate() { return date; }
    public String getCourse() { return course; }
    public String getType() { return type; }
    public double getWeight() { return weight; }
}