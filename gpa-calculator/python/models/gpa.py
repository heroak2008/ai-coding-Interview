"""GPA 计算器数据模型"""

from dataclasses import dataclass, field
from enum import Enum


class GradeScale(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


@dataclass
class Course:
    """课程成绩模型"""
    name: str
    credits: float
    grade: str
    is_pass_fail: bool = False
    semester: str = ""


@dataclass
class GPAReport:
    """GPA 报告模型"""
    gpa: float
    total_credits: float
    total_courses: int
    details: list[dict] = field(default_factory=list)