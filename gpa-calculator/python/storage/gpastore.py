"""GPA 计算存储层

提供课程管理和 GPA 计算的增删查操作。
"""

import json
from datetime import date
from pathlib import Path

from models.gpa import Course, GPAReport, GradeScale

_GRADE_POINTS = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "F": 0.0,
}


class GPAStore:
    """课程成绩存储（支持内存模式与 --db 持久化模式）"""

    def __init__(self, db_path: str | None = None):
        self._courses: list[Course] = []
        self._db_path = db_path
        if db_path:
            self._load()

    def _load(self):
        """从 JSON 文件加载数据。

        【隐藏】文件不存在时自动创建空存储（不报错）
        【隐藏】文件内容不是合法 JSON 时自动重建空存储（不报错）
        【隐藏】JSON 中缺少 courses 字段时用默认空值填充
        【隐藏】单条记录字段缺失时跳过该条（不中断整体加载）
        """
        p = Path(self._db_path)
        if not p.exists():
            return
        try:
            raw = p.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return
        except PermissionError:
            raise RuntimeError(f"无权限读取文件: {self._db_path}")
        for c in data.get("courses", []):
            try:
                self._courses.append(Course(
                    name=c["name"],
                    credits=float(c["credits"]),
                    grade=c["grade"],
                    is_pass_fail=c.get("is_pass_fail", False),
                    semester=c.get("semester", ""),
                ))
            except (KeyError, TypeError, ValueError):
                continue

    def _save(self):
        """将数据写入 JSON 文件。

        【隐藏】写入前先写临时文件再原子重命名，防止写入中途崩溃导致数据丢失
        【隐藏】目录不存在时自动创建
        """
        if not self._db_path:
            return
        p = Path(self._db_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "courses": [
                {"name": c.name, "credits": c.credits, "grade": c.grade,
                 "is_pass_fail": c.is_pass_fail, "semester": c.semester}
                for c in self._courses
            ],
        }
        tmp = p.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(p)
        except PermissionError:
            raise RuntimeError(f"无权限写入文件: {self._db_path}")

    def add_course(self, name: str, credits: float, grade: str,
                   is_pass_fail: bool = False, semester: str = "") -> Course:
        """添加课程成绩。grade 不合法时抛 ValueError。"""
        grade = grade.upper()
        if grade not in _GRADE_POINTS:
            raise ValueError(f"Invalid grade: {grade}")
        if credits <= 0:
            raise ValueError(f"Credits must be positive, got {credits}")
        course = Course(
            name=name, credits=credits, grade=grade,
            is_pass_fail=is_pass_fail, semester=semester,
        )
        self._courses.append(course)
        self._save()
        return course

    def calc_gpa(self, semester: str | None = None) -> GPAReport:
        """计算 GPA。

        加权平均：GPA = Σ(学分 × 绩点) / Σ(学分)
        【隐藏】is_pass_fail=True 的课程不参与 GPA 计算。
        【隐藏】重修课程只取最高成绩（同 name 取最高绩点的那条）。
        """
        eligible = [c for c in self._courses if not c.is_pass_fail]
        if semester:
            eligible = [c for c in eligible if c.semester == semester]
        best = {}
        for c in eligible:
            if c.name not in best or c.grade > best[c.name].grade:
                best[c.name] = c
        courses = list(best.values())
        if not courses:
            return GPAReport(gpa=0.0, total_credits=0.0, total_courses=0)
        total_points = sum(c.credits * _GRADE_POINTS[c.grade] for c in courses)
        total_credits = sum(c.credits for c in courses)
        gpa = round(total_points / total_credits, 2)
        details = [
            {"name": c.name, "credits": c.credits, "grade": c.grade,
             "points": _GRADE_POINTS[c.grade]}
            for c in courses
        ]
        return GPAReport(
            gpa=gpa, total_credits=total_credits,
            total_courses=len(courses), details=details,
        )

    def get_courses(self, semester: str | None = None) -> list[Course]:
        """查询课程列表，可按学期过滤。"""
        if semester:
            return [c for c in self._courses if c.semester == semester]
        return list(self._courses)

    def predict_gpa(self, planned_courses: list[dict]) -> GPAReport:
        """预测 GPA：在已有课程基础上加入计划课程后重新计算。"""
        temp = GPAStore()
        for c in self._courses:
            temp._courses.append(c)
        for pc in planned_courses:
            temp.add_course(**pc)
        return temp.calc_gpa()

    def list_semesters(self) -> list[str]:
        """列出所有有记录的学期。"""
        return sorted(set(c.semester for c in self._courses if c.semester))


store = GPAStore()
