package com.interview.schedule.storage;

import com.interview.schedule.models.ConflictResult;
import com.interview.schedule.models.Schedule;

import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class ScheduleStore {

    private static final Pattern DATE_PATTERN = Pattern.compile("^\\d{4}-\\d{2}-\\d{2}$");
    private static final Pattern TIME_PATTERN = Pattern.compile("^\\d{2}:\\d{2}$");

    private final Map<String, Schedule> schedules = new LinkedHashMap<>();
    private final AtomicLong idCounter = new AtomicLong(1);

    private static int timeToMinutes(String t) {
        if (!TIME_PATTERN.matcher(t).matches()) {
            throw new IllegalArgumentException("Invalid time format: " + t + ", expected HH:MM");
        }
        String[] parts = t.split(":");
        return Integer.parseInt(parts[0]) * 60 + Integer.parseInt(parts[1]);
    }

    private static String minutesToTime(int min) {
        return String.format("%02d:%02d", min / 60, min % 60);
    }

    public Schedule addSchedule(String title, String dateStr, String startTime, String endTime, String location) {
        if (!DATE_PATTERN.matcher(dateStr).matches()) {
            throw new IllegalArgumentException("Invalid date format: " + dateStr + ", expected YYYY-MM-DD");
        }
        int startMin = timeToMinutes(startTime);
        int endMin = timeToMinutes(endTime);
        if (startMin >= endMin) {
            throw new IllegalArgumentException("Start time (" + startTime + ") must be before end time (" + endTime + ")");
        }
        String id = String.valueOf(idCounter.getAndIncrement());
        Schedule schedule = new Schedule(id, title, dateStr, startTime, endTime, location);
        schedules.put(id, schedule);
        return schedule;
    }

    /**
     * 检查指定时段是否与已有日程冲突。
     * 【隐藏】相邻时段不算冲突（8:00-9:00 和 9:00-10:00 可以共存），使用 < 而非 <=。
     */
    public List<ConflictResult> checkConflict(String dateStr, String startTime, String endTime) {
        int startMin = timeToMinutes(startTime);
        int endMin = timeToMinutes(endTime);
        List<ConflictResult> conflicts = new ArrayList<>();
        for (Schedule s : schedules.values()) {
            if (!s.getDate().equals(dateStr)) continue;
            int sStart = timeToMinutes(s.getStartTime());
            int sEnd = timeToMinutes(s.getEndTime());
            if (startMin < sEnd && endMin > sStart) {
                int overlapStart = Math.max(startMin, sStart);
                int overlapEnd = Math.min(endMin, sEnd);
                conflicts.add(new ConflictResult(s.getId(), s.getTitle(), "new", "new",
                        minutesToTime(overlapStart), minutesToTime(overlapEnd)));
            }
        }
        return conflicts;
    }

    public List<Schedule> getSchedules(String dateStr) {
        List<Schedule> result = new ArrayList<>(schedules.values());
        if (dateStr != null) {
            result = result.stream().filter(s -> s.getDate().equals(dateStr)).collect(Collectors.toList());
        }
        result.sort(Comparator.comparing(Schedule::getDate).thenComparing(Schedule::getStartTime));
        return result;
    }

    public List<Map<String, String>> findFreeSlots(String dateStr, String start, String end) {
        List<Schedule> daySchedules = schedules.values().stream()
                .filter(s -> s.getDate().equals(dateStr))
                .sorted(Comparator.comparing(s -> timeToMinutes(s.getStartTime())))
                .collect(Collectors.toList());
        int current = timeToMinutes(start);
        int endMin = timeToMinutes(end);
        List<Map<String, String>> free = new ArrayList<>();
        for (Schedule s : daySchedules) {
            int sStart = timeToMinutes(s.getStartTime());
            int sEnd = timeToMinutes(s.getEndTime());
            if (current < sStart) {
                free.add(Map.of("start", minutesToTime(current), "end", minutesToTime(sStart)));
            }
            current = Math.max(current, sEnd);
        }
        if (current < endMin) {
            free.add(Map.of("start", minutesToTime(current), "end", minutesToTime(endMin)));
        }
        return free;
    }

    public boolean deleteSchedule(String scheduleId) {
        return schedules.remove(scheduleId) != null;
    }

    private static final ScheduleStore INSTANCE = new ScheduleStore();
    public static ScheduleStore getInstance() { return INSTANCE; }
}