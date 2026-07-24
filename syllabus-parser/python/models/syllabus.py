"""课程大纲解析数据模型"""

from dataclasses import dataclass, field


@dataclass
class Deadline:
    """截止日期条目"""
    title: str
    date: str
    course: str
    type: str = "assignment"
    weight: float = 0.0


@dataclass
class SyllabusInfo:
    """大纲解析结果"""
    course_name: str
    instructor: str = ""
    deadlines: list[Deadline] = field(default_factory=list)
    raw_text: str = ""