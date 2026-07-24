package com.interview.habit;

import com.interview.habit.commands.HabitCommands;

import java.util.HashMap;
import java.util.Map;

public class Main {

    static Map<String, String> parseArgs(String[] argv) {
        Map<String, String> args = new HashMap<>();
        String command = null;
        for (int i = 0; i < argv.length; i++) {
            String a = argv[i];
            if (a.startsWith("--") && i + 1 < argv.length) {
                args.put(a.substring(2), argv[++i]);
            } else if (!a.startsWith("--")) {
                if (command == null) command = a;
            }
        }
        if (command != null) args.put("command", command);
        return args;
    }

    public static void main(String[] argv) {
        Map<String, String> args = parseArgs(argv);
        String command = args.getOrDefault("command", "");

        try {
            switch (command) {
                case "add" -> HabitCommands.cmdAdd(args);
                case "checkin" -> HabitCommands.cmdCheckin(args);
                case "streak" -> HabitCommands.cmdStreak(args);
                case "report" -> HabitCommands.cmdReport(args);
                default -> {
                    System.out.println("Usage: mvn exec:java -Dexec.args=\"<add|checkin|streak|report> [options]\"");
                    System.out.println();
                    System.out.println("Commands:");
                    System.out.println("  add      --name NAME --target N");
                    System.out.println("  checkin  --habit NAME [--date YYYY-MM-DD] [--note \"text\"]");
                    System.out.println("  streak   [--habit NAME]");
                    System.out.println("  report   --period week|month");
                }
            }
        } catch (IllegalArgumentException e) {
            System.err.println("错误: " + e.getMessage());
            System.exit(2);
        } catch (Exception e) {
            System.err.println("错误: " + e.getMessage());
            System.exit(1);
        }
    }
}