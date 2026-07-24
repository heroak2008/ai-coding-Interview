"""课程大纲解析存储层

提供大纲解析和日期提取操作。已完整实现，无需修改。
"""

import re
from datetime import date, timedelta

from models.syllabus import Deadline, SyllabusInfo


class SyllabusStore:
    """内存大纲解析存储"""

    def __init__(self):
        self._syllabi: list[SyllabusInfo] = []

    def parse(self, text: str, course_name: str = "") -> SyllabusInfo:
        """解析大纲文本，提取关键日期。

        【隐藏】能识别相对日期："下周三"、"3天后"、"本周五"等。
        【隐藏】日期格式自动归一化：2025/1/15 → 2025-01-15，Jan 15 → 当年1月15日。
        """
        info = SyllabusInfo(course_name=course_name, raw_text=text)
        instructor_match = re.search(
            r'(?:教师|讲师|Instructor|Prof\.?)\s*[:：]\s*(.+)',
            text, re.IGNORECASE,
        )
        if instructor_match:
            info.instructor = instructor_match.group(1).strip()

        for line in text.split("\n"):
            line = line.strip()
            if not line:
                continue
            d = self._extract_deadline(line, course_name)
            if d:
                info.deadlines.append(d)
        self._syllabi.append(info)
        return info

    def _extract_deadline(self, line: str, course_name: str) -> Deadline | None:
        """从一行文本中提取截止日期。"""
        date_str = self._normalize_date(line)
        if not date_str:
            return None
        title = re.sub(
            r'\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}/\d{1,2}|\d{1,2}月\d{1,2}日|'
            r'下周[一二三四五六日天]|本周[一二三四五六日天]|\d+天后',
            '', line,
        ).strip()
        if not title:
            title = "未命名任务"
        dtype = "assignment"
        if re.search(r'(?:考试|exam|midterm|final)', line, re.IGNORECASE):
            dtype = "exam"
        elif re.search(r'(?:项目|project)', line, re.IGNORECASE):
            dtype = "project"
        weight = 0.0
        weight_match = re.search(r'(\d+)%', line)
        if weight_match:
            weight = float(weight_match.group(1))
        return Deadline(title=title, date=date_str, course=course_name, type=dtype, weight=weight)

    def _normalize_date(self, text: str) -> str | None:
        """归一化日期格式。

        支持：YYYY-MM-DD、YYYY/MM/DD、M月D日、下周X、N天后、本周X。
        """
        m = re.search(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', text)
        if m:
            return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        m = re.search(r'(\d{1,2})/(\d{1,2})', text)
        if m:
            year = date.today().year
            return f"{year}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
        m = re.search(r'(\d{1,2})月(\d{1,2})日', text)
        if m:
            year = date.today().year
            return f"{year}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
        m = re.search(r'(\d+)天后', text)
        if m:
            d = date.today() + timedelta(days=int(m.group(1)))
            return d.isoformat()
        weekday_map = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}
        m = re.search(r'下周([一二三四五六日天])', text)
        if m:
            target = weekday_map[m.group(1)]
            today = date.today()
            days_ahead = target - today.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            days_ahead += 7
            return (today + timedelta(days=days_ahead)).isoformat()
        m = re.search(r'本周([一二三四五六日天])', text)
        if m:
            target = weekday_map[m.group(1)]
            today = date.today()
            days_ahead = target - today.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            return (today + timedelta(days=days_ahead)).isoformat()
        return None

    def get_deadlines(self, course_name: str | None = None) -> list[Deadline]:
        """查询所有截止日期，可按课程过滤。"""
        deadlines = []
        for s in self._syllabi:
            for d in s.deadlines:
                if course_name is None or d.course == course_name:
                    deadlines.append(d)
        return sorted(deadlines, key=lambda d: d.date)

    def check_conflicts(self) -> list[tuple[Deadline, Deadline]]:
        """检测同一天有多个截止日期的冲突。"""
        deadlines = self.get_deadlines()
        conflicts = []
        for i in range(len(deadlines)):
            for j in range(i + 1, len(deadlines)):
                if deadlines[i].date == deadlines[j].date:
                    conflicts.append((deadlines[i], deadlines[j]))
        return conflicts

    def export_calendar(self, deadlines: list[Deadline] | None = None) -> list[dict]:
        """导出为日历格式（结构化数据）。"""
        if deadlines is None:
            deadlines = self.get_deadlines()
        return [
            {"title": d.title, "date": d.date, "course": d.course,
             "type": d.type, "weight": d.weight}
            for d in deadlines
        ]


store = SyllabusStore()