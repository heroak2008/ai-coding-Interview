"""日程冲突检测数据模型"""

from dataclasses import dataclass


@dataclass
class Schedule:
    """日程模型"""
    id: str
    title: str
    date: str
    start_time: str
    end_time: str
    location: str = ""


@dataclass
class ConflictResult:
    """冲突检测结果"""
    schedule1_id: str
    schedule1_title: str
    schedule2_id: str
    schedule2_title: str
    overlap_start: str
    overlap_end: str