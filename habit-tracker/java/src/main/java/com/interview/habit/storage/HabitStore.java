package com.interview.habit.storage;

import com.interview.habit.models.CheckIn;
import com.interview.habit.models.Habit;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

public class HabitStore {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    private final Map<String, Habit> habits = new LinkedHashMap<>();
    private final List<CheckIn> checkins = new ArrayList<>();
    private final String dbPath;

    private static String localDateStr(LocalDate d) {
        return (d != null ? d : LocalDate.now()).format(FMT);
    }

    public HabitStore() {
        this.dbPath = null;
    }

    public HabitStore(String dbPath) {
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
        Object habitsArr = data.getOrDefault("habits", new ArrayList<>());
        if (habitsArr instanceof List<?> list) {
            for (Object item : list) {
                if (item instanceof Map<?, ?> m) {
                    try {
                        String name = (String) m.get("name");
                        if (name == null) continue;
                        int targetDays = m.get("target_days") instanceof Number n ? n.intValue() : 30;
                        String createdAt = m.get("created_at") instanceof String s ? s : LocalDate.now().format(FMT);
                        habits.put(name, new Habit(name, targetDays, createdAt));
                    } catch (Exception e) {
                        continue;
                    }
                }
            }
        }
        Object checkinsArr = data.getOrDefault("checkins", new ArrayList<>());
        if (checkinsArr instanceof List<?> list) {
            for (Object item : list) {
                if (item instanceof Map<?, ?> m) {
                    try {
                        String habitName = (String) m.get("habit_name");
                        String date = (String) m.get("date");
                        if (habitName == null || date == null) continue;
                        String note = m.get("note") instanceof String s ? s : "";
                        checkins.add(new CheckIn(habitName, date, note));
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
        sb.append("{\n  \"habits\": [");
        List<Habit> habitList = new ArrayList<>(habits.values());
        for (int i = 0; i < habitList.size(); i++) {
            Habit h = habitList.get(i);
            if (i > 0) sb.append(",");
            sb.append("\n    {\"name\": ").append(jsonStr(h.getName()))
              .append(", \"target_days\": ").append(h.getTargetDays())
              .append(", \"created_at\": ").append(jsonStr(h.getCreatedAt())).append("}");
        }
        sb.append("\n  ],\n  \"checkins\": [");
        for (int i = 0; i < checkins.size(); i++) {
            CheckIn c = checkins.get(i);
            if (i > 0) sb.append(",");
            sb.append("\n    {\"habit_name\": ").append(jsonStr(c.getHabitName()))
              .append(", \"date\": ").append(jsonStr(c.getDate()))
              .append(", \"note\": ").append(jsonStr(c.getNote())).append("}");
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

    public Habit addHabit(String name, int targetDays) {
        if (habits.containsKey(name)) {
            throw new IllegalArgumentException("Habit '" + name + "' already exists");
        }
        Habit habit = new Habit(name, targetDays, localDateStr(null));
        habits.put(name, habit);
        save();
        return habit;
    }

    /**
     * 【隐藏】同一天同一习惯重复打卡抛 IllegalArgumentException
     */
    public CheckIn checkin(String habitName, String dateStr, String note) {
        if (!habits.containsKey(habitName)) {
            throw new IllegalArgumentException("Habit '" + habitName + "' not found");
        }
        String date = (dateStr != null) ? dateStr : localDateStr(null);
        for (CheckIn ci : checkins) {
            if (ci.getHabitName().equals(habitName) && ci.getDate().equals(date)) {
                throw new IllegalArgumentException("Already checked in '" + habitName + "' on " + date);
            }
        }
        CheckIn entry = new CheckIn(habitName, date, note);
        checkins.add(entry);
        save();
        return entry;
    }

    /**
     * 【隐藏】今天未打卡不算断
     * 【隐藏】中间断一天streak归零重新计算
     */
    public int calcStreak(String habitName) {
        if (!habits.containsKey(habitName)) {
            throw new IllegalArgumentException("Habit '" + habitName + "' not found");
        }
        Set<String> dates = checkins.stream()
                .filter(ci -> ci.getHabitName().equals(habitName))
                .map(CheckIn::getDate)
                .collect(Collectors.toCollection(TreeSet::new));
        if (dates.isEmpty()) return 0;

        LocalDate today = LocalDate.now();
        String todayStr = localDateStr(today);
        String yesterdayStr = localDateStr(today.minusDays(1));

        LocalDate checkDate;
        if (dates.contains(todayStr)) {
            checkDate = today;
        } else if (dates.contains(yesterdayStr)) {
            checkDate = today.minusDays(1);
        } else {
            return 0;
        }

        int streak = 0;
        while (dates.contains(localDateStr(checkDate))) {
            streak++;
            checkDate = checkDate.minusDays(1);
        }
        return streak;
    }

    public List<CheckIn> getCheckins(String habitName, String startDate, String endDate) {
        if (!habits.containsKey(habitName)) {
            throw new IllegalArgumentException("Habit '" + habitName + "' not found");
        }
        return checkins.stream()
                .filter(ci -> ci.getHabitName().equals(habitName))
                .filter(ci -> startDate == null || ci.getDate().compareTo(startDate) >= 0)
                .filter(ci -> endDate == null || ci.getDate().compareTo(endDate) <= 0)
                .sorted(Comparator.comparing(CheckIn::getDate))
                .collect(Collectors.toList());
    }

    /**
     * 打卡密度 = 打卡天数 / 天数。
     */
    public double checkinDensity(String habitName) {
        if (!habits.containsKey(habitName)) {
            throw new IllegalArgumentException("Habit '" + habitName + "' not found");
        }
        Habit habit = habits.get(habitName);
        long totalDays = habit.getTargetDays();
        if (totalDays <= 0) return 0.0;
        long checked = checkins.stream()
                .filter(ci -> ci.getHabitName().equals(habitName))
                .map(CheckIn::getDate)
                .distinct()
                .count();
        return (double) checked / totalDays;
    }

    public List<Habit> listHabits() {
        return new ArrayList<>(habits.values());
    }

    private static final HabitStore INSTANCE = new HabitStore();
    public static HabitStore getInstance() { return INSTANCE; }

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
