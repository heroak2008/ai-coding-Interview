package com.interview.gpa;

import com.interview.gpa.commands.GpaCommands;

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
                case "calc" -> GpaCommands.cmdCalc(args);
                case "detail" -> GpaCommands.cmdDetail(args);
                case "predict" -> GpaCommands.cmdPredict(args);
                case "rank" -> GpaCommands.cmdRank(args);
                default -> {
                    System.out.println("Usage: mvn exec:java -Dexec.args=\"<calc|detail|predict|rank> [options]\"");
                    System.out.println();
                    System.out.println("Commands:");
                    System.out.println("  calc     [--semester SEMESTER]");
                    System.out.println("  detail   [--semester SEMESTER]");
                    System.out.println("  predict  --plan \"OS:4:A,Net:3:B\"");
                    System.out.println("  rank");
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