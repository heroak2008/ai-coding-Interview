package expansetracker.storage;

import expansetracker.model.Expense;

import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * CSV 数据加载层。
 * load() 已完整实现，无需修改。
 * detectDuplicates() 为 L3 预留骨架，排序逻辑需候选人按 L3 验收标准完善。
 */
public class CsvLoader {
    private final Path path;

    public CsvLoader(String filePath) {
        Path p = Path.of(filePath);
        if (!Files.exists(p)) {
            throw new RuntimeException("CSV file not found: " + filePath);
        }
        this.path = p;
    }

    public List<Expense> load() {
        List<Expense> expenses = new ArrayList<>();
        try (BufferedReader reader = new BufferedReader(
                new InputStreamReader(new FileInputStream(path.toFile()), StandardCharsets.UTF_8))) {
            String headerLine = reader.readLine();
            if (headerLine == null) return expenses;
            String[] headers = headerLine.split(",");

            String line;
            while ((line = reader.readLine()) != null) {
                String[] values = line.split(",", -1);
                if (values.length < headers.length) continue;
                try {
                    Map<String, String> row = new LinkedHashMap<>();
                    for (int i = 0; i < headers.length; i++) {
                        row.put(headers[i], values[i]);
                    }
                    expenses.add(new Expense(
                        row.getOrDefault("id", ""),
                        row.getOrDefault("date", ""),
                        Double.parseDouble(row.getOrDefault("amount", "0")),
                        row.getOrDefault("category", ""),
                        row.getOrDefault("description", ""),
                        row.getOrDefault("paymentMethod", "")
                    ));
                } catch (NumberFormatException e) {
                    continue;
                }
            }
        } catch (IOException e) {
            throw new RuntimeException("Failed to read CSV: " + e.getMessage(), e);
        }
        return expenses;
    }

    /**
     * 检测重复消费记录。
     * 判定条件：同金额 + 同分类 + 同日。
     * 返回重复组列表，每项含 amount, category, date, count, ids。
     * 按 count 降序排列，count 相同时按 date 升序排列（L3 验收标准第 2 条）。
     */
    public static List<Map<String, Object>> detectDuplicates(List<Expense> expenses) {
        Map<String, List<String>> groups = new LinkedHashMap<>();
        for (Expense e : expenses) {
            String key = Math.round(e.getAmount() * 100) / 100.0 + "|" + e.getCategory() + "|" + e.getDate();
            groups.computeIfAbsent(key, k -> new ArrayList<>()).add(e.getId());
        }

        List<Map<String, Object>> duplicates = new ArrayList<>();
        for (Map.Entry<String, List<String>> entry : groups.entrySet()) {
            if (entry.getValue().size() > 1) {
                String[] parts = entry.getKey().split("\\|", 3);
                Map<String, Object> dup = new LinkedHashMap<>();
                dup.put("amount", Double.parseDouble(parts[0]));
                dup.put("category", parts[1]);
                dup.put("date", parts[2]);
                dup.put("count", entry.getValue().size());
                dup.put("ids", entry.getValue());
                duplicates.add(dup);
            }
        }

        duplicates.sort((a, b) -> Integer.compare((int) b.get("count"), (int) a.get("count")));
        return duplicates;
    }
}