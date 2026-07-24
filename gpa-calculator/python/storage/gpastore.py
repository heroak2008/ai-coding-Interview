"""GPA 计算存储层

提供课程管理和 GPA 计算的增删查操作。已完整实现，无需修改。
"""

from models.gpa import Course, GPAReport, GradeScale

_GRADE_POINTS = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "F": 0.0,
}


class GPAStore:
    """内存课程成绩存储"""

    def __init__(self):
        self._courses: list[Course] = []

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
            if c.name not in best or _GRADE_POINTS[c.grade] > _GRADE_POINTS[best[c.name].grade]:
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