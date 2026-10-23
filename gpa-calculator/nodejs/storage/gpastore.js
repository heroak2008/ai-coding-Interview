const fs = require("fs");
const path = require("path");
const { Course, GPAReport } = require("../models/gpa");

const GRADE_POINTS = { A: 4.0, B: 3.0, C: 2.0, D: 1.0, F: 0.0 };

class RuntimeError extends Error {
  constructor(message) {
    super(message);
    this.name = "RuntimeError";
  }
}

class GPAStore {
  constructor(dbPath = null) {
    this._courses = [];
    this._dbPath = dbPath;
    if (dbPath) {
      this._load();
    }
  }

  _load() {
    if (!fs.existsSync(this._dbPath)) {
      return;
    }
    let data;
    try {
      const raw = fs.readFileSync(this._dbPath, "utf-8");
      data = JSON.parse(raw);
    } catch (e) {
      if (e.code === "EACCES" || e.code === "EPERM") {
        throw new RuntimeError(`无权限读取文件: ${this._dbPath}`);
      }
      return;
    }
    for (const c of data.courses || []) {
      try {
        if (c.name == null || c.credits == null || c.grade == null) {
          continue;
        }
        this._courses.push(new Course(
          c.name,
          c.credits,
          c.grade,
          c.isPassFail || false,
          c.semester || ""
        ));
      } catch (_) {
        continue;
      }
    }
  }

  _save() {
    if (!this._dbPath) {
      return;
    }
    const dir = path.dirname(this._dbPath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    const data = {
      courses: this._courses.map((c) => ({
        name: c.name,
        credits: c.credits,
        grade: c.grade,
        isPassFail: c.isPassFail,
        semester: c.semester,
      })),
    };
    const tmpPath = this._dbPath + ".tmp";
    try {
      fs.writeFileSync(tmpPath, JSON.stringify(data, null, 2), "utf-8");
      fs.renameSync(tmpPath, this._dbPath);
    } catch (e) {
      if (e.code === "EACCES" || e.code === "EPERM") {
        throw new RuntimeError(`无权限写入文件: ${this._dbPath}`);
      }
      throw e;
    }
  }

  addCourse(name, credits, grade, isPassFail = false, semester = "") {
    grade = grade.toUpperCase();
    if (!Object.prototype.hasOwnProperty.call(GRADE_POINTS, grade)) {
      throw new Error(`Invalid grade: ${grade}`);
    }
    if (credits <= 0) {
      throw new Error(`Credits must be positive, got ${credits}`);
    }
    const course = new Course(name, credits, grade, isPassFail, semester);
    this._courses.push(course);
    this._save();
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
      if (!best[c.name] || c.grade > best[c.name].grade) {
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

module.exports = { GPAStore, RuntimeError, store, GRADE_POINTS };
