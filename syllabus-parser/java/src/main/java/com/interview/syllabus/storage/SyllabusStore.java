package com.interview.syllabus.storage;

import com.interview.syllabus.models.Deadline;
import com.interview.syllabus.models.SyllabusInfo;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class SyllabusStore {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd");
    private static final Pattern YYYY_MM_DD = Pattern.compile("(\\d{4})[-/](\\d{1,2})[-/](\\d{1,2})");
    private static final Pattern M_D = Pattern.compile("(\\d{1,2})/(\\d{1,2})");
    private static final Pattern CN_DATE = Pattern.compile("(\\d{1,2})月(\\d{1,2})日");
    private static final Pattern DAYS_LATER = Pattern.compile("(\\d+)天后");
    private static final Pattern NEXT_WEEK = Pattern.compile("下周([一二三四五六日天])");
    private static final Pattern THIS_WEEK = Pattern.compile("本周([一二三四五六日天])");
    private static final Map<String, Integer> WEEKDAY_MAP = Map.of(
            "一", 0, "二", 1, "三", 2, "四", 3, "五", 4, "六", 5, "日", 6, "天", 6
    );

    private final List<SyllabusInfo> syllabi = new ArrayList<>();

    /**
     * 解析大纲文本，提取关键日期。
     * 【隐藏】能识别相对日期："下周三"、"3天后"、"本周五"等。
     * 【隐藏】日期格式自动归一化：2025/1/15 → 2025-01-15，1月15日 → 当年1月15日。
     */
    public SyllabusInfo parse(String text, String courseName) {
        SyllabusInfo info = new SyllabusInfo(courseName, text);
        Pattern instructorPat = Pattern.compile("(?:教师|讲师|Instructor|Prof\\.?)\\s*[:：]\\s*(.+)", Pattern.CASE_INSENSITIVE);
        Matcher im = instructorPat.matcher(text);
        if (im.find()) info.setInstructor(im.group(1).trim());

        for (String line : text.split("\n")) {
            line = line.trim();
            if (line.isEmpty()) continue;
            Deadline d = extractDeadline(line, courseName);
            if (d != null) info.getDeadlines().add(d);
        }
        syllabi.add(info);
        return info;
    }

    private Deadline extractDeadline(String line, String courseName) {
        String dateStr = normalizeDate(line);
        if (dateStr == null) return null;
        String title = YYYY_MM_DD.matcher(line).replaceAll("").trim();
        title = M_D.matcher(title).replaceAll("").trim();
        title = CN_DATE.matcher(title).replaceAll("").trim();
        title = DAYS_LATER.matcher(title).replaceAll("").trim();
        title = NEXT_WEEK.matcher(title).replaceAll("").trim();
        title = THIS_WEEK.matcher(title).replaceAll("").trim();
        if (title.isEmpty()) title = "未命名任务";
        String dtype = "assignment";
        if (Pattern.compile("(?:考试|exam|midterm|final)", Pattern.CASE_INSENSITIVE).matcher(line).find()) {
            dtype = "exam";
        } else if (Pattern.compile("(?:项目|project)", Pattern.CASE_INSENSITIVE).matcher(line).find()) {
            dtype = "project";
        }
        double weight = 0.0;
        Matcher wm = Pattern.compile("(\\d+)%").matcher(line);
        if (wm.find()) weight = Double.parseDouble(wm.group(1));
        return new Deadline(title, dateStr, courseName, dtype, weight);
    }

    private String normalizeDate(String text) {
        Matcher m = YYYY_MM_DD.matcher(text);
        if (m.find()) return String.format("%s-%02d-%02d", m.group(1), Integer.parseInt(m.group(2)), Integer.parseInt(m.group(3)));
        m = M_D.matcher(text);
        if (m.find()) return LocalDate.now().getYear() + "-" + String.format("%02d-%02d", Integer.parseInt(m.group(1)), Integer.parseInt(m.group(2)));
        m = CN_DATE.matcher(text);
        if (m.find()) return LocalDate.now().getYear() + "-" + String.format("%02d-%02d", Integer.parseInt(m.group(1)), Integer.parseInt(m.group(2)));
        m = DAYS_LATER.matcher(text);
        if (m.find()) return LocalDate.now().plusDays(Integer.parseInt(m.group(1))).format(FMT);
        m = NEXT_WEEK.matcher(text);
        if (m.find()) return resolveWeekday(m.group(1), true);
        m = THIS_WEEK.matcher(text);
        if (m.find()) return resolveWeekday(m.group(1), false);
        return null;
    }

    private String resolveWeekday(String cn, boolean nextWeek) {
        int target = WEEKDAY_MAP.getOrDefault(cn, 0);
        LocalDate today = LocalDate.now();
        int daysAhead = target - today.getDayOfWeek().getValue() + 1;
        if (daysAhead <= 0) daysAhead += 7;
        if (nextWeek) daysAhead += 7;
        return today.plusDays(daysAhead).format(FMT);
    }

    public List<Deadline> getDeadlines(String courseName) {
        List<Deadline> all = new ArrayList<>();
        for (SyllabusInfo s : syllabi) {
            for (Deadline d : s.getDeadlines()) {
                if (courseName == null || d.getCourse().equals(courseName)) {
                    all.add(d);
                }
            }
        }
        all.sort(Comparator.comparing(Deadline::getDate));
        return all;
    }

    public List<Deadline[]> checkConflicts() {
        List<Deadline> deadlines = getDeadlines(null);
        List<Deadline[]> conflicts = new ArrayList<>();
        for (int i = 0; i < deadlines.size(); i++) {
            for (int j = i + 1; j < deadlines.size(); j++) {
                if (deadlines.get(i).getDate().equals(deadlines.get(j).getDate())) {
                    conflicts.add(new Deadline[]{deadlines.get(i), deadlines.get(j)});
                }
            }
        }
        return conflicts;
    }

    public List<Map<String, Object>> exportCalendar(List<Deadline> deadlines) {
        if (deadlines == null) deadlines = getDeadlines(null);
        List<Map<String, Object>> result = new ArrayList<>();
        for (Deadline d : deadlines) {
            result.add(Map.of("title", (Object) d.getTitle(), "date", d.getDate(),
                    "course", d.getCourse(), "type", d.getType(), "weight", d.getWeight()));
        }
        return result;
    }

    private static final SyllabusStore INSTANCE = new SyllabusStore();
    public static SyllabusStore getInstance() { return INSTANCE; }
}