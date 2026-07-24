const { Course, GPAReport } = require("../models/gpa");

const GRADE_POINTS = { A: 4.0, B: 3.0, C: 2.0, D: 1.0, F: 0.0 };

class GPAStore {
  constructor() {
    this._courses = [];
  }

  addCourse(name, credits, grade, isPassFail = false, semester = "") {
    grade = grade.toUpperCase();
    if (!GRADE_POINTS[grade]) {
      throw new Error(`Invalid grade: ${grade}`);
    }
    if (credits <= 0) {
      throw new Error(`Credits must be positive, got ${credits}`);
    }
    const course = new Course(name, credits, grade, isPassFail, semester);
    this._courses.push(course);
    return course;
  }

  /**
   * 计算加权平均 GPA。
   * 【隐藏】isPassFail=true 的课程不参与 GPA 计算。
   * 【隐藏】同名课程只取最高成绩（重修场景）。
   */
  calcGPA(semester = null) {
    let eligible = this._courses.filter((c) => !c.isPassFail);
    if (semester) {
      eligible = eligible.filter((c) => c.semester === semester);
    }
    const best = {};
    for (const c of eligible) {
      if (!best[c.name] || GRADE_POINTS[c.grade] > GRADE_POINTS[best[c.name].grade]) {
        best[c.name] = c;
      }
    }
    const courses = Object.values(best);
    if (courses.length === 0) {
      return new GPAReport(0.0, 0.0, 0);
    }
    const totalPoints = courses.reduce((s, c) => s + c.credits * GRADE_POINTS[c.grade], 0);
    const totalCredits = courses.reduce((s, c) => s + c.credits, 0);
    const gpa = Math.round((totalPoints / totalCredits) * 100) / 100;
    const details = courses.map((c) => ({
      name: c.name, credits: c.credits, grade: c.grade,
      points: GRADE_POINTS[c.grade],
    }));
    return new GPAReport(gpa, totalCredits, courses.length, details);
  }

  getCourses(semester = null) {
    if (semester) {
      return this._courses.filter((c) => c.semester === semester);
    }
    return [...this._courses];
  }

  predictGPA(plannedCourses) {
    const temp = new GPAStore();
    temp._courses = [...this._courses];
    for (const pc of plannedCourses) {
      temp.addCourse(pc.name, pc.credits, pc.grade, pc.isPassFail || false, pc.semester || "");
    }
    return temp.calcGPA();
  }

  listSemesters() {
    const semesters = new Set(this._courses.filter((c) => c.semester).map((c) => c.semester));
    return [...semesters].sort();
  }
}

const store = new GPAStore();

module.exports = { GPAStore, store, GRADE_POINTS };