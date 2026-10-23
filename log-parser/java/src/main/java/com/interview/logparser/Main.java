package com.interview.logparser;

import com.interview.logparser.commands.ParseCommands;
import com.interview.logparser.models.CliArgs;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public final class Main {
    public static final String USAGE = "Usage: java -cp target/classes com.interview.logparser.Main <parse|stats|errors|timeline> <file> [--level LEVEL | --pattern REGEX --limit N | --interval 1m|1h|1d]";

    public static CliArgs parseArgs(String[] argv) {
        if (argv.length == 0 || Arrays.asList(argv).contains("--help") || Arrays.asList(argv).contains("-h")) return null;
        String command = argv[0];
        Map<String, List<String>> allowed = Map.of("parse", List.of(), "stats", List.of("level"), "errors", List.of("pattern", "limit"), "timeline", List.of("interval"));
        if (!allowed.containsKey(command)) throw new IllegalArgumentException("Unknown command: " + command);
        Map<String, String> options = new HashMap<>();
        String file = null;
        for (int i = 1; i < argv.length; i++) {
            String token = argv[i];
            if (token.startsWith("--")) {
                int equal = token.indexOf('=');
                String key = token.substring(2, equal < 0 ? token.length() : equal);
                if (!allowed.get(command).contains(key)) throw new IllegalArgumentException("Unknown option: " + token);
                String value;
                if (equal >= 0) value = token.substring(equal + 1);
                else {
                    if (++i >= argv.length) throw new IllegalArgumentException("Missing value: --" + key);
                    value = argv[i];
                }
                options.put(key, value);
            } else {
                if (file != null) throw new IllegalArgumentException("Only one input file is allowed");
                file = token;
            }
        }
        if (file == null || file.isEmpty()) throw new IllegalArgumentException("An input file is required");
        String interval = options.getOrDefault("interval", "1h");
        if (!List.of("1m", "1h", "1d").contains(interval)) throw new IllegalArgumentException("Invalid interval");
        Integer limit = options.containsKey("limit") ? Integer.valueOf(options.get("limit")) : null;
        return new CliArgs(command, file, options.get("level"), options.get("pattern"), limit, interval);
    }

    public static void main(String[] argv) {
        try {
            CliArgs args = parseArgs(argv);
            if (args == null) { System.out.println(USAGE); return; }
            switch (args.command()) {
                case "parse" -> ParseCommands.cmdParse(args);
                case "stats" -> ParseCommands.cmdStats(args);
                case "errors" -> ParseCommands.cmdErrors(args);
                case "timeline" -> ParseCommands.cmdTimeline(args);
            }
        } catch (Exception error) {
            System.err.println("错误: " + error.getMessage());
            System.exit(1);
        }
    }
}
