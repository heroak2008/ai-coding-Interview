class Schedule {
  constructor(id, title, date, startTime, endTime, location = "") {
    this.id = id;
    this.title = title;
    this.date = date;
    this.startTime = startTime;
    this.endTime = endTime;
    this.location = location;
  }
}

class ConflictResult {
  constructor(schedule1Id, schedule1Title, schedule2Id, schedule2Title, overlapStart, overlapEnd) {
    this.schedule1Id = schedule1Id;
    this.schedule1Title = schedule1Title;
    this.schedule2Id = schedule2Id;
    this.schedule2Title = schedule2Title;
    this.overlapStart = overlapStart;
    this.overlapEnd = overlapEnd;
  }
}

module.exports = { Schedule, ConflictResult };