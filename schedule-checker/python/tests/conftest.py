"""测试辅助工具"""

from storage.schedulestore import ScheduleStore


class TempScheduleStore:
    """Context manager that creates a temp ScheduleStore with sample data.

    Creates 3 schedules on today:
      - 高数课 08:00-09:30
      - 英语课 10:00-11:30
      - 小组讨论 14:00-15:30
    """

    def __init__(self):
        self.store = ScheduleStore()

    def __enter__(self):
        from datetime import date
        today = date.today().isoformat()
        self.store.add_schedule("高数课", today, "08:00", "09:30")
        self.store.add_schedule("英语课", today, "10:00", "11:30")
        self.store.add_schedule("小组讨论", today, "14:00", "15:30")
        return self

    def __exit__(self, *args):
        pass