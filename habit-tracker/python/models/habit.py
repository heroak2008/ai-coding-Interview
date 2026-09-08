"""习惯打卡数据模型"""

from dataclasses import dataclass


@dataclass
class Habit:
    """习惯模型"""
    name: str
    target_days: int
    created_at: str


@dataclass
class CheckIn:
    """打卡记录模型"""
    habit_name: str
    date: str
    note: str = ""