package expansetracker.service;

import expansetracker.model.Expense;
import expansetracker.model.Summary;
import expansetracker.model.DateRange;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 消费分析服务。
 * 基线 analyze() 已完整实现。
 * 候选人需按 L1/L2/L3 验收标准在本模块中扩展分组、预算、趋势、重复检测等功能。
 */
public class Analyzer {

    public Map<String, Object> analyze(List<Expense> expenses) {
        Map<String, Object> result = new LinkedHashMap<>();

        if (expenses.isEmpty()) {
            Map<String, Object> summary = new LinkedHashMap<>();
            summary.put("total", 0.0);
            summary.put("count", 0);
            summary.put("dateRange", null);
            summary.put("avgAmount", 0.0);
            result.put("summary", summary);
            result.put("expenses", new ArrayList<>());
            return result;
        }

        double total = 0;
        for (Expense e : expenses) {
            total += e.getAmount();
        }
        int count = expenses.size();

        List<String> dates = new ArrayList<>();
        for (Expense e : expenses) {
            if (e.getDate() != null && !e.getDate().isEmpty()) {
                dates.add(e.getDate());
            }
        }
        dates.sort(Comparator.naturalOrder());
        DateRange dateRange = null;
        if (!dates.isEmpty()) {
            dateRange = new DateRange(dates.get(0), dates.get(dates.size() - 1));
        }

        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("total", Math.round(total * 100) / 100.0);
        summary.put("count", count);
        summary.put("dateRange", dateRange);
        summary.put("avgAmount", Math.round((total / count) * 100) / 100.0);
        result.put("summary", summary);

        List<Map<String, Object>> expenseList = new ArrayList<>();
        for (Expense e : expenses) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("id", e.getId());
            item.put("date", e.getDate());
            item.put("amount", e.getAmount());
            item.put("category", e.getCategory());
            item.put("description", e.getDescription());
            item.put("paymentMethod", e.getPaymentMethod());
            expenseList.add(item);
        }
        result.put("expenses", expenseList);

        return result;
    }
}