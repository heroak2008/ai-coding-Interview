package expansetracker;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import expansetracker.service.Analyzer;
import expansetracker.storage.CsvLoader;

import java.util.HashMap;
import java.util.Map;

/**
 * expense-tracker — 记账分析命令行工具。
 * 基线入口已完整实现。候选人需按 L1/L2/L3 扩展 argparse 参数。
 */
public class Main {
    public static void main(String[] args) {
        if (args.length < 1 || !args[0].equals("analyze")) {
            System.err.println("Usage: java -jar expense-tracker.jar analyze --input <csv-file>");
            System.exit(1);
        }

        String inputFile = null;
        for (int i = 1; i < args.length; i++) {
            if (args[i].equals("--input") && i + 1 < args.length) {
                inputFile = args[i + 1];
                i++;
            }
        }

        if (inputFile == null) {
            System.err.println("Error: --input is required");
            System.exit(1);
        }

        try {
            CsvLoader loader = new CsvLoader(inputFile);
            var expenses = loader.load();
            Analyzer analyzer = new Analyzer();
            Map<String, Object> result = analyzer.analyze(expenses);

            Gson gson = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();
            System.out.println(gson.toJson(result));
        } catch (Exception e) {
            System.err.println("错误: " + e.getMessage());
            System.exit(1);
        }
    }
}