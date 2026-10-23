package expensetracker.storage;

import expensetracker.model.Expense;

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
 * detectDuplicates() 为 L3 骨架方法，需候选人按 L3 验收标准完整实现。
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
            String[] headers = headerLine.replaceFirst("^\uFEFF", "").split(",");

            String line;
            while ((line = reader.readLine()) != null) {
                String[] values = line.split(",", -1);
                if (values.length < headers.length) continue;
                try {
                    Map<String, String> row = new LinkedHashMap<>();
                    for (int i = 0; i < headers.length; i++) {
                        row.put(headers[i], values[i]);
                    }
                    double amount = Double.parseDouble(row.getOrDefault("amount", ""));
                    if (!Double.isFinite(amount)) continue;
                    expenses.add(new Expense(
                        row.getOrDefault("id", ""),
                        row.getOrDefault("date", ""),
                        amount,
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
     * 检测重复消费记录（L3 需候选人实现）。
     * 判定条件：同金额 + 同分类 + 同日。
     * 返回重复组列表，每项含 amount, category, date, count, ids。
     * 按 count 降序排列，count 相同时按 date 升序排列（L3 验收标准第 2 条）。
     */
    public static List<Map<String, Object>> detectDuplicates(List<Expense> expenses) {
        // TODO: 候选人按 L3 验收标准实现重复检测逻辑
        return new ArrayList<>();
    }
}
