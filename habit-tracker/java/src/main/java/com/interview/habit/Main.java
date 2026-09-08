package com.interview.habit;

import com.interview.habit.commands.HabitCommands;
import com.interview.habit.storage.HabitStore;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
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

    static void initStore(Map<String, String> args) {
        if (args.containsKey("db")) {
            HabitStore persistentStore = new HabitStore(args.get("db"));
            HabitCommands.setStore(persistentStore);
        }
    }

    static void dispatch(Map<String, String> args) {
        String command = args.getOrDefault("command", "");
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
    }

    static String[] tokenize(String line) {
        return line.trim().split("\\s+");
    }

    public static void main(String[] argv) {
        if (argv.length >= 2 && argv[0].equals("--script")) {
            try (BufferedReader br = new BufferedReader(new FileReader(argv[1]))) {
                String line;
                while ((line = br.readLine()) != null) {
                    if (line.isBlank() || line.startsWith("#")) continue;
                    String[] tokens = tokenize(line);
                    Map<String, String> args = parseArgs(tokens);
                    try {
                        initStore(args);
                        dispatch(args);
                        System.out.println("---END---");
                    } catch (IllegalArgumentException e) {
                        System.err.println("错误: " + e.getMessage());
                        System.out.println("---EXIT:2---");
                    } catch (Exception e) {
                        System.err.println("错误: " + e.getMessage());
                        System.out.println("---EXIT:1---");
                    }
                }
            } catch (IOException e) {
                System.err.println("错误: " + e.getMessage());
                System.exit(1);
            }
            return;
        }

        Map<String, String> args = parseArgs(argv);
        try {
            initStore(args);
            dispatch(args);
        } catch (IllegalArgumentException e) {
            System.err.println("错误: " + e.getMessage());
            System.exit(2);

        }
    }
}
