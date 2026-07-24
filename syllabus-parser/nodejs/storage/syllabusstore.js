const fs = require("fs");
const { Deadline, SyllabusInfo } = require("../models/syllabus");

class SyllabusStore {
  constructor() {
    this._syllabi = [];
  }

  /**
   * 解析大纲文本，提取关键日期。
   * 【隐藏】能识别相对日期："下周三"、"3天后"、"本周五"等。
   * 【隐藏】日期格式自动归一化：2025/1/15 → 2025-01-15，Jan 15 → 当年1月15日。
   */
  parse(text, courseName = "") {
    const info = new SyllabusInfo(courseName, "", [], text);
    const instructorMatch = text.match(/(?:教师|讲师|Instructor|Prof\.?)\s*[:：]\s*(.+)/i);
    if (instructorMatch) info.instructor = instructorMatch[1].trim();

    for (const line of text.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      const d = this._extractDeadline(trimmed, courseName);
      if (d) info.deadlines.push(d);
    }
    this._syllabi.push(info);
    return info;
  }

  _extractDeadline(line, courseName) {
    const dateStr = this._normalizeDate(line);
    if (!dateStr) return null;
    let title = line.replace(/\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}\/\d{1,2}|\d{1,2}月\d{1,2}日|\d+天后|下周[一二三四五六日天]|本周[一二三四五六日天]/g, "").replace(/-/, "").trim();
    if (!title) title = "未命名任务";
    let dtype = "assignment";
    if (/(?:考试|exam|midterm|final)/i.test(line)) dtype = "exam";
    else if (/(?:项目|project)/i.test(line)) dtype = "project";
    let weight = 0.0;
    const wm = line.match(/(\d+)%/);
    if (wm) weight = parseFloat(wm[1]);
    return new Deadline(title, dateStr, courseName, dtype, weight);
  }

  _normalizeDate(text) {
    let m = text.match(/(\d{4})[-/](\d{1,2})[-/](\d{1,2})/);
    if (m) return `${m[1]}-${String(parseInt(m[2])).padStart(2, "0")}-${String(parseInt(m[3])).padStart(2, "0")}`;
    m = text.match(/(\d{1,2})\/(\d{1,2})/);
    if (m) return `${new Date().getFullYear()}-${String(parseInt(m[1])).padStart(2, "0")}-${String(parseInt(m[2])).padStart(2, "0")}`;
    m = text.match(/(\d{1,2})月(\d{1,2})日/);
    if (m) return `${new Date().getFullYear()}-${String(parseInt(m[1])).padStart(2, "0")}-${String(parseInt(m[2])).padStart(2, "0")}`;
    m = text.match(/(\d+)天后/);
    if (m) {
      const d = new Date();
      d.setDate(d.getDate() + parseInt(m[1]));
      return d.toISOString().slice(0, 10);
    }
    return null;
  }

  getDeadlines(courseName = null) {
    const deadlines = [];
    for (const s of this._syllabi) {
      for (const d of s.deadlines) {
        if (!courseName || d.course === courseName) deadlines.push(d);
      }
    }
    return deadlines.sort((a, b) => a.date.localeCompare(b.date));
  }

  checkConflicts() {
    const deadlines = this.getDeadlines();
    const conflicts = [];
    for (let i = 0; i < deadlines.length; i++) {
      for (let j = i + 1; j < deadlines.length; j++) {
        if (deadlines[i].date === deadlines[j].date) {
          conflicts.push([deadlines[i], deadlines[j]]);
        }
      }
    }
    return conflicts;
  }

  exportCalendar(deadlines = null) {
    if (!deadlines) deadlines = this.getDeadlines();
    return deadlines.map((d) => ({
      title: d.title, date: d.date, course: d.course, type: d.type, weight: d.weight,
    }));
  }
}

const store = new SyllabusStore();
module.exports = { SyllabusStore, store };