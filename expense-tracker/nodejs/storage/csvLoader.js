import fs from 'fs';
import path from 'path';
import { Expense } from '../models/expense.js';

/**
 * CSV 数据加载层。
 * load() 已完整实现，无需修改。
 * detectDuplicates() 为 L3 预留骨架，排序逻辑需候选人按 L3 验收标准完善。
 */
export class CsvLoader {
  constructor(filePath) {
    if (!fs.existsSync(filePath)) {
      throw new Error(`CSV file not found: ${filePath}`);
    }
    this.filePath = filePath;
  }

  load() {
    const content = fs.readFileSync(this.filePath, 'utf-8');
    const lines = content.split('\n').filter((line) => line.trim());
    if (lines.length < 1) return [];

    const headers = lines[0].split(',');
    const expenses = [];

    for (let i = 1; i < lines.length; i++) {
      const values = lines[i].split(',');
      if (values.length < headers.length) continue;
      try {
        const row = {};
        for (let j = 0; j < headers.length; j++) {
          row[headers[j]] = values[j];
        }
        expenses.push(new Expense({
          id: row.id || '',
          date: row.date || '',
          amount: parseFloat(row.amount || '0'),
          category: row.category || '',
          description: row.description || '',
          paymentMethod: row.paymentMethod || '',
        }));
      } catch {
        continue;
      }
    }
    return expenses;
  }

  /**
   * 检测重复消费记录。
   * 判定条件：同金额 + 同分类 + 同日。
   * 返回重复组列表，每项含 amount, category, date, count, ids。
   * 按 count 降序排列，count 相同时按 date 升序排列（L3 验收标准第 2 条）。
   */
  static detectDuplicates(expenses) {
    const groups = new Map();
    for (const e of expenses) {
      const key = `${Math.round(e.amount * 100) / 100}|${e.category}|${e.date}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(e.id);
    }

    const duplicates = [];
    for (const [key, ids] of groups) {
      if (ids.length > 1) {
        const [amount, category, date] = key.split('|');
        duplicates.push({
          amount: parseFloat(amount),
          category,
          date,
          count: ids.length,
          ids,
        });
      }
    }

    duplicates.sort((a, b) => b.count - a.count);
    return duplicates;
  }
}