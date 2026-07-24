package com.interview.gpa.storage;

import com.interview.gpa.models.Course;
import com.interview.gpa.models.GPAReport;

import java.util.*;
import java.util.stream.Collectors;

public class GPAStore {

    private static final Map<String, Double> GRADE_POINTS = Map.of(
            "A", 4.0, "B", 3.0, "C", 2.0, "D", 1.0, "F", 0.0
    );

    private final List<Course> courses = new ArrayList<>();

    public Course addCourse(String name, double credits, String grade, boolean isPassFail, String semester) {
        grade = grade.toUpperCase();
        if (!GRADE_POINTS.containsKey(grade)) {
            throw new IllegalArgumentException("Invalid grade: " + grade);
        }
        if (credits <= 0) {
            throw new IllegalArgumentException("Credits must be positive, got " + credits);
        }
        Course course = new Course(name, credits, grade, isPassFail, semester);
        courses.add(course);
        return course;
    }

    /**
     * 计算加权平均 GPA。
     * 【隐藏】isPassFail=true 的课程不参与 GPA 计算。
     * 【隐藏】同名课程只取最高成绩（重修场景）。
     */
    public GPAReport calcGPA(String semester) {
        List<Course> eligible = courses.stream()
                .filter(c -> !c.isPassFail())
                .filter(c -> semester == null || c.getSemester().equals(semester))
                .collect(Collectors.toList());

        Map<String, Course> best = new LinkedHashMap<>();
        for (Course c : eligible) {
            Course existing = best.get(c.getName());
            if (existing == null || GRADE_POINTS.get(c.getGrade()) > GRADE_POINTS.get(existing.getGrade())) {
                best.put(c.getName(), c);
            }
        }

        List<Course> unique = new ArrayList<>(best.values());
        if (unique.isEmpty()) {
            return new GPAReport(0.0, 0.0, 0);
        }

        double totalPoints = unique.stream()
                .mapToDouble(c -> c.getCredits() * GRADE_POINTS.get(c.getGrade()))
                .sum();
        double totalCredits = unique.stream()
                .mapToDouble(Course::getCredits)
                .sum();
        double gpa = Math.round(totalPoints / totalCredits * 100.0) / 100.0;
        return new GPAReport(gpa, totalCredits, unique.size());
    }

    public List<Course> getCourses(String semester) {
        if (semester != null) {
            return courses.stream().filter(c -> c.getSemester().equals(semester)).collect(Collectors.toList());
        }
        return new ArrayList<>(courses);
    }

    public GPAReport predictGPA(List<Course> plannedCourses) {
        GPAStore temp = new GPAStore();
        temp.courses.addAll(this.courses);
        for (Course pc : plannedCourses) {
            temp.addCourse(pc.getName(), pc.getCredits(), pc.getGrade(), pc.isPassFail(), pc.getSemester());
        }
        return temp.calcGPA(null);
    }

    public List<String> listSemesters() {
        return courses.stream()
                .map(Course::getSemester)
                .filter(s -> s != null && !s.isEmpty())
                .distinct()
                .sorted()
                .collect(Collectors.toList());
    }

    public static Map<String, Double> getGradePoints() { return GRADE_POINTS; }

    private static final GPAStore INSTANCE = new GPAStore();
    public static GPAStore getInstance() { return INSTANCE; }
}