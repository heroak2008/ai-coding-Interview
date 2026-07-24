package com.interview.syllabus;

import com.interview.syllabus.commands.SyllabusCommands;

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
                case "parse" -> SyllabusCommands.cmdParse(args);
                case "calendar" -> SyllabusCommands.cmdCalendar(args);
                case "conflict" -> SyllabusCommands.cmdConflict(args);
                case "export" -> SyllabusCommands.cmdExport(args);
                default -> {
                    System.out.println("Usage: mvn exec:java -Dexec.args=\"<parse|calendar|conflict|export> [options]\"");
                    System.out.println();
                    System.out.println("Commands:");
                    System.out.println("  parse    --file FILE [--course NAME]");
                    System.out.println("  calendar [--course NAME]");
                    System.out.println("  conflict");
                    System.out.println("  export   --format json|csv");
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