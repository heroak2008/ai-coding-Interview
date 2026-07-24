"""消费分析服务

提供基线分析功能。已完整实现，无需修改。
"""

from models.expense import Expense, Summary, DateRange


def analyze(expenses: list[Expense]) -> dict:
    """分析消费记录，返回统计摘要和明细。"""
    if not expenses:
        return {
            "summary": {
                "total": 0.0,
                "count": 0,
                "dateRange": None,
                "avgAmount": 0.0,
            },
            "expenses": [],
        }

    total = sum(e.amount for e in expenses)
    count = len(expenses)
    dates = [e.date for e in expenses if e.date]
    date_range = None
    if dates:
        sorted_dates = sorted(dates)
        date_range = {
            "from": sorted_dates[0],
            "to": sorted_dates[-1],
        }

    return {
        "summary": {
            "total": round(total, 2),
            "count": count,
            "dateRange": date_range,
            "avgAmount": round(total / count, 2) if count > 0 else 0.0,
        },
        "expenses": [
            {
                "id": e.id,
                "date": e.date,
                "amount": e.amount,
                "category": e.category,
                "description": e.description,
                "paymentMethod": e.payment_method,
            }
            for e in expenses
        ],
    }