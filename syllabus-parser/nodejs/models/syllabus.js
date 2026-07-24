class Deadline {
  constructor(title, date, course, type = "assignment", weight = 0.0) {
    this.title = title;
    this.date = date;
    this.course = course;
    this.type = type;
    this.weight = weight;
  }
}

class SyllabusInfo {
  constructor(courseName, instructor = "", deadlines = [], rawText = "") {
    this.courseName = courseName;
    this.instructor = instructor;
    this.deadlines = deadlines;
    this.rawText = rawText;
  }
}

module.exports = { Deadline, SyllabusInfo };