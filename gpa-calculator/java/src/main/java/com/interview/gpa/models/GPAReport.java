package com.interview.gpa.models;

import java.util.List;

public class GPAReport {
    private final double gpa;
    private final double totalCredits;
    private final int totalCourses;

    public GPAReport(double gpa, double totalCredits, int totalCourses) {
        this.gpa = gpa;
        this.totalCredits = totalCredits;
        this.totalCourses = totalCourses;
    }

    public double getGpa() { return gpa; }
    public double getTotalCredits() { return totalCredits; }
    public int getTotalCourses() { return totalCourses; }
}