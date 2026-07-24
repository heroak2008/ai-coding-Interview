package com.interview.schedule;

import com.interview.schedule.commands.ScheduleCommands;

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
                case "check" -> ScheduleCommands.cmdCheck(args);
                case "add" -> ScheduleCommands.cmdAdd(args);
                case "free" -> ScheduleCommands.cmdFree(args);
                case "week" -> ScheduleCommands.cmdWeek(args);
                default -> {
                    System.out.println("Usage: mvn exec:java -Dexec.args=\"<check|add|free|week> [options]\"");
                    System.out.println();
                    System.out.println("Commands:");
                    System.out.println("  check  --date YYYY-MM-DD --start HH:MM --end HH:MM");
                    System.out.println("  add    --title NAME --date YYYY-MM-DD --start HH:MM --end HH:MM");
                    System.out.println("  free   --date YYYY-MM-DD");
                    System.out.println("  week");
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