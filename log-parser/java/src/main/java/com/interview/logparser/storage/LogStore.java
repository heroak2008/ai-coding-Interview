package com.interview.logparser.storage;

import com.interview.logparser.models.LogEntry;
import com.interview.logparser.models.LevelStats;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/** Provided file reader and helper APIs. Aggregation belongs to the commands. */
public final class LogStore {
    public static final List<String> VALID_LEVELS = List.of("DEBUG", "ERROR", "INFO", "WARN");
    public static final String DEFAULT_ERROR_PATTERN = "ERROR|Exception|Failed";
    private static final Pattern LINE = Pattern.compile("^(\\d{4}-\\d{2}-\\d{2}\\s+\\d{2}:\\d{2}:\\d{2})\\s+(DEBUG|INFO|WARN|ERROR)\\s+\\[([^\\]]*)\\]\\s+(.*)$");
    private final Path path;
    private List<LogEntry> entries;

    public LogStore(String filename) throws IOException {
        path = Path.of(filename);
        if (!Files.exists(path)) throw new IOException("Log file not found: " + filename);
    }

    public List<LogEntry> load() throws IOException {
        if (entries != null) return entries;
        entries = new ArrayList<>();
        String content = Files.readString(path, StandardCharsets.UTF_8).replaceFirst("^\uFEFF", "");
        for (String line : content.split("\\r?\\n", -1)) {
            if (!line.isBlank()) entries.add(parseLine(line));
        }
        return entries;
    }

    public LogEntry parseLine(String line) {
        var match = LINE.matcher(line);
        if (match.matches()) return new LogEntry(match.group(1), match.group(2), match.group(4), match.group(3), line, true);
        return new LogEntry("", "", "", "", line, false);
    }

    public List<LevelStats> getStats(String level) throws IOException {
        String selected = level == null ? null : level.toUpperCase(Locale.ROOT);
        if (selected != null && !VALID_LEVELS.contains(selected)) throw new IllegalArgumentException("Invalid level: " + level);
        List<LogEntry> valid = load().stream().filter(entry -> entry.valid() && (selected == null || selected.equals(entry.level()))).toList();
        List<LevelStats> result = new ArrayList<>();
        for (String name : VALID_LEVELS) {
            int count = (int) valid.stream().filter(entry -> name.equals(entry.level())).count();
            double percentage = valid.isEmpty() ? 0 : Math.round(count * 10000.0 / valid.size()) / 100.0;
            result.add(new LevelStats(name, count, percentage));
        }
        return result;
    }

    public List<LogEntry> getErrors(String pattern, Integer limit) throws IOException {
        // Return raw matching entries. Grouping and limiting patterns belong to commands.
        var regex = Pattern.compile(pattern == null ? DEFAULT_ERROR_PATTERN : pattern, Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
        return load().stream().filter(entry -> entry.valid() && regex.matcher(entry.message()).find()).toList();
    }

    public List<LogEntry> getTimeline(String interval) throws IOException {
        return load().stream().filter(LogEntry::valid).toList();
    }

    public static String normalizeMessage(String message) {
        String result = message.replaceAll("(?i)\\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\\b", "<UUID>");
        return result.replaceAll("\\b\\d+\\.?\\d*\\b", "<N>");
    }

    public static LocalDateTime parseTimestamp(String timestamp) {
        return LocalDateTime.parse(timestamp.replaceAll("\\s+", " "), DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss"));
    }

    public static LocalDateTime floorDt(LocalDateTime date, Duration duration) {
        long seconds = duration.getSeconds();
        if (seconds <= 0 || duration.getNano() != 0) throw new IllegalArgumentException("Bucket duration must be positive whole seconds");
        LocalDateTime epoch = LocalDateTime.of(2000, 1, 1, 0, 0);
        long elapsed = Duration.between(epoch, date).getSeconds();
        return epoch.plusSeconds(Math.floorDiv(elapsed, seconds) * seconds);
    }
}
