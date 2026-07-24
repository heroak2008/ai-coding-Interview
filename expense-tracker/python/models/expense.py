"""记账数据模型"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Expense:
    """消费记录"""
    id: str
    date: str
    amount: float
    category: str
    description: str
    payment_method: str


@dataclass
class DateRange:
    """日期范围"""
    from_date: str
    to_date: str


@dataclass
class Summary:
    """消费统计摘要"""
    total: float
    count: int
    date_range: DateRange | None
    avg_amount: float