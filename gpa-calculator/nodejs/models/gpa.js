class Course {
  constructor(name, credits, grade, isPassFail = false, semester = "") {
    this.name = name;
    this.credits = credits;
    this.grade = grade.toUpperCase();
    this.isPassFail = isPassFail;
    this.semester = semester;
  }
}

class GPAReport {
  constructor(gpa, totalCredits, totalCourses, details = []) {
    this.gpa = gpa;
    this.totalCredits = totalCredits;
    this.totalCourses = totalCourses;
    this.details = details;
  }
}

module.exports = { Course, GPAReport };