package com.interview.gpa.storage;

import com.interview.gpa.models.Course;
import com.interview.gpa.models.GPAReport;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.*;
import java.util.stream.Collectors;

public class GPAStore {

    private static final Map<String, Double> GRADE_POINTS = Map.of(
            "A", 4.0, "B", 3.0, "C", 2.0, "D", 1.0, "F", 0.0
    );

    private final List<Course> courses = new ArrayList<>();
    private final String dbPath;

    public GPAStore() {
        this.dbPath = null;
    }

    public GPAStore(String dbPath) {
        this.dbPath = dbPath;
        load();
    }

    private void load() {
        if (dbPath == null) return;
        Path p = Path.of(dbPath);
        if (!Files.exists(p)) return;
        String raw;
        try {
            raw = Files.readString(p);
        } catch (IOException e) {
            return;
        }
        Map<String, Object> data;
        try {
            data = SimpleJson.parseObject(raw);
        } catch (Exception e) {
            return;
        }
        Object coursesArr = data.getOrDefault("courses", new ArrayList<>());
        if (coursesArr instanceof List<?> list) {
            for (Object item : list) {
                if (item instanceof Map<?, ?> m) {
                    try {
                        String name = (String) m.get("name");
                        Number creditsNum = m.get("credits") instanceof Number n ? n : null;
                        String grade = (String) m.get("grade");
                        if (name == null || creditsNum == null || grade == null) continue;
                        double credits = creditsNum.doubleValue();
                        boolean isPassFail = m.get("is_pass_fail") instanceof Boolean b ? b : false;
                        String semester = m.get("semester") instanceof String s ? s : "";
                        courses.add(new Course(name, credits, grade, isPassFail, semester));
                    } catch (Exception e) {
                        continue;
                    }
                }
            }
        }
    }

    private void save() {
        if (dbPath == null) return;
        Path p = Path.of(dbPath);
        try {
            if (p.getParent() != null) {
                Files.createDirectories(p.getParent());
            }
        } catch (IOException e) {
            throw new RuntimeException("无法创建目录: " + p.getParent(), e);
        }
        StringBuilder sb = new StringBuilder();
        sb.append("{\n  \"courses\": [");
        for (int i = 0; i < courses.size(); i++) {
            Course c = courses.get(i);
            if (i > 0) sb.append(",");
            sb.append("\n    {\"name\": ").append(jsonStr(c.getName()))
              .append(", \"credits\": ").append(c.getCredits())
              .append(", \"grade\": ").append(jsonStr(c.getGrade()))
              .append(", \"is_pass_fail\": ").append(c.isPassFail())
              .append(", \"semester\": ").append(jsonStr(c.getSemester())).append("}");
        }
        sb.append("\n  ]\n}");
        Path tmp = Path.of(dbPath + ".tmp");
        try {
            Files.writeString(tmp, sb.toString());
            Files.move(tmp, p, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (IOException e) {
            throw new RuntimeException("无法写入文件: " + dbPath, e);
        }
    }

    private static String jsonStr(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"")
                       .replace("\n", "\\n").replace("\r", "\\r") + "\"";
    }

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
        save();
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
            if (existing == null || c.getGrade().compareTo(existing.getGrade()) > 0) {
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

    static class SimpleJson {
        private final String input;
        private int pos;

        private SimpleJson(String input) {
            this.input = input;
            this.pos = 0;
        }

        static Map<String, Object> parseObject(String input) {
            SimpleJson p = new SimpleJson(input);
            p.skipWs();
            return p.readObject();
        }

        private void skipWs() {
            while (pos < input.length() && Character.isWhitespace(input.charAt(pos))) pos++;
        }

        private Map<String, Object> readObject() {
            expect('{');
            Map<String, Object> map = new LinkedHashMap<>();
            skipWs();
            if (pos < input.length() && input.charAt(pos) == '}') { pos++; return map; }
            while (true) {
                skipWs();
                String key = readString();
                skipWs();
                expect(':');
                skipWs();
                Object value = readValue();
                map.put(key, value);
                skipWs();
                if (pos < input.length() && input.charAt(pos) == ',') { pos++; continue; }
                if (pos < input.length() && input.charAt(pos) == '}') { pos++; break; }
                throw new RuntimeException("Expected ',' or '}' at pos " + pos);
            }
            return map;
        }

        private List<Object> readArray() {
            expect('[');
            List<Object> list = new ArrayList<>();
            skipWs();
            if (pos < input.length() && input.charAt(pos) == ']') { pos++; return list; }
            while (true) {
                skipWs();
                list.add(readValue());
                skipWs();
                if (pos < input.length() && input.charAt(pos) == ',') { pos++; continue; }
                if (pos < input.length() && input.charAt(pos) == ']') { pos++; return list; }
                throw new RuntimeException("Expected ',' or ']' at pos " + pos);
            }
        }

        private Object readValue() {
            skipWs();
            char c = input.charAt(pos);
            if (c == '"') return readString();
            if (c == '{') return readObject();
            if (c == '[') return readArray();
            if (c == 'n') { pos += 4; return null; }
            if (c == 't') { pos += 4; return true; }
            if (c == 'f') { pos += 5; return false; }
            return readNumber();
        }

        private Number readNumber() {
            int start = pos;
            if (input.charAt(pos) == '-') pos++;
            while (pos < input.length() && (Character.isDigit(input.charAt(pos)) || input.charAt(pos) == '.')) pos++;
            String s = input.substring(start, pos);
            if (s.contains(".")) return Double.parseDouble(s);
            return Long.parseLong(s);
        }

        private String readString() {
            expect('"');
            StringBuilder sb = new StringBuilder();
            while (pos < input.length()) {
                char c = input.charAt(pos);
                if (c == '"') { pos++; return sb.toString(); }
                if (c == '\\') {
                    pos++;
                    char esc = input.charAt(pos);
                    switch (esc) {
                        case '"' -> sb.append('"');
                        case '\\' -> sb.append('\\');
                        case 'n' -> sb.append('\n');
                        case 'r' -> sb.append('\r');
                        case 't' -> sb.append('\t');
                        default -> sb.append(esc);
                    }
                    pos++;
                } else {
                    sb.append(c);
                    pos++;
                }
            }
            throw new RuntimeException("Unterminated string");
        }

        private void expect(char c) {
            skipWs();
            if (pos >= input.length() || input.charAt(pos) != c)
                throw new RuntimeException("Expected '" + c + "' at pos " + pos);
            pos++;
        }
    }
}