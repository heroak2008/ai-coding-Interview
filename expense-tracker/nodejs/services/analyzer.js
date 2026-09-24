import { Expense } from '../models/expense.js';

/**
 * 消费分析服务。
 * 基线 analyze() 已完整实现。
 * 候选人需按 L1/L2/L3 验收标准在本模块中扩展分组、预算、趋势、重复检测等功能。
 */
export function analyze(expenses) {
  if (!expenses || expenses.length === 0) {
    return {
      summary: {
        total: 0.0,
        count: 0,
        dateRange: null,
        avgAmount: 0.0,
      },
      expenses: [],
    };
  }

  const total = expenses.reduce((sum, e) => sum + e.amount, 0);
  const count = expenses.length;

  const dates = expenses.map((e) => e.date).filter(Boolean).sort();
  const dateRange = dates.length > 0 ? { from: dates[0], to: dates[dates.length - 1] } : null;

  return {
    summary: {
      total: Math.round(total * 100) / 100,
      count,
      dateRange,
      avgAmount: Math.round((total / count) * 100) / 100,
    },
    expenses: expenses.map((e) => e.toJSON()),
  };
}