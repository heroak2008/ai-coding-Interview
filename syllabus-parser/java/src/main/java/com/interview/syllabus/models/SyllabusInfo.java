package com.interview.syllabus.models;

import java.util.ArrayList;
import java.util.List;

public class SyllabusInfo {
    private final String courseName;
    private final String rawText;
    private String instructor = "";
    private final List<Deadline> deadlines = new ArrayList<>();

    public SyllabusInfo(String courseName, String rawText) {
        this.courseName = courseName != null ? courseName : "";
        this.rawText = rawText;
    }

    public String getCourseName() { return courseName; }
    public String getRawText() { return rawText; }
    public String getInstructor() { return instructor; }
    public void setInstructor(String instructor) { this.instructor = instructor; }
    public List<Deadline> getDeadlines() { return deadlines; }
}