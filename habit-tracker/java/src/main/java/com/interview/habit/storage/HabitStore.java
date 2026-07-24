package com.interview.habit.storage;

import com.interview.habit.models.CheckIn;
import com.interview.habit.models.Habit;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

public class HabitStore {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    private final Map<String, Habit> habits = new LinkedHashMap<>();
    private final List<CheckIn> checkins = new ArrayList<>();

    private static String localDateStr(LocalDate d) {
        return (d != null ? d : LocalDate.now()).format(FMT);
    }

    public Habit addHabit(String name, int targetDays) {
        if (habits.containsKey(name)) {
            throw new IllegalArgumentException("Habit '" + name + "' already exists");
        }
        Habit habit = new Habit(name, targetDays, localDateStr(null));
        habits.put(name, habit);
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
     * 【隐藏】完成率分母是从创建日到今天的天数，而非targetDays
     */
    public double completionRate(String habitName) {
        if (!habits.containsKey(habitName)) {
            throw new IllegalArgumentException("Habit '" + habitName + "' not found");
        }
        Habit habit = habits.get(habitName);
        LocalDate created = LocalDate.parse(habit.getCreatedAt(), FMT);
        LocalDate today = LocalDate.now();
        long totalDays = java.time.temporal.ChronoUnit.DAYS.between(created, today) + 1;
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
}