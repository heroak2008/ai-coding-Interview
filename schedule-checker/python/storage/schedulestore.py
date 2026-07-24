"""日程冲突检测存储层

提供日程管理和冲突检测操作。已完整实现，无需修改。
"""

import re
from datetime import date

from models.schedule import ConflictResult, Schedule


def _time_to_minutes(t: str) -> int:
    """将 HH:MM 转换为分钟数。"""
    if not re.match(r"^\d{2}:\d{2}$", t):
        raise ValueError(f"Invalid time format: {t}, expected HH:MM")
    h, m = t.split(":")
    return int(h) * 60 + int(m)


class ScheduleStore:
    """内存日程存储"""

    def __init__(self):
        self._schedules: dict[str, Schedule] = {}
        self._next_id = 1

    def add_schedule(self, title: str, date_str: str,
                     start_time: str, end_time: str,
                     location: str = "") -> Schedule:
        """添加日程。

        Raises:
            ValueError: 日期格式非法、开始时间>=结束时间
        """
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            raise ValueError(f"Invalid date format: {date_str}, expected YYYY-MM-DD")
        start_min = _time_to_minutes(start_time)
        end_min = _time_to_minutes(end_time)
        if start_min >= end_min:
            raise ValueError(f"Start time ({start_time}) must be before end time ({end_time})")
        sid = str(self._next_id)
        self._next_id += 1
        schedule = Schedule(
            id=sid, title=title, date=date_str,
            start_time=start_time, end_time=end_time, location=location,
        )
        self._schedules[sid] = schedule
        return schedule

    def check_conflict(self, date_str: str, start_time: str,
                       end_time: str) -> list[ConflictResult]:
        """检查指定时段是否与已有日程冲突。

        【隐藏】相邻时段不算冲突（8:00-9:00 和 9:00-10:00 可以共存）。
        只有严格的时间重叠才算冲突。
        """
        start_min = _time_to_minutes(start_time)
        end_min = _time_to_minutes(end_time)
        conflicts = []
        for s in self._schedules.values():
            if s.date != date_str:
                continue
            s_start = _time_to_minutes(s.start_time)
            s_end = _time_to_minutes(s.end_time)
            if start_min < s_end and end_min > s_start:
                overlap_start = max(start_min, s_start)
                overlap_end = min(end_min, s_end)
                conflicts.append(ConflictResult(
                    schedule1_id=s.id, schedule1_title=s.title,
                    schedule2_id="new", schedule2_title="new",
                    overlap_start=f"{overlap_start // 60:02d}:{overlap_start % 60:02d}",
                    overlap_end=f"{overlap_end // 60:02d}:{overlap_end % 60:02d}",
                ))
        return conflicts

    def get_schedules(self, date_str: str | None = None) -> list[Schedule]:
        """查询日程列表，可按日期过滤。"""
        schedules = list(self._schedules.values())
        if date_str:
            schedules = [s for s in schedules if s.date == date_str]
        return sorted(schedules, key=lambda s: (s.date, s.start_time))

    def find_free_slots(self, date_str: str,
                        start: str = "08:00", end: str = "22:00") -> list[dict]:
        """查找指定日期的空闲时段。

        【隐藏】跨天日程会被拆分（split_overnight 逻辑），
        但本存储层暂不处理跨天，跨天日程按当天部分计算。
        """
        day_schedules = [s for s in self._schedules.values() if s.date == date_str]
        day_schedules.sort(key=lambda s: _time_to_minutes(s.start_time))
        start_min = _time_to_minutes(start)
        end_min = _time_to_minutes(end)
        free = []
        current = start_min
        for s in day_schedules:
            s_start = _time_to_minutes(s.start_time)
            s_end = _time_to_minutes(s.end_time)
            if current < s_start:
                free.append({
                    "start": f"{current // 60:02d}:{current % 60:02d}",
                    "end": f"{s_start // 60:02d}:{s_start % 60:02d}",
                })
            current = max(current, s_end)
        if current < end_min:
            free.append({
                "start": f"{current // 60:02d}:{current % 60:02d}",
                "end": f"{end_min // 60:02d}:{end_min % 60:02d}",
            })
        return free

    def delete_schedule(self, schedule_id: str) -> bool:
        """删除日程。"""
        if schedule_id in self._schedules:
            del self._schedules[schedule_id]
            return True
        return False


store = ScheduleStore()