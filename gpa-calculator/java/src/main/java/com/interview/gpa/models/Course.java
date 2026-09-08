package com.interview.gpa.models;

public class Course {
    private final String name;
    private final double credits;
    private final String grade;
    private final boolean isPassFail;
    private final String semester;

    public Course(String name, double credits, String grade, boolean isPassFail, String semester) {
        this.name = name;
        this.credits = credits;
        this.grade = grade.toUpperCase();
        this.isPassFail = isPassFail;
        this.semester = semester != null ? semester : "";
    }

    public String getName() { return name; }
    public double getCredits() { return credits; }
    public String getGrade() { return grade; }
    public boolean isPassFail() { return isPassFail; }
    public String getSemester() { return semester; }
}