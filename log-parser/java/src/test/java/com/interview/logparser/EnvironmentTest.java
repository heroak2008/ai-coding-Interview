package com.interview.logparser;

import com.interview.logparser.storage.LogStore;
import java.time.Duration;
import java.util.Map;
import java.util.stream.Collectors;

/** Standard-library environment checks; add business tests in ParseTest.java. */
public final class EnvironmentTest {
    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    public static void main(String[] argv) throws Exception {
        var store = new LogStore("sample-data/app.log");
        check(store.load().stream().filter(entry -> entry.valid()).count() == 4, "valid entries");
        check(store.load().stream().filter(entry -> !entry.valid()).count() == 1, "invalid entries");
        var counts = store.getStats(null).stream().collect(Collectors.toMap(item -> item.level(), item -> item.count()));
        check(counts.equals(Map.of("DEBUG", 1, "ERROR", 2, "INFO", 1, "WARN", 0)), "level counts");
        check(LogStore.normalizeMessage("request 123e4567-e89b-12d3-a456-426614174000 id 42").equals("request <UUID> id <N>"), "normalization");
        check(LogStore.floorDt(LogStore.parseTimestamp("2024-01-15 09:59:59"), Duration.ofMinutes(1)).toString().equals("2024-01-15T09:59"), "bucket boundary");
        var args = Main.parseArgs(new String[]{"errors", "sample-data/app.log", "--pattern", "Query failed", "--limit", "1"});
        check(args.pattern().equals("Query failed") && args.limit() == 1, "CLI arguments");
        System.out.println("Environment checks passed");
    }
}
